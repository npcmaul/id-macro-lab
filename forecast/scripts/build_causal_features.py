"""S1.1 strictly causal daily and monthly feature builder (stdlib, zero network).

Executes on Google Colab CPU via:
    bash scripts/run_on_colab.sh scripts/build_causal_features.py --payload-hex "$HEX"

Emits:
  - data/processed/daily_causal_features_2000_2025.csv
  - data/processed/monthly_emp_features_2000_2025.csv
  - data/processed/s11_data_summary.json
"""

from __future__ import annotations

import argparse
import base64
import bisect
import csv
import hashlib
import io
import json
import math
import re
import tempfile
import zlib
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

START_DATE = "2000-01-01"
CUTOFF_DATE = "2025-12-31"
RAW_KEYS = (
    "usdidr_d", "ihsg_d", "eido_d", "us10y_d", "vix_d",
    "id10y_m", "id_reserves_m", "id_cpi_m",
)
OUT_DAILY = "data/processed/daily_causal_features_2000_2025.csv"
OUT_MONTHLY = "data/processed/monthly_emp_features_2000_2025.csv"
OUT_SUMMARY = "data/processed/s11_data_summary.json"
OUT_KEY_MAP = {OUT_DAILY: "DAILY", OUT_MONTHLY: "MONTHLY", OUT_SUMMARY: "SUMMARY"}
SHA256_RE = re.compile(r"OUT_SHA256_([A-Z0-9_]+)=([0-9a-f]{64})")
BINARY_DAILY = ("y_fx_20d_gt3", "y_fx_60d_gt5", "y_ihsg_dd_20d_lt_m5", "y_ihsg_dd_60d_lt_m10")
Series = list[tuple[str, float]]

DAILY_COLS = (
    "date", "usdidr_close", "ihsg_close", "eido_close",
    "fx_rv_5d", "fx_rv_20d", "fx_rv_60d", "fx_ret_5d", "fx_ret_20d", "fx_ret_60d",
    "fx_dd_60d", "fx_dd_252d",
    "ihsg_rv_5d", "ihsg_rv_20d", "ihsg_rv_60d", "ihsg_ret_5d", "ihsg_ret_20d", "ihsg_ret_60d",
    "ihsg_dd_60d", "ihsg_dd_252d",
    "eido_ret_20d", "eido_rv_20d", "eido_dd_60d",
    "vix_level", "vix_chg_5d", "vix_chg_20d", "vix_pct_60d",
    "us10y_level", "us10y_chg_20d_bps", "us10y_chg_60d_bps",
    "id10y_m_lag1", "id_us_spread_10y", "id_reserves_yoy_lag2", "id_cpi_yoy_lag2",
    "y_fx_20d", "y_fx_60d", "y_fx_20d_gt3", "y_fx_60d_gt5",
    "y_ihsg_dd_20d", "y_ihsg_dd_60d", "y_ihsg_dd_20d_lt_m5", "y_ihsg_dd_60d_lt_m10",
)
MONTHLY_COLS = (
    "month", "usdidr_m", "d_usdidr_m", "id_reserves_m", "d_reserves_m",
    "id10y_m", "d_id10y_m", "id_cpi_yoy_m", "z_d_usdidr_m", "z_d_reserves_m",
    "emp_m", "z_d_id10y_m", "emp_with_rate_m", "emp_q85_m", "y_emp_next_gt_q85",
    "emp_lag1", "emp_lag2", "d_usdidr_lag1", "d_reserves_lag1",
    "vix_m_avg", "us10y_m_end", "id_us_spread_m_end", "id_cpi_yoy_lag1",
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fmt(val: float | None) -> str:
    return "" if val is None or not math.isfinite(val) else f"{val:.8f}"


def _add_months(ym: str, k: int) -> str:
    y, m = int(ym[:4]), int(ym[5:7]) + k
    y += (m - 1) // 12
    m = ((m - 1) % 12) + 1
    return f"{y:04d}-{m:02d}-01"


def _month_range(start_ym: str, end_ym: str) -> list[str]:
    out: list[str] = []
    cur = f"{start_ym[:7]}-01"
    end = f"{end_ym[:7]}-01"
    while cur <= end:
        out.append(cur)
        cur = _add_months(cur[:7], 1)
    return out


def _days_between(d_old: str, d_new: str) -> int:
    return (date.fromisoformat(d_new) - date.fromisoformat(d_old)).days


def _quantile(vals: list[float], q: float) -> float:
    s = sorted(vals)
    pos = q * (len(s) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (pos - lo) * (s[hi] - s[lo])


def _pct_rank_last(window: list[float]) -> float:
    x = window[-1]
    less = sum(1 for v in window if v < x)
    eq = sum(1 for v in window if v == x)
    return 100.0 * (less + 0.5 * (eq + 1)) / len(window)


def _load_series_csv(path: Path) -> Series:
    by_date: dict[str, float] = {}
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        next(reader, None)
        for row in reader:
            if len(row) < 2 or not row[1].strip():
                continue
            val = float(row[1])
            if math.isfinite(val):
                by_date[row[0].strip()] = val
    return sorted(by_date.items())


def _asof_lookup(
    dates: list[str],
    rows: list[dict[str, float | None]],
    target_d: str,
    max_lag_days: int | None,
    strict_before: bool = False,
) -> dict[str, float | None]:
    pos = (
        bisect.bisect_left(dates, target_d)
        if strict_before
        else bisect.bisect_right(dates, target_d)
    )
    idx = pos - 1
    if idx < 0:
        return {}
    if max_lag_days is not None and _days_between(dates[idx], target_d) > max_lag_days:
        return {}
    return rows[idx]


def _asset_feature_rows(
    series: Series, prefix: str, include_long: bool
) -> tuple[list[str], list[dict[str, float | None]]]:
    dates = [d for d, _ in series]
    px = [v for _, v in series]
    lrs: list[float | None] = [None] + [
        math.log(px[i] / px[i - 1]) * 100.0 for i in range(1, len(px))
    ]
    rows: list[dict[str, float | None]] = []
    for i, p in enumerate(px):
        rec: dict[str, float | None] = {f"{prefix}_close": p}
        rv_ws = (5, 20, 60) if include_long else (20,)
        dd_ws = (60, 252) if include_long else (60,)
        for w in rv_ws:
            if i >= w:
                seg = [x for x in lrs[i - w + 1 : i + 1] if x is not None]
                rec[f"{prefix}_rv_{w}d"] = (
                    math.sqrt(sum(x * x for x in seg) / w) if len(seg) == w else None
                )
                rec[f"{prefix}_ret_{w}d"] = math.log(p / px[i - w]) * 100.0
            else:
                rec[f"{prefix}_rv_{w}d"] = None
                rec[f"{prefix}_ret_{w}d"] = None
        for w in dd_ws:
            if i >= w - 1:
                hi = max(px[i - w + 1 : i + 1])
                rec[f"{prefix}_dd_{w}d"] = (p / hi - 1.0) * 100.0
            else:
                rec[f"{prefix}_dd_{w}d"] = None
        rows.append(rec)
    return dates, rows


def _forward_fx_targets(series: Series) -> dict[str, dict[str, float | None]]:
    px = [v for _, v in series]
    out: dict[str, dict[str, float | None]] = {}
    for i, (d, p) in enumerate(series):
        y20 = math.log(px[i + 20] / p) * 100.0 if i + 20 < len(px) else None
        y60 = math.log(px[i + 60] / p) * 100.0 if i + 60 < len(px) else None
        out[d] = {
            "y_fx_20d": y20,
            "y_fx_60d": y60,
            "y_fx_20d_gt3": None if y20 is None else (1.0 if y20 > 3.0 else 0.0),
            "y_fx_60d_gt5": None if y60 is None else (1.0 if y60 > 5.0 else 0.0),
        }
    return out


def _forward_dd_targets(series: Series) -> dict[str, dict[str, float | None]]:
    px = [v for _, v in series]
    out: dict[str, dict[str, float | None]] = {}
    for i, (d, p) in enumerate(series):
        d20 = (min(px[i + 1 : i + 21]) / p - 1.0) * 100.0 if i + 20 < len(px) else None
        d60 = (min(px[i + 1 : i + 61]) / p - 1.0) * 100.0 if i + 60 < len(px) else None
        out[d] = {
            "y_ihsg_dd_20d": d20,
            "y_ihsg_dd_60d": d60,
            "y_ihsg_dd_20d_lt_m5": None if d20 is None else (1.0 if d20 < -5.0 else 0.0),
            "y_ihsg_dd_60d_lt_m10": None if d60 is None else (1.0 if d60 < -10.0 else 0.0),
        }
    return out


def _lagged_monthly(
    series: Series, col_name: str, months_lag: int, yoy: bool
) -> tuple[list[str], list[dict[str, float | None]]]:
    by_m = {d[:7]: v for d, v in sorted(series)}
    avail: list[tuple[str, dict[str, float | None]]] = []
    for ym, val in sorted(by_m.items()):
        if yoy:
            prev_ym = _add_months(ym, -12)[:7]
            if prev_ym not in by_m or by_m[prev_ym] <= 0.0:
                continue
            out_val = (val / by_m[prev_ym] - 1.0) * 100.0
        else:
            out_val = val
        avail.append((_add_months(ym, months_lag), {col_name: out_val}))
    avail.sort(key=lambda x: x[0])
    return [d for d, _ in avail], [r for _, r in avail]


def build_daily_features(series_map: dict[str, Series]) -> list[dict[str, Any]]:
    """Build strictly causal daily features and forward targets on <= 2025-12-31."""
    fx_s = sorted(series_map["usdidr_d"])
    ihsg_s = sorted(series_map["ihsg_d"])
    eido_s = sorted(series_map["eido_d"])
    vix_s = sorted(series_map["vix_d"])
    us10_s = sorted(series_map["us10y_d"])

    fx_d, fx_r = _asset_feature_rows(fx_s, "fx", True)
    ih_d, ih_r = _asset_feature_rows(ihsg_s, "ihsg", True)
    ei_d, ei_r = _asset_feature_rows(eido_s, "eido", False)
    vix_d = [d for d, _ in vix_s]
    vix_v = [v for _, v in vix_s]
    vix_r: list[dict[str, float | None]] = [
        {
            "vix_level": v,
            "vix_chg_5d": v - vix_v[i - 5] if i >= 5 else None,
            "vix_chg_20d": v - vix_v[i - 20] if i >= 20 else None,
            "vix_pct_60d": _pct_rank_last(vix_v[i - 59 : i + 1]) if i >= 59 else None,
        }
        for i, v in enumerate(vix_v)
    ]
    us_d = [d for d, _ in us10_s]
    us_v = [v for _, v in us10_s]
    us_r: list[dict[str, float | None]] = [
        {
            "us10y_level": v,
            "us10y_chg_20d_bps": (v - us_v[i - 20]) * 100.0 if i >= 20 else None,
            "us10y_chg_60d_bps": (v - us_v[i - 60]) * 100.0 if i >= 60 else None,
        }
        for i, v in enumerate(us_v)
    ]
    m_lags = (
        (*_lagged_monthly(series_map["id10y_m"], "id10y_m_lag1", 1, False), 62),
        (*_lagged_monthly(series_map["id_reserves_m"], "id_reserves_yoy_lag2", 2, True), 62),
        (*_lagged_monthly(series_map["id_cpi_m"], "id_cpi_yoy_lag2", 2, True), 62),
    )
    fx_t = _forward_fx_targets(fx_s)
    ih_t = _forward_dd_targets(ihsg_s)

    cal = sorted(d for d in ({d for d, _ in fx_s} | {d for d, _ in ihsg_s})
                 if START_DATE <= d <= CUTOFF_DATE)
    out: list[dict[str, Any]] = []
    for d in cal:
        rec: dict[str, Any] = {c: None for c in DAILY_COLS}
        rec["date"] = d
        # Local/ECB series join <= d; US-close series join strictly < d (Amendment A1)
        for d_arr, r_arr, is_strict in (
            (fx_d, fx_r, False),
            (ih_d, ih_r, False),
            (ei_d, ei_r, True),
            (vix_d, vix_r, True),
            (us_d, us_r, True),
        ):
            rec.update(_asof_lookup(d_arr, r_arr, d, None, strict_before=is_strict))
        rec["usdidr_close"] = rec.pop("fx_close", None)
        for d_arr, r_arr, tol in m_lags:
            rec.update(_asof_lookup(d_arr, r_arr, d, tol))
        id10_v, us10_v = rec["id10y_m_lag1"], rec["us10y_level"]
        rec["id_us_spread_10y"] = (
            id10_v - us10_v if id10_v is not None and us10_v is not None else None
        )
        # Forward targets strictly on exact asset trading dates (zero stale ffill)
        if d in fx_t:
            rec.update(fx_t[d])
        if d in ih_t:
            rec.update(ih_t[d])
        out.append(rec)
    return out


def _expanding_z_prev(vals: list[float | None], min_p: int = 12) -> list[float | None]:
    out: list[float | None] = []
    hist: list[float] = []
    for v in vals:
        if v is not None and len(hist) >= min_p:
            mu = sum(hist) / len(hist)
            sd = math.sqrt(sum((x - mu) ** 2 for x in hist) / len(hist))
            out.append((v - mu) / sd if sd > 0.0 else None)
        else:
            out.append(None)
        if v is not None:
            hist.append(v)
    return out


def _opt_log_pct(cur: float | None, prv: float | None) -> float | None:
    if cur is not None and prv is not None and prv > 0.0 and cur > 0.0:
        return math.log(cur / prv) * 100.0
    return None


def _opt_diff(cur: float | None, prv: float | None) -> float | None:
    return cur - prv if cur is not None and prv is not None else None


def _opt_gt_flag(nxt: float | None, thresh: float | None) -> float | None:
    return (1.0 if nxt > thresh else 0.0) if nxt is not None and thresh is not None else None


def build_monthly_emp(series_map: dict[str, Series]) -> list[dict[str, Any]]:
    """Build strictly causal expanding monthly EMP table and next-month stress target."""
    fx_m = {d[:7]: v for d, v in sorted(series_map["usdidr_d"])}
    res_m = {d[:7]: v for d, v in sorted(series_map["id_reserves_m"])}
    id10_m = {d[:7]: v for d, v in sorted(series_map["id10y_m"])}
    cpi_m = {d[:7]: v for d, v in sorted(series_map["id_cpi_m"])}
    us10_m = {d[:7]: v for d, v in sorted(series_map["us10y_d"])}
    vix_buckets: dict[str, list[float]] = {}
    for d, v in sorted(series_map["vix_d"]):
        vix_buckets.setdefault(d[:7], []).append(v)
    vix_m = {ym: sum(vs) / len(vs) for ym, vs in vix_buckets.items()}

    months = _month_range(min(min(fx_m), min(res_m)), CUTOFF_DATE[:7])
    n = len(months)
    usdidr_l = [fx_m.get(m[:7]) for m in months]
    res_l = [res_m.get(m[:7]) for m in months]
    id10_l = [id10_m.get(m[:7]) for m in months]
    d_fx = [_opt_log_pct(usdidr_l[i], usdidr_l[i - 1]) if i > 0 else None for i in range(n)]
    d_res = [_opt_log_pct(res_l[i], res_l[i - 1]) if i > 0 else None for i in range(n)]
    d_id10 = [_opt_diff(id10_l[i], id10_l[i - 1]) if i > 0 else None for i in range(n)]
    cpi_yoy: list[float | None] = []
    for m in months:
        cur_c = cpi_m.get(m[:7])
        prv_c = cpi_m.get(_add_months(m[:7], -12)[:7])
        cpi_yoy.append((cur_c / prv_c - 1.0) * 100.0 if cur_c and prv_c else None)

    z_fx = _expanding_z_prev(d_fx, 12)
    z_res = _expanding_z_prev(d_res, 12)
    z_r = _expanding_z_prev(d_id10, 12)
    emp: list[float | None] = [
        a - b if a is not None and b is not None else None for a, b in zip(z_fx, z_res, strict=True)
    ]
    emp_rate: list[float | None] = [
        a + b if a is not None and b is not None else None for a, b in zip(emp, z_r, strict=True)
    ]
    q85: list[float | None] = []
    e_hist: list[float] = []
    for e_val in emp:
        if e_val is not None:
            e_hist.append(e_val)
        q85.append(_quantile(e_hist, 0.85) if len(e_hist) >= 24 else None)

    out: list[dict[str, Any]] = []
    for i, m in enumerate(months):
        if m < START_DATE:
            continue
        ym = m[:7]
        nxt_e = emp[i + 1] if i + 1 < n else None
        y_nxt = _opt_gt_flag(nxt_e, q85[i])
        u10 = us10_m.get(ym)
        out.append({
            "month": m,
            "usdidr_m": usdidr_l[i],
            "d_usdidr_m": d_fx[i],
            "id_reserves_m": res_l[i],
            "d_reserves_m": d_res[i],
            "id10y_m": id10_l[i],
            "d_id10y_m": d_id10[i],
            "id_cpi_yoy_m": cpi_yoy[i],
            "z_d_usdidr_m": z_fx[i],
            "z_d_reserves_m": z_res[i],
            "emp_m": emp[i],
            "z_d_id10y_m": z_r[i],
            "emp_with_rate_m": emp_rate[i],
            "emp_q85_m": q85[i],
            "y_emp_next_gt_q85": y_nxt,
            "emp_lag1": emp[i - 1] if i >= 1 else None,
            "emp_lag2": emp[i - 2] if i >= 2 else None,
            "d_usdidr_lag1": d_fx[i - 1] if i >= 1 else None,
            "d_reserves_lag1": d_res[i - 1] if i >= 1 else None,
            "vix_m_avg": vix_m.get(ym),
            "us10y_m_end": u10,
            "id_us_spread_m_end": _opt_diff(id10_l[i], u10),
            "id_cpi_yoy_lag1": cpi_yoy[i - 1] if i >= 1 else None,
        })
    return out


def _rows_to_csv_bytes(cols: Sequence[str], rows: list[dict[str, Any]], key_col: str) -> bytes:
    buf = io.StringIO()
    buf.write(",".join(cols) + "\n")
    for r in rows:
        vals = [str(r[c]) if c == key_col else _fmt(r[c]) for c in cols]
        buf.write(",".join(vals) + "\n")
    return buf.getvalue().encode("utf-8")


def _bin_stats(rows: list[dict[str, Any]], col: str) -> dict[str, Any]:
    vals = [float(r[col]) for r in rows if r[col] is not None]
    n_obs = len(vals)
    n_ev = int(sum(vals))
    return {
        "base_rate": round(n_ev / n_obs, 6) if n_obs else None,
        "events": n_ev,
        "n_valid": n_obs,
    }


def build_summary(
    series_map: dict[str, Series],
    daily_rows: list[dict[str, Any]],
    monthly_rows: list[dict[str, Any]],
    input_hashes: dict[str, str],
    output_hashes: dict[str, str],
) -> dict[str, Any]:
    """Assemble deterministic sorted summary JSON (zero timestamps)."""
    raw_spans = {
        k: {"max_date": s[-1][0], "min_date": s[0][0], "rows": len(s)}
        for k, s in sorted(series_map.items())
    }
    daily_nn = {c: sum(1 for r in daily_rows if r[c] is not None) for c in DAILY_COLS[1:]}
    monthly_nn = {c: sum(1 for r in monthly_rows if r[c] is not None) for c in MONTHLY_COLS[1:]}
    targets = {c: _bin_stats(daily_rows, c) for c in BINARY_DAILY}
    targets["y_emp_next_gt_q85"] = _bin_stats(monthly_rows, "y_emp_next_gt_q85")
    all_max: list[str] = [str(v["max_date"]) for v in raw_spans.values()]
    all_max.extend([str(daily_rows[-1]["date"]), str(monthly_rows[-1]["month"])])
    return {
        "cutoff_inclusive": CUTOFF_DATE,
        "daily_non_null": daily_nn,
        "daily_rows": len(daily_rows),
        "daily_span": [str(daily_rows[0]["date"]), str(daily_rows[-1]["date"])],
        "input_hashes": dict(sorted(input_hashes.items())),
        "monthly_non_null": monthly_nn,
        "monthly_rows": len(monthly_rows),
        "monthly_span": [str(monthly_rows[0]["month"]), str(monthly_rows[-1]["month"])],
        "output_hashes": dict(sorted(output_hashes.items())),
        "raw_spans": raw_spans,
        "schema_version": 1,
        "targets": targets,
        "zero_2026_rows": max(all_max) <= CUTOFF_DATE,
    }


def pack_payload_hex(root: Path) -> str:
    """Compress raw CSVs and MANIFEST.json into a hex payload for Colab CPU."""
    rels = ["data/MANIFEST.json", *(f"data/raw/{k}.csv" for k in RAW_KEYS)]
    bundle = {r: base64.b64encode((root / r).read_bytes()).decode("ascii") for r in rels}
    return zlib.compress(json.dumps(bundle, sort_keys=True).encode("ascii"), level=9).hex()


def _emit_b64(rel: str, data: bytes) -> str:
    digest = _sha256(data)
    b64 = base64.b64encode(data).decode("ascii")
    print(f"===BEGIN_FILE:{rel}===", flush=True)
    for pos in range(0, len(b64), 100):
        print(b64[pos : pos + 100], flush=((pos // 100) + 1) % 140 == 0)
    print(f"===END_FILE:{rel}===", flush=True)
    return digest


def _run_from_payload(payload_hex: str) -> int:
    raw_json = zlib.decompress(bytes.fromhex(payload_hex.strip())).decode("ascii")
    bundle: dict[str, str] = json.loads(raw_json)
    with tempfile.TemporaryDirectory() as tmp:
        wdir = Path(tmp)
        input_hashes: dict[str, str] = {}
        for rel, b64_val in sorted(bundle.items()):
            if rel.startswith("/") or ".." in Path(rel).parts or "\\" in rel:
                raise ValueError(f"Unsafe payload path: {rel}")
            raw_bytes = base64.b64decode(b64_val.encode("ascii"), validate=True)
            p = wdir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw_bytes)
            input_hashes[rel] = _sha256(raw_bytes)
        smap = {k: _load_series_csv(wdir / f"data/raw/{k}.csv") for k in RAW_KEYS}
    daily_rows = build_daily_features(smap)
    monthly_rows = build_monthly_emp(smap)
    daily_b = _rows_to_csv_bytes(DAILY_COLS, daily_rows, "date")
    monthly_b = _rows_to_csv_bytes(MONTHLY_COLS, monthly_rows, "month")
    out_hashes = {OUT_DAILY: _sha256(daily_b), OUT_MONTHLY: _sha256(monthly_b)}
    summary = build_summary(smap, daily_rows, monthly_rows, input_hashes, out_hashes)
    assert summary["zero_2026_rows"] is True
    summary_b = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8")
    out_hashes[OUT_SUMMARY] = _sha256(summary_b)
    bundle_sha = _sha256(json.dumps(out_hashes, sort_keys=True).encode("utf-8"))
    for rel, data in ((OUT_DAILY, daily_b), (OUT_MONTHLY, monthly_b), (OUT_SUMMARY, summary_b)):
        _emit_b64(rel, data)
    for rel in (OUT_DAILY, OUT_MONTHLY, OUT_SUMMARY):
        print(f"OUT_SHA256_{OUT_KEY_MAP[rel]}={out_hashes[rel]}", flush=True)
    print(f"OUT_SHA256_BUNDLE={bundle_sha}", flush=True)
    return 0


def unpack_log(log_path: Path, root: Path) -> dict[str, str]:
    """Extract, SHA-verify, and write processed outputs from a Colab log."""
    text = log_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pairs: list[tuple[str, str]] = re.findall(
        r"===BEGIN_FILE:(\S+)===\n(.*?)===END_FILE:\1===", text, re.S
    )
    if len(pairs) != 3:
        raise ValueError(f"Expected 3 BEGIN_FILE blocks, found {len(pairs)}")
    exp_shas = {k: v for k, v in SHA256_RE.findall(text)}
    written: dict[str, str] = {}
    for rel, body in pairs:
        if rel not in OUT_KEY_MAP or rel.startswith("/") or ".." in Path(rel).parts:
            raise ValueError(f"Refusing unsafe output path: {rel}")
        raw = base64.b64decode("".join(body.split()).encode("ascii"), validate=True)
        digest = _sha256(raw)
        if exp_shas.get(OUT_KEY_MAP[rel]) != digest:
            raise ValueError(f"SHA-256 mismatch for {rel}")
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        written[rel] = digest
        print(f"UNPACKED {rel} bytes={len(raw)} sha256={digest}", flush=True)
    b_map = {OUT_DAILY: written[OUT_DAILY], OUT_MONTHLY: written[OUT_MONTHLY]}
    summary_doc = json.loads((root / OUT_SUMMARY).read_text(encoding="utf-8"))
    assert summary_doc["output_hashes"] == b_map
    bundle_sha = _sha256(json.dumps(written, sort_keys=True).encode("utf-8"))
    if exp_shas.get("BUNDLE") != bundle_sha:
        raise ValueError("OUT_SHA256_BUNDLE mismatch")
    print(f"VERIFIED OUT_SHA256_BUNDLE={bundle_sha}", flush=True)
    return written


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for payload packing, Colab compute, or log unpacking."""
    parser = argparse.ArgumentParser(description="S1.1 causal feature builder")
    parser.add_argument("--pack-payload", action="store_true")
    parser.add_argument("--payload-hex", action="append", default=[])
    parser.add_argument("--unpack-log", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    if args.pack_payload:
        print(pack_payload_hex(args.root), flush=True)
        return 0
    if args.unpack_log is not None:
        unpack_log(args.unpack_log, args.root)
        return 0
    if args.payload_hex:
        return _run_from_payload("".join(args.payload_hex))
    parser.error("choose --pack-payload, --payload-hex, or --unpack-log")


if __name__ == "__main__":
    raise SystemExit(main())

"""S2.0 isolated live 2026+ risk snapshot builder (Colab CPU only).

Executes on Google Colab CPU via:
    bash scripts/run_on_colab.sh scripts/build_live_risk_snapshot.py --payload-hex ...

Reads sealed Phase 1 proof artifacts from --pack-payload (read-only), fetches
latest free market/macro observations under Amendment A1 causality rules
without a 2025-12-31 cap, fits locked S1.3 models causally, and emits:
  - data/live/risk_snapshot.json
"""

from __future__ import annotations

import argparse
import base64
import bisect
import csv
import hashlib
import importlib
import io
import json
import lzma
import math
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from collections.abc import Sequence
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

USER_AGENT = "macro-data-fetch/1.0"
TIMEOUT_SECONDS = 30
START_DATE = "2000-01-01"
SEED = 42
EWMA_LAMBDA = 0.94
MIN_OBS_DAILY = 504
ALPHA_MULTS = (0.005, 0.02, 0.06, 0.15)
FAN_HORIZON = 20
FAN_QUANTILES = (0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95)
FAN_LEVEL_KEYS = ("p05", "p10", "p25", "p50", "p75", "p90", "p95")
FAN_PCT_KEYS = (
    ("p05_pct", 0.05),
    ("p10_pct", 0.10),
    ("p50_pct", 0.50),
    ("p90_pct", 0.90),
    ("p95_pct", 0.95),
)
DIST_BINS = 16
ANALOG_MAX_PTS = 65
ANALOG_SPECS: tuple[tuple[str, str, str, str, str | None], ...] = (
    ("gfc_2008", "2008 GFC", "2008-01-01", "2008-06-30", "2009-09-30"),
    ("taper_2013", "2013 Taper", "2013-04-01", "2013-07-01", "2014-06-30"),
    ("covid_2020", "2020 COVID", "2020-01-01", "2020-02-29", "2020-12-31"),
    ("curr_2026", "2026 Current", "2026-01-01", "2026-03-31", None),
)

OUT_SNAPSHOT = "data/live/risk_snapshot.json"
OUT_KEY_MAP = {OUT_SNAPSHOT: "SNAPSHOT"}
SHA256_RE = re.compile(r"OUT_SHA256_([A-Z0-9_]+)=([0-9a-f]{64})")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

SUMMARY_REL = "data/processed/walkforward_summary.json"
OOS_REL = "data/processed/walkforward_oos_predictions.csv"
CHART_TASKS = frozenset({
    "fx_q90_20d", "fx_q95_20d", "fx_prob_20d_gt3",
    "ihsg_q10_20d", "ihsg_q05_20d", "ihsg_prob_20d_lt_m5",
    "ihsg_q10_60d",
})

ECB_SERIES = "EXR/D.IDR+USD.EUR.SP00.A"
ECB_URL = (
    f"https://data-api.ecb.europa.eu/service/data/{ECB_SERIES}"
    "?format=csvdata&startPeriod=1999-01-04"
)
YAHOO_SOURCES: tuple[tuple[str, str], ...] = (("ihsg_d", "^JKSE"), ("eido_d", "EIDO"))
FRED_SOURCES: tuple[tuple[str, str], ...] = (
    ("us10y_d", "DGS10"),
    ("vix_d", "VIXCLS"),
    ("id10y_m", "INDIRLTLT01STM"),
    ("id_reserves_m", "TRESEGIDM052N"),
    ("id_cpi_m", "IDNCPIALLMINMEI"),
)

DAILY_FEATURES = (
    "fx_rv_5d", "fx_rv_20d", "fx_rv_60d", "fx_ret_5d", "fx_ret_20d", "fx_ret_60d",
    "fx_dd_60d", "fx_dd_252d",
    "ihsg_rv_5d", "ihsg_rv_20d", "ihsg_rv_60d", "ihsg_ret_5d", "ihsg_ret_20d", "ihsg_ret_60d",
    "ihsg_dd_60d", "ihsg_dd_252d",
    "eido_ret_20d", "eido_rv_20d", "eido_dd_60d",
    "vix_level", "vix_chg_5d", "vix_chg_20d", "vix_pct_60d",
    "us10y_level", "us10y_chg_20d_bps", "us10y_chg_60d_bps",
    "id10y_m_lag1", "id_us_spread_10y", "id_reserves_yoy_lag2", "id_cpi_yoy_lag2",
)
FX_COLS_TO_LAG = tuple(c for c in DAILY_FEATURES if c.startswith("fx_")) + ("usdidr_close",)
Series = list[tuple[str, float]]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _r(val: float | None, nd: int = 2) -> float | None:
    if val is None or not math.isfinite(val):
        return None
    return round(float(val), nd)


def _add_months(ym: str, k: int) -> str:
    y, m = int(ym[:4]), int(ym[5:7]) + k
    y += (m - 1) // 12
    return f"{y:04d}-{((m - 1) % 12) + 1:02d}-01"


def _month_range(start_ym: str, end_ym: str) -> list[str]:
    out: list[str] = []
    cur, end = f"{start_ym[:7]}-01", f"{end_ym[:7]}-01"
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


def _http_get_bytes(url: str) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            return int(resp.status), resp.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 503:
            print(f"CIRCUIT_BREAKER: HTTP 503 on {url}", file=sys.stderr, flush=True)
        return int(exc.code), b""


def _parse_ecb_live(raw_csv: bytes) -> Series:
    eur_idr: dict[str, float] = {}
    eur_usd: dict[str, float] = {}
    for row in csv.DictReader(io.StringIO(raw_csv.decode("utf-8-sig"))):
        dstr = (row.get("TIME_PERIOD") or "").strip()
        ccy = (row.get("CURRENCY") or "").strip()
        vstr = (row.get("OBS_VALUE") or "").strip()
        if ccy not in ("IDR", "USD") or not ISO_DATE_RE.match(dstr) or not vstr:
            continue
        if date.fromisoformat(dstr).weekday() >= 5:
            continue
        val = float(vstr)
        if not math.isfinite(val) or val <= 0.0:
            continue
        (eur_idr if ccy == "IDR" else eur_usd)[dstr] = val
    return [
        (d, eur_idr[d] / eur_usd[d])
        for d in sorted(eur_idr.keys() & eur_usd.keys())
        if math.isfinite(eur_idr[d] / eur_usd[d]) and eur_idr[d] / eur_usd[d] > 0.0
    ]


def _parse_yahoo_live(raw_json: bytes) -> tuple[Series, str]:
    doc: Any = json.loads(raw_json.decode("utf-8"))
    res = doc["chart"]["result"][0]
    tz_name = str(res["meta"]["exchangeTimezoneName"]).strip()
    tz = ZoneInfo(tz_name)
    by_d: dict[str, float] = {}
    for ts, cv in zip(res["timestamp"], res["indicators"]["quote"][0]["close"], strict=True):
        if ts is None or cv is None:
            continue
        val = float(cv)
        if not math.isfinite(val) or val <= 0.0:
            continue
        dt = datetime.fromtimestamp(int(ts), tz=tz)
        if dt.weekday() >= 5:
            continue
        by_d[dt.strftime("%Y-%m-%d")] = val
    return sorted(by_d.items()), tz_name


def _parse_fred_live(raw_csv: bytes) -> Series:
    reader = csv.reader(io.StringIO(raw_csv.decode("utf-8-sig")))
    next(reader, None)
    by_d: dict[str, float] = {}
    for row in reader:
        if len(row) < 2:
            continue
        dstr, vstr = row[0].strip(), row[1].strip()
        if not ISO_DATE_RE.match(dstr) or not vstr or vstr == ".":
            continue
        val = float(vstr)
        if math.isfinite(val):
            by_d[dstr] = val
    return sorted(by_d.items())


def _fetch_live_sources() -> tuple[dict[str, Series], dict[str, dict[str, Any]]] | None:
    smap: dict[str, Series] = {}
    fresh: dict[str, dict[str, Any]] = {}

    status, body = _http_get_bytes(ECB_URL)
    if status == 503:
        return None
    if status != 200 or not body:
        raise RuntimeError(f"ECB live fetch failed: HTTP {status}")
    smap["usdidr_d"] = _parse_ecb_live(body)
    fresh["usdidr_d"] = {
        "latest_date": smap["usdidr_d"][-1][0],
        "rows": len(smap["usdidr_d"]),
        "source": "ECB",
        "series": ECB_SERIES,
        "status": "OK",
    }
    print(f"LIVE usdidr_d: OK latest={smap['usdidr_d'][-1][0]} rows={len(smap['usdidr_d'])}",
          flush=True)

    for key, ticker in YAHOO_SOURCES:
        enc = ticker.replace("^", "%5E")
        url = (
            f"https://query1.finance.yahoo.com/v8/finance/chart/{enc}"
            "?period1=631152000&period2=2000000000&interval=1d&events=history"
        )
        status, body = _http_get_bytes(url)
        if status == 503:
            return None
        if status != 200 or not body:
            raise RuntimeError(f"Yahoo {ticker} live fetch failed: HTTP {status}")
        rows, tz_name = _parse_yahoo_live(body)
        smap[key] = rows
        fresh[key] = {
            "exchange_timezone": tz_name,
            "latest_date": rows[-1][0],
            "rows": len(rows),
            "source": "IDX/Yahoo" if key == "ihsg_d" else "Yahoo",
            "series": ticker,
            "status": "OK",
        }
        print(f"LIVE {key}: OK tz={tz_name} latest={rows[-1][0]} rows={len(rows)}", flush=True)

    for key, sid in FRED_SOURCES:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
        status, body = _http_get_bytes(url)
        if status == 503:
            return None
        if status != 200 or not body:
            raise RuntimeError(f"FRED {sid} live fetch failed: HTTP {status}")
        rows = _parse_fred_live(body)
        smap[key] = rows
        fresh[key] = {
            "latest_date": rows[-1][0],
            "rows": len(rows),
            "source": "FRED",
            "series": sid,
            "status": "OK",
        }
        print(f"LIVE {key}: OK latest={rows[-1][0]} rows={len(rows)}", flush=True)
    return smap, fresh


def _asof(
    dates: list[str], rows: list[dict[str, float | None]], target_d: str,
    max_lag_days: int | None, strict_before: bool = False,
) -> dict[str, float | None]:
    pos = (
        bisect.bisect_left(dates, target_d) if strict_before
        else bisect.bisect_right(dates, target_d)
    )
    idx = pos - 1
    if idx < 0:
        return {}
    if max_lag_days is not None and _days_between(dates[idx], target_d) > max_lag_days:
        return {}
    return rows[idx]


def _asset_feats(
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
        for w in ((5, 20, 60) if include_long else (20,)):
            if i >= w:
                seg = [x for x in lrs[i - w + 1 : i + 1] if x is not None]
                rec[f"{prefix}_rv_{w}d"] = (
                    math.sqrt(sum(x * x for x in seg) / w) if len(seg) == w else None
                )
                rec[f"{prefix}_ret_{w}d"] = math.log(p / px[i - w]) * 100.0
            else:
                rec[f"{prefix}_rv_{w}d"] = None
                rec[f"{prefix}_ret_{w}d"] = None
        for w in ((60, 252) if include_long else (60,)):
            rec[f"{prefix}_dd_{w}d"] = (
                (p / max(px[i - w + 1 : i + 1]) - 1.0) * 100.0 if i >= w - 1 else None
            )
        rows.append(rec)
    return dates, rows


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
            ov = (val / by_m[prev_ym] - 1.0) * 100.0
        else:
            ov = val
        avail.append((_add_months(ym, months_lag), {col_name: ov}))
    avail.sort(key=lambda x: x[0])
    return [d for d, _ in avail], [r for _, r in avail]


def _build_live_daily(smap: dict[str, Series]) -> list[dict[str, Any]]:
    fx_s, ih_s, ei_s = sorted(smap["usdidr_d"]), sorted(smap["ihsg_d"]), sorted(smap["eido_d"])
    vix_s, us10_s = sorted(smap["vix_d"]), sorted(smap["us10y_d"])
    fx_d, fx_r = _asset_feats(fx_s, "fx", True)
    ih_d, ih_r = _asset_feats(ih_s, "ihsg", True)
    ei_d, ei_r = _asset_feats(ei_s, "eido", False)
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
        (*_lagged_monthly(smap["id10y_m"], "id10y_m_lag1", 1, False), 62),
        (*_lagged_monthly(smap["id_reserves_m"], "id_reserves_yoy_lag2", 2, True), 62),
        (*_lagged_monthly(smap["id_cpi_m"], "id_cpi_yoy_lag2", 2, True), 62),
    )
    fx_px = [v for _, v in fx_s]
    fx_t = {
        d: {
            "y_fx_20d": math.log(fx_px[i + 20] / p) * 100.0 if i + 20 < len(fx_px) else None,
            "y_fx_20d_gt3": (
                (1.0 if math.log(fx_px[i + 20] / p) * 100.0 > 3.0 else 0.0)
                if i + 20 < len(fx_px) else None
            ),
        }
        for i, (d, p) in enumerate(fx_s)
    }
    ih_px = [v for _, v in ih_s]
    ih_t: dict[str, dict[str, float | None]] = {}
    for i, (d, p) in enumerate(ih_s):
        d20 = (min(ih_px[i + 1 : i + 21]) / p - 1.0) * 100.0 if i + 20 < len(ih_px) else None
        d60 = (min(ih_px[i + 1 : i + 61]) / p - 1.0) * 100.0 if i + 60 < len(ih_px) else None
        ih_t[d] = {
            "y_ihsg_dd_20d": d20,
            "y_ihsg_dd_60d": d60,
            "y_ihsg_dd_20d_lt_m5": None if d20 is None else (1.0 if d20 < -5.0 else 0.0),
        }
    cal = sorted(d for d in ({d for d, _ in fx_s} | {d for d, _ in ih_s}) if d >= START_DATE)
    out: list[dict[str, Any]] = []
    for d in cal:
        rec: dict[str, Any] = {c: None for c in DAILY_FEATURES}
        rec["date"] = d
        rec["usdidr_close"] = None
        rec["ihsg_close"] = None
        for d_arr, r_arr, is_strict in (
            (fx_d, fx_r, False), (ih_d, ih_r, False),
            (ei_d, ei_r, True), (vix_d, vix_r, True), (us_d, us_r, True),
        ):
            rec.update(_asof(d_arr, r_arr, d, None, strict_before=is_strict))
        rec["usdidr_close"] = rec.pop("fx_close", None)
        for d_arr, r_arr, tol in m_lags:
            rec.update(_asof(d_arr, r_arr, d, tol))
        id10, u10 = rec.get("id10y_m_lag1"), rec.get("us10y_level")
        rec["id_us_spread_10y"] = id10 - u10 if id10 is not None and u10 is not None else None
        if d in fx_t:
            rec.update(fx_t[d])
        if d in ih_t:
            rec.update(ih_t[d])
        out.append(rec)
    return out


def _lag_fx_for_ihsg(daily_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for i, row in enumerate(daily_rows):
        rec = dict(row)
        for col in FX_COLS_TO_LAG:
            rec[col] = daily_rows[i - 1].get(col) if i > 0 else None
        out.append(rec)
    return out


def _ewma_daily_vol(closes: list[float]) -> list[float]:
    if not closes:
        return []
    if len(closes) == 1:
        return [0.0]
    lr1 = math.log(closes[1] / closes[0]) * 100.0
    var = lr1 * lr1
    out = [0.0, math.sqrt(var)]
    for i in range(2, len(closes)):
        lr = math.log(closes[i] / closes[i - 1]) * 100.0
        var = EWMA_LAMBDA * var + (1.0 - EWMA_LAMBDA) * (lr * lr)
        out.append(math.sqrt(var))
    return out


def _next_weekdays(start_iso: str, n: int) -> list[str]:
    out: list[str] = []
    cur = date.fromisoformat(start_iso)
    while len(out) < n:
        cur += timedelta(days=1)
        if cur.weekday() < 5:
            out.append(cur.isoformat())
    return out


def _build_forward_fan_and_dist(
    closes: list[float],
    ewma_v: list[float],
    last_d: str,
    last_t0: int,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    cur_px = closes[-1]
    cur_vol = ewma_v[-1]
    spot_r = round(cur_px, 1)
    step0: dict[str, Any] = {"step": 0, "date": last_d}
    for k in FAN_LEVEL_KEYS:
        step0[k] = spot_r
    for pk, _ in FAN_PCT_KEYS:
        step0[pk] = 0.0
    fan: list[dict[str, Any]] = [step0]
    future_dates = _next_weekdays(last_d, FAN_HORIZON)
    z20: list[float] = []
    for h in range(1, FAN_HORIZON + 1):
        sqrt_h = math.sqrt(float(h))
        end_i = last_t0 - (h - 1)
        z_h: list[float] = []
        raw_h: list[float] = []
        for i in range(max(0, end_i)):
            if ewma_v[i] > 1e-12:
                lr_h = math.log(closes[i + h] / closes[i]) * 100.0
                z_h.append(lr_h / (ewma_v[i] * sqrt_h))
                raw_h.append(lr_h)
        if not z_h:
            raise RuntimeError(f"Empty causal training pool for forward fan h={h}")
        cur_scale = cur_vol * sqrt_h
        use_scaled = cur_vol > 1e-12
        q_pct: dict[float, float] = {
            q: (_quantile(z_h, q) * cur_scale if use_scaled else _quantile(raw_h, q))
            for q in FAN_QUANTILES
        }
        levels = [round(cur_px * math.exp(q_pct[q] / 100.0), 1) for q in FAN_QUANTILES]
        for idx in range(1, len(levels)):
            if levels[idx] < levels[idx - 1]:
                levels[idx] = levels[idx - 1]
        entry: dict[str, Any] = {"step": h, "date": future_dates[h - 1]}
        for k, lv in zip(FAN_LEVEL_KEYS, levels, strict=True):
            entry[k] = lv
        for pk, q in FAN_PCT_KEYS:
            entry[pk] = round(q_pct[q], 2)
        fan.append(entry)
        if h == FAN_HORIZON:
            z20 = z_h

    cur_scale20 = cur_vol * math.sqrt(float(FAN_HORIZON))
    term_prices = [cur_px * math.exp((z * cur_scale20) / 100.0) for z in z20]
    n_paths = len(term_prices)
    lo_edge = _quantile(term_prices, 0.01)
    hi_edge = _quantile(term_prices, 0.99)
    width = hi_edge - lo_edge
    edges = [lo_edge + width * k / float(DIST_BINS) for k in range(DIST_BINS + 1)]
    counts = [0] * DIST_BINS
    for tp in term_prices:
        if width <= 1e-12:
            b_idx = 0
        else:
            clamped = min(max(tp, lo_edge), hi_edge)
            b_idx = min(DIST_BINS - 1, int((clamped - lo_edge) / width * float(DIST_BINS)))
        counts[b_idx] += 1
    bins = [
        {
            "low": round(edges[k], 1),
            "high": round(edges[k + 1], 1),
            "mid": round(0.5 * (edges[k] + edges[k + 1]), 1),
            "prob_pct": round(100.0 * counts[k] / float(n_paths), 2),
        }
        for k in range(DIST_BINS)
    ]
    term_dist: dict[str, Any] = {
        "horizon_days": FAN_HORIZON,
        "n_historical_paths": n_paths,
        "bins": bins,
    }
    return fan, term_dist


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
    if cur is not None and prv is not None and cur > 0.0 and prv > 0.0:
        return math.log(cur / prv) * 100.0
    return None


def _build_emp_context(smap: dict[str, Series]) -> dict[str, Any]:
    fx_m = {d[:7]: v for d, v in sorted(smap["usdidr_d"])}
    res_m = {d[:7]: v for d, v in sorted(smap["id_reserves_m"])}
    max_ym = max(max(fx_m), max(res_m))
    months = _month_range(min(min(fx_m), min(res_m)), max_ym)
    fx_l = [fx_m.get(m[:7]) for m in months]
    res_l = [res_m.get(m[:7]) for m in months]
    d_fx: list[float | None] = [
        _opt_log_pct(fx_l[i], fx_l[i - 1]) if i > 0 else None for i in range(len(months))
    ]
    d_res: list[float | None] = [
        _opt_log_pct(res_l[i], res_l[i - 1]) if i > 0 else None for i in range(len(months))
    ]
    z_fx = _expanding_z_prev(d_fx, 12)
    z_res = _expanding_z_prev(d_res, 12)
    emp_l: list[float | None] = [
        a - b if a is not None and b is not None else None for a, b in zip(z_fx, z_res, strict=True)
    ]
    series_out: list[dict[str, Any]] = []
    hist: list[float] = []
    for i, m in enumerate(months):
        ev = emp_l[i]
        if ev is not None:
            q70 = _quantile(hist, 0.70) if len(hist) >= 24 else 0.75
            q85 = _quantile(hist, 0.85) if len(hist) >= 24 else 1.25
            hist.append(ev)
        else:
            q70, q85 = 0.75, 1.25
        if m < START_DATE or ev is None:
            continue
        regime = "High Defense" if ev >= q85 else ("Elevated" if ev >= q70 else "Calm")
        series_out.append({
            "month": m[:7],
            "emp_z": _r(ev, 2),
            "usdidr_mom_pct": _r(d_fx[i], 2),
            "reserves_mom_pct": _r(d_res[i], 2),
            "regime": regime,
        })
    latest = series_out[-1]
    return {
        "is_forecast": False,
        "disclosure": (
            "Historical Context Only - monthly reserve and currency pressure tracks past "
            "defense episodes and does not predict next-month crises."
        ),
        "latest_month": latest["month"],
        "latest_emp_z": latest["emp_z"],
        "latest_regime": latest["regime"],
        "latest_usdidr_mom_pct": latest["usdidr_mom_pct"],
        "latest_reserves_mom_pct": latest["reserves_mom_pct"],
        "series": series_out,
    }


def _eligible_col_mask(x_ref: Any, min_obs: int, np: Any) -> Any:
    n_cols = int(x_ref.shape[1])
    mask = np.zeros(n_cols, dtype=bool)
    for j in range(n_cols):
        col = x_ref[:, j]
        fin = np.isfinite(col)
        if int(fin.sum()) >= min_obs and float(np.nanstd(col[fin])) > 1e-12:
            mask[j] = True
    return mask


def _fit_transform_causal(
    x_tr: Any, x_te: Any, np: Any, min_obs: int = 1, keep_mask: Any = None
) -> tuple[Any, Any]:
    if int(x_tr.shape[1]) == 0:
        return np.zeros((x_tr.shape[0], 0)), np.zeros((x_te.shape[0], 0))
    mask = (
        _eligible_col_mask(x_tr, min_obs, np) if keep_mask is None
        else np.asarray(keep_mask, dtype=bool)
    )
    keep_idx = np.where(mask)[0]
    if keep_idx.size == 0:
        return np.zeros((x_tr.shape[0], 0)), np.zeros((x_te.shape[0], 0))
    cols_tr: list[Any] = []
    cols_te: list[Any] = []
    for j in keep_idx:
        col_tr = x_tr[:, j]
        fin_tr = np.isfinite(col_tr)
        if int(fin_tr.sum()) < min_obs:
            continue
        obs = col_tr[fin_tr]
        mu, sd = float(np.nanmean(obs)), float(np.nanstd(obs))
        if not math.isfinite(sd) or sd <= 1e-12:
            continue
        z_tr = np.zeros(x_tr.shape[0], dtype=np.float64)
        z_tr[fin_tr] = (obs - mu) / sd
        col_te = x_te[:, j]
        fin_te = np.isfinite(col_te)
        z_te = np.zeros(x_te.shape[0], dtype=np.float64)
        z_te[fin_te] = (col_te[fin_te] - mu) / sd
        cols_tr.append(z_tr)
        cols_te.append(z_te)
    if not cols_tr:
        return np.zeros((x_tr.shape[0], 0)), np.zeros((x_te.shape[0], 0))
    return np.column_stack(cols_tr), np.column_stack(cols_te)


def _pinball_loss(y_true: list[float], y_pred: list[float], q: float) -> float:
    return sum(max(q * (yt - yp), (q - 1.0) * (yt - yp))
               for yt, yp in zip(y_true, y_pred, strict=True)) / len(y_true)


def _qr_dual_predict(
    x_tr: Any, y_tr: Any, x_te: Any, q: float, alpha: float, np: Any, linprog_fn: Any
) -> list[float]:
    n, p = x_tr.shape
    res = linprog_fn(
        c=-y_tr,
        A_ub=np.vstack((x_tr.T, -x_tr.T)),
        b_ub=np.full(2 * p, float(n) * alpha, dtype=np.float64),
        A_eq=np.ones((1, n), dtype=np.float64),
        b_eq=np.zeros(1, dtype=np.float64),
        bounds=(q - 1.0, q),
        method="highs",
    )
    if not res.success or res.eqlin.marginals is None or res.ineqlin.marginals is None:
        raise RuntimeError(f"Dual quantile LP failed: {res.message}")
    b = float(-res.eqlin.marginals[0])
    m = res.ineqlin.marginals
    w = m[p:] - m[:p]
    return [float(v) for v in (x_te @ w + b)]


def _build_matrix(rows: list[dict[str, Any]], cols: Sequence[str], np: Any) -> Any:
    return np.array(
        [[math.nan if r.get(c) is None else float(r[c]) for c in cols] for r in rows],
        dtype=np.float64,
    )


def _risk_tier(prob_pct: float, base_rate_pct: float) -> str:
    ratio = prob_pct / max(base_rate_pct, 1e-6)
    if ratio >= 1.75:
        return "High"
    if ratio >= 1.15:
        return "Watch"
    return "Calm"


def _downsample_chart(rows: list[dict[str, Any]], daily_cutoff: str) -> list[dict[str, Any]]:
    weekly: dict[tuple[int, int], dict[str, Any]] = {}
    recent: list[dict[str, Any]] = []
    for r in rows:
        d = str(r["date"])
        if d < "2005-01-01":
            continue
        if d >= daily_cutoff:
            recent.append(r)
        else:
            iso = date.fromisoformat(d).isocalendar()
            weekly[(iso.year, iso.week)] = r
    return [weekly[k] for k in sorted(weekly)] + recent


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n < 2 or n != len(ys):
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    dx = [x - mx for x in xs]
    dy = [y - my for y in ys]
    den = math.sqrt(sum(a * a for a in dx) * sum(b * b for b in dy))
    return sum(a * b for a, b in zip(dx, dy, strict=True)) / den if den > 1e-12 else None


def _build_macro_vitals(smap: dict[str, Series]) -> dict[str, Any]:
    ei_s, ih_s = sorted(smap["eido_d"]), sorted(smap["ihsg_d"])
    vx_s, us_s = sorted(smap["vix_d"]), sorted(smap["us10y_d"])
    id10_s, res_s = sorted(smap["id10y_m"]), sorted(smap["id_reserves_m"])

    ei_5 = round((ei_s[-1][1] / ei_s[-6][1] - 1.0) * 100.0, 2)
    ei_20 = round((ei_s[-1][1] / ei_s[-21][1] - 1.0) * 100.0, 2)
    ih_5 = round((ih_s[-1][1] / ih_s[-6][1] - 1.0) * 100.0, 2)
    lead_diff = round(ei_5 - ih_5, 2)
    if lead_diff <= -1.0:
        ei_sig = "Global selling"
        ei_int = "US-listed Indonesia shares lag Jakarta; watch for foreign selling pressure."
    elif lead_diff >= 1.0:
        ei_sig = "Global bounce"
        ei_int = "US-listed Indonesia shares lead Jakarta higher on firmer offshore appetite."
    else:
        ei_sig = "Aligned"
        ei_int = "Offshore and Jakarta equity pricing moved closely together over five days."

    vx_lvl = round(vx_s[-1][1], 2)
    vx_chg20 = round(vx_s[-1][1] - vx_s[-21][1], 2)
    vx_pct = round(_pct_rank_last([v for _, v in vx_s[-252:]]), 1)
    if vx_lvl >= 25.0 or vx_pct >= 85.0:
        vx_reg = "Stress"
        vx_int = "Global equity fear is stretched; foreign flows often turn defensive."
    elif vx_lvl >= 18.0 or vx_pct >= 65.0:
        vx_reg = "Elevated"
        vx_int = "Global option hedging picked up; expect wider daily market swings."
    else:
        vx_reg = "Calm"
        vx_int = "Global fear sits below stress levels; external shock risk is contained."

    us_dates = [d for d, _ in us_s]
    spreads: list[float] = []
    for d_id, id_val in id10_s:
        m_end = (date.fromisoformat(_add_months(d_id[:7], 1)) - timedelta(days=1)).isoformat()
        idx = bisect.bisect_right(us_dates, m_end) - 1
        if idx >= 0:
            spreads.append(id_val - us_s[idx][1])
    sp_pct = round(_pct_rank_last(spreads[-60:]), 1)
    id10_pct, us10_pct = round(id10_s[-1][1], 2), round(us_s[-1][1], 2)
    spread_pp = round(id10_pct - us10_pct, 2)
    us_bps20 = round((us_s[-1][1] - us_s[-21][1]) * 100.0, 1)
    if sp_pct < 30.0:
        sp_int = "Yield cushion over US Treasuries is thin, limiting support for Rupiah."
    elif sp_pct >= 70.0:
        sp_int = "Yield cushion over US Treasuries is wide relative to five years."
    else:
        sp_int = "Yield cushion sits mid-range; US rate swings remain a key driver."

    res_by_m = {d[:7]: v for d, v in res_s}
    cur_res_d, cur_res_v = res_s[-1]
    res_bn = round(cur_res_v / 1000.0, 2)
    res_mom = round((cur_res_v / res_s[-2][1] - 1.0) * 100.0, 2)
    prev_y_m = _add_months(cur_res_d[:7], -12)[:7]
    prev_y_v = res_by_m.get(prev_y_m)
    res_yoy = None if prev_y_v is None else round((cur_res_v / prev_y_v - 1.0) * 100.0, 2)
    if res_mom <= -1.5:
        res_int = "Reserve buffer dipped last month, consistent with active currency smoothing."
    elif res_yoy is not None and res_yoy >= 0.0:
        res_int = "Reserve buffer grew year over year, providing steady defense capacity."
    else:
        res_int = "Reserve buffer edged lower over twelve months; monitor monthly pace."

    return {
        "eido_vs_ihsg": {
            "latest_date": ei_s[-1][0],
            "eido_close": round(ei_s[-1][1], 2),
            "eido_ret_5d_pct": ei_5,
            "eido_ret_20d_pct": ei_20,
            "ihsg_ret_5d_pct": ih_5,
            "lead_diff_pp": lead_diff,
            "signal": ei_sig,
            "interpretation": ei_int,
        },
        "vix": {
            "latest_date": vx_s[-1][0],
            "level": vx_lvl,
            "chg_20d": vx_chg20,
            "pct_252d": vx_pct,
            "regime": vx_reg,
            "interpretation": vx_int,
        },
        "id_us_spread_10y": {
            "id10y_date": id10_s[-1][0],
            "us10y_date": us_s[-1][0],
            "id10y_pct": id10_pct,
            "us10y_pct": us10_pct,
            "spread_pp": spread_pp,
            "us10y_chg_20d_bps": us_bps20,
            "spread_pct_60m": sp_pct,
            "interpretation": sp_int,
        },
        "bi_reserves": {
            "latest_month": cur_res_d[:7],
            "usd_bn": res_bn,
            "mom_pct": res_mom,
            "yoy_pct": res_yoy,
            "interpretation": res_int,
        },
    }


def _build_cross_market(smap: dict[str, Series]) -> dict[str, Any]:
    fx_m = {d: v for d, v in smap["usdidr_d"] if d >= "2005-01-01"}
    ih_m = {d: v for d, v in smap["ihsg_d"] if d >= "2005-01-01"}
    ov = sorted(fx_m.keys() & ih_m.keys())
    r_fx = [fx_m[ov[i]] / fx_m[ov[i - 1]] - 1.0 for i in range(1, len(ov))]
    r_ih = [ih_m[ov[i]] / ih_m[ov[i - 1]] - 1.0 for i in range(1, len(ov))]
    c60 = _r(_pearson(r_fx[-60:], r_ih[-60:]), 2)
    if c60 is not None and c60 <= -0.25:
        interp = "Negative link persists: Rupiah weakness and equity drops often strike together."
    elif c60 is not None and c60 >= 0.25:
        interp = "Stocks and USD/IDR recently moved together instead of offsetting each other."
    else:
        interp = "Recent stock and currency moves show a weak day-to-day link."
    return {
        "basis": "daily_simple_returns_overlapping_dates",
        "corr_ihsg_fx_60d": c60,
        "corr_ihsg_fx_252d": _r(_pearson(r_fx[-252:], r_ih[-252:]), 2),
        "corr_ihsg_fx_all": _r(_pearson(r_fx, r_ih), 2),
        "n_overlap_days": len(r_fx),
        "interpretation": interp,
    }


def _build_crisis_analogs(smap: dict[str, Series]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for key, src_key, is_fx in (("ihsg", "ihsg_d", False), ("usd_idr", "usdidr_d", True)):
        ser = sorted(smap[src_key])
        eps: dict[str, Any] = {}
        for slug, label, a_start, a_end, t_end in ANALOG_SPECS:
            win = [(d, v) for d, v in ser if a_start <= d <= a_end]
            anc_d, anc_v = min(win, key=lambda x: x[1]) if is_fx else max(win, key=lambda x: x[1])
            track = [(d, v) for d, v in ser if d >= anc_d and (t_end is None or d <= t_end)]
            ext_i = (
                max(range(len(track)), key=lambda i: track[i][1]) if is_fx
                else min(range(len(track)), key=lambda i: track[i][1])
            )
            ext_d, ext_v = track[ext_i]
            n_t = len(track)
            if n_t <= ANALOG_MAX_PTS:
                keep = list(range(n_t))
            else:
                step = (n_t - 1) / float(ANALOG_MAX_PTS - 4)
                kset = {0, ext_i, n_t - 1}
                for k in range(ANALOG_MAX_PTS - 3):
                    kset.add(min(n_t - 1, round(k * step)))
                keep = sorted(kset)
            pts = [[i, round(track[i][1] / anc_v * 100.0, 2)] for i in keep]
            eps[slug] = {
                "label": label,
                "anchor_date": anc_d,
                "anchor_level": round(anc_v, 1),
                "extreme_date": ext_d,
                "extreme_level": round(ext_v, 1),
                "pct_move": round((ext_v / anc_v - 1.0) * 100.0, 2),
                "points": pts,
            }
        out[key] = eps
    return out


def _score_asset_live(
    asset: str,
    rows: list[dict[str, Any]],
    asset_dates: set[str],
    oos_map: dict[tuple[str, str], dict[str, float | None]],
    np: Any,
    linprog_fn: Any,
    lr_cls: Any,
    hgb_r_cls: Any,
) -> tuple[dict[str, Any], dict[str, Any]]:
    is_fx = asset == "fx"
    px_col = "usdidr_close" if is_fx else "ihsg_close"
    y20_col = "y_fx_20d" if is_fx else "y_ihsg_dd_20d"
    ye_col = "y_fx_20d_gt3" if is_fx else "y_ihsg_dd_20d_lt_m5"
    har_cols = (
        ("fx_rv_5d", "fx_rv_20d", "fx_rv_60d") if is_fx
        else ("ihsg_rv_5d", "ihsg_rv_20d", "ihsg_rv_60d")
    )
    own_col = ("fx_rv_20d",) if is_fx else ("ihsg_rv_20d",)
    t10_k = "fx_q90_20d" if is_fx else "ihsg_q10_20d"
    t20_k = "fx_q95_20d" if is_fx else "ihsg_q05_20d"
    te_k = "fx_prob_20d_gt3" if is_fx else "ihsg_prob_20d_lt_m5"
    texp_k = "fx_q95_20d" if is_fx else "ihsg_q10_60d"

    valid = [r for r in rows if r.get(px_col) is not None and str(r["date"]) in asset_dates]
    dates = [str(r["date"]) for r in valid]
    closes = [float(r[px_col]) for r in valid]
    ewma_v = _ewma_daily_vol(closes)
    scales20 = [v * math.sqrt(20.0) for v in ewma_v]
    x_full = _build_matrix(valid, DAILY_FEATURES, np)
    x_har = _build_matrix(valid, har_cols, np)
    x_own = _build_matrix(valid, own_col, np)
    y20_all = [None if r.get(y20_col) is None else float(r[y20_col]) for r in valid]
    ye_all = [None if r.get(ye_col) is None else float(r[ye_col]) for r in valid]
    yexp_col = "y_fx_20d" if is_fx else "y_ihsg_dd_60d"
    yexp_all = [None if r.get(yexp_col) is None else float(r[yexp_col]) for r in valid]

    last_oos = min(
        max(d for (tk, d) in oos_map if tk == k)
        for k in (t10_k, t20_k, te_k, texp_k)
    )
    post_idx = [i for i, d in enumerate(dates) if d > last_oos]
    if dates[-1] not in [dates[i] for i in post_idx]:
        post_idx.append(len(dates) - 1)

    q10_val, q20_val = (0.90, 0.95) if is_fx else (0.10, 0.05)
    qexp_val, h_exp = (0.95, 20) if is_fx else (0.10, 60)

    # Causally score every post-OOS date in 63-day refit blocks
    post_preds: dict[int, dict[str, float]] = {}
    last_t0 = post_idx[0]
    for start_pos in range(0, len(post_idx), 63):
        blk = post_idx[start_pos : start_pos + 63]
        t0 = blk[0]
        last_t0 = t0
        tr20 = [i for i in range(t0 - 19) if y20_all[i] is not None]
        tre = [i for i in range(t0 - 19) if ye_all[i] is not None]
        tr_exp = [i for i in range(t0 - (h_exp - 1)) if yexp_all[i] is not None]

        y20_vals = [float(y) for i in tr20 if (y := y20_all[i]) is not None]
        y20_tr = np.array(y20_vals, dtype=np.float64)
        sc_tr = np.array([scales20[i] for i in tr20], dtype=np.float64)
        valid_s = sc_tr > 1e-12
        z_tr = [float(y20_tr[k] / sc_tr[k]) for k in range(len(tr20)) if valid_s[k]]
        c10, c20 = _quantile(z_tr, q10_val), _quantile(z_tr, q20_val)
        b1_10, b1_20 = _quantile(list(y20_tr), q10_val), _quantile(list(y20_tr), q20_val)

        xh_tr, xh_te = _fit_transform_causal(x_har[tr20], x_har[blk], np, min_obs=1)
        b3_10 = _qr_dual_predict(xh_tr, y20_tr, xh_te, q10_val, 1e-4, np, linprog_fn)

        ye_vals = [int(float(y)) for i in tre if (y := ye_all[i]) is not None]
        ye_tr = np.array(ye_vals, dtype=int)
        xo_tr, xo_te = _fit_transform_causal(x_own[tre], x_own[blk], np, min_obs=1)
        lr_m = lr_cls(C=1.0, solver="lbfgs", max_iter=500, random_state=SEED).fit(xo_tr, ye_tr)
        prob_e = [float(v) * 100.0 for v in lr_m.predict_proba(xo_te)[:, 1]]
        br_pct = float(ye_tr.mean()) * 100.0

        n_ex = len(tr_exp)
        vs = int(0.8 * n_ex)
        ie = max(10, vs - h_exp)
        km = _eligible_col_mask(x_full[tr_exp][:ie], MIN_OBS_DAILY, np)
        xf_tr, xf_te = _fit_transform_causal(
            x_full[tr_exp], x_full[blk], np, min_obs=MIN_OBS_DAILY, keep_mask=km
        )
        yex_vals = [float(y) for i in tr_exp if (y := yexp_all[i]) is not None]
        yex_tr = np.array(yex_vals, dtype=np.float64)
        if is_fx:
            exp_m = hgb_r_cls(
                loss="quantile", quantile=0.95, max_depth=3, min_samples_leaf=50,
                learning_rate=0.05, max_iter=100, l2_regularization=1.0,
                early_stopping=False, random_state=SEED,
            ).fit(xf_tr, yex_tr)
            exp_p = [float(v) for v in exp_m.predict(xf_te)]
        else:
            s_q = math.sqrt(qexp_val * (1.0 - qexp_val))
            alphas = tuple(mult * s_q for mult in ALPHA_MULTS)
            best_a, best_l = alphas[1], math.inf
            xi_tr, xi_va = _fit_transform_causal(
                x_full[tr_exp][:ie], x_full[tr_exp][vs:], np,
                min_obs=MIN_OBS_DAILY, keep_mask=km,
            )
            yv = [float(v) for v in yex_tr[vs:]]
            for a in alphas:
                pv = _qr_dual_predict(xi_tr, yex_tr[:ie], xi_va, qexp_val, a, np, linprog_fn)
                lv = _pinball_loss(yv, pv, qexp_val)
                if lv < best_l:
                    best_l, best_a = lv, a
            exp_p = _qr_dual_predict(xf_tr, yex_tr, xf_te, qexp_val, best_a, np, linprog_fn)

        for k, idx in enumerate(blk):
            s20 = scales20[idx]
            post_preds[idx] = {
                "b2_10": c10 * s20 if s20 > 1e-12 else b1_10,
                "b2_20": c20 * s20 if s20 > 1e-12 else b1_20,
                "b3_10": b3_10[k],
                "prob_e": prob_e[k],
                "base_rate": br_pct,
                "exp_pct": exp_p[k],
            }

    # Assemble chart points splicing Phase 1 OOS (<= last_oos) + live post-OOS
    raw_series: list[dict[str, Any]] = []
    replay_rows: list[list[Any]] = []
    rep_start_px: float | None = None
    rep_last_px: float | None = None
    rep_start_d: str | None = None
    n_eval = 0
    hits_10 = 0
    hits_20 = 0
    for i, d in enumerate(dates):
        if d < "2005-01-01":
            continue
        px = closes[i]
        if d <= last_oos:
            r10 = oos_map.get((t10_k, d))
            r20 = oos_map.get((t20_k, d))
            re_p = oos_map.get((te_k, d))
            rex = oos_map.get((texp_k, d))
            if not r10 or not r20 or not re_p:
                continue
            p10 = r10["b2"]
            p20 = r20["b2"]
            pp = None if re_p["b2"] is None else re_p["b2"] * 100.0
            px_exp = None if not rex else (rex["m2"] if is_fx else rex["m1"])
        else:
            pp_rec = post_preds.get(i)
            if not pp_rec:
                continue
            p10 = pp_rec["b2_10"]
            p20 = pp_rec["b2_20"]
            pp = pp_rec["prob_e"]
            px_exp = pp_rec["exp_pct"]
        if p10 is None or p20 is None:
            continue
        b10_lvl = px * math.exp(p10 / 100.0) if is_fx else px * (1.0 + p10 / 100.0)
        b20_lvl = px * math.exp(p20 / 100.0) if is_fx else px * (1.0 + p20 / 100.0)
        exp_lvl = (
            None if px_exp is None
            else (px * math.exp(px_exp / 100.0) if is_fx else px * (1.0 + px_exp / 100.0))
        )
        key_px = "spot" if is_fx else "close"
        raw_series.append({
            "date": d,
            key_px: _r(px, 1),
            "band_1in10": _r(b10_lvl, 1),
            "band_1in20": _r(b20_lvl, 1),
            "band_1in20_pct": _r(p20, 2),
            "prob_tail_pct": _r(pp, 1),
            "exp_macro_band": _r(exp_lvl, 1),
        })
        if d >= "2026-01-01":
            if rep_start_d is None:
                rep_start_d = d
                rep_start_px = px
            rep_last_px = px
            b20_f: int | None = None
            b10_f: int | None = None
            if i + 20 < len(dates):
                if is_fx:
                    b20_f = 1 if closes[i + 20] > b20_lvl else 0
                    b10_f = 1 if closes[i + 20] > b10_lvl else 0
                else:
                    min_20 = min(closes[i + 1 : i + 21])
                    b20_f = 1 if min_20 < b20_lvl else 0
                    b10_f = 1 if min_20 < b10_lvl else 0
                n_eval += 1
                hits_20 += b20_f
                hits_10 += b10_f
            replay_rows.append([
                d, _r(px, 1), _r(b10_lvl, 1), _r(b20_lvl, 1), _r(exp_lvl, 1), b20_f, b10_f,
            ])

    last_d = dates[-1]
    cut_y = int(last_d[:4]) - 5
    daily_cut = f"{cut_y:04d}{last_d[4:]}"
    chart_dicts = _downsample_chart(raw_series, daily_cut)
    key_px = "spot" if is_fx else "close"
    cols = [
        "date", key_px, "band_1in10", "band_1in20",
        "band_1in20_pct", "prob_tail_pct", "exp_macro_band",
    ]
    chart = {"columns": cols, "rows": [[r[c] for c in cols] for r in chart_dicts]}
    cur_i = len(valid) - 1
    cur_px = closes[cur_i]
    cur_rec = valid[cur_i]
    cur_p = post_preds[cur_i]
    lvl_fn = (lambda pct: cur_px * math.exp(pct / 100.0)) if is_fx else (
        lambda pct: cur_px * (1.0 + pct / 100.0)
    )
    tier = _risk_tier(cur_p["prob_e"], cur_p["base_rate"])
    forward_fan, terminal_dist = _build_forward_fan_and_dist(closes, ewma_v, last_d, last_t0)
    asset_out: dict[str, Any] = {
        "as_of_date": last_d,
        "spot": _r(cur_px, 2),
        "ret_5d_pct": _r(cur_rec.get("fx_ret_5d" if is_fx else "ihsg_ret_5d"), 2),
        "ret_20d_pct": _r(cur_rec.get("fx_ret_20d" if is_fx else "ihsg_ret_20d"), 2),
        "ret_60d_pct": _r(cur_rec.get("fx_ret_60d" if is_fx else "ihsg_ret_60d"), 2),
        "vol_20d_pct": _r(cur_rec.get("fx_rv_20d" if is_fx else "ihsg_rv_20d"), 2),
        "ewma_daily_vol_pct": _r(ewma_v[cur_i], 2),
        "ewma_ann_vol_pct": _r(ewma_v[cur_i] * math.sqrt(252.0), 1),
        "dd_60d_pct": _r(cur_rec.get("fx_dd_60d" if is_fx else "ihsg_dd_60d"), 2),
        "dd_252d_pct": _r(cur_rec.get("fx_dd_252d" if is_fx else "ihsg_dd_252d"), 2),
        "band_1in10_20d_pct": _r(cur_p["b2_10"], 2),
        "band_1in10_20d_level": _r(lvl_fn(cur_p["b2_10"]), 1),
        "band_1in10_har_pct": _r(cur_p["b3_10"], 2),
        "band_1in10_har_level": _r(lvl_fn(cur_p["b3_10"]), 1),
        "band_1in20_20d_pct": _r(cur_p["b2_20"], 2),
        "band_1in20_20d_level": _r(lvl_fn(cur_p["b2_20"]), 1),
        "prob_tail_20d_pct": _r(cur_p["prob_e"], 1),
        "base_rate_20d_pct": _r(cur_p["base_rate"], 1),
        "risk_tier": tier,
        "exp_macro_pct": _r(cur_p["exp_pct"], 2),
        "exp_macro_level": _r(lvl_fn(cur_p["exp_pct"]), 1),
        "fan_basis": "close_to_close_fhs_ewma",
        "forward_fan": forward_fan,
        "terminal_distribution": terminal_dist,
        "series": chart,
        "n_post_oos_days": len(post_idx),
    }
    ytd_pct = (
        None if rep_start_px is None or rep_last_px is None
        else _r((rep_last_px / rep_start_px - 1.0) * 100.0, 2)
    )
    replay_out: dict[str, Any] = {
        "start_date": rep_start_d,
        "start_level": _r(rep_start_px, 1),
        "ytd_pct": ytd_pct,
        "n_eval": n_eval,
        "hit_1in10_pct": None if n_eval == 0 else _r(100.0 * hits_10 / float(n_eval), 1),
        "hit_1in20_pct": None if n_eval == 0 else _r(100.0 * hits_20 / float(n_eval), 1),
        "rows": replay_rows,
    }
    return asset_out, replay_out


def _build_proof_and_killed(
    summary_doc: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    tasks = summary_doc["tasks"]
    dm_map = {"ihsg_q10_60d": 1.18, "fx_q95_20d": 0.42, "fx_q90_60d": 0.77}
    labels = {
        "fx_q95_20d": ("Rupiah 1-in-20 worst drop (20 trading days)", 0.05),
        "fx_q90_20d": ("Rupiah 1-in-10 worst drop (20 trading days)", 0.10),
        "fx_q90_60d": ("Rupiah 1-in-10 worst drop (60 trading days)", 0.10),
        "ihsg_q05_20d": ("IHSG 1-in-20 worst pullback (20 trading days)", 0.05),
        "ihsg_q10_20d": ("IHSG 1-in-10 worst pullback (20 trading days)", 0.10),
        "ihsg_q10_60d": ("IHSG 1-in-10 worst pullback (60 trading days)", 0.10),
        "fx_prob_20d_gt3": ("Rupiah >3% 20-day drop probability", None),
        "ihsg_prob_20d_lt_m5": ("IHSG >5% 20-day pullback probability", None),
    }
    monitors: list[dict[str, Any]] = []
    for k, (plain, nom) in labels.items():
        t = tasks[k]
        bl = t["best_baseline"]
        cand = t["best_candidate"]
        entry: dict[str, Any] = {
            "task_key": k,
            "plain_name": plain,
            "n_oos": t["n_oos"],
            "oos_span": t["oos_span"],
            "best_baseline": bl,
            "best_candidate": cand,
            "s13_status": "PROVISIONAL_PASS" if k in ("fx_q95_20d", "ihsg_q10_60d")
            else "DEMOTE_TO_MONITOR",
            "dm_nw_t": dm_map.get(k),
            "dm_p_lt_005": False,
        }
        if t["kind"] == "q":
            entry["nominal_tail_rate_pct"] = _r(nom * 100.0 if nom else 0.0, 1)
            entry["bl_observed_tail_pct"] = _r(t["observed_tail_rate"][bl] * 100.0, 2)
            entry["bl_coverage_error_pp"] = _r(t["coverage_error"][bl] * 100.0, 2)
            entry["bl_skill_vs_b1_pct"] = _r(t["best_baseline_skill_vs_b1"] * 100.0, 2)
            entry["cand_observed_tail_pct"] = _r(t["observed_tail_rate"][cand] * 100.0, 2)
            entry["cand_skill_vs_bl_pct"] = _r(t["best_candidate_skill_vs_best_bl"] * 100.0, 2)
            entry["cand_skill_vs_b1_pct"] = _r(t["best_candidate_skill_vs_b1"] * 100.0, 2)
        else:
            entry["events"] = t["events"]
            entry["base_rate_pct"] = _r(t["base_rate"] * 100.0, 2)
            entry["bl_skill_vs_b1_pct"] = _r(t["best_baseline_bss_vs_b1"] * 100.0, 2)
            entry["bl_auroc"] = _r(t["auroc"][bl], 3)
            entry["cand_auroc"] = _r(t["auroc"][cand], 3)
            entry["cand_skill_vs_bl_pct"] = _r(t["best_candidate_bss_vs_best_bl"] * 100.0, 2)
        monitors.append(entry)

    killed_specs = (
        ("fx_q95_60d", "Rupiah 1-in-20 worst drop (60 trading days)",
         "Neither volatility nor macro models beat a simple historical average."),
        ("ihsg_q05_60d", "IHSG 1-in-20 worst pullback (60 trading days)",
         "Macro models trailed the historical average by -7.85%."),
        ("fx_prob_60d_gt5", "Rupiah >5% 60-day selloff probability",
         "Ranking accuracy (AUROC 0.377-0.468) was worse than a coin flip."),
        ("ihsg_prob_60d_lt_m10", "IHSG >10% 60-day crash probability",
         "Volatility baseline failed +2% bar and macro model scored AUROC 0.396."),
        ("emp_prob_next_gt_q85", "Next-month Bank Indonesia currency defense alert",
         "Ranking accuracy (AUROC 0.458-0.485) matched a coin flip; shown as history only."),
    )
    killed: list[dict[str, Any]] = []
    for k, plain, reason in killed_specs:
        t = tasks[k]
        rec: dict[str, Any] = {
            "task_key": k,
            "plain_name": plain,
            "n_oos": t["n_oos"],
            "reason": reason,
            "verdict": t["verdict"],
        }
        if t["kind"] == "e":
            rec["bl_auroc"] = _r(t["auroc"][t["best_baseline"]], 3)
            rec["cand_auroc"] = _r(t["auroc"][t["best_candidate"]], 3)
            rec["cand_skill_vs_bl_pct"] = _r(t["best_candidate_bss_vs_best_bl"] * 100.0, 2)
        else:
            rec["cand_skill_vs_b1_pct"] = _r(t["best_candidate_skill_vs_b1"] * 100.0, 2)
        killed.append(rec)

    proof = {
        "eval_cutoff": summary_doc["cutoff_inclusive"],
        "max_oos_date": summary_doc["max_oos_date"],
        "counts_primary_13": summary_doc["counts_primary_13"],
        "headline": (
            "Across 2005-2025 out-of-sample tests, simple causal 20-day volatility bands beat "
            "a flat historical average by +7.3% to +12.2% with tight calibration; zero macro "
            "models cleared classical p < 0.05 significance."
        ),
        "models": monitors,
    }
    return proof, killed


def pack_payload(root: Path) -> str:
    """Pack sealed walkforward summary + chart-task OOS subset into lzma base64."""
    sum_bytes = (root / SUMMARY_REL).read_bytes()
    lines = (root / OOS_REL).read_text(encoding="utf-8").splitlines()
    subset = "\n".join([lines[0]] + [ln for ln in lines[1:] if ln.split(",", 1)[0] in CHART_TASKS])
    bundle = {
        "walkforward_summary.json": base64.b64encode(sum_bytes).decode("ascii"),
        "walkforward_oos_subset.csv": base64.b64encode(
            (subset + "\n").encode("utf-8")
        ).decode("ascii"),
    }
    raw = json.dumps(bundle, sort_keys=True).encode("ascii")
    return "b64:" + base64.b64encode(lzma.compress(raw, preset=9)).decode("ascii")


def _decode_payload(payload: str) -> dict[str, str]:
    text = payload.strip()
    comp = (
        base64.b64decode(text[4:].encode("ascii")) if text.startswith("b64:")
        else bytes.fromhex(text)
    )
    return dict(json.loads(lzma.decompress(comp).decode("ascii")))


def _emit_b64(rel: str, data: bytes) -> None:
    b64 = base64.b64encode(data).decode("ascii")
    print(f"===BEGIN_FILE:{rel}===", flush=True)
    for pos in range(0, len(b64), 100):
        print(b64[pos : pos + 100], flush=((pos // 100) + 1) % 140 == 0)
    print(f"===END_FILE:{rel}===", flush=True)


def _run_from_payload(payload: str) -> int:
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(var, "1")
    np = importlib.import_module("numpy")
    sp_opt = importlib.import_module("scipy.optimize")
    lm = importlib.import_module("sklearn.linear_model")
    ens = importlib.import_module("sklearn.ensemble")

    bundle = _decode_payload(payload)
    sum_bytes = base64.b64decode(bundle["walkforward_summary.json"].encode("ascii"), validate=True)
    oos_b64 = bundle["walkforward_oos_subset.csv"].encode("ascii")
    oos_bytes = base64.b64decode(oos_b64, validate=True)
    summary_doc = json.loads(sum_bytes.decode("utf-8"))
    oos_map: dict[tuple[str, str], dict[str, float | None]] = {}
    for row in csv.DictReader(io.StringIO(oos_bytes.decode("utf-8"))):
        tk, dt = row["task"], row["date"]
        oos_map[(tk, dt)] = {
            k: (float(row[k]) if row.get(k) else None) for k in ("b1", "b2", "b3", "m1", "m2")
        }

    fetched = _fetch_live_sources()
    if fetched is None:
        return 2
    smap, fresh = fetched

    daily_rows = _build_live_daily(smap)
    ihsg_rows = _lag_fx_for_ihsg(daily_rows)
    emp_ctx = _build_emp_context(smap)

    fx_dates = {d for d, _ in smap["usdidr_d"]}
    ih_dates = {d for d, _ in smap["ihsg_d"]}
    fx_out, fx_rep = _score_asset_live("fx", daily_rows, fx_dates, oos_map, np, sp_opt.linprog,
                                       lm.LogisticRegression, ens.HistGradientBoostingRegressor)
    ih_out, ih_rep = _score_asset_live("ihsg", ihsg_rows, ih_dates, oos_map, np, sp_opt.linprog,
                                       lm.LogisticRegression, ens.HistGradientBoostingRegressor)
    macro_vitals = _build_macro_vitals(smap)
    cross_market = _build_cross_market(smap)
    crisis_analogs = _build_crisis_analogs(smap)
    as_of = max(str(fx_out["as_of_date"]), str(ih_out["as_of_date"]))
    proof, killed = _build_proof_and_killed(summary_doc)
    fx_q95_t = summary_doc["tasks"]["fx_q95_20d"]
    ih_q10_t = summary_doc["tasks"]["ihsg_q10_60d"]

    snapshot = {
        "schema_version": 1,
        "product": "Rupiah & IHSG Risk Pulse",
        "as_of_date": as_of,
        "data_freshness": {
            "as_of_date": as_of,
            "sources": fresh,
        },
        "usd_idr": fx_out,
        "ihsg": ih_out,
        "experimental_overlays": {
            "fx_20d_extreme_macro": {
                "task_key": "fx_q95_20d",
                "label": "Experimental macro model (Rupiah 1-in-20, 20-day)",
                "horizon_days": 20,
                "is_experimental": True,
                "dm_p_lt_005": False,
                "dm_nw_t": 0.42,
                "worst_case_pct": fx_out["exp_macro_pct"],
                "worst_case_level_rp": fx_out["exp_macro_level"],
                "baseline_ewma_pct": fx_out["band_1in20_20d_pct"],
                "diff_vs_baseline_pp": _r(
                    fx_out["exp_macro_pct"] - fx_out["band_1in20_20d_pct"], 2
                ),
                "oos_skill_vs_bl_pct": _r(fx_q95_t["best_candidate_skill_vs_best_bl"] * 100.0, 2),
                "oos_tail_rate_pct": _r(fx_q95_t["observed_tail_rate"]["m2"] * 100.0, 2),
                "disclosure": (
                    "Experimental macro model - modest backtest edge (+2.13% vs volatility "
                    "baseline), not statistically significant at p < 0.05."
                ),
            },
            "ihsg_60d_drawdown_macro": {
                "task_key": "ihsg_q10_60d",
                "label": "Experimental macro model (IHSG 1-in-10, 60-day)",
                "horizon_days": 60,
                "is_experimental": True,
                "dm_p_lt_005": False,
                "dm_nw_t": 1.18,
                "worst_case_pct": ih_out["exp_macro_pct"],
                "worst_case_level_pts": ih_out["exp_macro_level"],
                "oos_skill_vs_bl_pct": _r(ih_q10_t["best_candidate_skill_vs_best_bl"] * 100.0, 2),
                "oos_tail_rate_pct": _r(ih_q10_t["observed_tail_rate"]["m1"] * 100.0, 2),
                "disclosure": (
                    "Experimental 60-day macro model - modest backtest edge (+3.50% vs HAR-RV "
                    "baseline), not statistically significant at p < 0.05; "
                    "trails EWMA in 2021-2025."
                ),
            },
        },
        "emp_context": emp_ctx,
        "macro_vitals": macro_vitals,
        "cross_market": cross_market,
        "crisis_analogs": crisis_analogs,
        "live_2026_replay": {
            "ihsg": ih_rep,
            "usd_idr": fx_rep,
        },
        "proof_ledger": proof,
        "killed_claims": killed,
    }
    snap_b = (
        json.dumps(snapshot, separators=(",", ":"), sort_keys=True, allow_nan=False) + "\n"
    ).encode("utf-8")
    if len(snap_b) >= 400_000:
        raise ValueError(f"Snapshot JSON exceeded 400 KB limit: {len(snap_b)} bytes")
    snap_sha = _sha256(snap_b)
    bundle_sha = _sha256(json.dumps({OUT_SNAPSHOT: snap_sha}, sort_keys=True).encode("utf-8"))
    print(f"SNAPSHOT_BYTES={len(snap_b)} AS_OF={as_of}", flush=True)
    _emit_b64(OUT_SNAPSHOT, snap_b)
    print(f"OUT_SHA256_SNAPSHOT={snap_sha}", flush=True)
    print(f"OUT_SHA256_BUNDLE={bundle_sha}", flush=True)
    return 0


def unpack_log(log_path: Path, root: Path) -> dict[str, str]:
    """Extract, SHA-verify, and write data/live/risk_snapshot.json from a Colab log."""
    text = log_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pairs: list[tuple[str, str]] = re.findall(
        r"===BEGIN_FILE:(\S+)===\n(.*?)===END_FILE:\1===", text, re.S
    )
    if len(pairs) != 1:
        raise ValueError(f"Expected 1 BEGIN_FILE block, found {len(pairs)}")
    rel, body = pairs[0]
    if rel not in OUT_KEY_MAP or rel.startswith("/") or ".." in Path(rel).parts or "\\" in rel:
        raise ValueError(f"Refusing unsafe output path: {rel}")
    exp_shas = {k: v for k, v in SHA256_RE.findall(text)}
    raw = base64.b64decode("".join(body.split()).encode("ascii"), validate=True)
    digest = _sha256(raw)
    if exp_shas.get("SNAPSHOT") != digest:
        raise ValueError(f"SHA-256 mismatch for {rel}")
    bundle_sha = _sha256(json.dumps({OUT_SNAPSHOT: digest}, sort_keys=True).encode("utf-8"))
    if exp_shas.get("BUNDLE") != bundle_sha:
        raise ValueError("OUT_SHA256_BUNDLE mismatch")
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tf:
        tf.write(raw)
        tmp_p = Path(tf.name)
    tmp_p.replace(target)
    print(f"UNPACKED {rel} bytes={len(raw)} sha256={digest}", flush=True)
    print(f"VERIFIED OUT_SHA256_BUNDLE={bundle_sha}", flush=True)
    return {rel: digest}


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for payload packing, Colab live snapshot build, or log unpack."""
    parser = argparse.ArgumentParser(description="S2.0 live 2026+ risk snapshot builder")
    parser.add_argument("--pack-payload", action="store_true")
    parser.add_argument("--payload-hex", action="append", default=[])
    parser.add_argument("--unpack-log", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    if args.pack_payload:
        print(pack_payload(args.root), flush=True)
        return 0
    if args.unpack_log is not None:
        unpack_log(args.unpack_log, args.root)
        return 0
    if args.payload_hex:
        return _run_from_payload("".join(args.payload_hex))
    parser.error("choose --pack-payload, --payload-hex, or --unpack-log")


if __name__ == "__main__":
    raise SystemExit(main())

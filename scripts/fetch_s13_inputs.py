"""S1.3a external benchmark & inflation-forecast fetcher (Colab CPU only).

Locked rules: research/pre_reg_s13_b06_a29.md (Q1:A, Q2:A, Q3:A).
Truncates all observations to <= 2025-12-31 in memory before emit/write.
Generic User-Agent (macro-data-fetch/1.0), single attempt per endpoint (no retries).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from urllib import error, request

CUTOFF = "2026-01-01"
USER_AGENT = "macro-data-fetch/1.0"
QS = tuple(f"{y}Q{q}" for y in range(1991, 2026) for q in range(1, 5))
BENCH_PATH = "data/raw/s13_benchmarks_1991_2025.csv"
FCST_PATH = "data/raw/s13_inflation_forecasts_1991_2025.csv"
CPI_HIST_PATH = "data/raw/s13_cpi_history_1980_2025.csv"
META_PATH = "data/raw/s13_fetch_meta.json"
BENCH_COLS = (
    "quarter", "fx_rv", "fx_rv_source", "idn_10y", "us_10y",
    "bond_spread", "crisis_dummy", "crisis_types",
)
FCST_COLS = (
    "quarter", "cpi_yoy", "cpi_yoy_source", "weo_vintage",
    "weo_target_year", "weo_cpi_fcst",
)
CPI_COLS = ("quarter", "cpi_index", "cpi_yoy", "source")
URLS: dict[str, str] = {
    "bis_xru_d": (
        "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_XRU/1.0/"
        "D.ID.IDR.A?startPeriod=1990-01-01&endPeriod=2025-12-31&format=csv"
    ),
    "imf_ifs_fx_m": (
        "https://api.imf.org/external/sdmx/2.1/data/IFS/M.ID.ENDE_XDC_USD_RATE"
        "?startPeriod=1990-01&endPeriod=2025-12"
    ),
    "fred_fx_m": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CCUSMA02IDM618N",
    "fred_idn_10y": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=IRLTLT01IDM156N",
    "fred_us_10y": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=GS10",
    "imf_cpi_m": (
        "https://api.imf.org/external/sdmx/2.1/data/CPI/IDN.CPI._T.IX.M"
        "?startPeriod=1980-01&endPeriod=2025-12"
    ),
    "fred_cpi_m": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=IDNCPIALLMINMEI",
    "lv_2020_imf": (
        "https://raw.githubusercontent.com/Global-Macro-Database/Global-Macro-Database"
        "/main/data/processed/GMD.csv"
    ),
    "lv_2020_github": (
        "https://raw.githubusercontent.com/chickymonkeys/LaevenValenciaBankingCrises"
        "/master/LV2020_banking_crises.csv"
    ),
    "imf_weo_apr2025": (
        "https://www.imf.org/-/media/Files/Publications/WEO/WEO-Database/"
        "2025/April/WEOApr2025all.ashx"
    ),
    "imf_weo_oct2024": (
        "https://www.imf.org/-/media/Files/Publications/WEO/WEO-Database/"
        "2024/October/WEOOct2024all.ashx"
    ),
}
WEO_HIST_VINTAGES: tuple[tuple[int, str, str], ...] = tuple(
    (yr, m, f"https://www.imf.org/-/media/Files/Publications/WEO/WEO-Database/{yr}/{m}/"
            f"WEO{'Apr' if m == 'April' else 'Oct'}{yr}all.ashx")
    for yr in range(2007, 2026)
    for m in (("April", "October") if yr < 2025 else ("April",))
)
Ent = dict[str, Any]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def qof(date_str: str) -> str:
    return f"{date_str[:4]}Q{(int(date_str[5:7]) - 1) // 3 + 1}"


def qshift(q: str, k: int) -> str:
    idx = int(q[:4]) * 4 + int(q[5]) - 1 + k
    return f"{idx // 4:04d}Q{idx % 4 + 1}"


def http_get(url: str, timeout: int = 30) -> tuple[int, bytes | None]:
    req = request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "*/*", "Connection": "close"}
    )
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), resp.read()
    except error.HTTPError as exc:
        return int(exc.code), None
    except (error.URLError, TimeoutError, OSError):
        return 0, None


def parse_fred(raw: bytes) -> list[tuple[str, float]]:
    out: list[tuple[str, float]] = []
    for r in list(csv.reader(io.StringIO(raw.decode("utf-8-sig", errors="replace"))))[1:]:
        if len(r) >= 2 and r[0].strip() and r[1].strip() not in ("", "."):
            val = float(r[1].strip())
            if r[0].strip() < CUTOFF and math.isfinite(val):
                out.append((r[0].strip(), val))
    return sorted(out)


def parse_bis_csv(raw: bytes) -> list[tuple[str, float]]:
    out: list[tuple[str, float]] = []
    rdr = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace")))
    for r in rdr:
        tp = (r.get("TIME_PERIOD") or r.get("time_period") or "").strip()
        ov = (r.get("OBS_VALUE") or r.get("obs_value") or "").strip()
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", tp) or tp >= CUTOFF or ov in ("", "."):
            continue
        val = float(ov)
        if math.isfinite(val) and val > 0.0:
            out.append((tp, val))
    return sorted(out)


def parse_imf_sdmx(raw: bytes) -> list[tuple[str, float]]:
    txt = raw.decode("utf-8-sig", errors="replace")
    pairs = re.findall(r'TIME_PERIOD="(\d{4})-(?:M)?(\d{2})"[^>]*OBS_VALUE="([^"]+)"', txt)
    out: list[tuple[str, float]] = []
    for yr, mo, val_s in pairs:
        ds = f"{yr}-{mo}-01"
        if ds >= CUTOFF or val_s in ("", "."):
            continue
        val = float(val_s)
        if math.isfinite(val) and val > 0.0:
            out.append((ds, val))
    return sorted(out)


def realized_vol_daily(obs: Sequence[tuple[str, float]]) -> dict[str, float]:
    by_q: dict[str, list[tuple[str, float]]] = {}
    for d, v in obs:
        if d < CUTOFF and v > 0.0:
            by_q.setdefault(qof(d), []).append((d, v))
    out: dict[str, float] = {}
    prev_val: float | None = None
    for q in sorted(by_q):
        pts = sorted(by_q[q])
        rets: list[float] = []
        for _, v in pts:
            if prev_val is not None and prev_val > 0.0:
                rets.append(math.log(v / prev_val))
            prev_val = v
        if len(rets) >= 20:
            out[q] = math.sqrt(math.fsum(r * r for r in rets))
    return out


def monthly_fx_vol(obs: Sequence[tuple[str, float]]) -> dict[str, float]:
    by_q: dict[str, list[float]] = {}
    prev_val: float | None = None
    for d, v in sorted(obs):
        if d >= CUTOFF or v <= 0.0:
            continue
        if prev_val is not None and prev_val > 0.0:
            by_q.setdefault(qof(d), []).append(math.log(v / prev_val))
        prev_val = v
    out: dict[str, float] = {}
    for q, rets in sorted(by_q.items()):
        if len(rets) >= 2:
            mu = math.fsum(rets) / len(rets)
            out[q] = math.sqrt(math.fsum((r - mu) ** 2 for r in rets) / (len(rets) - 1))
    return out


def qmean(obs: Sequence[tuple[str, float]]) -> dict[str, float]:
    acc: dict[str, list[float]] = {}
    for d, v in obs:
        if d < CUTOFF:
            acc.setdefault(qof(d), []).append(v)
    return {q: math.fsum(vs) / len(vs) for q, vs in sorted(acc.items())}


def parse_weo_tsv(raw: bytes, target_year: int) -> float | None:
    txt = raw.decode("utf-8-sig", errors="replace")
    rdr = csv.DictReader(io.StringIO(txt), delimiter="\t")
    col = str(target_year)
    for r in rdr:
        if (r.get("ISO") or "").strip() == "IDN" and (
            r.get("WEO Subject Code") or ""
        ).strip() == "PCPIPCH":
            v = (r.get(col) or "").strip().replace(",", "")
            if v not in ("", "n/a", "--"):
                fv = float(v)
                if math.isfinite(fv):
                    return fv
    return None


def fetch_record(key: str, url: str, timeout: int = 30) -> tuple[bytes | None, Ent]:
    st, raw = http_get(url, timeout=timeout)
    ent: Ent = {"key": key, "url": url, "http_status": st, "fetched": raw is not None}
    if raw is not None:
        ent["raw_bytes"] = len(raw)
        ent["raw_sha256"] = sha(raw)
    print(f"FETCH {key} status={st} bytes={len(raw) if raw else 0}", flush=True)
    return raw, ent


def parse_lv_indonesia(raw: bytes) -> list[dict[str, str]]:
    txt = raw.decode("utf-8-sig", errors="replace")
    rows: list[dict[str, str]] = []
    for r in csv.DictReader(io.StringIO(txt)):
        ctry = (r.get("ISO3") or r.get("country") or r.get("Country") or "").strip()
        if ctry.upper() in ("IDN", "INDONESIA"):
            yr = (r.get("year") or r.get("Year") or "").strip()
            if yr and yr.isdigit() and int(yr) <= 2025:
                rows.append({k: v for k, v in r.items() if v not in ("", None)})
    return rows


def fetch_all() -> dict[str, str]:
    sources: dict[str, Ent] = {}
    bis_raw, sources["bis_xru_d"] = fetch_record("bis_xru_d", URLS["bis_xru_d"])
    bis_obs = parse_bis_csv(bis_raw) if bis_raw else []
    fx_rv = realized_vol_daily(bis_obs)
    fx_src = "bis_daily"
    if "1991Q1" not in fx_rv:
        fx_src = "monthly_fallback"
        imf_fx_raw, sources["imf_ifs_fx_m"] = fetch_record("imf_ifs_fx_m", URLS["imf_ifs_fx_m"])
        fx_m_obs = parse_imf_sdmx(imf_fx_raw) if imf_fx_raw else []
        if not fx_m_obs:
            fr_fx_raw, sources["fred_fx_m"] = fetch_record("fred_fx_m", URLS["fred_fx_m"])
            fx_m_obs = parse_fred(fr_fx_raw) if fr_fx_raw else []
            fx_src = "monthly_fallback_fred"
        fx_rv = monthly_fx_vol(fx_m_obs)
    sources["bis_xru_d"]["n_obs"] = len(bis_obs)
    sources["bis_xru_d"]["fx_rv_source"] = fx_src
    sources["bis_xru_d"]["coverage_start"] = min(fx_rv) if fx_rv else ""

    idn10_raw, sources["fred_idn_10y"] = fetch_record("fred_idn_10y", URLS["fred_idn_10y"])
    us10_raw, sources["fred_us_10y"] = fetch_record("fred_us_10y", URLS["fred_us_10y"])
    idn10_obs = parse_fred(idn10_raw) if idn10_raw else []
    us10_obs = parse_fred(us10_raw) if us10_raw else []
    idn10_q = qmean(idn10_obs)
    us10_q = qmean(us10_obs)
    sources["fred_idn_10y"]["coverage_start"] = min(idn10_q) if idn10_q else ""
    sources["fred_idn_10y"]["n_quarters"] = len([q for q in QS if q in idn10_q])
    sources["fred_idn_10y"]["status_flag"] = "OK" if idn10_q else "BLOCKED"
    sources["fred_us_10y"]["coverage_start"] = min(us10_q) if us10_q else ""

    lv_rows: list[dict[str, str]] = []
    lv_crisis_years: dict[int, list[str]] = {}
    lv_src_key = ""
    for lk in ("lv_2020_github", "lv_2020_imf"):
        lraw, lent = fetch_record(lk, URLS[lk])
        sources[lk] = lent
        if lraw:
            parsed = parse_lv_indonesia(lraw)
            if parsed:
                lv_rows = parsed
                lv_src_key = lk
                break
    if lv_src_key == "lv_2020_imf":
        for r in lv_rows:
            yr = int(r["year"])
            types = [
                t for col, t in (
                    ("BankingCrisis", "banking"),
                    ("CurrencyCrisis", "currency"),
                    ("SovDebtCrisis", "sovereign"),
                )
                if r.get(col) in ("1", "1.0")
            ]
            if types:
                lv_crisis_years[yr] = types
    elif lv_src_key == "lv_2020_github":
        for r in lv_rows:
            yr_s = r.get("Year") or r.get("year") or ""
            if yr_s.isdigit():
                lv_crisis_years[int(yr_s)] = ["banking"]

    cpi_imf_raw, sources["imf_cpi_m"] = fetch_record("imf_cpi_m", URLS["imf_cpi_m"])
    cpi_imf_obs = parse_imf_sdmx(cpi_imf_raw) if cpi_imf_raw else []
    cpi_fr_raw, sources["fred_cpi_m"] = fetch_record("fred_cpi_m", URLS["fred_cpi_m"])
    cpi_fr_obs = parse_fred(cpi_fr_raw) if cpi_fr_raw else []
    cpi_src = "imf_cpi" if (cpi_imf_obs and min(d for d, _ in cpi_imf_obs) <= "1981-03-01") else (
        "fred_IDNCPIALLMINMEI" if cpi_fr_obs else "none"
    )
    cpi_obs = cpi_imf_obs if cpi_src == "imf_cpi" else cpi_fr_obs
    cpi_q = qmean(cpi_obs)
    cpi_yoy = {
        q: 100.0 * (math.log(v) - math.log(cpi_q[p]))
        for q, v in sorted(cpi_q.items())
        if (p := qshift(q, -4)) in cpi_q and v > 0.0 and cpi_q[p] > 0.0
    }
    sources["imf_cpi_m"]["coverage_start"] = (
        min(qof(d) for d, _ in cpi_imf_obs) if cpi_imf_obs else ""
    )
    sources["fred_cpi_m"]["coverage_start"] = (
        min(qof(d) for d, _ in cpi_fr_obs) if cpi_fr_obs else ""
    )
    sources["cpi_selected"] = {"source": cpi_src, "coverage_start": min(cpi_yoy) if cpi_yoy else ""}

    weo_by_q: dict[str, tuple[str, int, float]] = {}
    weo_meta: list[Ent] = []
    weo_misses = 0
    for yr, month, wurl in WEO_HIST_VINTAGES:
        wraw, went = fetch_record(f"weo_{yr}_{month[:3].lower()}", wurl, timeout=15)
        try:
            val = parse_weo_tsv(wraw, yr + 1) if wraw else None
        except (ValueError, csv.Error, KeyError):
            val = None
        went["target_year"] = yr + 1
        went["idn_pcpipch_fcst"] = val
        weo_meta.append(went)
        if val is not None:
            weo_misses = 0
            vlabel = f"{yr}-{month[:3]}"
            qs_assign = (f"{yr}Q2", f"{yr}Q3") if month == "April" else (
                (f"{yr}Q4", f"{yr + 1}Q1") if yr < 2025 else (f"{yr}Q4",)
            )
            for q in qs_assign:
                if q in QS and q >= "1991Q1":
                    weo_by_q[q] = (vlabel, yr + 1, val)
        else:
            weo_misses += 1
            if weo_misses >= 4:
                print("FETCH WEO stopping early after 4 consecutive misses", flush=True)
                break

    bench_buf = io.StringIO()
    bw = csv.DictWriter(bench_buf, fieldnames=BENCH_COLS, lineterminator="\n")
    bw.writeheader()
    for q in QS:
        yr = int(q[:4])
        idn_v = idn10_q.get(q)
        us_v = us10_q.get(q)
        sp_v = (idn_v - us_v) if (idn_v is not None and us_v is not None) else None
        ctypes = lv_crisis_years.get(yr, [])
        bw.writerow({
            "quarter": q,
            "fx_rv": "" if q not in fx_rv else f"{fx_rv[q]:.8f}",
            "fx_rv_source": fx_src,
            "idn_10y": "" if idn_v is None else f"{idn_v:.6f}",
            "us_10y": "" if us_v is None else f"{us_v:.6f}",
            "bond_spread": "" if sp_v is None else f"{sp_v:.6f}",
            "crisis_dummy": "1" if ctypes else "0",
            "crisis_types": ";".join(ctypes),
        })

    fcst_buf = io.StringIO()
    fw = csv.DictWriter(fcst_buf, fieldnames=FCST_COLS, lineterminator="\n")
    fw.writeheader()
    for q in QS:
        wt = weo_by_q.get(q)
        fw.writerow({
            "quarter": q,
            "cpi_yoy": "" if q not in cpi_yoy else f"{cpi_yoy[q]:.6f}",
            "cpi_yoy_source": cpi_src if q in cpi_yoy else "",
            "weo_vintage": "" if wt is None else wt[0],
            "weo_target_year": "" if wt is None else str(wt[1]),
            "weo_cpi_fcst": "" if wt is None else f"{wt[2]:.4f}",
        })

    cpi_buf = io.StringIO()
    cw = csv.DictWriter(cpi_buf, fieldnames=CPI_COLS, lineterminator="\n")
    cw.writeheader()
    for q in sorted(cpi_q):
        if "1980Q1" <= q <= "2025Q4":
            cw.writerow({
                "quarter": q,
                "cpi_index": f"{cpi_q[q]:.8f}",
                "cpi_yoy": "" if q not in cpi_yoy else f"{cpi_yoy[q]:.6f}",
                "source": cpi_src,
            })

    meta = {
        "schema_version": 1,
        "cutoff_exclusive": CUTOFF,
        "user_agent": USER_AGENT,
        "fx_rv_source": fx_src,
        "cpi_source": cpi_src,
        "lv_source_key": lv_src_key,
        "lv_crisis_years": {str(k): v for k, v in sorted(lv_crisis_years.items())},
        "lv_raw_rows_count": len(lv_rows),
        "lv_raw_rows": lv_rows[:20],
        "weo_vintages_with_data": sum(
            1 for e in weo_meta if e.get("idn_pcpipch_fcst") is not None
        ),
        "weo_quarters_covered": len(weo_by_q),
        "sources": sources,
        "weo_vintages": weo_meta,
    }
    print(
        f"FETCH_SUMMARY fx_src={fx_src} fx_n={len([q for q in QS if q in fx_rv])} "
        f"idn10_n={len([q for q in QS if q in idn10_q])} lv_yrs={sorted(lv_crisis_years)} "
        f"cpi_src={cpi_src} cpi_start={min(cpi_yoy) if cpi_yoy else 'none'} "
        f"weo_q={len(weo_by_q)}",
        flush=True,
    )
    return {
        BENCH_PATH: bench_buf.getvalue(),
        FCST_PATH: fcst_buf.getvalue(),
        CPI_HIST_PATH: cpi_buf.getvalue(),
        META_PATH: json.dumps(meta, indent=2, sort_keys=True) + "\n",
    }


def unpack_log(log_path: Path, root: Path) -> None:
    allowed = {BENCH_PATH, FCST_PATH, CPI_HIST_PATH, META_PATH}
    txt = log_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pairs = re.findall(r"===BEGIN_FILE:(\S+)===\n(.*?)===END_FILE:\1===", txt, re.S)
    assert pairs, "No BEGIN_FILE blocks found in log"
    for p, body in pairs:
        assert p in allowed, f"Unexpected path in log: {p}"
        if p.endswith(".csv"):
            for r in csv.DictReader(io.StringIO(body)):
                q = (r.get("quarter") or "").strip()
                assert q and int(q[:4]) < 2026, f"2026 row detected in {p}: {q}"
        target = root / p
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body.encode("utf-8"))
        print(f"UNPACKED {p} sha256={sha(body.encode('utf-8'))[:16]}", flush=True)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="S1.3a Colab CPU data fetcher")
    ap.add_argument("--fetch-quarantine", action="store_true")
    ap.add_argument("--unpack-log", type=Path, default=None)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    args = ap.parse_args(argv)
    if args.unpack_log is not None:
        unpack_log(args.unpack_log, args.root)
        return 0
    if args.fetch_quarantine:
        for p, body in sorted(fetch_all().items()):
            print(f"===BEGIN_FILE:{p}===\n{body}===END_FILE:{p}===", flush=True)
        return 0
    ap.error("choose --fetch-quarantine or --unpack-log")


if __name__ == "__main__":
    raise SystemExit(main())

"""S1.2a fetch, zero-2026 quarantine, emit, and local log unpack (Colab CPU only).

Locked rules: research/pre_reg_s12_b11_b08.md section 3 (Amendment A1).
No estimation runs here; every HTTP observation dated >= 2026-01-01 is discarded
before any snapshot CSV or manifest is emitted. All requests use the generic
User-Agent macro-data-fetch/1.0 and one clean attempt per endpoint (no retries).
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
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
WB = "https://api.worldbank.org/v2/country/{}/indicator/{}?format=json&per_page=100"
IMF = "https://api.imf.org/external/sdmx/2.1/data/CPI/IDN.CPI._T.IX.M?startPeriod=2024-01"
VDIR = "data/vintages/v1_2026_12"
GIN = f"{VDIR}/global_inputs"
GF_PATH = "data/raw/global_factors_1991_2025.csv"
QS = tuple(f"{y}Q{q}" for y in range(1991, 2026) for q in range(1, 5))
GF_COLS = ("quarter", "us_10y_rate", "vix_level", "global_comm_yoy", "partner_gdp_yoy",
           "us_gdp_yoy", "imf_comm_yoy")
WEIGHTS = {"us": 0.40, "japan": 0.30, "china": 0.30}
VINT_FRED = ("CCUSMA02IDM618N", "IDNCPIALLMINMEI", "CCRETT01IDM661N", "RBIDBIS",
             "CRDQIDAPABIS", "IRSTCB01IDM156N", "IR3TIB01IDM156N", "IDNGDPRQPSMEI",
             "NAEXKP01IDQ661S", "NGDPRSAXDCIDQ", "QIDN628BIS", "TRESEGIDM052N",
             "SPASTT01IDM661N", "QIDPAM770A")
VINT_WB = ("FP.CPI.TOTL.ZG", "NY.GDP.MKTP.KD.ZG", "FI.RES.TOTL.CD",
           "FB.AST.NPER.ZS", "FB.BNK.CAPA.ZS")
GLOBAL_FRED = (("us_10y_rate", "GS10", "level"), ("us_10y_rate", "DGS10", "level"),
               ("vix_level", "VIXCLS", "level"), ("global_comm_yoy", "PPIACO", "yoy"),
               ("global_comm_yoy", "PALLFNFINDEXQ", "yoy"),
               ("partner_us", "GDPC1", "yoy"), ("partner_japan", "JPNRGDPEXP", "yoy"))
WB_GLOBAL = (("JPN", "NY.GDP.MKTP.KD.ZG"), ("CHN", "NY.GDP.MKTP.KD.ZG"))
PROCESSED_FILES = ("b11_global_variance_share.csv", "b11_rolling_40q_variance.csv",
                   "b08_vintage_revision_ledger.csv", "s12_b11_b08_summary.json")
VINT_NAMES = frozenset(f"{s}.csv" for s in (*VINT_FRED, *VINT_WB, "IMF_CPI_IDN_M"))
GLOBAL_SNAP_NAMES = frozenset({
    "GS10.csv", "DGS10.csv", "VIXCLS.csv", "PPIACO.csv", "PALLFNFINDEXQ.csv",
    "GDPC1.csv", "JPNRGDPEXP.csv", "wb_NY.GDP.MKTP.KD.ZG_JPN.csv",
    "wb_NY.GDP.MKTP.KD.ZG_CHN.csv",
})
g12, fsum, sqrt, log = "{:.12g}".format, math.fsum, math.sqrt, math.log


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def qof(d: str) -> str:
    return f"{d[:4]}Q{(int(d[5:7]) - 1) // 3 + 1}"


def qshift(q: str, k: int) -> str:
    n = int(q[:4]) * 4 + int(q[5]) - 1 + k
    return f"{n // 4:04d}Q{n % 4 + 1}"


def qmean(obs: Sequence[tuple[str, float]], annual: bool = False) -> dict[str, float]:
    acc: dict[str, list[float]] = {}
    for d, v in obs:
        for q in ([f"{d[:4]}Q{k}" for k in range(1, 5)] if annual else [qof(d)]):
            acc.setdefault(q, []).append(v)
    return {q: fsum(vs) / len(vs) for q, vs in sorted(acc.items())}


def yoy(qd: dict[str, float], lag: int = 4) -> dict[str, float]:
    return {q: 100.0 * (log(v) - log(qd[p])) for q, v in qd.items()
            if (p := qshift(q, -lag)) in qd and v > 0 and qd[p] > 0}


def annual_log(g: float) -> float:
    return 100.0 * log(1.0 + g / 100.0)


def parse_fred(raw: bytes) -> list[tuple[str, str]]:
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))[1:]
    return [(r[0].strip(), r[1].strip()) for r in rows
            if len(r) >= 2 and r[0].strip() and r[1].strip() not in ("", ".")]


def parse_wb(raw: bytes) -> list[tuple[str, str]]:
    data: Any = json.loads(raw.decode("utf-8-sig"))
    rows = data[1] if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list) else []
    return [(f"{e['date']}-01-01", str(e["value"])) for e in rows
            if isinstance(e, dict) and e.get("value") is not None]


def parse_imf(raw: bytes) -> list[tuple[str, str]]:
    pairs = re.findall(r'TIME_PERIOD="(\d{4}-M\d\d)"[^>]*OBS_VALUE="([^"]+)"',
                       raw.decode("utf-8-sig"))
    return [(f"{p[:4]}-{p[-2:]}-01", v) for p, v in pairs if v not in ("", ".")]


PARSERS = {"fred": parse_fred, "wb": parse_wb, "imf": parse_imf}
Row = dict[str, str]
Ent = dict[str, Any]


def parse_upstream(kind: str, raw: bytes) -> tuple[list[tuple[str, float]], int]:
    parsed = PARSERS[kind](raw)
    good: list[tuple[str, float]] = []
    for d, v in parsed:
        fv = float(v)
        if math.isfinite(fv):
            good.append((d, fv))
    good.sort()
    obs = [(d, v) for d, v in good if d < CUTOFF]
    assert all(d < CUTOFF for d, _ in obs)
    return obs, len(good) - len(obs)


def obs_csv(obs: Sequence[tuple[str, float]]) -> str:
    return "observation_date,value\n" + "".join(f"{d},{v!r}\n" for d, v in obs)


def http_get(url: str) -> tuple[int, bytes | None]:
    req = request.Request(url, headers={
        "User-Agent": USER_AGENT, "Accept": "*/*", "Connection": "close"})
    try:
        with request.urlopen(req, timeout=20) as resp:
            return int(resp.status), resp.read()
    except error.HTTPError as exc:
        return int(exc.code), None
    except (error.URLError, TimeoutError, OSError):
        return 0, None


def try_parse(kind: str, raw: bytes | None) -> tuple[list[tuple[str, float]], int, str]:
    if raw is None:
        return [], 0, ""
    raw_sha = sha(raw)
    try:
        obs, dropped = parse_upstream(kind, raw)
        return obs, dropped, raw_sha
    except (ValueError, KeyError, TypeError, IndexError, csv.Error, AttributeError):
        return [], 0, raw_sha


def fetch_one(label: str, kind: str, url: str, files: dict[str, str],
              snapshot_path: str | None) -> tuple[list[tuple[str, float]], Ent]:
    print(f"FETCHING {label} {url}", flush=True)
    status, raw = http_get(url)
    obs, dropped, raw_sha = try_parse(kind, raw)
    ent: Ent = {"label": label, "url": url, "http_status": status, "kind": kind,
                "fetched": raw is not None, "n_obs_kept": len(obs),
                "n_ge_2026_discarded": dropped}
    if raw_sha:
        ent["upstream_raw_sha256"] = raw_sha
    if obs:
        snap = obs_csv(obs)
        ent |= {"snapshot_sha256": sha(snap.encode()), "first_obs": obs[0][0],
                "last_obs": obs[-1][0]}
        if snapshot_path is not None:
            files[snapshot_path] = snap
            ent["snapshot_path"] = snapshot_path
    print(f"FETCH {label} status={status} kept={len(obs)} dropped2026={dropped}",
          flush=True)
    return obs, ent


def factor_ser(obs: Sequence[tuple[str, float]], tf: str) -> dict[str, float]:
    if not obs:
        return {}
    qd = qmean(obs)
    return yoy(qd) if tf == "yoy" else qd


def year_growth_q(obs: Sequence[tuple[str, float]]) -> dict[str, float]:
    out: dict[str, float] = {}
    for d, g in obs:
        for q in (f"{d[:4]}Q{k}" for k in range(1, 5)):
            out[q] = annual_log(g)
    return out


def select_full(cands: Sequence[str], data: dict[str, dict[str, float]]) -> tuple[str, bool]:
    ok = [s for s in cands if data.get(s)]
    chosen = next((s for s in ok if all(q in data[s] for q in QS)), ok[0] if ok else "")
    return chosen, chosen != (cands[0] if cands else "")


def fetch_quarantine() -> dict[str, str]:
    files: dict[str, str] = {}
    man: Ent = {"cutoff_exclusive": CUTOFF, "zero_2026_filter_applied_before_emit": True,
                "user_agent": USER_AGENT, "series": {}, "global_factors": {}}
    sman: dict[str, Ent] = man["series"]
    jobs = ([(sid, "fred", FRED.format(sid), f"{VDIR}/{sid}.csv", f"{sid}.csv")
             for sid in VINT_FRED]
            + [(w, "wb", WB.format("IDN", w), f"{VDIR}/{w}.csv", f"wb_{w}.json")
               for w in VINT_WB]
            + [("IMF_CPI_IDN_M", "imf", IMF, f"{VDIR}/IMF_CPI_IDN_M.csv", "t4.txt")])
    for sid, kind, url, snap, frozen_name in jobs:
        _, ent = fetch_one(sid, kind, url, files, snap)
        sman[sid] = ent | {"frozen_name": frozen_name}

    gdata: dict[str, dict[str, dict[str, float]]] = {}
    gent: dict[str, dict[str, Ent]] = {}
    gobs: dict[str, dict[str, list[tuple[str, float]]]] = {}
    for group, sid, tf in GLOBAL_FRED:
        obs, ent = fetch_one(sid, "fred", FRED.format(sid), files, None)
        ser = factor_ser(obs, tf)
        cov = [q for q in QS if q in ser]
        ent |= {"group": group, "transform": "quarterly_mean_yoy_log_pct" if tf == "yoy"
                else "quarterly_mean_level", "coverage_start_quarter": cov[0] if cov else "",
                "coverage_end_quarter": cov[-1] if cov else "", "n_quarters_in_sample": len(cov),
                "used": False, "role": ""}
        gdata.setdefault(group, {})[sid] = ser
        gent.setdefault(group, {})[sid] = ent
        gobs.setdefault(group, {})[sid] = obs

    us_sel, us_fb = select_full(("GS10", "DGS10"), gdata["us_10y_rate"])
    vix_sel, vix_fb = select_full(("VIXCLS",), gdata["vix_level"])
    pall = gdata["global_comm_yoy"].get("PALLFNFINDEXQ", {})
    trigger = not (pall and min(pall) <= "1990Q1")
    comm_sel = "PPIACO" if trigger else "PALLFNFINDEXQ"
    if not all(q in gdata["global_comm_yoy"].get(comm_sel, {}) for q in QS):
        comm_sel = next((s for s in ("PPIACO", "PALLFNFINDEXQ")
                         if all(q in gdata["global_comm_yoy"].get(s, {}) for q in QS)), "")
    us_gdp = gdata["partner_us"].get("GDPC1", {})
    jpn_q = gdata["partner_japan"].get("JPNRGDPEXP", {})
    wb_obs: dict[str, list[tuple[str, float]]] = {}
    wb_ent: dict[str, Ent] = {}
    for ctry, ind in WB_GLOBAL:
        key = f"{ctry}_{ind}"
        snap = f"{GIN}/wb_{ind}_{ctry}.csv"
        obs, ent = fetch_one(f"WB_{ctry}_{ind}", "wb", WB.format(ctry, ind), files, snap)
        wb_obs[key], wb_ent[key] = obs, ent

    assert all(q in us_gdp for q in QS), "GDPC1 YoY coverage incomplete"
    assert all(q in jpn_q for q in QS if q >= "1995Q1"), "JPNRGDPEXP YoY incomplete >=1995Q1"
    assert all(q in gdata["us_10y_rate"].get(us_sel, {}) for q in QS), "US 10Y coverage incomplete"
    assert all(q in gdata["vix_level"].get(vix_sel, {}) for q in QS), "VIX coverage incomplete"
    assert all(q in gdata["global_comm_yoy"].get(comm_sel, {}) for q in QS), (
        "Commodity coverage incomplete")
    jpn_wb = year_growth_q(wb_obs["JPN_NY.GDP.MKTP.KD.ZG"])
    chn_wb = year_growth_q(wb_obs["CHN_NY.GDP.MKTP.KD.ZG"])
    assert all(q in jpn_wb for q in QS if q < "1995Q1"), "World Bank JPN growth missing 1991-1994"
    assert all(q in chn_wb for q in QS), "World Bank CHN growth missing 1991-2025"
    jpn = {q: (jpn_q[q] if q >= "1995Q1" else jpn_wb[q]) for q in QS}
    partner = {q: WEIGHTS["us"] * us_gdp[q] + WEIGHTS["japan"] * jpn[q]
               + WEIGHTS["china"] * chn_wb[q] for q in QS}
    imf_c = gdata["global_comm_yoy"].get("PALLFNFINDEXQ", {})
    assert min(imf_c) == "1993Q1" and all(q in imf_c for q in QS if q >= "1993Q1"), (
        "PALLFNFINDEXQ YoY must start 1993Q1 and cover through 2025Q4")
    assert all(q not in imf_c for q in QS if q < "1993Q1")
    assert abs(fsum(WEIGHTS.values()) - 1.0) < 1e-12
    lines = [",".join(GF_COLS)]
    for q in QS:
        vals = [q, *(repr(x[q]) for x in (gdata["us_10y_rate"][us_sel],
                                            gdata["vix_level"][vix_sel],
                                            gdata["global_comm_yoy"][comm_sel],
                                            partner, us_gdp)),
                "" if q < "1993Q1" else repr(imf_c[q])]
        lines.append(",".join(vals))
    files[GF_PATH] = "\n".join(lines) + "\n"

    roles = {("us_10y_rate", us_sel): "primary_us_10y", ("vix_level", vix_sel): "primary_vix",
             ("global_comm_yoy", comm_sel): "primary_commodity_proxy",
             ("global_comm_yoy", "PALLFNFINDEXQ"): "imf_commodity_sensitivity",
             ("partner_us", "GDPC1"): "partner_us_component_and_us_growth_sensitivity",
             ("partner_japan", "JPNRGDPEXP"): "partner_japan_quarterly_from_1995Q1"}
    for (group, sid), role in roles.items():
        gent[group][sid]["used"], gent[group][sid]["role"] = True, role
        if gobs[group][sid]:
            sp = f"{GIN}/{sid}.csv"
            files[sp] = obs_csv(gobs[group][sid])
            gent[group][sid]["snapshot_path"] = sp
    gfm = man["global_factors"]
    gfm["us_10y_rate"] = {"selected": us_sel, "fallback_triggered": us_fb,
                          "candidates": list(gent["us_10y_rate"].values())}
    gfm["vix_level"] = {"selected": vix_sel, "fallback_triggered": vix_fb,
                        "candidates": list(gent["vix_level"].values())}
    gfm["global_comm_yoy"] = {
        "selected": comm_sel, "fallback_triggered": trigger,
        "fallback_reason": ("PALLFNFINDEXQ quarterly YoY starts 1993Q1, after the locked "
                            "1990Q1 trigger; PPIACO used as pre-registered proxy")
                           if trigger else "PALLFNFINDEXQ covers the locked sample",
        "label": "US producer prices, all commodities (pre-registered proxy)",
        "candidates": list(gent["global_comm_yoy"].values())}
    gfm["us_gdp_yoy"] = {"series_id": "GDPC1", "description": "US real GDP quarterly YoY",
                         "candidates": [gent["partner_us"]["GDPC1"]]}
    gfm["imf_comm_yoy"] = {
        "series_id": "PALLFNFINDEXQ", "description": "IMF commodity price index YoY",
        "blank_before_quarter": "1993Q1", "coverage_start_quarter": "1993Q1",
        "coverage_end_quarter": "2025Q4",
        "candidates": [gent["global_comm_yoy"]["PALLFNFINDEXQ"]]}
    gfm["partner_gdp_yoy"] = {
        "label": "fixed-weight partner growth composite", "weights": WEIGHTS,
        "weights_sum": fsum(WEIGHTS.values()), "weights_constant_all_140_quarters": True,
        "annual_conversion": "100*ln(1+g/100); same annual value in each quarter",
        "disclosure": ("Round pre-set weights are not measured trade shares. World Bank annual "
                       "values repeated within a year carry up to 3 quarters of within-year "
                       "information; rolling windows are backward-looking in membership but "
                       "not real-time."),
        "components": {
            "us": {"weight": WEIGHTS["us"], "source": "FRED GDPC1 quarterly YoY",
                   "entry": gent["partner_us"]["GDPC1"]},
            "japan": {"weight": WEIGHTS["japan"],
                      "quarterly_from_1995Q1": gent["partner_japan"]["JPNRGDPEXP"],
                      "world_bank_1991_1994": wb_ent["JPN_NY.GDP.MKTP.KD.ZG"]},
            "china": {"weight": WEIGHTS["china"],
                      "world_bank_all_years": wb_ent["CHN_NY.GDP.MKTP.KD.ZG"]}}}
    files[f"{VDIR}/VINTAGE_MANIFEST.json"] = json.dumps(man, indent=2, sort_keys=True) + "\n"
    print("FETCH COMPLETE files=" + str(len(files)), flush=True)
    return files


def read_obs(text: str) -> list[tuple[str, float]]:
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))[1:]
    return [(r[0].strip(), float(r[1])) for r in rows
            if len(r) >= 2 and r[0].strip() and r[1].strip() not in ("", ".")]


def validate_obs_csv(body: str) -> None:
    obs = read_obs(body)
    assert obs and all(d < CUTOFF and math.isfinite(v) for d, v in obs), (
        "Invalid/2026 observation in emitted snapshot")
    dates = [ln.split(",", 1)[0].strip() for ln in body.splitlines()[1:] if ln.strip()]
    assert len(dates) == len(obs) and all(d < CUTOFF for d in dates), (
        "Malformed or 2026 row in emitted snapshot")


def has_2026_token(value: str) -> bool:
    return re.search(r"(?<![0-9])20(?:2[6-9])(?:Q[1-4]|-|$)", value) is not None


def validate_manifest(body: str) -> None:
    man: dict[str, Any] = json.loads(body)
    assert man.get("cutoff_exclusive") == CUTOFF
    assert man.get("zero_2026_filter_applied_before_emit") is True
    assert man.get("user_agent") == USER_AGENT
    expected = set(VINT_FRED) | set(VINT_WB) | {"IMF_CPI_IDN_M"}
    assert set(man.get("series", {})) == expected, "Unexpected vintage series set"
    gf: dict[str, Any] = man.get("global_factors", {})
    assert set(gf) == {"us_10y_rate", "vix_level", "global_comm_yoy", "us_gdp_yoy",
                       "imf_comm_yoy", "partner_gdp_yoy"}, "Unexpected global_factors keys"
    dropped = {"CHNGDPNQDSMEI", "NGDPRXDCCNA", "NAEXKP01JPQ661S"}
    cand_text = json.dumps(gf)
    assert all(s not in cand_text for s in dropped), "Dropped candidate still in manifest"
    assert gf["partner_gdp_yoy"].get("label") == "fixed-weight partner growth composite"
    assert abs(float(gf["partner_gdp_yoy"].get("weights_sum", 0.0)) - 1.0) < 1e-12
    assert gf["partner_gdp_yoy"].get("weights") == WEIGHTS
    assert gf["global_comm_yoy"].get("label") == (
        "US producer prices, all commodities (pre-registered proxy)")
    assert gf["global_comm_yoy"].get("selected") == "PPIACO"
    assert gf["imf_comm_yoy"].get("series_id") == "PALLFNFINDEXQ"
    assert gf["imf_comm_yoy"].get("coverage_start_quarter") == "1993Q1"


def allowed_path(p: str) -> bool:
    if not p or p.startswith("/") or ".." in Path(p).parts:
        return False
    if p in (GF_PATH, f"{VDIR}/VINTAGE_MANIFEST.json"):
        return True
    if p.startswith(f"{VDIR}/global_inputs/"):
        name = p[len(VDIR) + len("/global_inputs/"):]
        return "/" not in name and name in GLOBAL_SNAP_NAMES
    if p.startswith(VDIR + "/"):
        name = p[len(VDIR) + 1:]
        return "/" not in name and name in VINT_NAMES
    if p.startswith("data/processed/"):
        name = p[len("data/processed/"):]
        return "/" not in name and name in PROCESSED_FILES
    return False


def unpack_log(log_path: Path, root: Path) -> None:
    txt = log_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pairs: list[tuple[str, str]] = re.findall(
        r"===BEGIN_FILE:(\S+)===\n(.*?)===END_FILE:\1===", txt, re.S)
    seen: set[str] = set()
    for p, body in pairs:
        assert p not in seen, f"Duplicate block in log: {p}"
        assert allowed_path(p), f"Refusing to unpack unexpected path: {p}"
        if p == GF_PATH:
            rows = list(csv.DictReader(io.StringIO(body)))
            assert rows and list(rows[0]) == list(GF_COLS), "Global factor schema mismatch"
            assert [r.get("quarter") for r in rows] == list(QS), "Global factor quarters mismatch"
            assert all((r.get("quarter") or "") < "2026" for r in rows), "2026 factor row"
            assert all(not has_2026_token(v) for r in rows for v in r.values() if v), (
                "2026 value in global factors")
        elif p == f"{VDIR}/VINTAGE_MANIFEST.json":
            validate_manifest(body)
        elif p.startswith(VDIR + "/") and p.endswith(".csv"):
            validate_obs_csv(body)
        elif p.endswith(".json"):
            doc: Any = json.loads(body)
            if p.startswith("data/processed/"):
                assert doc.get("zero_2026_rows") is True, "Summary zero_2026_rows not true"
        else:
            assert body.strip(), f"Empty CSV block: {p}"
            assert all(not has_2026_token(v) for row in csv.reader(io.StringIO(body))
                       for v in row), f"2026 token in processed CSV: {p}"
        target = root / p
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body.encode("utf-8"))
        seen.add(p)
        print(f"UNPACKED {p}", flush=True)
    assert seen, "No BEGIN_FILE blocks found in log"


def emit(files: dict[str, str]) -> None:
    for p, t in sorted(files.items()):
        print(f"===BEGIN_FILE:{p}===\n{t}===END_FILE:{p}===", flush=True)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="S1.2a fetch/quarantine and local unpack")
    ap.add_argument("--fetch-quarantine", action="store_true")
    ap.add_argument("--unpack-log", type=Path, default=None)
    ap.add_argument("--data-dir", "--root", dest="root", type=Path,
                    default=Path.cwd())
    args = ap.parse_args(argv)
    if args.unpack_log is not None:
        unpack_log(args.unpack_log, args.root)
        return 0
    if args.fetch_quarantine:
        emit(fetch_quarantine())
        return 0
    ap.error("choose --fetch-quarantine or --unpack-log")


if __name__ == "__main__":
    raise SystemExit(main())

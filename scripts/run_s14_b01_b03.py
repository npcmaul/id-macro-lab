"""S1.4a deterministic B01 & B03 evaluation engine (Colab CPU only).

Locked protocol: research/pre_reg_s14_b01_b03.md + Amendment A4 (2026-12-29).
Pure stdlib, deterministic, zero timestamps, fail-closed >= 2026 input guards.
Strictly quarantines P33 and P34 from policy_episodes_v1.csv before scoring.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import re
import zlib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

POLICY_REL = "data/raw/policy_episodes_v1.csv"
SRD_REL = "data/raw/s14_imf_srd_idn.csv"
COBHAM_REL = "data/raw/s14_cobham_idn.csv"
B03_FETCH_REL = "data/raw/s14_b03_legal_fetch.json"
META_REL = "data/raw/s14_fetch_meta.json"
INPUT_RELS = (POLICY_REL, SRD_REL, COBHAM_REL, B03_FETCH_REL, META_REL)

B01_OUT = "b01_policy_validation.csv"
B03_OUT = "b03_legal_text_verification.csv"
SUM_OUT = "s14_summary.json"

QUARANTINED_IDS = frozenset({"P33", "P34"})
LEAKED_IDS = frozenset({"P16"})
B03_TARGET_IDS = (
    "P02", "P06", "P08", "P10", "P12", "P13", "P14", "P15", "P16", "P17", "P21", "P29",
)
FISCAL_IDS = frozenset({"P08", "P23", "P28", "P29", "P30"})
FX_DEVAL_IDS = frozenset({"P11", "P12", "P14", "P15", "P17"})
OUT_OF_WINDOW_IDS = frozenset({
    "P01", "P02", "P03", "P04", "P05", "P06", "P07", "P09", "P10", "P31", "P32",
})
B01_COLS = (
    "policy_id", "judul", "effective_year", "year_source_field", "domain", "sikap_makro",
    "status_sikap_makro", "leaked_prior_inspection", "benchmarks_targeted", "ext_source",
    "ext_indicator_or_regime", "ext_year_matched", "ext_delta", "match_outcome",
    "srd_extfin_diag", "note",
)
B03_COLS = (
    "policy_id", "original_status", "portals_checked", "best_http_status",
    "best_http_host", "all_http_statuses", "response_kind", "source_sha256",
    "instrument_confirmed", "date_confirmed", "pasal_or_excerpt", "new_status",
    "verification_outcome",
)
CUTOFF_YEAR = 2025
_PRIMARY_LEGAL_HOSTS = frozenset({
    "peraturan.bpk.go.id",
    "peraturan.go.id",
    "jdih.kemenkeu.go.id",
    "jdih.setkab.go.id",
    "bi.go.id",
    "www.bi.go.id",
})
_PRESS_RELEASE_HOSTS = frozenset({"setkab.go.id"})
_PASAL_RE = re.compile(
    r"\bPasal\s+\d+[A-Z]?\b(?:\s*\(\d+\))?[^.;]{0,200}(?:[.;]|$)",
    re.I,
)
_MONTH_NAMES: dict[str, tuple[str, ...]] = {
    "01": ("januari", "jan", "january"),
    "02": ("februari", "feb", "february"),
    "03": ("maret", "mar", "march"),
    "04": ("april", "apr"),
    "05": ("mei", "may"),
    "06": ("juni", "jun", "june"),
    "07": ("juli", "jul", "july"),
    "08": ("agustus", "agu", "aug", "august"),
    "09": ("september", "sep", "sept"),
    "10": ("oktober", "okt", "oct", "october"),
    "11": ("november", "nov"),
    "12": ("desember", "des", "dec", "december"),
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _parse_first_year(val: str) -> int | None:
    m = re.search(r"(?<![0-9])(19\d{2}|20\d{2})(?![0-9])", val or "")
    return int(m.group(1)) if m else None


def resolve_episode_year(row: Mapping[str, str]) -> tuple[int, str]:
    for fld in ("mulai_berlaku", "penetapan", "pengumuman"):
        yr = _parse_first_year(row.get(fld, ""))
        if yr is not None:
            return yr, fld
    raise ValueError(f"No valid year found for {row.get('policy_id')}")


def parse_cobham_span(period_raw: str) -> tuple[int, int]:
    """Parse Cobham period_raw like '1974-78', '1979-2005', '2006-14', '2015-23'."""
    m = re.match(r"^\s*(\d{4})\s*-\s*(\d{2,4})\s*$", period_raw)
    if not m:
        raise ValueError(f"Unparseable Cobham period_raw: {period_raw!r}")
    y0 = int(m.group(1))
    end_s = m.group(2)
    if len(end_s) == 4:
        y1 = int(end_s)
    else:
        century = (y0 // 100) * 100
        y1 = century + int(end_s)
        if y1 < y0:
            y1 += 100
    if y0 > CUTOFF_YEAR or y1 > CUTOFF_YEAR:
        raise ValueError(f"Post-2025 Cobham span rejected: {y0}-{y1}")
    return y0, y1


def load_srd_series(raw_bytes: bytes) -> dict[str, dict[int, float]]:
    out: dict[str, dict[int, float]] = {}
    for r in csv.DictReader(io.StringIO(raw_bytes.decode("utf-8-sig"))):
        yr = int(r["year"])
        if yr > CUTOFF_YEAR:
            raise ValueError(f"Post-2025 SRD row rejected: {yr}")
        code = r["indicator_code"].strip()
        val_s = r["obs_value"].strip()
        if code and val_s not in ("", ".", "NA"):
            out.setdefault(code, {})[yr] = float(val_s)
    return out


def _srd_deltas_in_window(
    series: Mapping[int, float], ep_yr: int,
) -> list[tuple[int, float]]:
    hits: list[tuple[int, float]] = []
    for y in range(ep_yr - 1, ep_yr + 2):
        if y in series and (y - 1) in series:
            d = series[y] - series[y - 1]
            hits.append((y, d))
    return hits


def _best_nonzero(
    deltas: Sequence[tuple[int, float]],
    ep_yr: int,
) -> tuple[int, float] | None:
    nz = [(y, d) for y, d in deltas if abs(d) > 1e-12]
    if not nz:
        return None
    return max(
        nz,
        key=lambda yd: (abs(yd[1]), -abs(yd[0] - ep_yr), 1 if yd[0] >= ep_yr else 0, -yd[0]),
    )


def _fmt_delta(val: float | None) -> str:
    return "" if val is None else f"{val:+.6f}"


def evaluate_b01(
    policy_rows: Sequence[Mapping[str, str]],
    srd: Mapping[str, Mapping[int, float]],
    cobham_rows: Sequence[Mapping[str, str]],
    meta: Mapping[str, Any],
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    b01_src = meta["b01_sources"]
    s37_ok = b01_src.get("s37_status", {}).get("status") == "OK"
    s29_ok = b01_src.get("s29_status", {}).get("status") == "OK"
    s28_ok = b01_src.get("s28_status", {}).get("status") == "OK"
    assert not (s37_ok or s29_ok or s28_ok), "Update rules before scoring newly unblocked sources"

    spans: list[tuple[int, int, str, str]] = []
    for r in cobham_rows:
        y0, y1 = parse_cobham_span(r["period_raw"])
        ys_raw = (r.get("year_start") or "").strip()
        ye_raw = (r.get("year_end") or "").strip()
        if ys_raw and ye_raw:
            assert (int(ys_raw), int(ye_raw)) == (y0, y1), (
                f"Cobham CSV span mismatch for {r['period_raw']!r}: {ys_raw}-{ye_raw}"
            )
        spans.append((y0, y1, r["regime"], r["notes"]))
    spans.sort(key=lambda t: (t[0], t[1]))
    cob_boundaries = sorted({y for y0, y1, _, _ in spans for y in (y0, y1 + 1) if y <= 2023})

    pre2026: list[Mapping[str, str]] = []
    quarantined_found: list[str] = []
    for r in policy_rows:
        pid = r["policy_id"].strip()
        if pid in QUARANTINED_IDS:
            quarantined_found.append(pid)
            continue
        yr, _ = resolve_episode_year(r)
        if yr > CUTOFF_YEAR:
            raise ValueError(f"Unquarantined post-2025 episode: {pid} ({yr})")
        pre2026.append(r)

    dom_ovl = srd.get("DOMFIN_OVL_NUM", {})
    dom_cred = srd.get("DOMFIN_CREDIT_NUM", {})
    dom_entry = srd.get("DOMFIN_ENTRY_NUM", {})
    dom_sup = srd.get("DOMFIN_SUP_NUM", {})
    dom_priv = srd.get("DOMFIN_PRIV_NUM", {})
    ext_ovl = srd.get("EXTFIN_OVL_NUM", {})

    p13_floor = 1973 in dom_cred and abs(dom_cred[1973]) <= 1e-12 and 1972 not in dom_cred
    p13_diag_note = (
        "DOMFIN_CREDIT_NUM is already at floor 0.0 in 1973 (no 1972 base year), "
        "so a negative delta is mechanically floor-censored"
        if p13_floor
        else "DOMFIN_CREDIT_NUM not floor-censored in 1973"
    )
    priv_1996 = dom_priv.get(1996, 0.0) - dom_priv.get(1995, 0.0) if (
        1996 in dom_priv and 1995 in dom_priv
    ) else None
    priv_1998 = dom_priv.get(1998, 0.0) - dom_priv.get(1997, 0.0) if (
        1998 in dom_priv and 1997 in dom_priv
    ) else None
    ent_1998 = dom_entry.get(1998, 0.0) - dom_entry.get(1997, 0.0) if (
        1998 in dom_entry and 1997 in dom_entry
    ) else None
    sup_1999 = dom_sup.get(1999, 0.0) - dom_sup.get(1998, 0.0) if (
        1999 in dom_sup and 1998 in dom_sup
    ) else None
    p20_diag_note = (
        f"DOMFIN_OVL_NUM(1996)=+0.055556 driven by pre-crisis DOMFIN_PRIV_NUM(1996)="
        f"{_fmt_delta(priv_1996)}; in 1998 DOMFIN_PRIV_NUM({_fmt_delta(priv_1998)}) and "
        f"DOMFIN_ENTRY_NUM({_fmt_delta(ent_1998)}) cancel in DOMFIN_OVL_NUM; "
        f"DOMFIN_SUP_NUM jumps {_fmt_delta(sup_1999)} only in 1999"
    )

    out_rows: list[dict[str, str]] = []
    for r in pre2026:
        pid = r["policy_id"].strip()
        ep_yr, yr_field = resolve_episode_year(r)
        leaked = pid in LEAKED_IDS
        ext_diag = ""
        ed_hits = _srd_deltas_in_window(ext_ovl, ep_yr)
        ed_nz = _best_nonzero(ed_hits, ep_yr)
        if ed_nz is not None:
            ext_diag = f"EXTFIN_OVL_NUM({ed_nz[0]})={ed_nz[1]:+.6f}"
        elif ed_hits:
            ext_diag = "EXTFIN_OVL_NUM=0.000000"

        bench_t = "none"
        ext_src = ""
        ext_ind = ""
        ext_yr_s = ""
        ext_delta: float | None = None
        outcome = "out_of_benchmark_window"
        note = ""

        if pid == "P13":
            bench_t = "S35(DOMFIN)"
            ext_src = "S35"
            d_cred = _srd_deltas_in_window(dom_cred, ep_yr)
            d_ovl = _srd_deltas_in_window(dom_ovl, ep_yr)
            neg_c = [yd for yd in d_cred if yd[1] < -1e-12]
            neg_o = [yd for yd in d_ovl if yd[1] < -1e-12]
            if neg_c or neg_o:
                yr_m, dl = neg_c[0] if neg_c else neg_o[0]
                ext_ind = "DOMFIN_CREDIT_NUM" if neg_c else "DOMFIN_OVL_NUM"
                ext_yr_s, ext_delta, outcome = str(yr_m), dl, "agree"
                note = "Restrictive credit/DOMFIN step matches ketat"
            else:
                pick = (
                    _best_nonzero(d_cred, ep_yr)
                    or _best_nonzero(d_ovl, ep_yr)
                    or (d_ovl[0] if d_ovl else None)
                )
                ext_ind = "DOMFIN_CREDIT_NUM/DOMFIN_OVL_NUM"
                if pick is not None:
                    ext_yr_s, ext_delta = str(pick[0]), pick[1]
                outcome = "disagree"
                note = f"No negative DOMFIN_OVL/CREDIT delta within +/-1 yr; {p13_diag_note}"
        elif pid == "P16":
            bench_t = "S35(DOMFIN)"
            ext_src = "S35"
            d_cred = _srd_deltas_in_window(dom_cred, ep_yr)
            d_ovl = _srd_deltas_in_window(dom_ovl, ep_yr)
            pos_c = [yd for yd in d_cred if yd[1] > 1e-12]
            pos_o = [yd for yd in d_ovl if yd[1] > 1e-12]
            if pos_c or pos_o:
                yr_m, dl = pos_c[0] if pos_c else pos_o[0]
                ext_ind = "DOMFIN_CREDIT_NUM" if pos_c else "DOMFIN_OVL_NUM"
                ext_yr_s, ext_delta, outcome = str(yr_m), dl, "agree"
                note = "LEAKED prior inspection (B02); positive credit/DOMFIN step"
            else:
                pick = _best_nonzero(d_cred, ep_yr) or _best_nonzero(d_ovl, ep_yr)
                ext_ind = "DOMFIN_CREDIT_NUM/DOMFIN_OVL_NUM"
                if pick is not None:
                    ext_yr_s, ext_delta = str(pick[0]), pick[1]
                outcome = "disagree"
                note = "LEAKED prior inspection (B02); no positive step"
        elif pid == "P18":
            bench_t = "S35(DOMFIN)"
            ext_src = "S35"
            d_ent = _srd_deltas_in_window(dom_entry, ep_yr)
            d_cred = _srd_deltas_in_window(dom_cred, ep_yr)
            d_ovl = _srd_deltas_in_window(dom_ovl, ep_yr)
            pos = (
                [("DOMFIN_ENTRY_NUM", y, d) for y, d in d_ent if d > 1e-12]
                + [("DOMFIN_CREDIT_NUM", y, d) for y, d in d_cred if d > 1e-12]
                + [("DOMFIN_OVL_NUM", y, d) for y, d in d_ovl if d > 1e-12]
            )
            if pos:
                ext_ind, yr_m, dl = pos[0]
                ext_yr_s, ext_delta, outcome = str(yr_m), dl, "agree"
                note = "Liberalizing entry/credit/DOMFIN step matches longgar"
            else:
                first_d = d_ent[0] if d_ent else (
                    d_cred[0] if d_cred else (d_ovl[0] if d_ovl else None)
                )
                pick = (
                    _best_nonzero(d_ent, ep_yr)
                    or _best_nonzero(d_cred, ep_yr)
                    or _best_nonzero(d_ovl, ep_yr)
                    or first_d
                )
                ext_ind = "DOMFIN_ENTRY_NUM/DOMFIN_CREDIT_NUM/DOMFIN_OVL_NUM"
                if pick is not None:
                    ext_yr_s, ext_delta = str(pick[0]), pick[1]
                outcome = "disagree"
                note = "No positive DOMFIN delta within +/-1 yr"
        elif pid == "P20":
            bench_t = "S35(DOMFIN);S29(BLOCKED)"
            ext_src = "S35"
            d_sup = _srd_deltas_in_window(dom_sup, ep_yr)
            d_ovl = _srd_deltas_in_window(dom_ovl, ep_yr)
            nz_s = _best_nonzero(d_sup, ep_yr)
            nz_o = _best_nonzero(d_ovl, ep_yr)
            if nz_s is not None:
                ext_ind = "DOMFIN_SUP_NUM"
                yr_m, dl = nz_s
                ext_yr_s, ext_delta, outcome = str(yr_m), dl, "agree"
                note = f"Nonzero DOMFIN_SUP_NUM delta; {p20_diag_note}; S29 BLOCKED"
            elif nz_o is not None:
                ext_ind = "DOMFIN_OVL_NUM"
                yr_m, dl = nz_o
                ext_yr_s, ext_delta, outcome = str(yr_m), dl, "agree"
                note = f"Nonzero DOMFIN_OVL_NUM delta; {p20_diag_note}; S29 BLOCKED"
            else:
                ext_ind = "DOMFIN_SUP_NUM/DOMFIN_OVL_NUM"
                outcome = "disagree"
                note = f"Zero DOMFIN delta within +/-1 yr; {p20_diag_note}; S29 BLOCKED"
        elif pid == "P21":
            bench_t = "S29(BLOCKED);S35(non_comparable)"
            ext_src = "S29"
            outcome = "untestable_source_blocked"
            note = "S29 HTTP 403; S35 non_comparable (crisis guarantee != structural reform)"
        elif pid in ("P24", "P26"):
            bench_t = "S35(DOMFIN_SUP);S29(BLOCKED)"
            ext_src = "S35"
            d_sup = _srd_deltas_in_window(dom_sup, ep_yr)
            d_ovl = _srd_deltas_in_window(dom_ovl, ep_yr)
            sup_ok = bool(d_sup) and all(d >= -1e-12 for _, d in d_sup)
            nz_s = _best_nonzero(d_sup, ep_yr)
            nz_o = _best_nonzero(d_ovl, ep_yr)
            best_hit = nz_s if nz_s is not None else nz_o
            if sup_ok and best_hit is not None:
                yr_m, dl = best_hit
                ext_ind = "DOMFIN_SUP_NUM" if nz_s is not None else "DOMFIN_OVL_NUM"
                ext_yr_s, ext_delta, outcome = str(yr_m), dl, "agree"
                note = "Supervision >= 0 across +/-1 yr with nonzero structural step; S29 BLOCKED"
            else:
                pick = _best_nonzero(d_sup, ep_yr) or _best_nonzero(d_ovl, ep_yr)
                ext_ind = "DOMFIN_SUP_NUM/DOMFIN_OVL_NUM"
                if pick is not None:
                    ext_yr_s, ext_delta = str(pick[0]), pick[1]
                outcome = "disagree"
                note = "No supervision >= 0 structural step within +/-1 yr; S29 BLOCKED"
        elif pid in FX_DEVAL_IDS:
            bench_t = "S37(BLOCKED)"
            ext_src = "S37"
            outcome = "untestable_source_blocked"
            note = "S37 BLOCKED (no parseable xlsx); S35 EXTFIN diagnostic only"
        elif pid in ("P19", "P22", "P25", "P27"):
            bench_t = "S38;S37(BLOCKED)" if pid == "P19" else "S38"
            ext_src = "S38"
            b_hit = [y for y in cob_boundaries if abs(y - ep_yr) <= 1]
            prose_mentions = [
                f"{y0}-{y1}"
                for y0, y1, reg, _ in spans
                if re.search(rf"\b{ep_yr}\b", reg)
            ]
            prose_note = (
                f"; regime prose cites {ep_yr} ({','.join(prose_mentions)})"
                if prose_mentions
                else f"; regime prose does not cite {ep_yr}"
            )
            if b_hit:
                yr_m = min(b_hit, key=lambda y: (abs(y - ep_yr), 0 if y >= ep_yr else 1, y))
                ext_ind = "regime_boundary"
                ext_yr_s, outcome = str(yr_m), "agree"
                note = f"Cobham boundary at {yr_m} within +/-1 yr{prose_note}"
            else:
                ext_ind = "regime_boundary"
                outcome = "disagree"
                span_lbls = ", ".join(f"{y0}-{y1}" for y0, y1, _, _ in spans)
                note = (
                    f"No Cobham boundary within +/-1 yr of {ep_yr} "
                    f"(spans: {span_lbls}){prose_note}"
                )
        elif pid in FISCAL_IDS:
            bench_t = "S28(BLOCKED)"
            ext_src = "S28"
            outcome = "untestable_source_blocked"
            note = "S28 IMF WP/26/43 landing page HTTP 404 (no proxy substituted)"
        elif pid in OUT_OF_WINDOW_IDS:
            bench_t = "none_in_window"
            outcome = "out_of_benchmark_window"
            note = "Outside 1973-2014 S35 / 1974-2023 S38 coverage (or S29 BLOCKED)"

        out_rows.append({
            "policy_id": pid,
            "judul": r["judul"],
            "effective_year": str(ep_yr),
            "year_source_field": yr_field,
            "domain": r["domain"],
            "sikap_makro": r["sikap_makro"],
            "status_sikap_makro": r["status_sikap_makro"],
            "leaked_prior_inspection": "true" if leaked else "false",
            "benchmarks_targeted": bench_t,
            "ext_source": ext_src,
            "ext_indicator_or_regime": ext_ind,
            "ext_year_matched": ext_yr_s,
            "ext_delta": _fmt_delta(ext_delta),
            "match_outcome": outcome,
            "srd_extfin_diag": ext_diag,
            "note": note,
        })

    def _tally(rows_sub: Sequence[Mapping[str, str]]) -> dict[str, Any]:
        comp = [x for x in rows_sub if x["match_outcome"] in ("agree", "disagree")]
        agr = [x for x in comp if x["match_outcome"] == "agree"]
        pct = round(100.0 * len(agr) / len(comp), 2) if comp else 0.0
        return {"n_comp": len(comp), "n_agree": len(agr), "agreement_pct": pct}

    ex_p16_rows = [x for x in out_rows if x["leaked_prior_inspection"] != "true"]
    ex_p16 = _tally(ex_p16_rows)
    ex_p16_ex_p20 = _tally([x for x in ex_p16_rows if x["policy_id"] != "P20"])
    incl = _tally(out_rows)
    sep_ex = _tally([x for x in ex_p16_rows if x["status_sikap_makro"] == "sepakat"])
    deb_ex = _tally([x for x in ex_p16_rows if x["status_sikap_makro"] == "diperdebatkan"])
    sep_in = _tally([x for x in out_rows if x["status_sikap_makro"] == "sepakat"])
    deb_in = _tally([x for x in out_rows if x["status_sikap_makro"] == "diperdebatkan"])
    pass_bar = ex_p16["n_comp"] >= 10 and ex_p16["agreement_pct"] >= 80.0
    counts_by_outcome: dict[str, int] = {}
    for x in out_rows:
        counts_by_outcome[x["match_outcome"]] = counts_by_outcome.get(x["match_outcome"], 0) + 1

    summary: dict[str, Any] = {
        "n_pre2026_episodes": len(out_rows),
        "quarantined_excluded": sorted(quarantined_found),
        "leaked_episode_ids": sorted(LEAKED_IDS),
        "ex_p16": ex_p16,
        "inclusive": incl,
        "diagnostics": {
            "ex_p16_ex_p20": ex_p16_ex_p20,
            "p20_attribution_note": p20_diag_note,
            "p13_floor_censoring_note": p13_diag_note,
        },
        "by_status_sikap_makro": {
            "sepakat_ex_p16": sep_ex,
            "diperdebatkan_ex_p16": deb_ex,
            "sepakat_inclusive": sep_in,
            "diperdebatkan_inclusive": deb_in,
        },
        "counts_by_outcome": dict(sorted(counts_by_outcome.items())),
        "pass_bar_n_comp_min": 10,
        "pass_bar_pct_min": 80.0,
        "pass_bar_met": pass_bar,
        "policy_codes_verdict": "validated" if pass_bar else "context_only",
        "sources_status": {
            "S35_imf_srd": b01_src["s35_imf_srd"]["status"],
            "S38_cobham": b01_src["s38_cobham"]["status"],
            "S37_irr": b01_src["s37_status"]["status"],
            "S29_imapp": b01_src["s29_status"]["status"],
            "S28_das": b01_src["s28_status"]["status"],
        },
        "cobham_spans_parsed": [f"{y0}-{y1}" for y0, y1, _, _ in spans],
    }
    return out_rows, summary


def _classify_endpoint_kind(ep: Mapping[str, Any]) -> str:
    status = int(ep.get("http_status", 0))
    host = str(ep.get("host", "")).lower()
    url = str(ep.get("url", "")).lower()
    title = str(ep.get("title", "")).lower()
    if status != 200:
        return "waf_or_network_error"
    if host == "jdih.kemenkeu.go.id" and ("/search?" in url or "pencarian | jdih" in title):
        return "spa_search_shell"
    if host in _PRESS_RELEASE_HOSTS or (
        host in ("kemenkeu.go.id", "www.kemenkeu.go.id") and "/berita-utama/" in url
    ):
        return "official_press_release"
    if host in _PRIMARY_LEGAL_HOSTS:
        return "primary_legal_text"
    return "official_press_release"


def _instrument_confirmed(prow: Mapping[str, str], text: str) -> bool:
    judul = prow.get("judul", "")
    m = re.search(
        r"\b(UU|Keppres|Perpres|Perpu|PP|KMK|SKB|Penpres)\s+(\d+)\s*/\s*(\d{4})\b",
        judul,
        re.I,
    )
    if m is not None:
        kind, num, yr = m.group(1), m.group(2), m.group(3)
        pat = re.compile(
            rf"\b{re.escape(kind)}\s+(?:(?:Nomor|No\.?)\s*)?{re.escape(num)}"
            rf"\s*(?:/|Tahun\s+){re.escape(yr)}\b",
            re.I,
        )
        return pat.search(text) is not None
    stop = {"dan", "atau", "yang", "untuk", "pada", "dari", "ke", "per", "dolar", "as"}
    toks = [t.lower() for t in re.findall(r"[A-Za-z0-9]{4,}", judul) if t.lower() not in stop]
    return bool(toks) and all(re.search(rf"\b{re.escape(t)}\b", text, re.I) for t in toks[:2])


def _date_confirmed(prow: Mapping[str, str], text: str) -> bool:
    for fld in ("mulai_berlaku", "penetapan", "pengumuman"):
        raw = prow.get(fld, "")
        m_full = re.search(r"(?<![0-9])(19\d{2}|20\d{2})-(\d{2})-(\d{2})(?![0-9])", raw)
        if m_full is not None:
            yr, mo, dy = m_full.group(1), m_full.group(2), m_full.group(3)
            if re.search(rf"(?<![0-9]){yr}-{mo}-{dy}(?![0-9])", text):
                return True
            months = "|".join(_MONTH_NAMES[mo])
            dy_int = int(dy)
            return bool(re.search(rf"\b0?{dy_int}\s+(?:{months})\s+{yr}\b", text, re.I))
        m_ym = re.search(r"(?<![0-9])(19\d{2}|20\d{2})-(\d{2})(?![0-9])", raw)
        if m_ym is not None:
            yr, mo = m_ym.group(1), m_ym.group(2)
            months = "|".join(_MONTH_NAMES[mo])
            return bool(
                re.search(rf"(?<![0-9]){yr}-{mo}(?![0-9])", text)
                or re.search(rf"\b(?:{months})\s+{yr}\b", text, re.I)
            )
        m_y = re.search(r"(?<![0-9])(19\d{2}|20\d{2})(?![0-9])", raw)
        if m_y is not None:
            return re.search(rf"\b{m_y.group(1)}\b", text) is not None
    return False


def _extract_pasal_excerpt(snippet: str) -> str:
    m = _PASAL_RE.search(snippet)
    return m.group(0).strip()[:260] if m is not None else ""


def _valid_sha256(val: str) -> bool:
    return re.fullmatch(r"[0-9a-f]{64}", val) is not None


def _ep_rank(ep: Mapping[str, Any]) -> tuple[int, int]:
    kind = _classify_endpoint_kind(ep)
    status = int(ep.get("http_status", 0))
    order = {
        "primary_legal_text": 0,
        "official_press_release": 1,
        "spa_search_shell": 2,
        "waf_or_network_error": 3,
    }
    return (order.get(kind, 4), status if status > 0 else 9999)


def evaluate_b03(
    policy_rows: Sequence[Mapping[str, str]],
    b03_fetch: Mapping[str, Any],
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    pmap = {r["policy_id"].strip(): r for r in policy_rows}
    fmap = {e["policy_id"]: e for e in b03_fetch["episodes"]}
    out_rows: list[dict[str, str]] = []
    counts = {"upgraded": 0, "blocked_by_portal_waf": 0, "not_found_automated": 0, "excluded": 0}

    for pid in B03_TARGET_IDS:
        prow = pmap[pid]
        orig_status = prow["status_bukti"]
        fent = fmap[pid]
        eps: list[dict[str, Any]] = list(fent["endpoints_checked"])
        assert len(eps) <= 3, f"Exceeded 3 portals for {pid}"
        statuses = [int(e["http_status"]) for e in eps]
        all_statuses_s = ";".join(str(s) for s in statuses)
        if 200 in statuses:
            best_http = 200
        else:
            nz_st = [s for s in statuses if s > 0]
            best_http = min(nz_st) if nz_st else 0

        upgraded_ep: tuple[dict[str, Any], str] | None = None
        for ep in eps:
            kind = _classify_endpoint_kind(ep)
            sha_val = str(ep.get("sha256", "")).strip()
            ctype = str(ep.get("content_type", "")).lower()
            if kind != "primary_legal_text" or not _valid_sha256(sha_val):
                continue
            if "html" not in ctype and "text" not in ctype and ctype != "":
                continue
            combined = f"{ep.get('title', '')} {ep.get('snippet', '')}"
            inst_hit = _instrument_confirmed(prow, combined)
            date_hit = _date_confirmed(prow, combined)
            pasal_hit = _extract_pasal_excerpt(str(ep.get("snippet", "")))
            if inst_hit and date_hit and pasal_hit:
                upgraded_ep = (ep, pasal_hit)
                break

        if upgraded_ep is not None:
            best_ep, pasal_txt = upgraded_ep
            resp_kind = "primary_legal_text"
            best_host = str(best_ep.get("host", "")).lower()
            best_sha = str(best_ep.get("sha256", "")).strip()
            inst_s = "yes"
            date_s = "yes"
            new_status = "Verified"
            outcome = "verified_official_primary_text"
            counts["upgraded"] += 1
        else:
            best_ep = min(eps, key=_ep_rank) if eps else {}
            resp_kind = _classify_endpoint_kind(best_ep) if best_ep else "waf_or_network_error"
            best_host = str(best_ep.get("host", "")).lower() if best_ep else ""
            raw_sha = str(best_ep.get("sha256", "")).strip() if best_ep else ""
            best_sha = raw_sha if (int(best_ep.get("http_status", 0)) == 200 and raw_sha) else ""
            if resp_kind == "primary_legal_text" and _valid_sha256(best_sha):
                combined = f"{best_ep.get('title', '')} {best_ep.get('snippet', '')}"
                inst_s = "yes" if _instrument_confirmed(prow, combined) else "no"
                date_s = "yes" if _date_confirmed(prow, combined) else "no"
                pasal_txt = _extract_pasal_excerpt(str(best_ep.get("snippet", "")))
            else:
                inst_s = "no"
                date_s = "no"
                pasal_txt = ""
            new_status = orig_status
            has_403_bpk = any(
                str(e.get("host", "")).lower() == "peraturan.bpk.go.id"
                and int(e.get("http_status", 0)) == 403
                for e in eps
            )
            has_non_shell_200 = any(
                int(e.get("http_status", 0)) == 200
                and _classify_endpoint_kind(e) != "spa_search_shell"
                for e in eps
            )
            if has_403_bpk and not has_non_shell_200:
                outcome = "blocked_by_portal_waf"
                counts["blocked_by_portal_waf"] += 1
            else:
                outcome = "official_source_not_found_automated"
                counts["not_found_automated"] += 1

        out_rows.append({
            "policy_id": pid,
            "original_status": orig_status,
            "portals_checked": str(len(eps)),
            "best_http_status": str(best_http) if best_http > 0 else "0",
            "best_http_host": best_host,
            "all_http_statuses": all_statuses_s,
            "response_kind": resp_kind,
            "source_sha256": best_sha,
            "instrument_confirmed": inst_s,
            "date_confirmed": date_s,
            "pasal_or_excerpt": pasal_txt,
            "new_status": new_status,
            "verification_outcome": outcome,
        })

    p33 = fmap["P33"]
    assert p33["status"] == "EXCLUDED_2026" and int(p33["http_requests_made"]) == 0
    counts["excluded"] += 1
    out_rows.append({
        "policy_id": "P33",
        "original_status": pmap["P33"]["status_bukti"],
        "portals_checked": "0",
        "best_http_status": "",
        "best_http_host": "",
        "all_http_statuses": "",
        "response_kind": "EXCLUDED_2026",
        "source_sha256": "",
        "instrument_confirmed": "no",
        "date_confirmed": "no",
        "pasal_or_excerpt": "",
        "new_status": "EXCLUDED_2026",
        "verification_outcome": "EXCLUDED_2026",
    })
    summary: dict[str, Any] = {
        "targets_checked": len(B03_TARGET_IDS),
        "upgraded_to_verified": counts["upgraded"],
        "unchanged_blocked_by_portal_waf": counts["blocked_by_portal_waf"],
        "unchanged_official_source_not_found_automated": counts["not_found_automated"],
        "excluded_2026_count": counts["excluded"],
        "p33_http_requests": 0,
    }
    return out_rows, summary


def _to_csv(cols: Sequence[str], rows: Sequence[Mapping[str, str]]) -> str:
    buf = io.StringIO()
    wr = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
    return buf.getvalue()


def compute_all(inputs: Mapping[str, bytes]) -> dict[str, str]:
    policy_rows = list(csv.DictReader(io.StringIO(inputs[POLICY_REL].decode("utf-8-sig"))))
    srd = load_srd_series(inputs[SRD_REL])
    cobham_rows = list(csv.DictReader(io.StringIO(inputs[COBHAM_REL].decode("utf-8-sig"))))
    b03_fetch: dict[str, Any] = json.loads(inputs[B03_FETCH_REL].decode("utf-8"))
    meta: dict[str, Any] = json.loads(inputs[META_REL].decode("utf-8"))

    b01_rows, b01_sum = evaluate_b01(policy_rows, srd, cobham_rows, meta)
    b03_rows, b03_sum = evaluate_b03(policy_rows, b03_fetch)

    b01_csv = _to_csv(B01_COLS, b01_rows)
    b03_csv = _to_csv(B03_COLS, b03_rows)
    summary: dict[str, Any] = {
        "schema_version": 1,
        "amendment": "A4",
        "zero_2026_rows": True,
        "no_p_values": True,
        "b01": b01_sum,
        "b03": b03_sum,
        "input_hashes": {k: sha(inputs[k]) for k in sorted(inputs)},
        "output_hashes": {
            B01_OUT: sha(b01_csv.encode("utf-8")),
            B03_OUT: sha(b03_csv.encode("utf-8")),
        },
    }
    sum_json = json.dumps(summary, indent=2, sort_keys=True) + "\n"
    return {B01_OUT: b01_csv, B03_OUT: b03_csv, SUM_OUT: sum_json}


def _emit(outputs: Mapping[str, str]) -> None:
    h_b01 = sha(outputs[B01_OUT].encode("utf-8"))
    h_b03 = sha(outputs[B03_OUT].encode("utf-8"))
    h_sum = sha(outputs[SUM_OUT].encode("utf-8"))
    bundle = sha(f"{h_b01}:{h_b03}:{h_sum}".encode("ascii"))
    for name in (B01_OUT, B03_OUT, SUM_OUT):
        print(f"===BEGIN_FILE:{name}===\n{outputs[name]}===END_FILE:{name}===", flush=True)
    print(f"OUT_SHA256_B01={h_b01}", flush=True)
    print(f"OUT_SHA256_B03={h_b03}", flush=True)
    print(f"OUT_SHA256_SUMMARY={h_sum}", flush=True)
    print(f"OUT_SHA256_BUNDLE={bundle}", flush=True)
    print("ZERO_2026_ROWS=true", flush=True)


def pack_payload_hex(root: Path) -> str:
    bundle = {
        rel: base64.b64encode((root / rel).read_bytes()).decode("ascii")
        for rel in INPUT_RELS
    }
    raw = json.dumps(bundle, sort_keys=True).encode("utf-8")
    return zlib.compress(raw, level=9).hex()


def unpack_payload_hex(hex_str: str) -> dict[str, bytes]:
    raw = zlib.decompress(bytes.fromhex(hex_str.strip()))
    bundle: dict[str, str] = json.loads(raw.decode("utf-8"))
    return {k: base64.b64decode(v.encode("ascii")) for k, v in bundle.items()}


def unpack_log(log_path: Path, out_dir: Path) -> dict[str, str]:
    txt = log_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pairs = re.findall(r"===BEGIN_FILE:(\S+)===\n(.*?)===END_FILE:\1===", txt, re.S)
    allowed = {B01_OUT, B03_OUT, SUM_OUT}
    assert pairs, "No BEGIN_FILE blocks found in log"
    out_dir.mkdir(parents=True, exist_ok=True)
    digests: dict[str, str] = {}
    for name, body in pairs:
        assert name in allowed, f"Unexpected output file: {name}"
        raw = body.encode("utf-8")
        (out_dir / name).write_bytes(raw)
        digests[name] = sha(raw)
        print(f"UNPACKED {name} bytes={len(raw)} sha256={digests[name][:16]}", flush=True)
    return digests


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="S1.4a B01 & B03 deterministic compute engine")
    ap.add_argument("--pack-payload", action="store_true")
    ap.add_argument("--payload-hex", action="append", default=[])
    ap.add_argument("--unpack-log", type=Path, default=None)
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=Path("data/processed"))
    ap.add_argument("--root", type=Path, default=Path.cwd())
    args = ap.parse_args(argv)
    if args.pack_payload:
        print(pack_payload_hex(args.root), flush=True)
        return 0
    if args.unpack_log is not None:
        unpack_log(args.unpack_log, args.out_dir)
        return 0
    if args.payload_hex:
        inputs = unpack_payload_hex("".join(args.payload_hex))
        _emit(compute_all(inputs))
        return 0
    if args.data_dir is not None:
        inputs = {rel: (args.data_dir / Path(rel).name).read_bytes() for rel in INPUT_RELS}
        outs = compute_all(inputs)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        for name, body in outs.items():
            (args.out_dir / name).write_text(body, encoding="utf-8")
        _emit(outs)
        return 0
    ap.error("choose --pack-payload, --payload-hex, --unpack-log, or --data-dir")


if __name__ == "__main__":
    raise SystemExit(main())

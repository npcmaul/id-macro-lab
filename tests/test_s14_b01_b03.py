"""Non-tautological contract, counterfactual, raw-recompute, and receipt tests for S1.4a."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data" / "raw"
PROC_DIR = REPO_ROOT / "data" / "processed"
RUNS_DIR = REPO_ROOT / "data" / "colab_runs"

S14_RAW_FILES = (
    "s14_imf_srd_idn.csv",
    "s14_cobham_idn.csv",
    "s14_b03_legal_fetch.json",
    "s14_fetch_meta.json",
)
S14_PROC_FILES = (
    "b01_policy_validation.csv",
    "b03_legal_text_verification.csv",
    "s14_summary.json",
)
PVAL_KEY_RE = re.compile(r"(?:p_?val|p-val|significan)", re.I)
VALID_RESPONSE_KINDS = frozenset({
    "primary_legal_text",
    "spa_search_shell",
    "official_press_release",
    "waf_or_network_error",
    "EXCLUDED_2026",
})
FAKE_SHA = "a" * 64


def _load_mod(name: str, rel: str) -> ModuleType:
    path = REPO_ROOT / rel
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _all_json_keys(obj: Any) -> list[str]:
    keys: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.append(str(k))
            keys.extend(_all_json_keys(v))
    elif isinstance(obj, list):
        for item in obj:
            keys.extend(_all_json_keys(item))
    return keys


def _base_meta() -> dict[str, Any]:
    return {
        "b01_sources": {
            "s35_imf_srd": {"status": "OK"},
            "s38_cobham": {"status": "OK"},
            "s37_status": {"status": "BLOCKED"},
            "s29_status": {"status": "BLOCKED"},
            "s28_status": {"status": "BLOCKED"},
        },
    }


def _b03_stub_episodes(
    overrides: dict[str, list[dict[str, Any]]] | None = None,
    p33_http: int = 0,
) -> dict[str, Any]:
    ov = overrides or {}
    targets = (
        "P02", "P06", "P08", "P10", "P12", "P13",
        "P14", "P15", "P16", "P17", "P21", "P29",
    )
    eps: list[dict[str, Any]] = []
    for pid in targets:
        checks = ov.get(pid, [{
            "url": "https://peraturan.bpk.go.id/Search?keywords=test",
            "host": "peraturan.bpk.go.id",
            "http_status": 403,
            "content_type": "",
            "bytes": 0,
            "sha256": "",
            "error": "HTTP 403",
            "title": "",
            "snippet": "",
            "detail_links": [],
        }])
        eps.append({
            "policy_id": pid,
            "status": "CHECKED",
            "hint_year": "1968",
            "http_requests_made": len(checks),
            "endpoints_checked": checks,
        })
    eps.append({
        "policy_id": "P33",
        "status": "EXCLUDED_2026",
        "hint_year": "",
        "http_requests_made": p33_http,
        "endpoints_checked": [],
    })
    return {"episodes": eps}


def test_s14_quarantine_and_zero_2026_dates() -> None:
    """P33/P34 excluded, P33 has 0 HTTP calls, and zero >=2026 observation dates appear."""
    b01_rows = _read_csv(PROC_DIR / "b01_policy_validation.csv")
    b03_rows = _read_csv(PROC_DIR / "b03_legal_text_verification.csv")
    b03_fetch = json.loads((RAW_DIR / "s14_b03_legal_fetch.json").read_text(encoding="utf-8"))

    b01_ids = [r["policy_id"] for r in b01_rows]
    assert len(b01_rows) == 32
    assert len(set(b01_ids)) == 32
    assert "P33" not in b01_ids and "P34" not in b01_ids

    b03_map = {r["policy_id"]: r for r in b03_rows}
    assert "P34" not in b03_map
    assert b03_map["P33"]["portals_checked"] == "0"
    assert b03_map["P33"]["best_http_host"] == ""
    assert b03_map["P33"]["all_http_statuses"] == ""
    assert b03_map["P33"]["response_kind"] == "EXCLUDED_2026"
    assert b03_map["P33"]["new_status"] == "EXCLUDED_2026"
    assert b03_map["P33"]["verification_outcome"] == "EXCLUDED_2026"
    assert b03_map["P33"]["source_sha256"] == ""

    fmap = {e["policy_id"]: e for e in b03_fetch["episodes"]}
    assert "P34" not in fmap
    assert fmap["P33"]["status"] == "EXCLUDED_2026"
    assert int(fmap["P33"]["http_requests_made"]) == 0
    assert fmap["P33"]["endpoints_checked"] == []

    q_re = re.compile(r"(?<![0-9])202[6-9]Q[1-4](?![0-9])")
    d_re = re.compile(r"(?<![0-9])202[6-9]-(?:0[1-9]|1[0-2])-[0-9]{2}")
    for fname in (*S14_RAW_FILES, *S14_PROC_FILES):
        fp = (RAW_DIR if fname in S14_RAW_FILES else PROC_DIR) / fname
        txt = fp.read_text(encoding="utf-8")
        assert q_re.search(txt) is None, f"Disallowed >=2026 quarter token in {fname}"
        scrubbed = (
            txt.replace('"cutoff_exclusive": "2026-01-01"', "").replace(
                "Issues/2026/03/06/", ""
            )
            if fname == "s14_fetch_meta.json"
            else txt
        )
        assert d_re.search(scrubbed) is None, f"Disallowed >=2026 date token in {fname}"

    for r in _read_csv(RAW_DIR / "s14_imf_srd_idn.csv"):
        assert int(r["year"]) <= 2025
    for r in b01_rows:
        assert int(r["effective_year"]) <= 2025
        if r["ext_year_matched"]:
            assert int(r["ext_year_matched"]) <= 2025


def test_s14_cobham_raw_integrity_and_b01_raw_recompute() -> None:
    """Recompute all comparable B01 episodes directly from raw SRD & Cobham CSVs."""
    mod = _load_mod("run_s14_b01_b03", "scripts/run_s14_b01_b03.py")
    cob_rows = _read_csv(RAW_DIR / "s14_cobham_idn.csv")
    meta = json.loads((RAW_DIR / "s14_fetch_meta.json").read_text(encoding="utf-8"))
    assert len(cob_rows) == 4
    assert meta["b01_sources"]["s38_cobham"]["year_max"] == 2023
    for r in cob_rows:
        ys, ye = int(r["year_start"]), int(r["year_end"])
        assert ys <= ye <= 2025
        assert mod.parse_cobham_span(r["period_raw"]) == (ys, ye)
        assert len(r["regime"]) > 200, f"Truncated regime prose in {r['period_raw']}"

    srd = mod.load_srd_series((RAW_DIR / "s14_imf_srd_idn.csv").read_bytes())
    b01_rows = _read_csv(PROC_DIR / "b01_policy_validation.csv")
    bmap = {r["policy_id"]: r for r in b01_rows}
    summary = json.loads((PROC_DIR / "s14_summary.json").read_text(encoding="utf-8"))
    b01_sum = summary["b01"]

    def delta(code: str, yr: int) -> float | None:
        ser = srd.get(code, {})
        return ser[yr] - ser[yr - 1] if yr in ser and (yr - 1) in ser else None

    # P13 (1974): floor-censored at 0.0 in 1973 -> disagree
    assert srd["DOMFIN_CREDIT_NUM"][1973] == 0.0 and 1972 not in srd["DOMFIN_CREDIT_NUM"]
    assert all((delta("DOMFIN_CREDIT_NUM", y) or 0.0) >= -1e-12 for y in (1973, 1974, 1975))
    assert bmap["P13"]["match_outcome"] == "disagree"
    assert "floor-censored" in bmap["P13"]["note"]

    # P16 (1983): leaked +2.0 credit jump
    assert delta("DOMFIN_CREDIT_NUM", 1983) == 2.0
    assert bmap["P16"]["leaked_prior_inspection"] == "true"
    assert bmap["P16"]["match_outcome"] == "agree"
    assert bmap["P16"]["ext_delta"] == "+2.000000"

    # P18 (1988): +1.0 entry jump
    assert delta("DOMFIN_ENTRY_NUM", 1988) == 1.0
    assert bmap["P18"]["match_outcome"] == "agree"
    assert bmap["P18"]["ext_indicator_or_regime"] == "DOMFIN_ENTRY_NUM"
    assert bmap["P18"]["ext_delta"] == "+1.000000"

    # P20 (1997): driven by 1996 PRIV +1.0; 1998 cancel; SUP +1.0 only in 1999
    assert delta("DOMFIN_PRIV_NUM", 1996) == 1.0
    assert delta("DOMFIN_PRIV_NUM", 1998) == -1.0
    assert delta("DOMFIN_ENTRY_NUM", 1998) == 1.0
    assert delta("DOMFIN_SUP_NUM", 1999) == 1.0
    assert bmap["P20"]["match_outcome"] == "agree"
    assert bmap["P20"]["ext_year_matched"] == "1996"
    assert "DOMFIN_PRIV_NUM(1996)=+1.000000" in bmap["P20"]["note"]
    assert "1999" in bmap["P20"]["note"]

    # P24 (2005): flat 2004-2006 -> disagree
    assert all(abs(delta("DOMFIN_SUP_NUM", y) or 0.0) <= 1e-12 for y in (2004, 2005, 2006))
    assert bmap["P24"]["match_outcome"] == "disagree"

    # P26 (2011): tied +1.0 in 2010 and 2012 -> post-enactment 2012 wins
    assert delta("DOMFIN_SUP_NUM", 2010) == 1.0
    assert delta("DOMFIN_SUP_NUM", 2012) == 1.0
    assert bmap["P26"]["match_outcome"] == "agree"
    assert bmap["P26"]["ext_year_matched"] == "2012"
    assert bmap["P26"]["ext_delta"] == "+1.000000"

    # Symmetric Cobham boundaries: 1974, 1979, 2006, 2015
    boundaries = sorted({
        y for r in cob_rows for y in (int(r["year_start"]), int(r["year_end"]) + 1) if y <= 2023
    })
    assert boundaries == [1974, 1979, 2006, 2015]
    for pid, ep_yr, exp_out in (
        ("P19", 1997, "disagree"),
        ("P22", 1999, "disagree"),
        ("P25", 2005, "agree"),
        ("P27", 2016, "agree"),
    ):
        assert bmap[pid]["match_outcome"] == exp_out
        has_b = any(abs(b - ep_yr) <= 1 for b in boundaries)
        assert (exp_out == "agree") is has_b
    assert "regime prose cites 1997" in bmap["P19"]["note"]
    assert "regime prose does not cite 1999" in bmap["P22"]["note"]
    assert "regime prose cites 2005" in bmap["P25"]["note"]
    assert "regime prose cites 2016" in bmap["P27"]["note"]

    def tally(sub: list[dict[str, str]]) -> dict[str, Any]:
        comp = [x for x in sub if x["match_outcome"] in ("agree", "disagree")]
        agr = [x for x in comp if x["match_outcome"] == "agree"]
        pct = round(100.0 * len(agr) / len(comp), 2) if comp else 0.0
        return {"n_comp": len(comp), "n_agree": len(agr), "agreement_pct": pct}

    ex_rows = [r for r in b01_rows if r["policy_id"] != "P16"]
    ex_p20_rows = [r for r in ex_rows if r["policy_id"] != "P20"]
    exp_ex = tally(ex_rows)
    assert b01_sum["ex_p16"] == exp_ex
    assert b01_sum["inclusive"] == tally(b01_rows)
    assert b01_sum["diagnostics"]["ex_p16_ex_p20"] == tally(ex_p20_rows)
    assert "floor-censored" in b01_sum["diagnostics"]["p13_floor_censoring_note"]
    assert "DOMFIN_PRIV_NUM(1996)" in b01_sum["diagnostics"]["p20_attribution_note"]

    by_st = b01_sum["by_status_sikap_makro"]
    assert by_st["sepakat_ex_p16"] == tally(
        [r for r in ex_rows if r["status_sikap_makro"] == "sepakat"]
    )
    assert by_st["diperdebatkan_ex_p16"] == tally(
        [r for r in ex_rows if r["status_sikap_makro"] == "diperdebatkan"]
    )
    assert by_st["sepakat_inclusive"] == tally(
        [r for r in b01_rows if r["status_sikap_makro"] == "sepakat"]
    )
    assert by_st["diperdebatkan_inclusive"] == tally(
        [r for r in b01_rows if r["status_sikap_makro"] == "diperdebatkan"]
    )
    exp_pass = exp_ex["n_comp"] >= 10 and exp_ex["agreement_pct"] >= 80.0
    assert b01_sum["pass_bar_met"] is exp_pass
    assert b01_sum["policy_codes_verdict"] == ("validated" if exp_pass else "context_only")


def test_s14_b01_counterfactuals() -> None:
    """Counterfactual checks: negative SUP, post-2025 error, validated flip, P18 disagree."""
    mod = _load_mod("run_s14_b01_b03", "scripts/run_s14_b01_b03.py")
    cob = [
        {"period_raw": "2006-14", "year_start": "2006", "year_end": "2014",
         "regime": "", "notes": ""},
        {"period_raw": "2015-23", "year_start": "2015", "year_end": "2023",
         "regime": "", "notes": ""},
    ]
    meta = _base_meta()

    # (a) Negative DOMFIN_SUP_NUM + 0.0 delta MUST disagree for both P24 and P26
    pol_sup = [
        {"policy_id": "P24", "judul": "LPS", "mulai_berlaku": "2005-09-22",
         "penetapan": "", "pengumuman": "", "domain": "kelembagaan",
         "sikap_makro": "netral", "status_sikap_makro": "sepakat"},
        {"policy_id": "P26", "judul": "OJK", "mulai_berlaku": "2011-11-22",
         "penetapan": "", "pengumuman": "", "domain": "kelembagaan",
         "sikap_makro": "netral", "status_sikap_makro": "sepakat"},
    ]
    srd_neg = {
        "DOMFIN_SUP_NUM": {2003: 1.0, 2004: 0.0, 2005: 0.0, 2006: 0.0,
                           2009: 2.0, 2010: 1.0, 2011: 1.0, 2012: 1.0},
        "DOMFIN_OVL_NUM": {2003: 0.5, 2004: 0.4, 2005: 0.5, 2006: 0.5,
                           2009: 0.7, 2010: 0.6, 2011: 0.7, 2012: 0.7},
    }
    rows_neg, _ = mod.evaluate_b01(pol_sup, srd_neg, cob, meta)
    assert all(r["match_outcome"] == "disagree" for r in rows_neg)

    # (b) Unquarantined post-2025 episode raises ValueError
    try:
        mod.evaluate_b01(
            [{"policy_id": "P99", "judul": "Future", "mulai_berlaku": "2026-03-01",
              "penetapan": "", "pengumuman": "", "domain": "fiskal",
              "sikap_makro": "ketat", "status_sikap_makro": "sepakat"}],
            {}, cob, meta,
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Expected unquarantined 2026 episode to raise ValueError")

    # (c) Synthetic >=10 comparable & >=80% ex-P16 flips pass_bar_met=True & 'validated'
    def _pr(pid: str, yr: str) -> dict[str, str]:
        return {
            "policy_id": pid, "judul": pid, "mulai_berlaku": f"{yr}-01-01",
            "penetapan": "", "pengumuman": "", "domain": "sektor keuangan",
            "sikap_makro": "longgar", "status_sikap_makro": "sepakat",
        }

    # 10 synthetic non-P16 comparable rows (repeating P18 slot to simulate 1 unblocked benchmark)
    pol_val = [
        _pr("P13", "1974"), _pr("P18", "1988"), _pr("P18", "1988"),
        _pr("P19", "1997"), _pr("P20", "1997"), _pr("P22", "1999"),
        _pr("P24", "2005"), _pr("P25", "2005"), _pr("P26", "2011"),
        _pr("P27", "2016"),
    ]
    cob_val = [
        {"period_raw": "1974-96", "year_start": "1974", "year_end": "1996",
         "regime": "", "notes": ""},
        {"period_raw": "1997-98", "year_start": "1997", "year_end": "1998",
         "regime": "", "notes": ""},
        {"period_raw": "1999-2005", "year_start": "1999", "year_end": "2005",
         "regime": "", "notes": ""},
        {"period_raw": "2006-14", "year_start": "2006", "year_end": "2014",
         "regime": "", "notes": ""},
        {"period_raw": "2015-23", "year_start": "2015", "year_end": "2023",
         "regime": "", "notes": ""},
    ]
    srd_val = {
        "DOMFIN_CREDIT_NUM": {1973: 2.0, 1974: 1.0, 1975: 1.0},
        "DOMFIN_ENTRY_NUM": {1987: 1.0, 1988: 2.0, 1989: 2.0},
        "DOMFIN_SUP_NUM": {1996: 0.0, 1997: 1.0, 2004: 1.0, 2005: 2.0,
                           2010: 2.0, 2011: 2.0, 2012: 3.0},
        "DOMFIN_OVL_NUM": {1973: 0.5, 1974: 0.4, 1996: 0.5, 1997: 0.6,
                           2004: 0.5, 2005: 0.6, 2010: 0.7, 2011: 0.7, 2012: 0.8},
    }
    _, sum_val = mod.evaluate_b01(pol_val, srd_val, cob_val, meta)
    assert sum_val["ex_p16"]["n_comp"] == 10
    assert sum_val["ex_p16"]["agreement_pct"] == 100.0
    assert sum_val["pass_bar_met"] is True
    assert sum_val["policy_codes_verdict"] == "validated"

    # (d) P18 disagree populates ext_year_matched and ext_delta
    rows_p18, _ = mod.evaluate_b01(
        [_pr("P18", "1988")],
        {"DOMFIN_ENTRY_NUM": {1987: 2.0, 1988: 1.0, 1989: 1.0}},
        cob, meta,
    )
    assert rows_p18[0]["match_outcome"] == "disagree"
    assert rows_p18[0]["ext_year_matched"] == "1988"
    assert rows_p18[0]["ext_delta"] == "-1.000000"


def test_s14_b03_strict_upgrade_guard_and_provenance() -> None:
    """Cross-check B03 provenance columns, strict upgrade guard, and summary parity."""
    b03_rows = _read_csv(PROC_DIR / "b03_legal_text_verification.csv")
    b03_fetch = json.loads((RAW_DIR / "s14_b03_legal_fetch.json").read_text(encoding="utf-8"))
    summary = json.loads((PROC_DIR / "s14_summary.json").read_text(encoding="utf-8"))
    fmap = {e["policy_id"]: e for e in b03_fetch["episodes"]}

    assert len(b03_rows) == 13
    for r in b03_rows:
        pid = r["policy_id"]
        assert r["response_kind"] in VALID_RESPONSE_KINDS
        assert int(r["portals_checked"]) <= 3
        if pid != "P33":
            eps = fmap[pid]["endpoints_checked"]
            assert int(r["portals_checked"]) == len(eps)
            statuses = [int(e["http_status"]) for e in eps]
            assert r["all_http_statuses"] == ";".join(str(s) for s in statuses)
            exp_best = 200 if 200 in statuses else min((s for s in statuses if s > 0), default=0)
            assert int(r["best_http_status"]) == exp_best
            hosts = {str(e["host"]).lower() for e in eps}
            assert r["best_http_host"] in hosts
            if r["source_sha256"]:
                assert any(
                    str(e["host"]).lower() == r["best_http_host"]
                    and str(e["sha256"]) == r["source_sha256"]
                    for e in eps
                )
        if r["new_status"] == "Verified":
            assert r["best_http_status"] == "200"
            assert r["response_kind"] == "primary_legal_text"
            assert re.fullmatch(r"[0-9a-f]{64}", r["source_sha256"]) is not None
            assert r["instrument_confirmed"] == "yes"
            assert r["date_confirmed"] == "yes"
            assert r["pasal_or_excerpt"].strip() != ""

    # Confirm P29 picked setkab press release cleanly without hardcoding
    b03_map = {r["policy_id"]: r for r in b03_rows}
    assert b03_map["P29"]["best_http_host"] == "setkab.go.id"
    assert b03_map["P29"]["response_kind"] == "official_press_release"
    assert b03_map["P29"]["all_http_statuses"] == "200;200;403"
    assert b03_map["P29"]["verification_outcome"] == "official_source_not_found_automated"

    b03_sum = summary["b03"]
    assert b03_sum["targets_checked"] == 12
    assert b03_sum["upgraded_to_verified"] == sum(
        1 for r in b03_rows if r["new_status"] == "Verified" and r["original_status"] != "Verified"
    )
    assert b03_sum["unchanged_blocked_by_portal_waf"] == sum(
        1 for r in b03_rows if r["verification_outcome"] == "blocked_by_portal_waf"
    )
    assert b03_sum["unchanged_official_source_not_found_automated"] == sum(
        1 for r in b03_rows if r["verification_outcome"] == "official_source_not_found_automated"
    )
    assert b03_sum["excluded_2026_count"] == sum(
        1 for r in b03_rows if r["verification_outcome"] == "EXCLUDED_2026"
    )


def test_s14_b03_counterfactuals() -> None:
    """Counterfactual checks for evaluate_b03 upgrade, rejection, and P33 guard."""
    mod = _load_mod("run_s14_b01_b03", "scripts/run_s14_b01_b03.py")
    pol = _read_csv(RAW_DIR / "policy_episodes_v1.csv")

    # (a) Genuine official non-shell HTTP 200 with ID + date + Pasal upgrades P10 -> Verified
    good_ep = {
        "url": "https://peraturan.go.id/id/uu-no-13-tahun-1968",
        "host": "peraturan.go.id",
        "http_status": 200,
        "content_type": "text/html",
        "bytes": 4096,
        "sha256": FAKE_SHA,
        "error": "",
        "title": "UU Nomor 13 Tahun 1968 tentang Bank Sentral",
        "snippet": (
            "Undang-Undang UU Nomor 13 Tahun 1968 ditetapkan 7 Desember 1968. "
            "Pasal 1 Bank Indonesia adalah Bank Sentral Republik Indonesia."
        ),
        "detail_links": [],
    }
    rows_up, sum_up = mod.evaluate_b03(pol, _b03_stub_episodes({"P10": [good_ep]}))
    rmap_up = {r["policy_id"]: r for r in rows_up}
    assert rmap_up["P10"]["new_status"] == "Verified"
    assert rmap_up["P10"]["verification_outcome"] == "verified_official_primary_text"
    assert rmap_up["P10"]["response_kind"] == "primary_legal_text"
    assert rmap_up["P10"]["instrument_confirmed"] == "yes"
    assert rmap_up["P10"]["date_confirmed"] == "yes"
    assert rmap_up["P10"]["pasal_or_excerpt"].startswith("Pasal 1")
    assert sum_up["upgraded_to_verified"] == 1

    # (b) SPA shell, press release, missing Pasal, and 403 stay unchanged
    spa_ep = {**good_ep, "host": "jdih.kemenkeu.go.id",
              "url": "https://jdih.kemenkeu.go.id/search?search=UU+13+1968",
              "title": "Pencarian | JDIH Kementerian Keuangan"}
    pr_ep = {**good_ep, "host": "setkab.go.id",
             "url": "https://setkab.go.id/berita-uu-13-1968/"}
    nopasal_ep = {**good_ep, "snippet": "UU Nomor 13 Tahun 1968 ditetapkan 7 Desember 1968."}
    bpk_403 = {
        "url": "https://peraturan.bpk.go.id/Details/49173",
        "host": "peraturan.bpk.go.id", "http_status": 403, "content_type": "",
        "bytes": 0, "sha256": "", "error": "HTTP 403", "title": "", "snippet": "",
        "detail_links": [],
    }
    rows_rej, sum_rej = mod.evaluate_b03(
        pol,
        _b03_stub_episodes({
            "P10": [bpk_403, spa_ep],
            "P21": [pr_ep],
            "P29": [nopasal_ep],
        }),
    )
    rmap_rej = {r["policy_id"]: r for r in rows_rej}
    assert sum_rej["upgraded_to_verified"] == 0
    assert rmap_rej["P10"]["response_kind"] == "spa_search_shell"
    assert rmap_rej["P10"]["verification_outcome"] == "blocked_by_portal_waf"
    assert rmap_rej["P21"]["response_kind"] == "official_press_release"
    assert rmap_rej["P21"]["verification_outcome"] == "official_source_not_found_automated"
    assert rmap_rej["P29"]["response_kind"] == "primary_legal_text"
    assert rmap_rej["P29"]["pasal_or_excerpt"] == ""
    assert rmap_rej["P29"]["verification_outcome"] == "official_source_not_found_automated"

    # (c) Nonzero P33 HTTP requests raises AssertionError
    try:
        mod.evaluate_b03(pol, _b03_stub_episodes(p33_http=1))
    except AssertionError:
        pass
    else:
        raise AssertionError("Expected nonzero P33 HTTP requests to raise AssertionError")


def test_fetch_s14_inputs_unit_guards() -> None:
    """Unit tests for fetch_s14_inputs parsers, HTML stripping, regex boundaries, unpack guards."""
    fmod = _load_mod("fetch_s14_inputs", "scripts/fetch_s14_inputs.py")

    # parse_srd_csv drops > 2025
    srd_raw = (
        b"COUNTRY,INDICATOR,TIME_PERIOD,OBS_VALUE\n"
        b"IDN,DOMFIN_OVL_NUM,2014,0.8\n"
        b"IDN,DOMFIN_OVL_NUM,2026,0.9\n"
    )
    csv_out, nrows, info = fmod.parse_srd_csv(srd_raw)
    assert nrows == 1 and info["rows_dropped_post_2025"] == 1
    assert "2026" not in csv_out and "2014" in csv_out

    # parse_cobham_html expands shorthand years and keeps full prose (>200 chars)
    long_desc = "managed float transition from August 1997; " + ("framework detail " * 18)
    cob_html = (
        "<table><tr><th>Period</th><th>Regime</th><th>Notes</th></tr>"
        f"<tr><td>1974-78</td><td>{long_desc}</td><td>AERF</td></tr>"
        f"<tr><td>2015-23</td><td>{long_desc}</td><td>FCIT</td></tr>"
        "<tr><td>2026-28</td><td>future</td><td>DROP</td></tr></table>"
    ).encode()
    cob_csv, cob_n, cob_info = fmod.parse_cobham_html(cob_html)
    assert cob_n == 2 and cob_info["rows_dropped_post_2025"] == 1
    assert cob_info["year_min"] == 1974 and cob_info["year_max"] == 2023
    parsed_cob = list(csv.DictReader(cob_csv.splitlines()))
    assert parsed_cob[0]["year_start"] == "1974" and parsed_cob[0]["year_end"] == "1978"
    assert parsed_cob[1]["year_start"] == "2015" and parsed_cob[1]["year_end"] == "2023"
    assert len(parsed_cob[0]["regime"]) > 200

    # html_to_text strips comments/head/nav/header/footer and prefers <article>
    noisy_html = (
        b"<html><head><title>Title</title><!-- secret --></head>"
        b"<body><header>HEADER</header><nav>NAV</nav>"
        b"<article><p>Real body text Pasal 1.</p></article>"
        b"<footer>FOOTER</footer></body></html>"
    )
    cleaned = fmod.html_to_text(noisy_html)
    assert "Real body text Pasal 1." in cleaned
    for noise in ("secret", "HEADER", "NAV", "FOOTER", "-->", "Title"):
        assert noise not in cleaned

    # extract_snippet \b boundaries reject PUU / PPID / SIPPU
    assert fmod.B03_KEYWORDS.search("Rancangan PUU PPID SIPPU") is None
    assert fmod.B03_KEYWORDS.search("UU No 13 Tahun 1968") is not None
    assert fmod.B03_KEYWORDS.search("PP Nomor 16 Tahun 1970") is not None
    assert fmod.B03_KEYWORDS.search("Pasal 12 ayat 1") is not None
    snip = fmod.extract_snippet("Menu PUU PPID SIPPU berita lain tanpa keyword 1999", "2020")
    assert snip.startswith("Menu PUU")

    # unpack_log rejects traversal, inverted/post-2025 CSV spans, and >=2026 JSON dates
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "repo"
        (root / "data").mkdir(parents=True)
        (root / "data" / "MANIFEST.json").write_text('{"artifacts": []}\n', encoding="utf-8")

        bad_cases = [
            "===BEGIN_FILE:../evil.csv===\na\n1\n===END_FILE:../evil.csv===\n",
            "===BEGIN_FILE:data/raw/s14_cobham_idn.csv===\n"
            "period_raw,year_start,year_end,regime,notes\n"
            "2006-05,2006,2005,x,y\n"
            "===END_FILE:data/raw/s14_cobham_idn.csv===\n",
            "===BEGIN_FILE:data/raw/s14_cobham_idn.csv===\n"
            "period_raw,year_start,year_end,regime,notes\n"
            "2025-26,2025,2026,x,y\n"
            "===END_FILE:data/raw/s14_cobham_idn.csv===\n",
            '===BEGIN_FILE:data/raw/s14_fetch_meta.json===\n'
            '{"obs_date": "2026-05-01"}\n'
            '===END_FILE:data/raw/s14_fetch_meta.json===\n',
            '===BEGIN_FILE:data/raw/s14_fetch_meta.json===\n'
            '{"quarter": "2026Q2"}\n'
            '===END_FILE:data/raw/s14_fetch_meta.json===\n',
        ]
        for idx, payload in enumerate(bad_cases):
            lp = Path(tmp) / f"bad_{idx}.log"
            lp.write_text(payload, encoding="utf-8")
            try:
                fmod.unpack_log(lp, root)
            except AssertionError:
                pass
            else:
                raise AssertionError(f"unpack_log should have rejected bad case {idx}")

        ok_log = Path(tmp) / "ok.log"
        ok_log.write_text(
            '===BEGIN_FILE:data/raw/s14_fetch_meta.json===\n'
            '{"cutoff_exclusive": "2026-01-01", "url": "https://www.imf.org/Issues/2026/03/06/x"}\n'
            '===END_FILE:data/raw/s14_fetch_meta.json===\n',
            encoding="utf-8",
        )
        fmod.unpack_log(ok_log, root)
        assert (root / "data/raw/s14_fetch_meta.json").is_file()


def test_s14_no_p_values_hashes_and_helpers() -> None:
    """Block p-values, verify summary SHA-256 parity, and test Cobham/2026 guards."""
    for fname in ("b01_policy_validation.csv", "b03_legal_text_verification.csv"):
        with (PROC_DIR / fname).open(encoding="utf-8-sig", newline="") as handle:
            hdrs = list(csv.reader(handle))[0]
        assert all(PVAL_KEY_RE.search(h) is None for h in hdrs), f"p-value col in {fname}"

    summary = json.loads((PROC_DIR / "s14_summary.json").read_text(encoding="utf-8"))
    assert all(
        PVAL_KEY_RE.search(k) is None
        for k in _all_json_keys(summary)
        if k != "no_p_values"
    )
    assert summary["no_p_values"] is True
    assert summary["zero_2026_rows"] is True
    assert summary["amendment"] == "A4"

    for rel, exp_sha in summary["input_hashes"].items():
        assert _sha256(REPO_ROOT / rel) == exp_sha, f"Input hash mismatch for {rel}"
    for fname, exp_sha in summary["output_hashes"].items():
        assert _sha256(PROC_DIR / fname) == exp_sha, f"Output hash mismatch for {fname}"

    mod = _load_mod("run_s14_b01_b03", "scripts/run_s14_b01_b03.py")
    assert mod.parse_cobham_span("1974-78") == (1974, 1978)
    assert mod.parse_cobham_span("1979-2005") == (1979, 2005)
    assert mod.parse_cobham_span("2006-14") == (2006, 2014)
    assert mod.parse_cobham_span("2015-23") == (2015, 2023)
    try:
        mod.parse_cobham_span("2025-26")
    except ValueError:
        pass
    else:
        raise AssertionError("Expected parse_cobham_span to reject post-2025 span")

    assert mod.resolve_episode_year(
        {"policy_id": "P06", "mulai_berlaku": "tidak berlaku",
         "penetapan": "tidak berlaku", "pengumuman": "1963-03-28"}
    ) == (1963, "pengumuman")
    try:
        mod.load_srd_series(b"year,country,indicator_code,obs_value,api_label\n2026,IDN,X,1,\n")
    except ValueError:
        pass
    else:
        raise AssertionError("Expected load_srd_series to reject 2026 row")

    prereg = (REPO_ROOT / "research" / "pre_reg_s14_b01_b03.md").read_text(encoding="utf-8")
    assert "Amendment `A4`" in prereg
    assert "Round 2 Fetch Refresh" in prereg
    assert "8/8" in prereg and "7/7" not in prereg


def test_s14_colab_fetch_and_twin_compute_receipts() -> None:
    """Verify fetch receipt and twin bit-identical compute receipts match live files."""
    fetch_rcpts = sorted(RUNS_DIR.glob("*-fetch_s14_inputs_.json"))
    assert len(fetch_rcpts) == 1
    fdoc = json.loads(fetch_rcpts[0].read_text(encoding="utf-8"))
    assert fdoc["exit_code"] == 0
    assert fdoc["active_assignments_after"] == 0
    assert fdoc["script_sha256"] == _sha256(REPO_ROOT / "scripts" / "fetch_s14_inputs.py")

    comp_rcpts = sorted(RUNS_DIR.glob("*-run_s14_b01_b03_.json"))
    assert len(comp_rcpts) == 2
    comp_sha = _sha256(REPO_ROOT / "scripts" / "run_s14_b01_b03.py")
    bundles: list[dict[str, str]] = []
    for rp in comp_rcpts:
        doc = json.loads(rp.read_text(encoding="utf-8"))
        assert doc["exit_code"] == 0
        assert doc["active_assignments_after"] == 0
        assert doc["script_sha256"] == comp_sha
        found = dict(re.findall(r"^(OUT_SHA256_\w+)=([0-9a-f]{64})$", doc["log_tail"], re.M))
        assert set(found) == {
            "OUT_SHA256_B01", "OUT_SHA256_B03", "OUT_SHA256_SUMMARY", "OUT_SHA256_BUNDLE",
        }
        bundles.append(found)
    assert bundles[0] == bundles[1]
    assert bundles[0]["OUT_SHA256_B01"] == _sha256(PROC_DIR / "b01_policy_validation.csv")
    assert bundles[0]["OUT_SHA256_B03"] == _sha256(PROC_DIR / "b03_legal_text_verification.csv")
    assert bundles[0]["OUT_SHA256_SUMMARY"] == _sha256(PROC_DIR / "s14_summary.json")

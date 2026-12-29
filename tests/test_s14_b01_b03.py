"""Non-tautological contract, quarantine, parity, and receipt tests for S1.4a (B01 + B03)."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
import sys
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
            txt.replace('"cutoff_exclusive": "2026-01-01"', "")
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


def test_s14_b01_p16_leakage_and_independent_recompute() -> None:
    """Recompute ex-P16/inclusive agreement, status splits, and pass bar from CSV alone."""
    b01_rows = _read_csv(PROC_DIR / "b01_policy_validation.csv")
    summary = json.loads((PROC_DIR / "s14_summary.json").read_text(encoding="utf-8"))
    b01_sum = summary["b01"]

    leaked = [r["policy_id"] for r in b01_rows if r["leaked_prior_inspection"] == "true"]
    assert leaked == ["P16"]

    def tally(sub: list[dict[str, str]]) -> dict[str, Any]:
        comp = [x for x in sub if x["match_outcome"] in ("agree", "disagree")]
        agr = [x for x in comp if x["match_outcome"] == "agree"]
        pct = round(100.0 * len(agr) / len(comp), 2) if comp else 0.0
        return {"n_comp": len(comp), "n_agree": len(agr), "agreement_pct": pct}

    ex_rows = [r for r in b01_rows if r["policy_id"] != "P16"]
    exp_ex = tally(ex_rows)
    exp_in = tally(b01_rows)
    assert b01_sum["ex_p16"] == exp_ex
    assert b01_sum["inclusive"] == exp_in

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

    counts: dict[str, int] = {}
    for r in b01_rows:
        counts[r["match_outcome"]] = counts.get(r["match_outcome"], 0) + 1
    assert b01_sum["counts_by_outcome"] == dict(sorted(counts.items()))
    assert sum(counts.values()) == 32


def test_s14_b03_strict_upgrade_guard_and_http_status() -> None:
    """No Verified upgrade without HTTP 200 + SHA-256 + confirmed ID/date/pasal; exact parity."""
    b03_rows = _read_csv(PROC_DIR / "b03_legal_text_verification.csv")
    b03_fetch = json.loads((RAW_DIR / "s14_b03_legal_fetch.json").read_text(encoding="utf-8"))
    summary = json.loads((PROC_DIR / "s14_summary.json").read_text(encoding="utf-8"))
    fmap = {e["policy_id"]: e for e in b03_fetch["episodes"]}

    assert len(b03_rows) == 13
    for r in b03_rows:
        pid = r["policy_id"]
        assert int(r["portals_checked"]) <= 3
        if pid != "P33":
            eps = fmap[pid]["endpoints_checked"]
            assert int(r["portals_checked"]) == len(eps)
            statuses = [int(e["http_status"]) for e in eps]
            exp_best = 200 if 200 in statuses else min((s for s in statuses if s > 0), default=0)
            assert int(r["best_http_status"]) == exp_best, (
                f"{pid}: best_http_status={r['best_http_status']} expected={exp_best}"
            )
        if r["new_status"] == "Verified":
            assert r["best_http_status"] == "200"
            assert re.fullmatch(r"[0-9a-f]{64}", r["source_sha256"]) is not None
            assert r["instrument_confirmed"] == "yes"
            assert r["date_confirmed"] == "yes"
            assert r["pasal_or_excerpt"].strip() != ""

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

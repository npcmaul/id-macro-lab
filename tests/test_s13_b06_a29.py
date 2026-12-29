"""Tests for Wave 1 Slice S1.3a (B06 external benchmarks + A29 causal real rate)."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "data" / "raw"
PROC = REPO / "data" / "processed"
RUNS = REPO / "data" / "colab_runs"
DATE_2026_RE = re.compile(r"(?<![0-9])20(?:2[6-9])(?:Q[1-4]|-|$)")
PVAL_TOKEN_RE = re.compile(r"(?:p[-_]?val(?:ue)?)", re.IGNORECASE)


def _load_s13_module() -> Any:
    spec = importlib.util.spec_from_file_location(
        "run_s13_b06_a29", REPO / "scripts" / "run_s13_b06_a29.py"
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_summary() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((PROC / "s13_summary.json").read_text(encoding="utf-8"))
    return data


def _read_csv(path: Path) -> list[dict[str, str]]:
    return list(csv.DictReader(path.read_text(encoding="utf-8").splitlines()))


def test_zero_2026_rows_raw_and_processed() -> None:
    for fn in (
        "s13_benchmarks_1991_2025.csv",
        "s13_inflation_forecasts_1991_2025.csv",
        "s13_cpi_history_1980_2025.csv",
    ):
        rows = _read_csv(RAW / fn)
        assert rows
        assert all(int(r["quarter"][:4]) < 2026 for r in rows), f"2026 row in {fn}"
    for fn in ("b06_external_benchmarks.csv", "a29_exante_real_rate.csv"):
        lines = (PROC / fn).read_text(encoding="utf-8").splitlines()
        raw_rows = list(csv.reader(lines))
        assert len(raw_rows) >= 2
        header, body = raw_rows[0], raw_rows[1:]
        assert all(not PVAL_TOKEN_RE.search(col) for col in header), f"p-value col in {fn}"
        for row in body:
            for cell in row:
                assert not DATE_2026_RE.search(cell), f"2026 token {cell!r} in {fn}"
                assert not PVAL_TOKEN_RE.search(cell), f"p-value token {cell!r} in {fn}"
    sm = _load_summary()
    assert sm["zero_2026_rows"] is True
    assert sm["no_p_values"] is True


def test_b06_threshold_sign_and_windows() -> None:
    sm = _load_summary()
    b06 = sm["b06"]
    thresh = float(b06["threshold"])
    assert thresh == 0.30
    assert b06["attempt_number"] == 2
    csv_rows = _read_csv(PROC / "b06_external_benchmarks.csv")
    assert len(csv_rows) == 3
    by_name = {r["benchmark"]: r for r in csv_rows}
    assert set(by_name) == {"fx_rv", "bond_spread", "crisis_dummy"}
    for r in csv_rows:
        if r["status"] == "OK":
            rf, re_ = float(r["r_full"]), float(r["r_ex_afc"])
            rlf, rle = float(r["r_lo_full"]), float(r["r_lo_ex_afc"])
            exp_plain = rf > 0 and re_ > 0 and rf >= thresh and re_ >= thresh
            exp_ind = (
                exp_plain and rlf > 0 and rle > 0 and rlf >= thresh and rle >= thresh
            )
            assert r["plain_pass"] == ("yes" if exp_plain else "no")
            assert r["independent_pass"] == ("yes" if exp_ind else "no")
        else:
            assert r["plain_pass"] == "no"
            assert r["independent_pass"] == "no"
    fx = by_name["fx_rv"]
    assert fx["window_full"] == "1991Q1-2025Q4"
    assert int(fx["n_full"]) == 140
    assert int(fx["n_ex_afc"]) == 130
    assert fx["samples_identical"] == "no"
    assert fx["overlap_dropped"] == "kurs"
    bs = by_name["bond_spread"]
    assert bs["status"] == "BLOCKED"
    cd = by_name["crisis_dummy"]
    assert cd["status"] == "BLOCKED"
    assert b06["independent_passes"] == sum(
        1 for r in csv_rows if r["independent_pass"] == "yes"
    )
    assert b06["independent_passes"] < 2
    assert b06["upgrade_allowed"] is False
    assert b06["label_verdict"] == "Macro Conditions Index (permanent)"
    assert b06["stop_rule_final"] is True


def test_b06_summary_matches_csv() -> None:
    sm = _load_summary()
    csv_rows = _read_csv(PROC / "b06_external_benchmarks.csv")
    assert len(sm["b06"]["benchmarks"]) == len(csv_rows)
    for jrow, crow in zip(sm["b06"]["benchmarks"], csv_rows, strict=True):
        assert jrow["benchmark"] == crow["benchmark"]
        assert jrow["status"] == crow["status"]
        assert jrow["r_full"] == crow["r_full"]
        assert jrow["r_ex_afc"] == crow["r_ex_afc"]
        assert jrow["r_lo_full"] == crow["r_lo_full"]
        assert jrow["r_lo_ex_afc"] == crow["r_lo_ex_afc"]
        assert jrow["plain_pass"] == crow["plain_pass"]
        assert jrow["independent_pass"] == crow["independent_pass"]


def test_a29_no_lookahead_ar1_perturbation() -> None:
    s13 = _load_s13_module()
    cpi_rows = _read_csv(RAW / "s13_cpi_history_1980_2025.csv")
    cpi_hist = {r["quarter"]: float(r["cpi_yoy"]) for r in cpi_rows if r["cpi_yoy"].strip()}
    target_qs = [f"{y}Q{q}" for y in range(1991, 2026) for q in range(1, 5)]
    ref_fcst, _, burn_in = s13.recursive_ar1(cpi_hist, target_qs)
    assert burn_in == 0
    for idx in (0, 20, 40, 80, 120, 135):
        tq = target_qs[idx]
        for extreme in (9e6, -9e6):
            mut = {k: (extreme if k > tq else v) for k, v in cpi_hist.items()}
            mf, _, _ = s13.recursive_ar1(mut, target_qs)
            assert mf[idx] == ref_fcst[idx], f"Look-ahead leak at {tq}"


def test_a29_summary_matches_csv_and_oracle_label() -> None:
    sm = _load_summary()
    a29 = sm["a29"]
    assert a29["no_lookahead_ar1_guard"] == "PASS"
    assert a29["oracle_upper_bound"]["variant"] == "oracle_infl_t_plus_4"
    assert "oracle upper bound" in a29["oracle_upper_bound"]["label"].lower()
    csv_rows = _read_csv(PROC / "a29_exante_real_rate.csv")
    assert len(csv_rows) == 9
    assert len(a29["variants"]) == 9
    assert all(r["variant"] != "oracle_infl_t_plus_4" for r in csv_rows)
    assert all(r["variant"] != "oracle_infl_t_plus_4" for r in a29["variants"])
    for jrow, crow in zip(a29["variants"], csv_rows, strict=True):
        assert jrow["variant"] == crow["variant"]
        assert jrow["credit_mode"] == crow["credit_mode"]
        assert jrow["status"] == crow["status"]
        assert str(jrow["net_infl_coef_per_1pp"]) == crow["net_infl_coef_per_1pp"]
        assert str(jrow["rec_2020_8q"]) == crow["rec_2020_8q"]
        assert str(jrow["k2_mean97_gt_20"]) == crow["k2_mean97_gt_20"]
        assert str(jrow["k3a_peak_1998q3"]) == crow["k3a_peak_1998q3"]
        assert str(jrow["k3b_peak_2020q2"]) == crow["k3b_peak_2020q2"]

    locked_ok = [r for r in a29["variants"] if r["credit_mode"] == "locked" and r["status"] == "OK"]
    n_pos = sum(1 for r in locked_ok if float(r["net_infl_coef_per_1pp"]) >= 0.0)
    n_k22 = sum(
        1 for r in locked_ok
        if r["rec_2020_status"] != "recovered" or abs(int(r["rec_2020_8q"]) - 9) > 2
    )
    assert a29["reading_rule_1_count"] == f"{n_pos}/{len(locked_ok)}"
    assert a29["reading_rule_1_reversal"] == ("resolved" if n_pos >= 2 else "unresolved")
    assert a29["reading_rule_2_count"] == f"{n_k22}/{len(locked_ok)}"
    assert a29["reading_rule_2_k22"] == (
        "specification artifact" if n_k22 >= 2 else "9Q survives causal checks"
    )

    def _has_pval_key(obj: Any) -> bool:
        if isinstance(obj, dict):
            return any(
                (k != "no_p_values" and bool(PVAL_TOKEN_RE.search(k))) or _has_pval_key(v)
                for k, v in obj.items()
            )
        if isinstance(obj, list):
            return any(_has_pval_key(x) for x in obj)
        return False

    assert not _has_pval_key(sm)


def test_twin_colab_receipts_bit_identical() -> None:
    script_sha = hashlib.sha256(
        (REPO / "scripts" / "run_s13_b06_a29.py").read_bytes()
    ).hexdigest()
    bundles: list[str] = []
    for fp in sorted(RUNS.glob("*.json")):
        rec = json.loads(fp.read_text(encoding="utf-8"))
        if (
            rec.get("script_path") == "scripts/run_s13_b06_a29.py"
            and rec.get("script_sha256") == script_sha
            and rec.get("exit_code") == 0
            and rec.get("active_assignments_after") == 0
        ):
            m = re.search(r"OUT_SHA256_BUNDLE=([0-9a-f]{64})", str(rec.get("log_tail", "")))
            assert m is not None, f"Missing OUT_SHA256_BUNDLE in {fp.name}"
            bundles.append(m.group(1))
    assert len(bundles) >= 2, f"Expected >=2 twin receipts, found {len(bundles)}"
    assert len(set(bundles)) == 1, f"Non-identical bundle hashes: {bundles}"


def test_manifest_and_amendment_a3_present() -> None:
    man = json.loads((REPO / "data" / "MANIFEST.json").read_text(encoding="utf-8"))
    by_path = {a["path"]: a for a in man["artifacts"]}
    for fn in (
        "s13_benchmarks_1991_2025.csv",
        "s13_inflation_forecasts_1991_2025.csv",
        "s13_cpi_history_1980_2025.csv",
        "s13_fetch_meta.json",
    ):
        key = f"data/raw/{fn}"
        assert key in by_path, f"Missing {key} in MANIFEST.json"
        digest = hashlib.sha256((REPO / key).read_bytes()).hexdigest()
        assert by_path[key]["sha256"] == digest
    contract = (REPO / "research" / "pre_reg_s13_b06_a29.md").read_text(encoding="utf-8")
    assert "## Amendment A3" in contract

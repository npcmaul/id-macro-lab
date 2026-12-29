"""Tests for Wave 1 Slice S1.3a (B06 external benchmarks + A29 causal real rate)."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "data" / "raw"
PROC = REPO / "data" / "processed"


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
    sm = _load_summary()
    assert sm["zero_2026_rows"] is True
    assert sm["no_p_values"] is True


def test_b06_threshold_sign_and_windows() -> None:
    sm = _load_summary()
    b06 = sm["b06"]
    assert b06["threshold"] == 0.30
    assert b06["attempt_number"] == 2
    csv_rows = _read_csv(PROC / "b06_external_benchmarks.csv")
    assert len(csv_rows) == 3
    by_name = {r["benchmark"]: r for r in csv_rows}
    assert set(by_name) == {"fx_rv", "bond_spread", "crisis_dummy"}
    fx = by_name["fx_rv"]
    assert fx["window_full"] == "1991Q1-2025Q4"
    assert int(fx["n_full"]) == 140
    assert int(fx["n_ex_afc"]) == 130
    assert fx["samples_identical"] == "no"
    assert fx["overlap_dropped"] == "kurs"
    bs = by_name["bond_spread"]
    assert bs["status"] == "BLOCKED"
    assert bs["plain_pass"] == "no"
    assert bs["independent_pass"] == "no"
    cd = by_name["crisis_dummy"]
    assert cd["status"] == "BLOCKED"
    assert cd["independent_pass"] == "no"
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
    for idx in (0, 20, 40, 80, 120, 139):
        tq = target_qs[idx]
        for extreme in (9e6, -9e6):
            mut = {k: (extreme if k > tq else v) for k, v in cpi_hist.items()}
            mf, _, _ = s13.recursive_ar1(mut, target_qs[: idx + 1])
            assert mf[idx] == ref_fcst[idx], f"Look-ahead leak at {tq}"


def test_a29_summary_matches_csv_and_oracle_label() -> None:
    sm = _load_summary()
    a29 = sm["a29"]
    assert a29["no_lookahead_ar1_guard"] == "PASS"
    assert "oracle upper bound" in a29["oracle_upper_bound"]["label"].lower()
    csv_rows = _read_csv(PROC / "a29_exante_real_rate.csv")
    assert len(csv_rows) == 9
    assert len(a29["variants"]) == 9
    for jrow, crow in zip(a29["variants"], csv_rows, strict=True):
        assert jrow["variant"] == crow["variant"]
        assert jrow["credit_mode"] == crow["credit_mode"]
        assert jrow["status"] == crow["status"]
        assert str(jrow["net_infl_coef_per_1pp"]) == crow["net_infl_coef_per_1pp"]
        assert str(jrow["rec_2020_8q"]) == crow["rec_2020_8q"]
        assert str(jrow["k2_mean97_gt_20"]) == crow["k2_mean97_gt_20"]
        assert str(jrow["k3a_peak_1998q3"]) == crow["k3a_peak_1998q3"]
        assert str(jrow["k3b_peak_2020q2"]) == crow["k3b_peak_2020q2"]
    def _has_pval_key(obj: Any) -> bool:
        if isinstance(obj, dict):
            return any(
                (k != "no_p_values" and ("p_value" in k.lower() or "pval" in k.lower()))
                or _has_pval_key(v)
                for k, v in obj.items()
            )
        if isinstance(obj, list):
            return any(_has_pval_key(x) for x in obj)
        return False

    assert not _has_pval_key(sm)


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

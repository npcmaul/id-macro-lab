"""S1.2 walk-forward embargo, causality, metric math, and twin-receipt tests."""

from __future__ import annotations

import base64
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
PROC_DIR = REPO_ROOT / "data" / "processed"
RUNS_DIR = REPO_ROOT / "data" / "colab_runs"
PRED_PATH = PROC_DIR / "walkforward_oos_predictions.csv"
SUMMARY_PATH = PROC_DIR / "walkforward_summary.json"
CUTOFF = "2025-12-31"
DATE_GE_2026_RE = re.compile(r"(?<![0-9])202[6-9]-\d{2}-\d{2}(?![0-9])")


def _load_mod(name: str, rel: str) -> ModuleType:
    path = REPO_ROOT / rel
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


WF_MOD = _load_mod("run_walkforward_eval", "scripts/run_walkforward_eval.py")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_zero_2026_dates_in_s12_outputs() -> None:
    """Enforce zero >= 2026 dates in S1.2 OOS predictions and summary JSON."""
    summary: dict[str, Any] = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    assert summary["cutoff_inclusive"] == CUTOFF
    assert summary["zero_2026_rows"] is True
    assert summary["max_oos_date"] <= CUTOFF
    assert DATE_GE_2026_RE.search(SUMMARY_PATH.read_text(encoding="utf-8")) is None

    pred_txt = PRED_PATH.read_text(encoding="utf-8")
    assert DATE_GE_2026_RE.search(pred_txt) is None
    with PRED_PATH.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    assert rows, "Empty walkforward_oos_predictions.csv"
    for r in rows:
        assert r["date"] <= CUTOFF


def test_strict_embargo_and_future_target_mutation_guard() -> None:
    """Verify strict horizon embargo daily (H) and monthly (2), plus future-y invariance."""
    for h in (20, 60):
        folds = WF_MOD.walkforward_folds(n_rows=2000, min_train=1260, embargo=h, refit_every=63)
        assert folds
        for tr_idx, te_idx in folds:
            assert len(tr_idx) >= 1260
            assert max(tr_idx) <= min(te_idx) - h

    m_folds = WF_MOD.walkforward_folds(n_rows=287, min_train=60, embargo=2, refit_every=1)
    assert len(m_folds) == 287 - 61
    for tr_idx, te_idx in m_folds:
        assert len(tr_idx) >= 60
        assert max(tr_idx) <= min(te_idx) - 2

    # Counterfactual check: mutating future targets >= t0 - H + 1 cannot touch prediction at t0
    n = 1400
    h = 20
    t0 = 1279
    y_base = [0.5 if i % 7 else 4.0 for i in range(n)]
    y_mut = list(y_base)
    for i in range(t0 - h + 1, n):
        y_mut[i] = 9999.0
    folds = WF_MOD.walkforward_folds(n, 1260, h, 63)
    tr_t0, te_t0 = next((tr, te) for tr, te in folds if t0 in te)
    assert WF_MOD._quantile([y_base[i] for i in tr_t0], 0.90) == WF_MOD._quantile(
        [y_mut[i] for i in tr_t0], 0.90
    )

    # Verify EWMA daily vol strictly ignores future closes
    closes_base = [100.0 + (i % 5) * 0.5 for i in range(50)]
    closes_mut = list(closes_base)
    for i in range(30, 50):
        closes_mut[i] = 50000.0
    v_base = WF_MOD.ewma_daily_vol(closes_base)
    v_mut = WF_MOD.ewma_daily_vol(closes_mut)
    assert v_base[0] == 0.0
    assert v_base[:30] == v_mut[:30]
    assert v_base[30] != v_mut[30]


def test_ihsg_fx_cross_asset_one_row_lag_and_emp_guard() -> None:
    """Mutating fx_* at t0 must leave IHSG feature vector at t0 bit-identical."""
    spine = [
        {
            "date": f"2020-03-0{i}",
            "usdidr_close": 14000.0 + i * 100.0,
            "fx_rv_5d": 0.5 + i,
            "fx_rv_20d": 0.6 + i,
            "fx_rv_60d": 0.7 + i,
            "fx_ret_5d": 1.0 + i,
            "fx_ret_20d": 2.0 + i,
            "fx_ret_60d": 3.0 + i,
            "fx_dd_60d": -1.0 * i,
            "fx_dd_252d": -2.0 * i,
            "ihsg_rv_20d": 1.2,
        }
        for i in range(1, 5)
    ]
    base_lag = WF_MOD.prepare_ihsg_lagged_fx(spine)
    assert base_lag[0]["fx_rv_5d"] is None
    assert base_lag[2]["fx_rv_5d"] == spine[1]["fx_rv_5d"]

    mut_spine = [dict(r) for r in spine]
    for c in WF_MOD.FX_COLS_TO_LAG:
        mut_spine[2][c] = 9e6
    mut_lag = WF_MOD.prepare_ihsg_lagged_fx(mut_spine)
    for c in WF_MOD.FX_COLS_TO_LAG:
        assert base_lag[2][c] == mut_lag[2][c]
        assert base_lag[3][c] != mut_lag[3][c]

    forbidden = {"emp_m", "emp_q85_m", "d_reserves_m", "id_cpi_yoy_m",
                 "z_d_usdidr_m", "z_d_reserves_m", "emp_with_rate_m", "z_d_id10y_m"}
    assert forbidden.isdisjoint(set(WF_MOD.EMP_FEATURES))


def test_synthetic_metrics_and_verdict_classifier() -> None:
    """Verify exact Pinball, coverage error, Brier, AUROC (ties), ECE, and verdicts."""
    assert abs(WF_MOD.pinball_loss([10.0, 0.0], [5.0, 5.0], 0.90) - 2.5) < 1e-12
    obs_hi, err_hi = WF_MOD.coverage_error([1.0, 2.0, 3.0, 10.0], [5.0] * 4, 0.75)
    assert abs(obs_hi - 0.25) < 1e-12 and abs(err_hi - 0.0) < 1e-12
    obs_lo, err_lo = WF_MOD.coverage_error([1.0, 2.0, 3.0, 10.0], [2.5] * 4, 0.25)
    assert abs(obs_lo - 0.50) < 1e-12 and abs(err_lo - 0.25) < 1e-12

    assert abs(WF_MOD.brier_score([1.0, 0.0], [0.8, 0.2]) - 0.04) < 1e-12
    au = WF_MOD.auroc_score([0.0, 1.0, 0.0, 1.0], [0.1, 0.5, 0.5, 0.9])
    assert au is not None and abs(au - 0.875) < 1e-9
    assert WF_MOD.auroc_score([1.0, 1.0], [0.2, 0.8]) is None
    assert abs(WF_MOD.ece_score([0.0, 1.0], [0.25, 0.25], n_bins=10) - 0.25) < 1e-12

    assert WF_MOD.classify_quantile_verdict(0.03, [0.01, -0.01, 0.04], 0.02, 0.05, 0.02) == "PASS"
    assert (
        WF_MOD.classify_quantile_verdict(0.01, [0.01, 0.02, 0.01], 0.02, 0.03, 0.02)
        == "DEMOTE_TO_MONITOR"
    )
    assert WF_MOD.classify_quantile_verdict(-0.02, [-0.01, -0.02, 0.0], 0.02, -0.01, 0.0) == "KILL"

    assert (
        WF_MOD.classify_event_verdict(0.03, [0.01, 0.02, -0.01], 0.03, 0.70, 0.05, 0.02, 0.60)
        == "PASS"
    )
    assert (
        WF_MOD.classify_event_verdict(-0.01, [-0.01, 0.0, -0.02], 0.02, 0.68, -0.01, 0.0, 0.55)
        == "DEMOTE_TO_MONITOR"
    )
    assert (
        WF_MOD.classify_event_verdict(-0.05, [-0.01, -0.02, -0.03], 0.08, 0.52, -0.05, 0.0, 0.54)
        == "KILL"
    )


def test_unpack_rejects_path_traversal(tmp_path: Path) -> None:
    """unpack_log must refuse path traversal on a valid 2-block fixture."""
    b64 = base64.b64encode(b"x").decode("ascii")
    bad_log = tmp_path / "bad_s12.log"
    bad_log.write_text(
        f"===BEGIN_FILE:../evil.csv===\n{b64}\n===END_FILE:../evil.csv===\n"
        f"===BEGIN_FILE:{WF_MOD.OUT_SUMMARY}===\n{b64}\n===END_FILE:{WF_MOD.OUT_SUMMARY}===\n",
        encoding="utf-8",
    )
    try:
        WF_MOD.unpack_log(bad_log, tmp_path / "out")
    except ValueError as exc:
        assert "unsafe" in str(exc).lower()
    else:
        raise AssertionError("Expected run_walkforward_eval.unpack_log to reject path traversal")


def test_twin_colab_receipts_and_summary_parity() -> None:
    """Verify bit-identical twin Colab CPU receipts (all 3 digests) and summary parity."""
    summary: dict[str, Any] = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    assert summary["schema_version"] == 1
    assert summary["seed"] == 42
    assert summary["zero_2026_rows"] is True
    assert "timestamp" not in json.dumps(summary).lower()
    assert len(summary["tasks"]) == 14
    assert sum(summary["counts_primary_13"].values()) == 13
    assert summary["output_hashes"] == {WF_MOD.OUT_PRED: _sha256(PRED_PATH)}
    for rel, exp_sha in summary["input_hashes"].items():
        assert _sha256(REPO_ROOT / rel) == exp_sha, f"Input hash mismatch for {rel}"

    wf_sha = _sha256(REPO_ROOT / "scripts" / "run_walkforward_eval.py")
    receipts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(RUNS_DIR.glob("*.json"))]
    wf_rcpts = [
        r for r in receipts
        if r["script_path"] == "scripts/run_walkforward_eval.py"
        and r["script_sha256"] == wf_sha
        and r["exit_code"] == 0
        and r["active_assignments_after"] == 0
    ]
    assert len(wf_rcpts) >= 2, "Need at least 2 independent S1.2 Colab CPU receipts"
    assert len({r["timestamp_utc"] for r in wf_rcpts}) >= 2

    digests: dict[str, set[str]] = {}
    for r in wf_rcpts:
        tail = str(r.get("log_tail", ""))
        for k in ("PREDICTIONS", "SUMMARY", "BUNDLE"):
            m = re.search(rf"OUT_SHA256_{k}=([0-9a-f]{{64}})", tail)
            assert m is not None, f"Missing OUT_SHA256_{k} in receipt {r['timestamp_utc']}"
            digests.setdefault(k, set()).add(m.group(1))
    for k, vals in digests.items():
        assert len(vals) == 1, f"Non-identical OUT_SHA256_{k}: {vals}"
    assert next(iter(digests["PREDICTIONS"])) == _sha256(PRED_PATH)
    assert next(iter(digests["SUMMARY"])) == _sha256(SUMMARY_PATH)
    exp_bundle = hashlib.sha256(
        json.dumps(
            {WF_MOD.OUT_PRED: _sha256(PRED_PATH), WF_MOD.OUT_SUMMARY: _sha256(SUMMARY_PATH)},
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    assert next(iter(digests["BUNDLE"])) == exp_bundle

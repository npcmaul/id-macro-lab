"""S1.2 walk-forward embargo, causality, metric math, and twin-receipt tests."""

from __future__ import annotations

import base64
import csv
import hashlib
import importlib.util
import json
import math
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

    assert (
        WF_MOD.classify_quantile_verdict(0.03, [0.01, -0.01, 0.04], 0.02, 0.05, 0.02, 0.02)
        == "PASS"
    )
    assert (
        WF_MOD.classify_quantile_verdict(0.01, [0.01, 0.02, 0.01], 0.02, 0.03, 0.02, 0.02)
        == "DEMOTE_TO_MONITOR"
    )
    # Weak BL (< 2%) and candidate losing to B1 -> KILL
    assert (
        WF_MOD.classify_quantile_verdict(-0.02, [-0.01, -0.02, 0.0], 0.02, -0.01, 0.015, 0.01)
        == "KILL"
    )
    # Strong BL (>= 2%) but uncalibrated (cov_err > 0.03) and candidate <= B1 -> KILL
    assert (
        WF_MOD.classify_quantile_verdict(-0.05, [-0.01, -0.02, 0.0], 0.05, -0.02, 0.03, 0.04)
        == "KILL"
    )
    # Strong calibrated BL (>= 2%, cov_err <= 0.03) -> DEMOTE_TO_MONITOR
    assert (
        WF_MOD.classify_quantile_verdict(-0.05, [-0.01, -0.02, 0.0], 0.05, -0.02, 0.03, 0.02)
        == "DEMOTE_TO_MONITOR"
    )

    assert (
        WF_MOD.classify_event_verdict(0.03, [0.01, 0.02, -0.01], 0.03, 0.70, 0.05, 0.02, 0.60)
        == "PASS"
    )
    assert (
        WF_MOD.classify_event_verdict(-0.01, [-0.01, 0.0, -0.02], 0.02, 0.68, -0.01, 0.0, 0.55)
        == "DEMOTE_TO_MONITOR"
    )
    # Coin-flip AUROC = 0.48 with +1.9% Brier must be KILL (Amendment A2.3)
    assert (
        WF_MOD.classify_event_verdict(-0.04, [-0.01, -0.02, -0.03], 0.04, 0.43, -0.02, 0.019, 0.48)
        == "KILL"
    )
    # Positive BL BSS >= 2% with weak AUROC < 0.55 -> KILL
    assert (
        WF_MOD.classify_event_verdict(-0.05, [-0.01, -0.02, -0.03], 0.05, 0.48, -0.05, 0.03, 0.48)
        == "KILL"
    )
    # Positive BL BSS >= 2% with AUROC >= 0.55 -> DEMOTE_TO_MONITOR
    assert (
        WF_MOD.classify_event_verdict(-0.05, [-0.01, -0.02, -0.03], 0.05, 0.50, -0.05, 0.025, 0.58)
        == "DEMOTE_TO_MONITOR"
    )
    assert (
        WF_MOD.classify_event_verdict(-0.05, [-0.01, -0.02, -0.03], 0.08, 0.52, -0.05, 0.0, 0.54)
        == "KILL"
    )


class _FakeArr:
    """Minimal pure-Python 1D/2D array shim for thin-host unit tests (no numpy locally)."""

    def __init__(self, data: Any) -> None:
        if isinstance(data, _FakeArr):
            self._data: list[Any] = [list(r) if isinstance(r, list) else r for r in data._data]
        else:
            self._data = list(data)
        self.is_2d = bool(self._data) and isinstance(self._data[0], list)

    @property
    def shape(self) -> tuple[int, ...]:
        if not self._data:
            return (0,)
        if self.is_2d:
            return (len(self._data), len(self._data[0]))
        return (len(self._data),)

    @property
    def size(self) -> int:
        return len(self._data)

    @property
    def T(self) -> _FakeArr:
        if not self.is_2d:
            return self
        return _FakeArr([[r[j] for r in self._data] for j in range(len(self._data[0]))])

    def _vals(self) -> list[float]:
        return [float(x) for x in self._data]

    def sum(self) -> float:
        return float(
            sum(1.0 if x is True else (0.0 if x is False else float(x)) for x in self._data)
        )

    def mean(self) -> float:
        vs = self._vals()
        return sum(vs) / len(vs)

    def __len__(self) -> int:
        return len(self._data)

    def __iter__(self) -> Any:
        return iter(self._data)

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, tuple):
            r_k, c_k = key
            rows = self._data[r_k] if isinstance(r_k, slice) else [self._data[r_k]]
            if isinstance(c_k, slice):
                sub = [r[c_k] for r in rows]
                return _FakeArr(sub) if isinstance(r_k, slice) else _FakeArr(sub[0])
            col = [r[c_k] for r in rows]
            return _FakeArr(col) if isinstance(r_k, slice) else col[0]
        if isinstance(key, _FakeArr):
            return _FakeArr([v for v, m in zip(self._data, key._data, strict=True) if m])
        if isinstance(key, slice):
            return _FakeArr(self._data[key])
        return self._data[key]

    def __setitem__(self, key: Any, val: Any) -> None:
        if isinstance(key, _FakeArr):
            it = iter(val._data if isinstance(val, _FakeArr) else val)
            for i, m in enumerate(key._data):
                if m:
                    self._data[i] = next(it)
            return
        self._data[key] = val

    def __neg__(self) -> _FakeArr:
        if self.is_2d:
            return _FakeArr([[-float(x) for x in r] for r in self._data])
        return _FakeArr([-float(x) for x in self._data])

    def __add__(self, other: float) -> _FakeArr:
        return _FakeArr([float(x) + other for x in self._data])

    def __sub__(self, other: float | _FakeArr) -> _FakeArr:
        if isinstance(other, _FakeArr):
            pairs = zip(self._data, other._data, strict=True)
            return _FakeArr([float(a) - float(b) for a, b in pairs])
        return _FakeArr([float(x) - other for x in self._data])

    def __truediv__(self, other: float) -> _FakeArr:
        return _FakeArr([float(x) / other for x in self._data])

    def __gt__(self, other: float) -> _FakeArr:
        return _FakeArr([float(x) > other for x in self._data])

    def __matmul__(self, other: _FakeArr) -> _FakeArr:
        return _FakeArr([sum(float(a) * float(b) for a, b in zip(r, other._data, strict=True))
                         for r in self._data])

    def copy(self) -> _FakeArr:
        return _FakeArr(self)


class _FakeNP:
    float64 = float

    @staticmethod
    def zeros(shape: int | tuple[int, int], dtype: Any = float) -> _FakeArr:
        fill: Any = False if dtype is bool else 0.0
        if isinstance(shape, int):
            return _FakeArr([fill] * shape)
        return _FakeArr([[fill] * shape[1] for _ in range(shape[0])])

    @staticmethod
    def full(shape: int, fill_value: float, dtype: Any = float) -> _FakeArr:
        del dtype
        return _FakeArr([fill_value] * shape)

    @staticmethod
    def ones(shape: tuple[int, int], dtype: Any = float) -> _FakeArr:
        del dtype
        return _FakeArr([[1.0] * shape[1] for _ in range(shape[0])])

    @staticmethod
    def asarray(x: Any, dtype: Any = bool) -> _FakeArr:
        return _FakeArr([bool(v) if dtype is bool else float(v) for v in x])

    @staticmethod
    def isfinite(arr: _FakeArr) -> _FakeArr:
        return _FakeArr([isinstance(v, (int, float)) and math.isfinite(float(v)) for v in arr])

    @staticmethod
    def where(mask: _FakeArr) -> tuple[_FakeArr]:
        return (_FakeArr([i for i, v in enumerate(mask) if v]),)

    @staticmethod
    def nanmean(arr: _FakeArr) -> float:
        vals = [float(v) for v in arr if math.isfinite(float(v))]
        return sum(vals) / len(vals)

    @staticmethod
    def nanstd(arr: _FakeArr) -> float:
        vals = [float(v) for v in arr if math.isfinite(float(v))]
        mu = sum(vals) / len(vals)
        return math.sqrt(sum((v - mu) ** 2 for v in vals) / len(vals))

    @staticmethod
    def column_stack(cols: list[_FakeArr]) -> _FakeArr:
        n_rows = len(cols[0])
        return _FakeArr([[cols[j][i] for j in range(len(cols))] for i in range(n_rows)])

    @staticmethod
    def max(x: Any) -> float:
        return max(float(v) for v in x)

    @staticmethod
    def abs(x: Any) -> list[float]:
        return [abs(float(v)) for v in x]

    @staticmethod
    def vstack(pair: tuple[_FakeArr, _FakeArr]) -> _FakeArr:
        return _FakeArr(pair[0]._data + pair[1]._data)


def test_fit_transform_causal_min_obs_and_observed_only_std() -> None:
    """Sparse columns (<504 daily / <24 monthly) drop; observed-only mu/sd avoids blowup."""
    np = _FakeNP()
    # col 0: dense; col 1: 500 finite rows (< 504 daily); col 2: 520 finite rows (>= 504)
    x_tr = _FakeArr([
        [
            10.0 + (i % 7) - 3.0,
            5.0 + (i % 5) if i >= 100 else math.nan,
            100.0 + ((i - 80) % 11) * 2.0 if i >= 80 else math.nan,
        ]
        for i in range(600)
    ])
    x_te = _FakeArr([[10.0, -50.0, 110.0], [10.0, -50.0, math.nan]])

    z_tr, z_te = WF_MOD._fit_transform_causal(x_tr, x_te, np, min_obs=504)
    assert z_tr.shape == (600, 2) and z_te.shape == (2, 2)
    assert all(z_tr[i, 1] == 0.0 for i in range(80))
    obs2 = _FakeArr([x_tr[i, 2] for i in range(80, 600)])
    exp_mu2, exp_sd2 = np.nanmean(obs2), np.nanstd(obs2)
    assert abs(float(z_te[0, 1]) - (110.0 - exp_mu2) / exp_sd2) < 1e-12
    assert float(z_te[1, 1]) == 0.0

    # Monthly threshold drops < 24 finite rows
    xm_tr = _FakeArr([
        [float(i) if i >= 7 else math.nan, float(i) if i >= 6 else math.nan]
        for i in range(30)
    ])
    xm_te = _FakeArr([[5.0, 17.5]])
    zm_tr, zm_te = WF_MOD._fit_transform_causal(xm_tr, xm_te, np, min_obs=24)
    assert zm_tr.shape == (30, 1) and zm_te.shape == (1, 1)
    assert abs(float(zm_te[0, 0])) < 1e-12

    # Inner-CV mask parity: keep_mask computed on earlier slice excludes late-start column
    x_early_nan = _FakeArr([
        [float(i % 9), float(i) if i >= 500 else math.nan] for i in range(600)
    ])
    mask = WF_MOD._eligible_col_mask(x_early_nan[:450], min_obs=24, np=np)
    assert list(mask) == [True, False]
    zf_tr, zf_te = WF_MOD._fit_transform_causal(
        x_early_nan, _FakeArr([[0.5, 99.0]]), np, min_obs=24, keep_mask=mask
    )
    assert zf_tr.shape == (600, 1) and zf_te.shape == (1, 1)


def test_end_to_end_fold_future_mutation_and_m1_non_constant() -> None:
    """Mutating future rows leaves t0 predictions bit-identical; alpha scales by sqrt(q(1-q))."""
    np = _FakeNP()
    seen_alphas: list[tuple[float, float]] = []

    class _FakeRes:
        def __init__(self, p: int, b: float, w: list[float]) -> None:
            self.success = True
            self.message = "ok"
            self.eqlin = type("E", (), {"marginals": [-b]})()
            self.ineqlin = type("I", (), {"marginals": _FakeArr([0.0] * p + w)})()

    def _fake_linprog(
        c: Any, A_ub: Any, b_ub: Any, A_eq: Any, b_eq: Any, bounds: tuple[float, float], method: str
    ) -> _FakeRes:
        del c, A_ub, A_eq, b_eq, method
        q = float(bounds[1])
        p = len(b_ub) // 2
        alpha_seen = float(b_ub[0])
        seen_alphas.append((q, alpha_seen))
        w = [max(0.0, 0.5 - 0.001 * alpha_seen)] * p
        return _FakeRes(p, 1.0 + q, w)

    class _FakeHGB:
        def __init__(self, **_: Any) -> None:
            pass

        def fit(self, x: _FakeArr, y: Any) -> _FakeHGB:
            del x, y
            return self

        def predict(self, x: _FakeArr) -> list[float]:
            return [0.2 * float(row[0]) for row in x]

        def predict_proba(self, x: _FakeArr) -> _FakeArr:
            return _FakeArr([
                [0.5, 1.0 / (1.0 + math.exp(max(-50.0, min(50.0, -0.2 * float(row[0])))))]
                for row in x
            ])

    class _FakeLR:
        def __init__(self, **_: Any) -> None:
            pass

        def fit(self, x: _FakeArr, y: Any) -> _FakeLR:
            del x, y
            return self

        def predict_proba(self, x: _FakeArr) -> _FakeArr:
            return _FakeArr([
                [0.5, 1.0 / (1.0 + math.exp(max(-50.0, min(50.0, -0.3 * float(row[0])))))]
                for row in x
            ])

    x_tr = _FakeArr([[float((i + j) % 13) for j in range(3)] for i in range(700)])
    x_te = _FakeArr([[float((i + j) % 7) for j in range(3)] for i in range(20)])
    y_tr = _FakeArr([0.1 * float(i % 13) for i in range(700)])
    s_tr = _FakeArr([1.5] * 700)
    s_te = _FakeArr([1.5] * 20)

    for q in (0.05, 0.95):
        seen_alphas.clear()
        meta: dict[str, Any] = {}
        out = WF_MOD._fit_predict_quantile_fold(
            x_tr, x_te, x_tr[:, :2], x_te[:, :2], y_tr, s_tr, s_te,
            q, 20, np, _fake_linprog, _FakeHGB, min_obs=504, fold_meta=meta,
        )
        assert not meta["m1_constant"]
        assert max(out["m1"]) - min(out["m1"]) > 1e-4
        s_q = math.sqrt(q * (1.0 - q))
        exp_a = [m * s_q for m in WF_MOD.ALPHA_MULTS]
        assert abs(float(meta["best_alpha"]) - exp_a[0]) < 1e-12 or meta["best_alpha"] in exp_a

        x_te_mut = _FakeArr([x_te[0]] + [[9e6] * 3 for _ in range(19)])
        out_mut = WF_MOD._fit_predict_quantile_fold(
            x_tr, x_te_mut, x_tr[:, :2], x_te_mut[:, :2], y_tr, s_tr, s_te,
            q, 20, np, _fake_linprog, _FakeHGB, min_obs=504,
        )
        for k in ("b1", "b2", "b3", "m1", "m2"):
            assert out[k][0] == out_mut[k][0]

    y_bin = _FakeArr([1 if i % 3 == 0 else 0 for i in range(700)])
    ev = WF_MOD._fit_predict_event_fold(
        x_tr, x_te, x_tr[:, :1], x_te[:, :1], y_bin, 20, False,
        np, _FakeLR, _FakeHGB, min_obs=504,
    )
    x_te_mut_e = _FakeArr([x_te[0]] + [[-9e6] * 3 for _ in range(19)])
    ev_mut = WF_MOD._fit_predict_event_fold(
        x_tr, x_te_mut_e, x_tr[:, :1], x_te_mut_e[:, :1], y_bin, 20, False,
        np, _FakeLR, _FakeHGB, min_obs=504,
    )
    for k in ("b1", "b2", "m1", "m2"):
        assert ev[k][0] == ev_mut[k][0]
    z_tr1, z_te1 = WF_MOD._fit_transform_causal(x_tr, x_te, np, min_obs=504)
    z_tr2, z_te2 = WF_MOD._fit_transform_causal(x_tr, x_te_mut_e, np, min_obs=504)
    assert z_tr1._data == z_tr2._data
    assert z_te1[0] == z_te2[0]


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

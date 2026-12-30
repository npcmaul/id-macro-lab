"""S1.2 strictly expanding embargoed walk-forward backtest and kill gate.

Executes on Google Colab CPU via:
    bash scripts/run_on_colab.sh scripts/run_walkforward_eval.py --payload-hex "$HEX"

Emits:
  - data/processed/walkforward_oos_predictions.csv
  - data/processed/walkforward_summary.json
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import importlib
import io
import json
import lzma
import math
import os
import re
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any

CUTOFF_DATE = "2025-12-31"
PACK_RELS = (
    "data/processed/daily_causal_features_2000_2025.csv",
    "data/processed/monthly_emp_features_2000_2025.csv",
    "data/processed/s11_data_summary.json",
    "data/raw/usdidr_d.csv",
    "data/raw/id_reserves_m.csv",
)
OUT_PRED = "data/processed/walkforward_oos_predictions.csv"
OUT_SUMMARY = "data/processed/walkforward_summary.json"
OUT_KEY_MAP = {OUT_PRED: "PREDICTIONS", OUT_SUMMARY: "SUMMARY"}
SHA256_RE = re.compile(r"OUT_SHA256_([A-Z0-9_]+)=([0-9a-f]{64})")
SEED = 42
EWMA_LAMBDA = 0.94
ALPHA_MULTS = (0.005, 0.02, 0.06, 0.15)
MIN_OBS_DAILY = 504
MIN_OBS_MONTHLY = 24
CS = (0.01, 0.1, 1.0)
SUBPERIODS = (
    ("P1", "0000-01-01", "2015-12-31"),
    ("P2", "2016-01-01", "2020-12-31"),
    ("P3", "2021-01-01", "2025-12-31"),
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
EMP_FEATURES = (
    "d_usdidr_m", "d_usdidr_lag1", "d_reserves_lag1", "emp_lag1", "emp_lag2",
    "id_cpi_yoy_lag1", "vix_m_avg", "us10y_m_end", "id_us_spread_m_end",
)
TASKS: tuple[dict[str, Any], ...] = (
    {"id": "fx_q90_20d", "kind": "q", "asset": "fx", "y": "y_fx_20d", "h": 20, "q": 0.90},
    {"id": "fx_q95_20d", "kind": "q", "asset": "fx", "y": "y_fx_20d", "h": 20, "q": 0.95},
    {"id": "fx_q90_60d", "kind": "q", "asset": "fx", "y": "y_fx_60d", "h": 60, "q": 0.90},
    {"id": "fx_q95_60d", "kind": "q", "asset": "fx", "y": "y_fx_60d", "h": 60, "q": 0.95},
    {"id": "fx_prob_20d_gt3", "kind": "e", "asset": "fx", "y": "y_fx_20d_gt3", "h": 20},
    {"id": "fx_prob_60d_gt5", "kind": "e", "asset": "fx", "y": "y_fx_60d_gt5", "h": 60},
    {"id": "ihsg_q10_20d", "kind": "q", "asset": "ihsg", "y": "y_ihsg_dd_20d", "h": 20, "q": 0.10},
    {"id": "ihsg_q05_20d", "kind": "q", "asset": "ihsg", "y": "y_ihsg_dd_20d", "h": 20, "q": 0.05},
    {"id": "ihsg_q10_60d", "kind": "q", "asset": "ihsg", "y": "y_ihsg_dd_60d", "h": 60, "q": 0.10},
    {"id": "ihsg_q05_60d", "kind": "q", "asset": "ihsg", "y": "y_ihsg_dd_60d", "h": 60, "q": 0.05},
    {"id": "ihsg_prob_20d_lt_m5", "kind": "e", "asset": "ihsg",
     "y": "y_ihsg_dd_20d_lt_m5", "h": 20},
    {"id": "ihsg_prob_60d_lt_m10", "kind": "e", "asset": "ihsg",
     "y": "y_ihsg_dd_60d_lt_m10", "h": 60},
    {"id": "emp_prob_next_gt_q85", "kind": "e", "asset": "emp", "y": "y_emp_next_gt_q85", "h": 1},
    {"id": "emp_prob_common1999_sensitivity", "kind": "e", "asset": "emp_s99",
     "y": "y_emp_next_gt_q85", "h": 1, "is_sensitivity": True},
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _parse_float(raw: str | None) -> float | None:
    if raw is None or not raw.strip():
        return None
    val = float(raw)
    return val if math.isfinite(val) else None


def _load_csv_rows(path: Path, key_col: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8", newline="") as fh:
        for raw in csv.DictReader(fh):
            rec: dict[str, Any] = {key_col: (raw.get(key_col) or "").strip()}
            for k, v in raw.items():
                if k != key_col:
                    rec[k] = _parse_float(v)
            rows.append(rec)
    rows.sort(key=lambda r: str(r[key_col]))
    return rows


def prepare_ihsg_lagged_fx(daily_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Shift all fx_* features down by 1 row on the full sorted daily calendar spine."""
    ordered = sorted(daily_rows, key=lambda r: str(r["date"]))
    out: list[dict[str, Any]] = []
    for i, row in enumerate(ordered):
        rec = dict(row)
        for col in FX_COLS_TO_LAG:
            if col in rec:
                rec[col] = ordered[i - 1].get(col) if i > 0 else None
        out.append(rec)
    return out


def walkforward_folds(
    n_rows: int, min_train: int, embargo: int, refit_every: int
) -> list[tuple[list[int], list[int]]]:
    """Generate expanding walk-forward (train_idx, test_idx) pairs with strict embargo."""
    folds: list[tuple[list[int], list[int]]] = []
    test_start = min_train + embargo - 1
    while test_start < n_rows:
        train_end_excl = test_start - embargo + 1
        test_end_excl = min(test_start + refit_every, n_rows)
        folds.append((list(range(train_end_excl)), list(range(test_start, test_end_excl))))
        test_start = test_end_excl
    return folds


def _quantile(vals: list[float], q: float) -> float:
    s = sorted(vals)
    pos = q * (len(s) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (pos - lo) * (s[hi] - s[lo])


def ewma_daily_vol(closes: list[float], lam: float = EWMA_LAMBDA) -> list[float]:
    """Strictly causal recursive EWMA daily volatility (pct units)."""
    if not closes:
        return []
    if len(closes) == 1:
        return [0.0]
    lr1 = math.log(closes[1] / closes[0]) * 100.0
    var = lr1 * lr1
    out = [0.0, math.sqrt(var)]
    for i in range(2, len(closes)):
        lr = math.log(closes[i] / closes[i - 1]) * 100.0
        var = lam * var + (1.0 - lam) * (lr * lr)
        out.append(math.sqrt(var))
    return out


def pinball_loss(y_true: list[float], y_pred: list[float], q: float) -> float:
    """Mean pinball loss at quantile q."""
    total = 0.0
    for yt, yp in zip(y_true, y_pred, strict=True):
        diff = yt - yp
        total += max(q * diff, (q - 1.0) * diff)
    return total / len(y_true)


def coverage_error(y_true: list[float], y_pred: list[float], q: float) -> tuple[float, float]:
    """Return (observed_tail_rate, |observed - nominal_tail|)."""
    if q >= 0.5:
        obs = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt > yp) / len(y_true)
        nom = 1.0 - q
    else:
        obs = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt < yp) / len(y_true)
        nom = q
    return obs, abs(obs - nom)


def brier_score(y_true: list[float], y_prob: list[float]) -> float:
    """Mean squared probability error."""
    return sum((yp - yt) ** 2 for yt, yp in zip(y_true, y_prob, strict=True)) / len(y_true)


def auroc_score(y_true: list[float], y_prob: list[float]) -> float | None:
    """Exact tie-aware Mann-Whitney AUROC."""
    n_pos = sum(1 for y in y_true if y >= 0.5)
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        return None
    pairs = sorted(zip(y_prob, y_true, strict=True), key=lambda p: p[0])
    rank_sum = 0.0
    i = 0
    while i < len(pairs):
        j = i + 1
        while j < len(pairs) and pairs[j][0] == pairs[i][0]:
            j += 1
        avg_rank = 0.5 * (i + 1 + j)
        rank_sum += sum(avg_rank for k in range(i, j) if pairs[k][1] >= 0.5)
        i = j
    return (rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def ece_score(y_true: list[float], y_prob: list[float], n_bins: int = 10) -> float:
    """Equal-width Expected Calibration Error over [0, 1]."""
    n = len(y_true)
    buckets: list[list[tuple[float, float]]] = [[] for _ in range(n_bins)]
    for yt, yp in zip(y_true, y_prob, strict=True):
        clipped = min(max(yp, 0.0), 1.0)
        idx = min(int(clipped * n_bins), n_bins - 1)
        buckets[idx].append((yt, clipped))
    err = 0.0
    for b in buckets:
        if b:
            mean_y = sum(yt for yt, _ in b) / len(b)
            mean_p = sum(yp for _, yp in b) / len(b)
            err += (len(b) / n) * abs(mean_p - mean_y)
    return err


def _skill(cand: float, base: float) -> float:
    return 0.0 if base <= 0.0 else 1.0 - (cand / base)


def classify_quantile_verdict(
    best_skill_vs_bl: float,
    sub_skills_vs_bl: list[float],
    cov_err: float,
    best_cand_skill_vs_b1: float,
    best_bl_skill_vs_b1: float,
    best_bl_cov_err: float,
) -> str:
    """Pre-registered anti-delusion verdict for quantile targets (Amendment A2.3)."""
    if (
        best_skill_vs_bl >= 0.02
        and sum(1 for s in sub_skills_vs_bl if s >= 0.0) >= 2
        and cov_err <= 0.03
    ):
        return "PASS"
    if best_cand_skill_vs_b1 > 0.0 or (
        best_bl_skill_vs_b1 >= 0.02 and best_bl_cov_err <= 0.03
    ):
        return "DEMOTE_TO_MONITOR"
    return "KILL"


def classify_event_verdict(
    best_bss_vs_bl: float,
    sub_bss_vs_bl: list[float],
    ece: float,
    cand_auroc: float | None,
    best_cand_bss_vs_b1: float,
    best_bl_bss_vs_b1: float,
    b2_auroc: float | None,
) -> str:
    """Pre-registered anti-delusion verdict for event probability targets (Amendment A2.3)."""
    au = cand_auroc or 0.0
    b2_au = b2_auroc or 0.0
    if (
        best_bss_vs_bl >= 0.02
        and sum(1 for s in sub_bss_vs_bl if s >= 0.0) >= 2
        and ece <= 0.05
        and au >= 0.60
    ):
        return "PASS"
    if (
        (best_cand_bss_vs_b1 > 0.0 and au >= 0.55)
        or au >= 0.65
        or (best_bl_bss_vs_b1 >= 0.02 and b2_au >= 0.55)
        or b2_au >= 0.65
    ):
        return "DEMOTE_TO_MONITOR"
    return "KILL"


def _add_months(ym: str, k: int) -> str:
    y, m = int(ym[:4]), int(ym[5:7]) + k
    y += (m - 1) // 12
    return f"{y:04d}-{((m - 1) % 12) + 1:02d}-01"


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


def build_common1999_emp_rows(
    usdidr_path: Path, reserves_path: Path, monthly_rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Rebuild monthly EMP causally from 1999-01 common start (Tier 2 sensitivity)."""
    fx_m: dict[str, float] = {}
    with usdidr_path.open(encoding="utf-8", newline="") as fh:
        for d, v in sorted((r[0], float(r[1])) for r in list(csv.reader(fh))[1:] if r[1].strip()):
            if "1999-01-01" <= d <= CUTOFF_DATE:
                fx_m[d[:7]] = v
    res_m: dict[str, float] = {}
    with reserves_path.open(encoding="utf-8", newline="") as fh:
        for d, v in sorted((r[0], float(r[1])) for r in list(csv.reader(fh))[1:] if r[1].strip()):
            if "1999-01-01" <= d <= CUTOFF_DATE:
                res_m[d[:7]] = v
    months: list[str] = []
    cur = "1999-01-01"
    while cur <= "2025-12-01":
        months.append(cur)
        cur = _add_months(cur[:7], 1)
    fx_l = [fx_m.get(m[:7]) for m in months]
    res_l = [res_m.get(m[:7]) for m in months]
    d_fx: list[float | None] = []
    d_res: list[float | None] = []
    for i in range(len(months)):
        f_cur, f_prv = fx_l[i], (fx_l[i - 1] if i > 0 else None)
        d_fx.append(
            math.log(f_cur / f_prv) * 100.0
            if f_cur is not None and f_prv is not None and f_cur > 0.0 and f_prv > 0.0
            else None
        )
        r_cur, r_prv = res_l[i], (res_l[i - 1] if i > 0 else None)
        d_res.append(
            math.log(r_cur / r_prv) * 100.0
            if r_cur is not None and r_prv is not None and r_cur > 0.0 and r_prv > 0.0
            else None
        )
    z_fx = _expanding_z_prev(d_fx, 12)
    z_res = _expanding_z_prev(d_res, 12)
    emp: list[float | None] = [
        a - b if a is not None and b is not None else None for a, b in zip(z_fx, z_res, strict=True)
    ]
    q85: list[float | None] = []
    hist: list[float] = []
    for e_val in emp:
        if e_val is not None:
            hist.append(e_val)
        q85.append(_quantile(hist, 0.85) if len(hist) >= 24 else None)
    aux = {str(r["month"]): r for r in monthly_rows}
    out: list[dict[str, Any]] = []
    for i, m in enumerate(months):
        if m < "2000-01-01":
            continue
        nxt = emp[i + 1] if i + 1 < len(months) else None
        q_i = q85[i]
        y_nxt = (1.0 if nxt > q_i else 0.0) if nxt is not None and q_i is not None else None
        a = aux.get(m, {})
        out.append({
            "month": m, "d_usdidr_m": d_fx[i], "d_usdidr_lag1": d_fx[i - 1] if i >= 1 else None,
            "d_reserves_lag1": d_res[i - 1] if i >= 1 else None,
            "emp_lag1": emp[i - 1] if i >= 1 else None, "emp_lag2": emp[i - 2] if i >= 2 else None,
            "id_cpi_yoy_lag1": a.get("id_cpi_yoy_lag1"), "vix_m_avg": a.get("vix_m_avg"),
            "us10y_m_end": a.get("us10y_m_end"), "id_us_spread_m_end": a.get("id_us_spread_m_end"),
            "y_emp_next_gt_q85": y_nxt,
        })
    return out


def _build_matrix(rows: list[dict[str, Any]], cols: Sequence[str], np: Any) -> Any:
    return np.array(
        [[math.nan if r.get(c) is None else float(r[c]) for c in cols] for r in rows],
        dtype=np.float64,
    )


def _eligible_col_mask(x_ref: Any, min_obs: int, np: Any) -> Any:
    """Boolean mask of columns with >= min_obs finite rows and observed std > 1e-12."""
    n_cols = int(x_ref.shape[1])
    mask = np.zeros(n_cols, dtype=bool)
    for j in range(n_cols):
        col = x_ref[:, j]
        fin = np.isfinite(col)
        if int(fin.sum()) < min_obs:
            continue
        if float(np.nanstd(col[fin])) > 1e-12:
            mask[j] = True
    return mask


def _fit_transform_causal(
    x_tr: Any,
    x_te: Any,
    np: Any,
    min_obs: int = 1,
    keep_mask: Any = None,
) -> tuple[Any, Any]:
    """Standardize using finite observed training rows only, then fill non-finite with 0.0."""
    if int(x_tr.shape[1]) == 0:
        return np.zeros((x_tr.shape[0], 0), dtype=np.float64), np.zeros(
            (x_te.shape[0], 0), dtype=np.float64
        )
    mask = _eligible_col_mask(x_tr, min_obs, np) if keep_mask is None else np.asarray(
        keep_mask, dtype=bool
    )
    keep_idx = np.where(mask)[0]
    if keep_idx.size == 0:
        return np.zeros((x_tr.shape[0], 0), dtype=np.float64), np.zeros(
            (x_te.shape[0], 0), dtype=np.float64
        )
    cols_tr: list[Any] = []
    cols_te: list[Any] = []
    for j in keep_idx:
        col_tr = x_tr[:, j]
        fin_tr = np.isfinite(col_tr)
        if int(fin_tr.sum()) < min_obs:
            continue
        obs = col_tr[fin_tr]
        mu = float(np.nanmean(obs))
        sd = float(np.nanstd(obs))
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
        return np.zeros((x_tr.shape[0], 0), dtype=np.float64), np.zeros(
            (x_te.shape[0], 0), dtype=np.float64
        )
    return np.column_stack(cols_tr), np.column_stack(cols_te)


def _fit_predict_qr_dual_coef(
    x_tr: Any, y_tr: Any, x_te: Any, q: float, alpha: float, np: Any, linprog_fn: Any
) -> tuple[list[float], Any]:
    """Exact L1-regularized quantile regression via Koenker dual LP returning (preds, w)."""
    n, p = x_tr.shape
    a_eq = np.ones((1, n), dtype=np.float64)
    a_ub = np.vstack((x_tr.T, -x_tr.T))
    b_ub = np.full(2 * p, float(n) * alpha, dtype=np.float64)
    res = linprog_fn(
        c=-y_tr,
        A_ub=a_ub,
        b_ub=b_ub,
        A_eq=a_eq,
        b_eq=np.zeros(1, dtype=np.float64),
        bounds=(q - 1.0, q),
        method="highs",
    )
    if not res.success or res.eqlin.marginals is None or res.ineqlin.marginals is None:
        raise RuntimeError(f"Dual quantile LP failed: {res.message}")
    b = float(-res.eqlin.marginals[0])
    m = res.ineqlin.marginals
    w = m[p:] - m[:p]
    return [float(v) for v in (x_te @ w + b)], w


def _fit_predict_qr_dual(
    x_tr: Any, y_tr: Any, x_te: Any, q: float, alpha: float, np: Any, linprog_fn: Any
) -> list[float]:
    """Exact L1-regularized quantile regression via Koenker dual LP (61 rows vs 5k+ primal)."""
    preds, _ = _fit_predict_qr_dual_coef(x_tr, y_tr, x_te, q, alpha, np, linprog_fn)
    return preds


def _fit_predict_quantile_fold(
    x_full_tr: Any, x_full_te: Any, x_har_tr: Any, x_har_te: Any,
    y_tr: Any, scales_tr: Any, scales_te: Any, q: float, embargo: int,
    np: Any, linprog_fn: Any, hgb_cls: Any,
    min_obs: int = MIN_OBS_DAILY,
    fold_meta: dict[str, Any] | None = None,
) -> dict[str, list[float]]:
    n_tr, n_te = len(y_tr), x_full_te.shape[0]
    b1_val = _quantile([float(v) for v in y_tr], q)
    b1_p = [b1_val] * n_te

    valid_s = scales_tr > 1e-12
    z_tr = [float(y_tr[i] / scales_tr[i]) for i in range(n_tr) if valid_s[i]]
    c_q = _quantile(z_tr, q) if z_tr else b1_val
    b2_p = [c_q * float(s) if s > 1e-12 else b1_val for s in scales_te]

    xh_tr, xh_te = _fit_transform_causal(x_har_tr, x_har_te, np, min_obs=1)
    if xh_tr.shape[1] > 0:
        b3_p = _fit_predict_qr_dual(xh_tr, y_tr, xh_te, q, 1e-4, np, linprog_fn)
    else:
        b3_p = list(b1_p)

    val_start = int(0.8 * n_tr)
    in_end = max(10, val_start - embargo)
    use_inner = val_start < n_tr and in_end >= 20
    keep_mask = _eligible_col_mask(x_full_tr[:in_end], min_obs, np) if use_inner else None
    xf_tr, xf_te = _fit_transform_causal(
        x_full_tr, x_full_te, np, min_obs=min_obs, keep_mask=keep_mask
    )
    m1_constant = True
    s_q = math.sqrt(q * (1.0 - q))
    alphas = tuple(mult * s_q for mult in ALPHA_MULTS)
    best_a = alphas[1]
    if xf_tr.shape[1] > 0:
        if use_inner:
            xi_tr, xi_va = _fit_transform_causal(
                x_full_tr[:in_end], x_full_tr[val_start:], np,
                min_obs=min_obs, keep_mask=keep_mask,
            )
            if xi_tr.shape[1] > 0:
                best_l = math.inf
                yv = [float(v) for v in y_tr[val_start:]]
                for a in alphas:
                    pv = _fit_predict_qr_dual(xi_tr, y_tr[:in_end], xi_va, q, a, np, linprog_fn)
                    lv = pinball_loss(yv, pv, q)
                    if lv < best_l:
                        best_l, best_a = lv, a
        m1_p, m1_w = _fit_predict_qr_dual_coef(xf_tr, y_tr, xf_te, q, best_a, np, linprog_fn)
        m1_constant = bool(float(np.max(np.abs(m1_w))) <= 1e-10)
        m2_m = hgb_cls(
            loss="quantile", quantile=q, max_depth=3, min_samples_leaf=50,
            learning_rate=0.05, max_iter=100, l2_regularization=1.0,
            early_stopping=False, random_state=SEED,
        ).fit(xf_tr, y_tr)
        m2_p = [float(v) for v in m2_m.predict(xf_te)]
    else:
        m1_p, m2_p = list(b1_p), list(b1_p)
    if fold_meta is not None:
        fold_meta["m1_constant"] = m1_constant
        fold_meta["best_alpha"] = best_a
        fold_meta["n_features"] = int(xf_tr.shape[1])
    return {"b1": b1_p, "b2": b2_p, "b3": b3_p, "m1": m1_p, "m2": m2_p}


def _fit_predict_event_fold(
    x_full_tr: Any, x_full_te: Any, x_own_tr: Any, x_own_te: Any,
    y_tr: Any, embargo: int, is_monthly: bool, np: Any, lr_cls: Any, hgb_cls: Any,
    min_obs: int | None = None,
) -> dict[str, list[float]]:
    n_tr, n_te = len(y_tr), x_full_te.shape[0]
    base_rate = float(y_tr.mean())
    b1_p = [base_rate] * n_te
    if len(set(int(v) for v in y_tr)) < 2:
        return {"b1": b1_p, "b2": list(b1_p), "m1": list(b1_p), "m2": list(b1_p)}

    xo_tr, xo_te = _fit_transform_causal(x_own_tr, x_own_te, np, min_obs=1)
    if xo_tr.shape[1] > 0:
        b2_m = lr_cls(C=1.0, solver="lbfgs", max_iter=500, random_state=SEED).fit(xo_tr, y_tr)
        b2_p = [float(v) for v in b2_m.predict_proba(xo_te)[:, 1]]
    else:
        b2_p = list(b1_p)

    eff_min_obs = (MIN_OBS_MONTHLY if is_monthly else MIN_OBS_DAILY) if min_obs is None else min_obs
    val_start = int(0.8 * n_tr)
    in_end = max(10, val_start - embargo)
    use_inner = val_start < n_tr and in_end >= 20 and len(set(int(v) for v in y_tr[:in_end])) == 2
    keep_mask = _eligible_col_mask(x_full_tr[:in_end], eff_min_obs, np) if use_inner else None
    xf_tr, xf_te = _fit_transform_causal(
        x_full_tr, x_full_te, np, min_obs=eff_min_obs, keep_mask=keep_mask
    )
    if xf_tr.shape[1] > 0:
        best_c = CS[1]
        if use_inner:
            xi_tr, xi_va = _fit_transform_causal(
                x_full_tr[:in_end], x_full_tr[val_start:], np,
                min_obs=eff_min_obs, keep_mask=keep_mask,
            )
            if xi_tr.shape[1] > 0:
                best_b = math.inf
                yv = [float(v) for v in y_tr[val_start:]]
                for c in CS:
                    mdl = lr_cls(C=c, solver="lbfgs", max_iter=500, random_state=SEED).fit(
                        xi_tr, y_tr[:in_end]
                    )
                    pv = [float(v) for v in mdl.predict_proba(xi_va)[:, 1]]
                    bv = brier_score(yv, pv)
                    if bv < best_b:
                        best_b, best_c = bv, c
        m1_m = lr_cls(C=best_c, solver="lbfgs", max_iter=500, random_state=SEED).fit(xf_tr, y_tr)
        m1_p = [float(v) for v in m1_m.predict_proba(xf_te)[:, 1]]
        m2_m = hgb_cls(
            max_depth=2 if is_monthly else 3, min_samples_leaf=15 if is_monthly else 50,
            learning_rate=0.05, max_iter=100, l2_regularization=1.0,
            early_stopping=False, random_state=SEED,
        ).fit(xf_tr, y_tr)
        m2_p = [float(v) for v in m2_m.predict_proba(xf_te)[:, 1]]
    else:
        m1_p, m2_p = list(b1_p), list(b1_p)
    return {"b1": b1_p, "b2": b2_p, "m1": m1_p, "m2": m2_p}


def _evaluate_task(
    spec: dict[str, Any], rows: list[dict[str, Any]], pred_log: list[dict[str, Any]],
    np: Any, linprog_fn: Any, lr_cls: Any, hgb_r_cls: Any, hgb_c_cls: Any,
) -> dict[str, Any]:
    asset = str(spec["asset"])
    is_m = asset in ("emp", "emp_s99")
    date_col = "month" if is_m else "date"
    y_col = str(spec["y"])
    valid = [r for r in rows if r.get(y_col) is not None]
    min_tr, embargo, refit = (60, 2, 1) if is_m else (1260, int(spec["h"]), 63)
    min_obs = MIN_OBS_MONTHLY if is_m else MIN_OBS_DAILY
    folds = walkforward_folds(len(valid), min_tr, embargo, refit)
    fcols = EMP_FEATURES if is_m else DAILY_FEATURES
    if asset == "fx":
        har_cols: tuple[str, ...] = ("fx_rv_5d", "fx_rv_20d", "fx_rv_60d")
        own_cols: tuple[str, ...] = ("fx_rv_20d",)
        close_col = "usdidr_close"
    elif asset == "ihsg":
        har_cols = ("ihsg_rv_5d", "ihsg_rv_20d", "ihsg_rv_60d")
        own_cols = ("ihsg_rv_20d",)
        close_col = "ihsg_close"
    else:
        har_cols = ()
        own_cols = ("emp_lag1", "d_usdidr_m")
        close_col = ""

    x_full = _build_matrix(valid, fcols, np)
    x_har = _build_matrix(valid, har_cols, np) if har_cols else np.zeros((len(valid), 0))
    x_own = _build_matrix(valid, own_cols, np)
    y_all = np.array([float(r[y_col]) for r in valid], dtype=np.float64)
    scales = (
        np.array([v * math.sqrt(int(spec["h"])) for v in ewma_daily_vol(
            [float(r[close_col]) for r in valid]
        )], dtype=np.float64)
        if not is_m and spec["kind"] == "q" else np.zeros(len(valid))
    )

    recs: list[dict[str, Any]] = []
    step = 25 if is_m else 1
    m1_const_folds = 0
    for fi, (tr_idx, te_idx) in enumerate(folds):
        if spec["kind"] == "q":
            meta: dict[str, Any] = {}
            p = _fit_predict_quantile_fold(
                x_full[tr_idx], x_full[te_idx], x_har[tr_idx], x_har[te_idx],
                y_all[tr_idx], scales[tr_idx], scales[te_idx], float(spec["q"]), embargo,
                np, linprog_fn, hgb_r_cls, min_obs=min_obs, fold_meta=meta,
            )
            if meta.get("m1_constant", False):
                m1_const_folds += 1
            for k, i in enumerate(te_idx):
                recs.append({"task": spec["id"], "date": valid[i][date_col], "y_true": y_all[i],
                             "b1": p["b1"][k], "b2": p["b2"][k], "b3": p["b3"][k],
                             "m1": p["m1"][k], "m2": p["m2"][k]})
        else:
            p = _fit_predict_event_fold(
                x_full[tr_idx], x_full[te_idx], x_own[tr_idx], x_own[te_idx],
                y_all[tr_idx].astype(int), embargo, is_m, np, lr_cls, hgb_c_cls,
                min_obs=min_obs,
            )
            for k, i in enumerate(te_idx):
                recs.append({"task": spec["id"], "date": valid[i][date_col], "y_true": y_all[i],
                             "b1": p["b1"][k], "b2": p["b2"][k], "b3": None,
                             "m1": p["m1"][k], "m2": p["m2"][k]})
        if fi == 0 or (fi + 1) % step == 0 or fi + 1 == len(folds):
            print(f"FOLD {spec['id']} {fi + 1}/{len(folds)}", flush=True)
    pred_log.extend(recs)
    return _summarize_task(spec, recs, n_folds=len(folds), m1_constant_folds=m1_const_folds)


def _summarize_task(
    spec: dict[str, Any],
    recs: list[dict[str, Any]],
    n_folds: int = 0,
    m1_constant_folds: int = 0,
) -> dict[str, Any]:
    y_t = [float(r["y_true"]) for r in recs]
    dates = [str(r["date"]) for r in recs]
    base_info: dict[str, Any] = {
        "horizon": int(spec["h"]),
        "is_sensitivity": bool(spec.get("is_sensitivity", False)),
        "kind": str(spec["kind"]),
        "n_folds": n_folds,
        "n_oos": len(recs),
        "oos_span": [dates[0], dates[-1]],
    }
    if spec["kind"] == "q":
        q = float(spec["q"])
        mnames = ("b1", "b2", "b3", "m1", "m2")
        losses = {m: pinball_loss(y_t, [float(r[m]) for r in recs], q) for m in mnames}
        covs = {m: coverage_error(y_t, [float(r[m]) for r in recs], q) for m in mnames}
        best_bl = min(("b1", "b2", "b3"), key=lambda m: losses[m])
        best_cand = min(("m1", "m2"), key=lambda m: losses[m])
        subs: dict[str, Any] = {}
        sub_skills: list[float] = []
        for pid, d_lo, d_hi in SUBPERIODS:
            seg = [r for r in recs if d_lo <= str(r["date"]) <= d_hi]
            if not seg:
                continue
            ys = [float(r["y_true"]) for r in seg]
            sl = {m: pinball_loss(ys, [float(r[m]) for r in seg], q) for m in mnames}
            sk = _skill(sl[best_cand], sl[best_bl])
            sub_skills.append(sk)
            subs[pid] = {"n": len(seg), "pinball": {m: round(sl[m], 6) for m in mnames},
                         "skill_vs_best_bl": round(sk, 6)}
        sk_best = _skill(losses[best_cand], losses[best_bl])
        sk_cand_b1 = _skill(losses[best_cand], losses["b1"])
        sk_bl_b1 = _skill(losses[best_bl], losses["b1"])
        verdict = classify_quantile_verdict(
            sk_best, sub_skills, covs[best_cand][1], sk_cand_b1, sk_bl_b1, covs[best_bl][1]
        )
        return {
            **base_info, "best_baseline": best_bl, "best_baseline_skill_vs_b1": round(sk_bl_b1, 6),
            "best_candidate": best_cand, "best_candidate_skill_vs_b1": round(sk_cand_b1, 6),
            "best_candidate_skill_vs_best_bl": round(sk_best, 6),
            "coverage_error": {m: round(covs[m][1], 6) for m in mnames},
            "m1_constant_folds": m1_constant_folds,
            "observed_tail_rate": {m: round(covs[m][0], 6) for m in mnames},
            "pinball": {m: round(losses[m], 6) for m in mnames}, "quantile": q,
            "subperiods": subs, "verdict": verdict,
        }
    mnames_e = ("b1", "b2", "m1", "m2")
    briers = {m: brier_score(y_t, [float(r[m]) for r in recs]) for m in mnames_e}
    aurocs = {m: auroc_score(y_t, [float(r[m]) for r in recs]) for m in mnames_e}
    eces = {m: ece_score(y_t, [float(r[m]) for r in recs]) for m in mnames_e}
    best_bl_e = min(("b1", "b2"), key=lambda m: briers[m])
    best_cand_e = min(("m1", "m2"), key=lambda m: briers[m])
    subs_e: dict[str, Any] = {}
    sub_bss: list[float] = []
    for pid, d_lo, d_hi in SUBPERIODS:
        seg = [r for r in recs if d_lo <= str(r["date"]) <= d_hi]
        if not seg:
            continue
        ys = [float(r["y_true"]) for r in seg]
        sb = {m: brier_score(ys, [float(r[m]) for r in seg]) for m in mnames_e}
        sk = _skill(sb[best_cand_e], sb[best_bl_e])
        sub_bss.append(sk)
        subs_e[pid] = {"n": len(seg), "brier": {m: round(sb[m], 6) for m in mnames_e},
                       "bss_vs_best_bl": round(sk, 6)}
    bss_best = _skill(briers[best_cand_e], briers[best_bl_e])
    bss_cand_b1 = _skill(briers[best_cand_e], briers["b1"])
    bss_bl_b1 = _skill(briers[best_bl_e], briers["b1"])
    verdict_e = classify_event_verdict(
        bss_best, sub_bss, eces[best_cand_e], aurocs[best_cand_e],
        bss_cand_b1, bss_bl_b1, aurocs["b2"],
    )
    return {
        **base_info, "auroc": {m: None if aurocs[m] is None else round(aurocs[m] or 0.0, 6)
                               for m in mnames_e},
        "base_rate": round(sum(y_t) / len(y_t), 6), "best_baseline": best_bl_e,
        "best_baseline_bss_vs_b1": round(bss_bl_b1, 6), "best_candidate": best_cand_e,
        "best_candidate_bss_vs_b1": round(bss_cand_b1, 6),
        "best_candidate_bss_vs_best_bl": round(bss_best, 6),
        "brier": {m: round(briers[m], 6) for m in mnames_e},
        "ece": {m: round(eces[m], 6) for m in mnames_e},
        "events": int(sum(y_t)), "subperiods": subs_e, "verdict": verdict_e,
    }


def _preds_to_csv_bytes(rows: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    buf.write("task,date,y_true,b1,b2,b3,m1,m2\n")
    for r in sorted(rows, key=lambda x: (str(x["task"]), str(x["date"]))):
        vals = [str(r["task"]), str(r["date"])]
        for k in ("y_true", "b1", "b2", "b3", "m1", "m2"):
            v = r.get(k)
            vals.append("" if v is None else f"{float(v):.8f}")
        buf.write(",".join(vals) + "\n")
    return buf.getvalue().encode("utf-8")


def pack_payload_hex(root: Path) -> str:
    """Compress <= 2025-12-31 inputs into an ARG_MAX-safe lzma base64 payload."""
    bundle = {r: base64.b64encode((root / r).read_bytes()).decode("ascii") for r in PACK_RELS}
    raw = json.dumps(bundle, sort_keys=True).encode("ascii")
    return "b64:" + base64.b64encode(lzma.compress(raw, preset=9)).decode("ascii")


def _decode_payload(payload: str) -> dict[str, str]:
    text = payload.strip()
    comp = (
        base64.b64decode(text[4:].encode("ascii"))
        if text.startswith("b64:")
        else bytes.fromhex(text)
    )
    return dict(json.loads(lzma.decompress(comp).decode("ascii")))


def _emit_b64(rel: str, data: bytes) -> None:
    b64 = base64.b64encode(data).decode("ascii")
    print(f"===BEGIN_FILE:{rel}===", flush=True)
    for pos in range(0, len(b64), 100):
        print(b64[pos : pos + 100], flush=((pos // 100) + 1) % 140 == 0)
    print(f"===END_FILE:{rel}===", flush=True)


def _run_a2_self_checks(
    np: Any, linprog_fn: Any, qr_cls: Any, lr_cls: Any, hgb_r_cls: Any, hgb_c_cls: Any
) -> dict[str, bool]:
    """Verify dual LP parity, Amendment A2 causal scaling, active M1 path, and no-lookahead."""
    rng = np.random.default_rng(SEED)
    cx = rng.standard_normal((80, 4))
    cy = 1.5 + cx @ np.array([2.0, -1.0, 0.5, 0.0]) + rng.standard_normal(80) * 0.3
    for cq, ca in ((0.10, 1e-2), (0.90, 1e-2)):
        ref_p = qr_cls(quantile=cq, alpha=ca, solver="highs").fit(cx, cy).predict(cx[:10])
        dual_p = np.array(_fit_predict_qr_dual(cx, cy, cx[:10], cq, ca, np, linprog_fn))
        max_d = float(np.max(np.abs(ref_p - dual_p)))
        assert max_d < 1e-6, f"Dual QR parity mismatch q={cq}: max_diff={max_d}"
    print("CHECK dual_qr_parity=PASS", flush=True)

    # A2.1: observed-only mu/sd, min_obs drop, and inner-CV mask parity
    x_sp = np.full((600, 3), math.nan, dtype=np.float64)
    x_sp[:, 0] = rng.normal(10.0, 2.0, size=600)
    x_sp[-500:, 1] = rng.normal(5.0, 1.0, size=500)
    x_sp[-520:, 2] = rng.normal(100.0, 10.0, size=520)
    x_sp_te = np.array([[10.0, -50.0, 110.0], [10.0, -50.0, math.nan]], dtype=np.float64)
    z_tr, z_te = _fit_transform_causal(x_sp, x_sp_te, np, min_obs=MIN_OBS_DAILY)
    assert z_tr.shape == (600, 2) and z_te.shape == (2, 2)
    assert bool(np.all(z_tr[:80, 1] == 0.0)) and float(z_te[1, 1]) == 0.0
    obs2 = x_sp[-520:, 2]
    exp_z = (110.0 - float(np.nanmean(obs2))) / float(np.nanstd(obs2))
    assert abs(float(z_te[0, 1]) - exp_z) < 1e-12
    xm = np.full((30, 2), math.nan, dtype=np.float64)
    xm[-23:, 0] = np.linspace(1.0, 23.0, 23)
    xm[-24:, 1] = np.linspace(1.0, 24.0, 24)
    zm_tr, zm_te = _fit_transform_causal(xm, np.array([[5.0, 12.5]]), np, min_obs=MIN_OBS_MONTHLY)
    assert zm_tr.shape == (30, 1) and abs(float(zm_te[0, 0])) < 1e-12
    x_late = np.full((600, 2), math.nan, dtype=np.float64)
    x_late[:, 0] = rng.normal(0.0, 1.0, size=600)
    x_late[500:, 1] = rng.normal(0.0, 1.0, size=100)
    lmask = _eligible_col_mask(x_late[:450], MIN_OBS_MONTHLY, np)
    assert list(lmask) == [True, False]
    zl_tr, _ = _fit_transform_causal(
        x_late, np.array([[0.5, 99.0]]), np, min_obs=MIN_OBS_MONTHLY, keep_mask=lmask
    )
    assert zl_tr.shape == (600, 1)
    print("CHECK a2_causal_std=PASS", flush=True)

    # A2.2 + counterfactual t > t0 mutation invariance through full folds
    n_tr, n_te, p = 700, 30, 5
    x_tr = rng.standard_normal((n_tr, p))
    x_te = rng.standard_normal((n_te, p))
    beta = np.array([1.8, -1.2, 0.7, 0.0, 0.4])
    y_tr = x_tr @ beta + rng.standard_normal(n_tr) * 0.4
    scales_tr = np.full(n_tr, 1.5)
    scales_te = np.full(n_te, 1.5)
    for q in (0.05, 0.95):
        meta: dict[str, Any] = {}
        out = _fit_predict_quantile_fold(
            x_tr, x_te, x_tr[:, :2], x_te[:, :2], y_tr, scales_tr, scales_te,
            q, 20, np, linprog_fn, hgb_r_cls, min_obs=MIN_OBS_DAILY, fold_meta=meta,
        )
        assert not meta["m1_constant"], f"M1 collapsed to constant at q={q}"
        assert max(out["m1"]) - min(out["m1"]) > 1e-4
        x_te_mut = x_te.copy()
        x_te_mut[1:, :] = 9e6
        out_mut = _fit_predict_quantile_fold(
            x_tr, x_te_mut, x_tr[:, :2], x_te_mut[:, :2], y_tr, scales_tr, scales_te,
            q, 20, np, linprog_fn, hgb_r_cls, min_obs=MIN_OBS_DAILY,
        )
        for k in ("b1", "b2", "b3", "m1", "m2"):
            assert out[k][0] == out_mut[k][0]
    y_bin = (x_tr @ beta + rng.standard_normal(n_tr) * 0.5 > 0.0).astype(int)
    ev = _fit_predict_event_fold(
        x_tr, x_te, x_tr[:, :1], x_te[:, :1], y_bin, 20, False,
        np, lr_cls, hgb_c_cls, min_obs=MIN_OBS_DAILY,
    )
    x_te_mut_e = x_te.copy()
    x_te_mut_e[1:, :] = -9e6
    ev_mut = _fit_predict_event_fold(
        x_tr, x_te_mut_e, x_tr[:, :1], x_te_mut_e[:, :1], y_bin, 20, False,
        np, lr_cls, hgb_c_cls, min_obs=MIN_OBS_DAILY,
    )
    for k in ("b1", "b2", "m1", "m2"):
        assert ev[k][0] == ev_mut[k][0]
    print("CHECK a2_m1_active_path=PASS", flush=True)
    print("CHECK a2_future_mutation_invariance=PASS", flush=True)
    return {
        "a2_causal_std": True,
        "a2_future_mutation_invariance": True,
        "a2_m1_active_path": True,
        "dual_qr_parity": True,
    }


def _run_from_payload(payload: str) -> int:
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(var, "1")
    np = importlib.import_module("numpy")
    sp_opt = importlib.import_module("scipy.optimize")
    lm = importlib.import_module("sklearn.linear_model")
    ens = importlib.import_module("sklearn.ensemble")
    linprog_fn, qr_cls, lr_cls = sp_opt.linprog, lm.QuantileRegressor, lm.LogisticRegression
    hgb_r_cls, hgb_c_cls = ens.HistGradientBoostingRegressor, ens.HistGradientBoostingClassifier
    self_checks = _run_a2_self_checks(np, linprog_fn, qr_cls, lr_cls, hgb_r_cls, hgb_c_cls)

    bundle = _decode_payload(payload)
    with tempfile.TemporaryDirectory() as tmp:
        wdir = Path(tmp)
        input_hashes: dict[str, str] = {}
        for rel, b64_val in sorted(bundle.items()):
            if rel.startswith("/") or ".." in Path(rel).parts or "\\" in rel:
                raise ValueError(f"Unsafe payload path: {rel}")
            raw_bytes = base64.b64decode(b64_val.encode("ascii"), validate=True)
            p = wdir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw_bytes)
            input_hashes[rel] = _sha256(raw_bytes)
        daily_rows = _load_csv_rows(wdir / PACK_RELS[0], "date")
        monthly_rows = _load_csv_rows(wdir / PACK_RELS[1], "month")
        ihsg_rows = prepare_ihsg_lagged_fx(daily_rows)
        emp_s99_rows = build_common1999_emp_rows(
            wdir / PACK_RELS[3], wdir / PACK_RELS[4], monthly_rows
        )

    print(f"LOADED inputs={len(input_hashes)} tasks={len(TASKS)}", flush=True)
    asset_data = {"fx": daily_rows, "ihsg": ihsg_rows, "emp": monthly_rows, "emp_s99": emp_s99_rows}
    pred_log: list[dict[str, Any]] = []
    task_results: dict[str, dict[str, Any]] = {}
    for spec in TASKS:
        res = _evaluate_task(
            spec,
            asset_data[str(spec["asset"])],
            pred_log,
            np,
            linprog_fn,
            lr_cls,
            hgb_r_cls,
            hgb_c_cls,
        )
        task_results[str(spec["id"])] = res
        print(f"TASK {spec['id']}: verdict={res['verdict']} n_oos={res['n_oos']}", flush=True)

    pred_b = _preds_to_csv_bytes(pred_log)
    max_date = max(str(r["date"]) for r in pred_log)
    primary = [v["verdict"] for v in task_results.values() if not v["is_sensitivity"]]
    counts = {v: sum(1 for x in primary if x == v) for v in ("PASS", "DEMOTE_TO_MONITOR", "KILL")}
    out_hashes = {OUT_PRED: _sha256(pred_b)}
    summary = {
        "alpha_mults": list(ALPHA_MULTS),
        "counts_primary_13": counts, "cutoff_inclusive": CUTOFF_DATE,
        "input_hashes": dict(sorted(input_hashes.items())), "max_oos_date": max_date,
        "min_obs_daily": MIN_OBS_DAILY, "min_obs_monthly": MIN_OBS_MONTHLY,
        "output_hashes": out_hashes, "schema_version": 1, "seed": SEED,
        "self_checks": self_checks,
        "tasks": dict(sorted(task_results.items())), "zero_2026_rows": max_date <= CUTOFF_DATE,
    }
    assert summary["zero_2026_rows"] is True
    summary_b = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8")
    all_hashes = {OUT_PRED: _sha256(pred_b), OUT_SUMMARY: _sha256(summary_b)}
    bundle_sha = _sha256(json.dumps(all_hashes, sort_keys=True).encode("utf-8"))
    _emit_b64(OUT_PRED, pred_b)
    _emit_b64(OUT_SUMMARY, summary_b)
    print(f"OUT_SHA256_PREDICTIONS={all_hashes[OUT_PRED]}", flush=True)
    print(f"OUT_SHA256_SUMMARY={all_hashes[OUT_SUMMARY]}", flush=True)
    print(f"OUT_SHA256_BUNDLE={bundle_sha}", flush=True)
    return 0


def unpack_log(log_path: Path, root: Path) -> dict[str, str]:
    """Extract, SHA-verify, and write S1.2 outputs from a Colab log."""
    text = log_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pairs: list[tuple[str, str]] = re.findall(
        r"===BEGIN_FILE:(\S+)===\n(.*?)===END_FILE:\1===", text, re.S
    )
    if len(pairs) != 2:
        raise ValueError(f"Expected 2 BEGIN_FILE blocks, found {len(pairs)}")
    exp_shas = {k: v for k, v in SHA256_RE.findall(text)}
    written: dict[str, str] = {}
    for rel, body in pairs:
        if rel not in OUT_KEY_MAP or rel.startswith("/") or ".." in Path(rel).parts or "\\" in rel:
            raise ValueError(f"Refusing unsafe output path: {rel}")
        raw = base64.b64decode("".join(body.split()).encode("ascii"), validate=True)
        digest = _sha256(raw)
        if exp_shas.get(OUT_KEY_MAP[rel]) != digest:
            raise ValueError(f"SHA-256 mismatch for {rel}")
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        written[rel] = digest
        print(f"UNPACKED {rel} bytes={len(raw)} sha256={digest}", flush=True)
    summary_doc = json.loads((root / OUT_SUMMARY).read_text(encoding="utf-8"))
    assert summary_doc["output_hashes"] == {OUT_PRED: written[OUT_PRED]}
    bundle_sha = _sha256(json.dumps(written, sort_keys=True).encode("utf-8"))
    if exp_shas.get("BUNDLE") != bundle_sha:
        raise ValueError("OUT_SHA256_BUNDLE mismatch")
    print(f"VERIFIED OUT_SHA256_BUNDLE={bundle_sha}", flush=True)
    return written


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for payload packing, Colab evaluation, or log unpacking."""
    parser = argparse.ArgumentParser(description="S1.2 walk-forward evaluator")
    parser.add_argument("--pack-payload", action="store_true")
    parser.add_argument("--payload-hex", action="append", default=[])
    parser.add_argument("--unpack-log", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    if args.pack_payload:
        print(pack_payload_hex(args.root), flush=True)
        return 0
    if args.unpack_log is not None:
        unpack_log(args.unpack_log, args.root)
        return 0
    if args.payload_hex:
        return _run_from_payload("".join(args.payload_hex))
    parser.error("choose --pack-payload, --payload-hex, or --unpack-log")


if __name__ == "__main__":
    raise SystemExit(main())

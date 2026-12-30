# Phase 1 Target Survival Lock (`S1.3` - `research/forecast_verdict_lock.md`)

Locked Date: `2026-12-30`
Scope: Strictly out-of-sample expanding walk-forward evaluation (`<= 2025-12-31`, `0` post-2025 rows) on branch `feat/s12-walkforward-eval` (`2c46f42`), verified by twin bit-identical Google Colab CPU runs (`run-f4d01d`, `run-d20355`; `OUT_SHA256_BUNDLE=7394d888049114c906b9c40057345b39de81832f418d4c48f6355511b4ebe0f2`) and isolated Tier 2 re-audit (`42506d1d-8396-43c4-8aef-cccfa972d5e9`, `0` blocking defects).

---

## 1. Executive Headline Verdict

- **Engineering & Causality Proof (`S1.1` + `S1.2`):** **`PASS`** (`0` lookahead leakage, `0` calendar embargo violations, `0` post-2025 rows, `0` NaN/inf across `62,168` OOS predictions, `21/21` pytest, `ruff`, `mypy --strict`, `5/5` Colab proof receipts, `Active assignments: 0`).
- **Mechanical Pre-Registered Scoreboard (`13` primary + `1` sensitivity):** **`3 PASS` | `5 DEMOTE_TO_MONITOR` | `5 KILL`** (+ `1` sensitivity `KILL`).
- **S1.3 Reality-Translator Adjudication (Statistical & Recent-Regime Lock):**
  - **`0` targets reach classical `p < 0.05` (`|t| >= 1.96`) Newey-West Diebold-Mariano significance** over simple causal own-asset volatility baselines (`B2` FHS-EWMA / `B3` HAR-RV).
  - **`2 PROVISIONAL PASS` (Experimental Macro-Overlay Only, Side-by-Side with EWMA/HAR-RV):** `fx_q95_20d` (`M2`) and `ihsg_q10_60d` (`M1`).
  - **`1` Mechanical Pass Downgraded to `DEMOTE_TO_MONITOR`:** `fx_q90_60d` (`M1`) passed `P2` by `+0.07%` and lost `-7.20%` in `P3` (`2021-2025`) and `-2.49%` across `2016-2025`.
  - **`5` (`6` total with downgrade) `DEMOTE_TO_MONITOR`:** 20-day Rupiah and IHSG tail bands + event probabilities powered by simple causal `B2` (FHS-EWMA) and `B3` (HAR-RV), which beat naive constant `B1` by `+7.32%` to `+12.21%` across `3/3` sub-periods with `0.0012-0.0147` coverage error.
  - **`5` Primary + `1` Sensitivity Permanently `KILL`ed:** All 60-day crash probability classifiers, `fx_q95_60d`, `ihsg_q05_60d`, and **Bank Indonesia Monthly `EMP` Forecasting** (`emp_prob_next_gt_q85` `AUROC 0.458-0.485`, `emp_prob_common1999_sensitivity` `KILL`).

---

## 2. Locked Target Survival Matrix (`13` Primary + `1` Sensitivity)

### A. Quantile Tail-Risk Targets (`8` Primary)

| Target | `n_oos` | Best BL | BL vs `B1` | Best Cand | Cand vs BL | Cand vs `B1` | Cov Err (BL / Cand) | `P1/P2/P3` vs Full BL | Mechanical Verdict | `S1.3` Final Lock |
|---|---:|---|---:|---|---:|---:|---|---|---|---|
| `ihsg_q10_60d` | 4,931 | `b3` | `+1.99%` | `m1` | `+3.50%` | `+5.42%` | `0.0469` / `0.0041` | `-0.05%, +9.20%, +6.54%` | `PASS` | **`PROVISIONAL_PASS`** (experimental overlay; `DM t=+1.18`; loses `-8.30%` to `B2` in `P3`) |
| `fx_q95_20d` | 5,355 | `b2` | `+9.98%` | `m2` | `+2.13%` | `+11.90%` | `0.0019` / `0.0217` | `+3.37%, -4.77%, +9.28%` | `PASS` | **`PROVISIONAL_PASS`** (experimental overlay; `DM t=+0.42`; beats local BL `2/3`; pair with `B2`) |
| `fx_q90_60d` | 5,275 | `b3` | `+1.96%` | `m1` | `+2.51%` | `+4.43%` | `0.0335` / `0.0094` | `+5.13%, +0.07%, -7.20%` | `PASS` | **`DEMOTE_TO_MONITOR`** (downgraded: `DM t=+0.77`, `-7.20%` in `P3`, `-2.49%` across `2016-2025`) |
| `ihsg_q05_20d` | 5,011 | `b2` | `+12.21%` | `m1` | `-10.51%` | `+2.98%` | `0.0039` / `0.0015` | `-15.29%, +2.29%, -12.01%` | `DEMOTE_TO_MONITOR` | **`DEMOTE_TO_MONITOR`** (`B2` EWMA beats `B1` `3/3` sub-periods: `+4.3%, +16.5%, +31.7%`) |
| `ihsg_q10_20d` | 5,011 | `b2` | `+8.18%` | `m1` | `-4.83%` | `+3.74%` | `0.0024` / `0.0056` | `-6.99%, +2.53%, -7.40%` | `DEMOTE_TO_MONITOR` | **`DEMOTE_TO_MONITOR`** (`B2` EWMA beats `B1` `3/3` sub-periods: `+5.3%, +9.9%, +17.5%`) |
| `fx_q90_20d` | 5,355 | `b3` | `+7.32%` | `m2` | `-3.12%` | `+4.43%` | `0.0147` / `0.0262` | `-3.42%, -4.98%, +1.51%` | `DEMOTE_TO_MONITOR` | **`DEMOTE_TO_MONITOR`** (`B3` HAR-RV / `B2` EWMA beat `B1` `3/3` sub-periods) |
| `fx_q95_60d` | 5,275 | `b1` | `0.00%` | `m2` | `-4.03%` | `-4.03%` | `0.0310` / `0.0459` | `-18.42%, +6.78%, +35.44%` | `KILL` | **`KILL`** (permanently excluded) |
| `ihsg_q05_60d` | 4,931 | `b3` | `+0.55%` | `m1` | `-8.45%` | `-7.85%` | `0.0137` / `0.0125` | `-15.73%, +1.94%, -1.03%` | `KILL` | **`KILL`** (permanently excluded) |

### B. Event Probability Targets (`5` Primary + `1` Sensitivity)

| Target | `n_oos` (Events) | Best BL | BL vs `B1` | Best Cand | Cand vs BL | AUROC (BL / Cand) | ECE (BL / Cand) | Mechanical Verdict | `S1.3` Final Lock |
|---|---:|---|---:|---|---:|---|---|---|---|
| `fx_prob_20d_gt3` | 5,355 (395) | `b2` | `+6.15%` | `m1` | `-3.70%` | `0.599` / `0.578` | `0.0432` / `0.0335` | `DEMOTE_TO_MONITOR` | **`DEMOTE_TO_MONITOR`** (own-vol `B2` risk indicator only) |
| `ihsg_prob_20d_lt_m5` | 5,011 (989) | `b2` | `+2.67%` | `m1` | `-3.03%` | `0.612` / `0.552` | `0.0562` / `0.0545` | `DEMOTE_TO_MONITOR` | **`DEMOTE_TO_MONITOR`** (own-vol `B2` risk indicator only) |
| `fx_prob_60d_gt5` | 5,275 (468) | `b2` | `+2.87%` | `m2` | `-9.37%` | `0.468` / `0.377` | `0.0591` / `0.0786` | `KILL` | **`KILL`** (worse than coin flip) |
| `ihsg_prob_60d_lt_m10` | 4,931 (869) | `b2` | `+1.47%` | `m1` | `-8.84%` | `0.594` / `0.396` | `0.0904` / `0.1312` | `KILL` | **`KILL`** (fails `< 2%` BL bar & `M1` `AUROC < 0.40`) |
| `emp_prob_next_gt_q85` | 226 (30) | `b2` | `+1.94%` | `m1` | `-3.95%` | `0.485` / `0.458` | `0.0496` / `0.0355` | `KILL` | **`KILL`** (coin-flip `AUROC`; BI `EMP` = historical context only) |
| `emp_prob_common1999_sensitivity` | 226 (27) | `b1` | `0.00%` | `m1` | `-6.04%` | `0.369` / `0.461` | `0.0111` / `0.0549` | `KILL` | **`KILL`** (confirms zero `EMP` forecast skill) |

---

## 3. Mandatory Fragility Disclosures for Any Downstream Product or Report

1. **No Statistically Significant Macro Alpha (`DM_NW` lag=`H`):** `ihsg_q10_60d` (`t = +1.18`), `fx_q90_60d` (`t = +0.77`), and `fx_q95_20d` (`t = +0.42`) do not clear `p < 0.05` (`|t| >= 1.96`). Never claim "AI/macro models statistically beat volatility baselines."
2. **Sub-Period Calibration Drift on 60-Day Linear Quantiles:** `ihsg_q10_60d` (`M1`) achieves `0.0041` full-sample coverage error via offsetting regime drift (`15.11%` breach rate in `P1` vs `1.05%` in `P3`, over-predicting calm-market crash risk post-2020) and trails `B2` EWMA by `-8.30%` in `P3`.
3. **Shock-Regime Fragility on `fx_q95_20d` (`M2`):** Beats all 3 baselines in `P1` (`+3.37%`) and `P3` (`+5.81%`) with tight post-2015 coverage (`0.0086` / `0.0072`), but under-covers full-sample (`7.17%` vs `5.0%`) and loses during sudden unmodeled spikes (`2013` Taper Tantrum, `2020` COVID; `-1.90%` vs `B3` over `2016-2025`).
4. **Simple Causal Volatility Dominance:** Across 20-day Rupiah and IHSG tail-risk horizons, 1-parameter FHS-EWMA (`B2`) and 3-parameter HAR-RV (`B3`) are the clear operational winners (`+7.3%` to `+12.2%` Pinball reduction vs naive constant across all 3 sub-periods, `< 0.004` coverage error on `B2`).

---

## 4. Phase 2 Product Guardrails & Go/No-Go Contract

- **Hard Prohibition (NO-GO):** Do NOT build or market an "AI Macro Crisis Forecaster", a "Monthly BI EMP Stress Predictor", or 60-day crash probability alerts.
- **Permitted Phase 2 Product Scope (Only After Explicit User Approval of Live `2026+` Unlock):**
  1. **Primary Product Wedge:** Plain-English **Indonesia 20-Day Market Risk & Tail-Band Monitor** (Rupiah `USD/IDR` & `IHSG`) powered by causal `FHS-EWMA` (`B2`) and `HAR-RV` (`B3`) volatility bands (`+7.3%` to `+12.2%` proven OOS risk-band accuracy vs constant baseline).
  2. **Optional Experimental Overlay:** Display `fx_q95_20d` (`M2`) and `ihsg_q10_60d` (`M1`) strictly alongside the EWMA/HAR-RV baseline with an explicit "experimental macro overlay - not statistically significant at `p < 0.05`" disclosure.
  3. **Historical Context Only:** Show lagged Bank Indonesia `EMP` strictly as a descriptive historical gauge (zero forward forecast claims).
  4. **Hard Exclusion List:** Permanently exclude `fx_q95_60d`, `ihsg_q05_60d`, `fx_prob_60d_gt5`, `ihsg_prob_60d_lt_m10`, and `emp_prob_next_gt_q85` from any forecasting screen.

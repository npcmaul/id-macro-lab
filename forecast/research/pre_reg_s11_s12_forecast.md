# Pre-Registration Contract: Phase 1 Walk-Forward Proof (`S1.1` & `S1.2`)

Locked Date: `2026-12-30`
Scope: Strictly `<= 2025-12-31` out-of-sample walk-forward evaluation (`Q2B-first` inside clean sibling repo `id-macro-risk-forecast`).
Zero `>= 2026-01-01` observations may be written to disk, logs, manifests, or test fixtures during Phase 1.

---

## 1. Verified Free Data Sources (`S1.1`, `$0`, Zero Scraping of Paywalls)

All network fetching MUST run on **Google Colab CPU** via `bash scripts/run_on_colab.sh scripts/fetch_market_macro.py --fetch-quarantine` using `User-Agent: macro-data-fetch/1.0`, one clean attempt per endpoint (zero blind retry loops), truncating all observations strictly to `date <= 2025-12-31` in memory before emitting `===BEGIN_FILE===` blocks for local `--unpack-log`.

| Key | Source | Endpoint / Ticker | Frequency | Expected Span (`<= 2025-12-31`) | Role |
|---|---|---|---|---|---|
| `usdidr_d` | Yahoo Finance | `IDR=X` (daily chart JSON) | Daily | Earliest available (typically `2001`-`2025`) | Primary FX spot series (`FX-at-Risk`, `EMP`) |
| `ihsg_d` | Yahoo Finance | `^JKSE` (daily chart JSON) | Daily | Earliest available (`1997`/`2000`-`2025`) | Primary Indonesian equity index (`Drawdown-at-Risk`) |
| `eido_d` | Yahoo Finance | `EIDO` (daily chart JSON) | Daily | `2010-05` to `2025-12-31` | Auxiliary USD-denominated Indonesia equity stress check |
| `us10y_d` | FRED CSV | `DGS10` | Daily | `1990-01-02` to `2025-12-31` | Global risk-free rate driver + `ID-US 10Y` spread leg |
| `vix_d` | FRED CSV | `VIXCLS` | Daily | `1990-01-02` to `2025-12-31` | Global equity volatility / fear driver |
| `id10y_m` | FRED CSV | `INDIRLTLT01STM` | Monthly | `2011-12-01` to `2025-12-01` | Sovereign yield level & `ID-US 10Y` spread proxy (replaces paywalled 5Y CDS) |
| `id_reserves_m` | FRED CSV | `TRESEGIDM052N` | Monthly | `1990-01-01` to `2025-12-01` | FX reserve changes for Bank Indonesia `EMP` |
| `id_cpi_m` | FRED CSV | `IDNCPIALLMINMEI` | Monthly | `1990-01-01` to `2025-12-01` | YoY domestic inflation context (strictly lagged for publication delay) |

- **Fallback / missingness rule:** Never invent, interpolate across missing endpoints, or scrape paywalled sites (`Bloomberg`, `Refinitiv`, `Stooq` bot-blocked HTML). If an optional series (`eido_d`, `id10y_m`) has shorter start date, preserve exact `NaN` prior to its start date and evaluate sub-sample availability explicitly.
- **Publication lag rule (anti-lookahead):** Monthly macro series (`id_reserves_m`, `id_cpi_m`, `id10y_m`) joined onto daily rows MUST use a strict causal availability lag:
  - `id10y_m` (month-end market yield): available on the first trading day of month `m+1` (`lag = 1` month-end release).
  - `id_reserves_m` (BI FX reserves) and `id_cpi_m` (BPS CPI): available only after `1` full calendar month lag (i.e., month `m` value becomes usable starting month `m+2`, conservative publication-lag guard so zero within-month future data leaks into daily features!).

---

## 2. Pre-Registered Targets (`S1.2` Evaluation Contracts)

All forward returns and drawdowns at date `t` use strictly future prices `(t, t+H]`, while all predictors use strictly `<= t` information.

1. **Target 1 - Rupiah Downside Tail Risk (`FX-at-Risk`, Horizons `H = 20` and `H = 60` trading days):**
   - Forward log depreciation: `y_fx(t, H) = 100 * ln(USDIDR_{t+H} / USDIDR_t)` (positive = Rupiah weakening).
   - **Quantile task (`q90` & `q95`):** Predict the 90th and 95th percentile worst Rupiah depreciation over the next `H` trading days.
   - **Event probability task:** Predict `P(y_fx(t, 20) > 3.0%)` (sharp monthly Rupiah selloff) and `P(y_fx(t, 60) > 5.0%)` (sharp quarterly Rupiah selloff).
2. **Target 2 - Indonesian Equity Drawdown Tail Risk (`IHSG Drawdown-at-Risk`, Horizons `H = 20` and `H = 60` trading days):**
   - Forward max drawdown over `(t, t+H]`: `y_dd(t, H) = 100 * (min_{k=1..H}(IHSG_{t+k}) / IHSG_t - 1)` (negative = loss from `t`).
   - **Quantile task (`q10` & `q05`):** Predict the 10th and 5th percentile worst drawdown over the next `H` trading days.
   - **Event probability task:** Predict `P(y_dd(t, 20) < -5.0%)` and `P(y_dd(t, 60) < -10.0%)`.
3. **Target 3 - Monthly Bank Indonesia Exchange Market Pressure (`EMP`, Horizon `H = 1` month ahead):**
   - Strictly causal expanding-window inverse-volatility weighted monthly `EMP_m`:
     `EMP_m = z_expanding(d_usdidr_m) - z_expanding(d_reserves_m)`
     (using month-end USD/IDR log change minus FX reserve log change, each standardized using strictly expanding statistics up to month `m-1` to prevent full-sample standardization leakage; interest-rate leg tested as sensitivity once `id10y_m` starts in `2011-12`).
   - **Event probability task:** Predict `P(EMP_{m+1} > expanding_q85(EMP_{<=m}))` (next-month high currency-defense pressure).

---

## 3. Strictly Causal Feature Engineering (`S1.1`)

- Daily causal features (all strictly `<= t`, zero full-sample z-scores):
  - Multi-horizon realized volatility (`5d`, `20d`, `60d` HAR-RV blocks) for `USD/IDR` and `IHSG`.
  - Trailing returns (`5d`, `20d`, `60d`) and trailing drawdown from `60d`/`252d` rolling high for `USD/IDR` and `IHSG`.
  - Global market features: `VIX` level + `5d`/`20d` change + trailing `60d` percentile; `US 10Y` level + `20d`/`60d` yield change (bps).
  - Lagged monthly macro features (strictly publication-lagged): `ID-US 10Y` spread (where available `>= 2012`), YoY FX reserve growth, YoY CPI inflation.
- **Counterfactual No-Lookahead Guard (`tests/test_causal_features.py`):** Mutating ANY raw input row strictly after date `t_0` by `+9e6` / `-9e6` MUST leave ALL engineered features at `date <= t_0` bit-identical (`0.0` max abs diff).

---

## 4. Walk-Forward Protocol, Baselines & Anti-Delusion Kill Criteria (`S1.2`)

- **Expanding Walk-Forward Split (Zero Random Shuffles, Strict Embargo):**
  - Initial burn-in training window: minimum `5` years (`~1,260` trading days for daily targets; `60` months for monthly `EMP`), with an explicit **horizon embargo gap of `H` trading days (or `1` month)** between the last training target window and test origin `t` so zero overlapping target outcomes leak across the train/test boundary!
  - Refit cadence: quarterly (every `63` trading days) for daily models, monthly for `EMP`, stepping forward strictly through `2025-12-31`.
- **Mandatory Simple Baselines (Every Model Must Beat These):**
  - Quantile tasks: (1) **Expanding Historical Empirical Quantile** (naive constant risk), (2) **EWMA (`lambda=0.94`) Volatility-Scaled Normal/Student-t Quantile**, and (3) **HAR-RV Quantile Regression** (own-asset past volatility only).
  - Event probability tasks: (1) **Expanding Historical Base Rate**, (2) **Logistic Regression on own-asset 20d realized volatility only**.
- **Candidate Models (Compact, Interpretable, Zero Deep-Learning Hype):**
  - `M1`: Regularized Quantile Regression (`QuantileRegressor`, L1/L2 tuned inside inner causal CV only) / L2 Logistic Regression with full global+macro features.
  - `M2`: Shallow Monotone/Regularized Gradient-Boosted Quantiles / Classifier (`HistGradientBoostingRegressor(loss="quantile")` / `HistGradientBoostingClassifier`, shallow depth `<= 3`, fixed seed `42`).
- **Pre-Registered Scoring Rules & Hard Verdict (`PASS` / `DEMOTE_TO_MONITOR` / `KILL`):**
  - Quantile tasks: **Out-of-Sample Pinball Loss Skill Score** (`1 - Loss_model / Loss_best_baseline`) + **Empirical Coverage Error** (`|observed_exceedance_rate - nominal_alpha|`).
  - Event tasks: **Out-of-Sample Brier Skill Score (`BSS`)** (`1 - Brier_model / Brier_best_baseline`) + **AUROC** + **Expected Calibration Error (`ECE`)**.
  - **Hard Decision Rule per Target:**
    - **`PASS` (Cleared for Forecast UI):** Strictly positive skill score (`>= +2.0%` improvement over the **strongest** baseline, not just naive constant!) across the full OOS period AND non-negative skill in at least `2` of `3` chronological OOS sub-periods (e.g., `2011-2015`, `2016-2020`, `2021-2025`), with calibrated coverage (`|coverage - alpha| <= 0.03`).
    - **`DEMOTE_TO_MONITOR`:** Beats naive constant baseline (`> 0%`) or tracks risk regimes cleanly (`AUROC >= 0.65`), but fails to beat `HAR-RV`/`EWMA` by `>= +2.0%` -> ship ONLY as an honest descriptive real-time risk/volatility monitor, NEVER marketed as an alpha/forecast beat.
    - **`KILL`:** Fails to beat naive constant baseline (`Skill <= 0%`) -> permanently excluded from forecasting claims.

---

## 5. Mandatory Determinism & Colab Compute Gate

- Both `scripts/fetch_market_macro.py` and `scripts/build_causal_features.py` (`S1.1`) and `scripts/run_walkforward_eval.py` (`S1.2`) MUST execute on **Google Colab CPU** via `bash scripts/run_on_colab.sh`.
- Compute scripts (`build_causal_features.py`, `run_walkforward_eval.py`) MUST run **twice independently** (`sleep 2` between runs) and emit bit-identical `OUT_SHA256_*` and `OUT_SHA256_BUNDLE` digests with `active_assignments_after: 0`.

---

## 6. Pre-Registration Amendments

### Amendment A1 (`2026-12-30` - Post-`S1.1` Round 1 Data Integrity & Cross-Timezone Causality Audit)

Triggered before any `S1.2` modeling or backtest execution by `@orchestrator` Round 1 audit findings on `feat/s11-causal-data-features` (`c562659`):

1. **Primary Daily `USD/IDR` Source Upgraded from Yahoo `IDR=X` to Official ECB Daily Reference Cross-Rate (`EXR/D.IDR+USD.EUR.SP00.A`):**
   - **Empirical Trigger:** Yahoo `IDR=X` exhibited severe unrecoverable data-feed corruption: (a) two 10x decimal-shift prints (`2010-11-01 = 888.11`, `2012-02-07 = 892.00` injecting `+/-230%` fake returns and exploding realized volatility), (b) nine Oct-Dec 2013 stale `9612.45` prints during `11,025-11,972` spot trading (`+/-21%` fake crashes), (c) a 7-month missing hole (`2003-05` to `2003-11`), and (d) `716` Sunday dates caused by `Europe/London` BST midnight timestamps parsed as UTC.
   - **Replacement Rule:** Fetch official European Central Bank daily reference rates (`EXR.D.IDR.EUR.SP00.A` and `EXR.D.USD.EUR.SP00.A`, free HTTP 200 CSV starting `1999-01-04`) via `https://data-api.ecb.europa.eu/service/data/EXR/D.IDR+USD.EUR.SP00.A?format=csvdata&startPeriod=1999-01-04&endPeriod=2025-12-31`, compute exact daily `USD/IDR(d) = (EUR/IDR)(d) / (EUR/USD)(d)` on matched trading dates strictly `<= 2025-12-31`, and write canonical `data/raw/usdidr_d.csv`.
   - **Yahoo Timezone Rule:** Remaining Yahoo equity feeds (`^JKSE`, `EIDO`) MUST convert bar timestamps using `ZoneInfo(meta["exchangeTimezoneName"])` (`Asia/Jakarta`, `America/New_York`) rather than `UTC`, with zero weekend (`Sat`/`Sun`) dates permitted.
2. **Strict Cross-Timezone Causality Clock (Zero Overnight US-to-Asia Lookahead):**
   - On calendar date `d`: US markets (`vix_d`, `us10y_d`, `eido_d`) close at `16:00 America/New_York` (`~03:00-04:00 WIB` on `d+1`), which is `11-12` hours AFTER `IHSG` closes (`16:00 WIB` on `d`) and `7-8` hours AFTER the ECB FX fix (`14:15 CET` = `19:15-20:15 WIB` on `d`).
   - **Rule (`daily_causal_features_2000_2025.csv`):** All US-close series (`vix_d`, `us10y_d`, `eido_d`) MUST join onto daily row `d` using **strict `< d`** (`bisect_left(dates, d) - 1`, latest US close strictly prior to calendar date `d`), enforced by a counterfactual test mutating `d >= t0` on US-close inputs.
   - **Rule (`S1.2` Cross-Asset `IHSG` Models):** Because ECB `usdidr_d` fixes `3-4` hours after `IHSG` closes (`19:15-20:15 WIB` vs `16:00 WIB`), `fx_*` features joined `<= d` are causal for `FX` targets (`y_fx_*`), whereas any `S1.2` model predicting `IHSG` targets (`y_ihsg_dd_*`) MUST lag all `fx_*` cross-asset features by `1` row (`<= prev_date < d`).
3. **Monthly `EMP` Predictor Publication-Lag Guard (`S1.2`):**
   - Because Bank Indonesia FX reserves (`id_reserves_m`) and BPS CPI (`id_cpi_yoy_m`) for month `m` are published in early month `m+1`, `S1.2` models predicting `y_emp_next_gt_q85` at month-end `m` MUST restrict reserve/CPI/EMP predictors strictly to `*_lag1` / `*_lag2` (`d_reserves_lag1`, `emp_lag1`, `emp_lag2`, `id_cpi_yoy_lag1`) alongside month-end market features (`d_usdidr_m`, `d_usdidr_lag1`, `vix_m_avg`, `us10y_m_end`, `id_us_spread_m_end`).
4. **Colab Receipt Digest Auditability:**
   - Compute scripts (`build_causal_features.py`, `run_walkforward_eval.py`) MUST print all `OUT_SHA256_*` summary lines together at the very end of stdout so every file digest and `OUT_SHA256_BUNDLE` appear inside `run_on_colab.sh`'s `20`-line `log_tail`.

### Amendment A2 (`2026-12-30` - Post-`S1.2` Round 1 Isolated Tier 2 Audit Remediation)

Triggered by `@orchestrator` + isolated Tier 2 audit (`3649040e-d565-49d7-b364-09feb0acb051`) findings on `feat/s12-walkforward-eval` (`caef60a`), which confirmed zero lookahead leakage and exact Koenker dual LP math but identified 3 blocking defects affecting `M1` scaling, extreme-quantile penalty calibration, and `DEMOTE_TO_MONITOR` vs `KILL` discrimination:

1. **Observed-Only Causal Standardization & Minimum Training Coverage Guard:**
   - Computing `std` after median-imputing `96.5%-99.25%` missing rows of late-start optional features (`eido_*`, `id10y_m_lag1`, `id_us_spread_10y`) collapses `sd` by `sqrt(f)` and injects `-36` to `-61` sigma test blowups (`M1` predicting `+25.8%` as a 10th-percentile IHSG crash).
   - **Rule:** Inside every fold, a feature column is eligible ONLY if it has at least `504` finite observations (`2` trading years) for daily tasks or `24` finite observations (`2` years) for monthly `EMP`, evaluated strictly on the inner-CV training slice (`x_tr[:in_end]`) when inner CV is active so inner-CV and full-fold feature masks are identical. Compute `mu` and `sd` strictly over **finite observed training rows only** (`sd > 1e-12`), standardize observed rows `(x - mu) / sd`, and fill missing train/test entries with `0.0`.
2. **Quantile-Scaled Active-Path `L1` Grid for `M1` Quantile Regression:**
   - Because dual multipliers satisfy `std(lambda) <= sqrt(q * (1 - q))`, fixed `alpha = 0.1` sits above `alpha_max` at `q in {0.05, 0.10, 0.90, 0.95}` and collapsed `M1` to constant `B1` (`w == 0`) in `25.6%-71.3%` of folds.
   - **Rule:** Scale the inner-CV `L1` penalty grid by `s_q = sqrt(q * (1 - q))` using `ALPHA_MULTS = (0.005, 0.02, 0.06, 0.15)` so all candidate penalties lie inside the active regularization path while keeping `4` deterministic inner-CV points.
3. **Strict `PASS` / `DEMOTE_TO_MONITOR` / `KILL` Discrimination Guard:**
   - **`PASS` (Forecast UI Cleared):** Candidate (`M1` or `M2`) beats the strongest baseline (`B1`/`B2`/`B3`) by `>= +2.0%` full-sample AND achieves `>= 0%` in `>= 2/3` sub-periods (`P1`/`P2`/`P3`), with `coverage_error <= 0.03` (quantiles) or `ECE <= 0.05` and `AUROC >= 0.60` (events).
   - **`DEMOTE_TO_MONITOR` (Descriptive Volatility/Risk Monitor Only):** Fails `PASS`, AND either (a) Quantiles: `best_cand_skill_vs_b1 > 0.0` OR `(best_bl_skill_vs_b1 >= 0.02 and best_bl_cov_err <= 0.03)`; or (b) Events: `(best_cand_bss_vs_b1 > 0.0 and cand_auroc >= 0.55)` OR `cand_auroc >= 0.65` OR `(best_bl_bss_vs_b1 >= 0.02 and b2_auroc >= 0.55)` OR `b2_auroc >= 0.65`. Never rescue coin-flip event models (`AUROC < 0.55`) or weak `< +2%` uncalibrated baselines into `DEMOTE_TO_MONITOR`.
   - **`KILL`:** All remaining targets failing both `PASS` and `DEMOTE_TO_MONITOR`.

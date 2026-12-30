# Review Ledger (`handoff/REVIEW.md`)

## Slice `S1.1` - Round 1 Review (`feat/s11-causal-data-features` @ `c562659`)

- **Reviewer:** `@orchestrator` (Layer 1 Verification-First Review)
- **Date:** `2026-12-30`
- **Verdict:** **`FAIL` (Changes Requested - Return to `@ds` for Round 2 on same branch)**
- **Hygiene / Static Gates (Independently Re-run):**
  - `python3 scripts/verify_colab_proof.py`: `PASS`
  - `pytest -q --tb=short`: `PASS` (`10/10`)
  - `ruff check scripts/ tests/`: `PASS`
  - `mypy --strict scripts/ tests/`: `PASS` (`6` files)
  - `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`), `audit_tier = TIER_2_REQUIRED` (deferred to Round 2 once blocking bugs are fixed)
  - `colab usage`: `Active assignments: 0`, `200.00 CU` remaining
  - `id-macrofinancial-regimes`: untouched (`main...origin/main` clean)

### Blocking Findings (Must Fix Before `S1.1` PASS)

1. **`BLOCKING-1` - Yahoo `IDR=X` Severe Corrupt Ticks & 2003 Missing-Month Hole (`data/raw/usdidr_d.csv`):**
   - Two 10x decimal-shift bad prints (`2010-11-01 = 888.11`, `2012-02-07 = 892.00`) inject `-230.74%`/`+230.55%` and `-230.35%`/`+230.37%` fake daily returns, corrupting `y_fx_20d` (`-232.76%` to `+232.40%`), `y_fx_60d`, and `fx_rv_*` for 60 trading days around each print.
   - Nine stale `9612.45` prints across `2013-10-28` to `2013-12-09` (while spot traded `11,025-11,972`) inject fake `-15%` to `-22%` crashes and make `2013-12-03` a spurious `+23.98%` 20-day return.
   - Seven consecutive months (`2003-05` through `2003-11`) are completely missing from `usdidr_d`, breaking `monthly_emp_features_2000_2025.csv`.
   - **Required Fix (Amendment A1):** Switch `usdidr_d` from Yahoo `IDR=X` to official European Central Bank daily reference rates (`EXR/D.IDR+USD.EUR.SP00.A`, free HTTP 200 CSV starting `1999-01-04`, computing `USD/IDR = (EUR/IDR) / (EUR/USD)` on matched dates strictly `<= 2025-12-31`).
2. **`BLOCKING-2` - UTC Timestamp Parsing Shifts `716` Yahoo `IDR=X` Trading Days onto Sundays (`scripts/fetch_market_macro.py:90`):**
   - `parse_yahoo_chart` used `datetime.fromtimestamp(int(ts), tz=UTC)`, shifting `Europe/London` BST midnight bars (`23:00 UTC`) backward by 1 calendar day (`716` Sunday rows, `1,067` `usdidr_d` dates misaligned against `ihsg_d`).
   - **Required Fix (Amendment A1):** Parse Yahoo chart timestamps (`^JKSE`, `EIDO`) using `ZoneInfo(meta["exchangeTimezoneName"])`, and add a pytest assertion enforcing zero weekend (`Sat`/`Sun`) dates across all daily raw CSVs.
3. **`BLOCKING-3` - Cross-Timezone Lookahead Leakage from US Close (`VIX`, `US 10Y`, `EIDO`) into Same-Day Jakarta Close (`scripts/build_causal_features.py:224-228`):**
   - `build_daily_features` joined `vix_d`, `us10y_d`, and `eido_d` via `_asof_lookup(..., target_d=d)` (`<= d`). On `2020-03-16`, `IHSG` closed at `16:00 WIB` (`09:00 UTC`), while `VIX` (`82.69`) and `EIDO` (`15.50`, `-14.2%`) closed at `16:00 EDT` (`03:00 WIB` on `2020-03-17` - 11 hours AFTER `IHSG` closed), leaking post-close US crash information directly into features predicting `IHSG`'s `t+1` gap-down.
   - **Required Fix (Amendment A1):** Join all US-close daily series (`vix_d`, `us10y_d`, `eido_d`) strictly with `< d` (`bisect_left(dates, d) - 1`). Enforce with a counterfactual no-lookahead test mutating US-close inputs at `d >= t0` and asserting bit-identical `vix_*`, `us10y_*`, `eido_*`, and `id_us_spread_10y` at `date <= t0`.

### Non-Blocking Hygiene Fixes Bundled into Round 2

- Print all `OUT_SHA256_*` lines (`DAILY`, `MONTHLY`, `SUMMARY`, `BUNDLE`) together at the end of `scripts/build_causal_features.py` so every digest is directly visible in `run_on_colab.sh`'s 20-line `log_tail` and verified in `tests/test_s11_causal_features.py`.
- Add raw FX data-hygiene tests (zero weekend rows, `6000 <= usdidr <= 20000` on `2000-2025`, zero single-day `|log return| > 15%`, zero missing months in `usdidr_m` across `2000-01..2025-12`).
- Remove stale Round 1 receipts from `data/colab_runs/` before committing fresh passing Round 2 receipts (`1` fetch + `2` bit-identical build runs, all `active_assignments_after: 0`).

---

## Slice `S1.1` - Round 2 Review & Isolated Tier 2 Audit (`feat/s11-causal-data-features` @ `7c1e7c8`)

- **Reviewers:** `@orchestrator` (Layer 1) + Isolated Tier 2 `research` Subagent (`3cd77b45-ad14-4a62-a2a9-3ded182a59b9`, fresh read-only context)
- **Date:** `2026-12-30`
- **Verdict:** **`PASS`** (zero blocking defects; `S1.2` unlocked)
- **Independent Gate Verification:**
  - `python3 scripts/verify_colab_proof.py`: `PASS` (3 fresh Round 2 receipts, 0 stale Round 1 receipts)
  - `pytest -q --tb=short`: `PASS` (`13/13`)
  - `ruff check scripts/ tests/`: `PASS`
  - `mypy --strict scripts/ tests/`: `PASS` (`6` files)
  - `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`)
  - `colab usage`: `Active assignments: 0`, `200.00 CU` remaining
  - `id-macrofinancial-regimes`: untouched (`main...origin/main` clean)
- **Blocking Fix Verification:**
  - `BLOCKING-1` FIXED: ECB `EXR/D.IDR+USD.EUR.SP00.A` (`6,913` rows `1999-01-04..2025-12-31`, 2000-2025 min `7050.13`, max `16958.25`, max daily `|logret| = 8.81%`, `312/312` monthly coverage, zero corrupt ticks).
  - `BLOCKING-2` FIXED: Yahoo `^JKSE` (`Asia/Jakarta`) and `EIDO` (`America/New_York`) parsed via `ZoneInfo(meta["exchangeTimezoneName"])`; zero weekend rows across all daily CSVs.
  - `BLOCKING-3` FIXED: US-close feeds (`vix_d`, `us10y_d`, `eido_d`) joined strictly `< d` (`strict_before=True`); `2020-03-16` carries `2020-03-13` `VIX=57.83` (not `82.69`); counterfactual `d >= t0` guard passes.
  - All 4 digests (`OUT_SHA256_DAILY`, `OUT_SHA256_MONTHLY`, `OUT_SHA256_SUMMARY`, `OUT_SHA256_BUNDLE`) appear in `log_tail`, are bit-identical across twin Colab CPU runs (`run-d42d97`, `run-aafbf2`, `16s` apart), and match disk.
- **Non-Blocking Tier 2 Watch-Items Routed to `S1.2`:**
  1. `EMP` pre-float reserve vol (`1971-1987`) deflates `std(z_d_reserves_m) = 0.291` vs `std(z_d_usdidr_m) = 0.618` across `2000-2025`; `S1.2` will evaluate primary locked `y_emp_next_gt_q85` PLUS a causal common-start (`1999-01`) `EMP` sensitivity side-by-side.
  2. Enforce Amendment A1 `S1.2` rules: lag `fx_*` by `1` row (`< d`) for `IHSG` targets, restrict monthly `EMP` reserve/CPI/EMP predictors to `*_lag1`/`*_lag2`, and impute missing `eido_*`/`id_us_spread_10y`/late-2025 `id_cpi_yoy_lag2` causally inside training folds without dropping OOS rows.
  3. Clean up two minor `tests/test_s11_causal_features.py` nits in `S1.2`: double-negative `v - mag` on line 104, and 3-block path-traversal fixture for `FEAT_MOD`.

---

## Slice `S1.2` - Round 1 Review & Isolated Tier 2 Audit (`feat/s12-walkforward-eval` @ `caef60a`)

- **Reviewers:** `@orchestrator` (Layer 1) + Isolated Tier 2 `research` Subagent (`3649040e-d565-49d7-b364-09feb0acb051`, fresh read-only context)
- **Date:** `2026-12-30`
- **Verdict:** **`FAIL` (Changes Requested - Return to `@ds` for Round 2 on `feat/s12-walkforward-eval` under Amendment A2)**
- **Independent Gate Verification (All Local & Determinism Gates Clean):**
  - `python3 scripts/verify_colab_proof.py`: `PASS` (`5` receipts, twin `run-3580ab` & `run-40d5be` bit-identical across all 3 digests, `active_assignments_after: 0`)
  - `pytest -q --tb=short`: `PASS` (`19/19`)
  - `ruff check scripts/ tests/` & `mypy --strict scripts/ tests/`: `PASS` (`8` files)
  - `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`), `audit_tier = TIER_2_REQUIRED`
  - `colab usage`: `Active assignments: 0`, `199.95 CU` remaining
  - Causality & math verified clean: `0` calendar embargo violations across all `5` calendars (`85/84/80/79/226` folds), `0` post-2025 dates (`max_oos_date = 2025-12-01`), `0` NaN/inf in `62,168` prediction rows, `0` summary recomputation mismatches, exact Koenker dual LP parity `< 1e-6`, sibling `id-macrofinancial-regimes` untouched.

### Blocking Findings (Must Fix in `S1.2` Round 2 Under Amendment A2)

1. **`BLOCKING-1` - Sparse-Feature Median-Imputation Variance Collapse + Inner-CV Mask Mismatch (`scripts/run_walkforward_eval.py:249-268`, `302-313`, `343-358`):**
   - Retaining columns with `>= 1` finite training value and computing `std` AFTER median-imputing `96.5%-99.25%` missing rows collapsed `sd` by `sqrt(f)`, injecting `-36.56` sigma (`eido_dd_60d` on `2011-01-24`, causing `M1` to predict `+25.76%` as the 10th-percentile IHSG crash) and `-61.29` sigma (`id10y_m_lag1` on `2012-03-01`) blowups. Compounded by inner CV dropping those columns when `x_tr[:in_end]` was `100%` NaN and selecting weak regularization before the full-fold fit included them.
   - **Required Fix (Amendment A2.1):** Enforce minimum observed training coverage (`>= 504` daily / `>= 24` monthly finite rows) evaluated strictly on `x_tr[:in_end]` when inner CV runs (matching inner-CV and full-fold feature masks), compute `mu`/`sd` strictly over observed finite rows only, and fill missing train/test values with `0.0` AFTER z-scoring.
2. **`BLOCKING-2` - Extreme-Quantile `ALPHAS` Grid Collapses `M1` to Constant `B1` (`w == 0`) in `25.6%-71.3%` of Folds (`scripts/run_walkforward_eval.py:44`):**
   - Fixed `ALPHAS = (1e-3, 1e-2, 1e-1)` places `0.1` above `alpha_max` for `q in {0.05, 0.10, 0.90, 0.95}`, forcing `w == 0` in `60/84` (`71.3%`) folds on `fx_q90_60d`, `48.5%` on `ihsg_q10_60d`, and `41.2%` on `fx_q95_20d`.
   - **Required Fix (Amendment A2.2):** Scale inner-CV `L1` grid by `sqrt(q * (1 - q))` using `ALPHA_MULTS = (0.005, 0.02, 0.06, 0.15)` so all candidates stay inside the active regularization path.
3. **`BLOCKING-3` - Kill Gate Rescues Coin-Flip Event Targets (`AUROC < 0.50`) Into `DEMOTE_TO_MONITOR` (`scripts/run_walkforward_eval.py:199-243`):**
   - `emp_prob_next_gt_q85` (`b2` AUROC `0.4852`, `m1/m2` both lose to `b1`, common-1999 sensitivity `KILL`) and `fx_prob_60d_gt5` (`b2` AUROC `0.4681`, `m1/m2` lose by `-19%` to `-33%`) were labeled `DEMOTE_TO_MONITOR` solely because `b2` had positive Brier vs `b1`.
   - **Required Fix (Amendment A2.3):** Enforce strict discrimination & calibration guards in `classify_quantile_verdict` and `classify_event_verdict` per Amendment A2.3 (`best_bl_skill_vs_b1 >= 0.02` + `best_bl_cov_err <= 0.03` for quantiles; `AUROC >= 0.55` with positive skill or `AUROC >= 0.65` for events).

### Non-Blocking Test Strengthening Bundled into Round 2

- Add unit tests in `tests/test_s12_walkforward_eval.py` covering: (1) `_fit_transform_causal` dropping sparse columns `< 504`/`< 24` and computing observed-only `mu`/`sd` without `1/sqrt(f)` explosion, (2) end-to-end counterfactual future-mutation invariance through `_fit_transform_causal` and `_fit_predict_*_fold`, and (3) non-degenerate (`std > 1e-4`) `M1` predictions under the `sqrt(q*(1-q))` grid at `q=0.05`/`0.95`.
- Remove stale Round 1 `run_walkforward_eval` Colab receipts (`20261230T084820Z`, `20261230T090328Z`) once fresh bit-identical Round 2 twin Colab CPU receipts pass.

---

## Slice `S1.2` Round 2 Re-Audit & Slice `S1.3` Target Lock (`feat/s12-walkforward-eval` @ `2c46f42`)

- **Reviewers:** `@orchestrator` (Layer 1) + Isolated Tier 2 `research` Subagent (`42506d1d-8396-43c4-8aef-cccfa972d5e9`, fresh read-only context)
- **Date:** `2026-12-30`
- **Verdict:** **`PASS` (Zero Blocking Defects; Phase 1 `S1.1`-`S1.3` Complete; `S1.3` Target Survival Lock Written)**
- **Independent Gate Verification:**
  - `python3 scripts/verify_colab_proof.py`: `PASS` (`5` fresh passing receipts; Round 1 stale receipts deleted)
  - `pytest -q --tb=short`: `PASS` (`21/21`)
  - `ruff check scripts/ tests/` & `mypy --strict scripts/ tests/`: `PASS` (`8` files)
  - `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`), `audit_tier = TIER_2_REQUIRED`
  - `colab usage`: `Active assignments: 0`, `199.91 CU` remaining
  - Twin Colab CPU receipts (`20261230T093114Z` / `run-f4d01d`, `20261230T094626Z` / `run-d20355`): bit-identical across `OUT_SHA256_PREDICTIONS`, `OUT_SHA256_SUMMARY`, `OUT_SHA256_BUNDLE`, matching disk and `script_sha256`.
  - Independent CSV recomputation across `62,168` rows (`14` tasks): `0` real mismatches, `0` NaN/inf, `0` post-2025 dates (`max_oos_date = 2025-12-01`), sibling `id-macrofinancial-regimes` untouched.
- **Amendment A2 Fix Verification:**
  - `BLOCKING-1` FIXED: `_eligible_col_mask` (`min_obs=504` daily / `24` monthly on `x_tr[:in_end]`, reused identically in full fold) + observed-only `nanmean`/`nanstd` before zero-imputation eliminated all `-36` to `-61` sigma z-score blowups.
  - `BLOCKING-2` FIXED: quantile-scaled `ALPHA_MULTS = (0.005, 0.02, 0.06, 0.15)` * `sqrt(q*(1-q))` cut constant `M1` folds from `25.6%-71.3%` to `7/656` (`1.07%`; `0` on `7/8` quantile tasks).
  - `BLOCKING-3` FIXED: Amendment A2.3 discrimination & calibration kill gate verified verbatim across all `14` tasks (`emp_prob_next_gt_q85` and `fx_prob_60d_gt5` now `KILL`).
- **`S1.3` Target Survival Lock (`research/forecast_verdict_lock.md`):**
  - Mechanical pre-reg scoreboard: **`3 PASS` | `5 DEMOTE_TO_MONITOR` | `5 KILL`** (+ `emp_prob_common1999_sensitivity: KILL`).
  - Reality-Translator adjudication: `0/3` mechanical passes reach `p < 0.05` Newey-West DM significance (`t = +1.18`, `+0.77`, `+0.42`). Locked `2 PROVISIONAL_PASS` (`ihsg_q10_60d` `M1`, `fx_q95_20d` `M2`, experimental overlays alongside EWMA/HAR-RV), downgraded fragile `fx_q90_60d` (`-7.20%` in `P3`, `-2.49%` in `2016-2025`) to `DEMOTE_TO_MONITOR`, locked `5` (`6` total) 20d volatility monitors (`B2` EWMA / `B3` HAR-RV beat `B1` by `+7.3%` to `+12.2%` across `3/3` sub-periods), and permanently killed `5` primary + `1` sensitivity targets (including BI `EMP` forecasting).
- **Non-Blocking Nits Noted:** (1) Local unit tests use lightweight shims while real `numpy`/`scipy`/`sklearn` self-checks run on Colab CPU (`4/4` `self_checks=true` in `walkforward_summary.json`); (2) commit `2c46f42` omitted leading emoji.

---

## Slice `S2.0` - Live `2026+` Risk Snapshot Review & Isolated Tier 2 Audit (`feat/s20-live-risk-snapshot` @ `fae7f70`)

- **Reviewers:** `@orchestrator` (Layer 1) + Isolated Tier 2 `research` Subagent (`a40c1d41-6e7c-4df9-b840-35c94a0d69bd`, fresh read-only context)
- **Date:** `2026-12-30`
- **Verdict:** **`PASS` (Zero Blocking Defects; Merged to Local `main`; `S2.1` Unlocked for `@swe`)**
- **Independent Gate Verification:**
  - `python3 scripts/verify_colab_proof.py`: `PASS` (`7` passing receipts; twin `run-a9ea6c` & `run-21cc08` bit-identical across `OUT_SHA256_SNAPSHOT` & `OUT_SHA256_BUNDLE`, `38s` each, `active_assignments_after: 0`)
  - `pytest -q --tb=short`: `PASS` (`26/26`: `21` untouched Phase 1 tests + `5` new `S2.0` tests)
  - `ruff check scripts/ tests/` & `mypy --strict scripts/ tests/`: `PASS` (`10` files)
  - `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`), `audit_tier = TIER_2_REQUIRED` (`net_logic_loc=1317`)
  - `colab usage`: `Active assignments: 0`, `199.91 CU` remaining (`0.00 CU` net delta)
  - Isolation verified: only `6` files touched (`0` edits to Phase 1 sealed files or `id-macrofinancial-regimes`).
- **Live Data & Contract Checks:**
  - `data/live/risk_snapshot.json` (`266 KB`, `as_of_date: 2026-12-30`): verified live ECB `USD/IDR` (`Rp 18,471.60` on `2026-12-29`) and IDX `IHSG` (`5,151.49` on `2026-12-30`), strict Amendment A1/A2 causal refits, monotonic `1-in-20 >= 1-in-10` bands across all `2,167` FX / `2,063` IHSG rows, `emp_context.is_forecast == false`, both experimental overlays flagged `dm_p_lt_005 == false`, and `0` killed targets outside `killed_claims`.
- **Non-Blocking UX Caveats Routed to `@swe` (`S2.1`):**
  1. Label `risk_tier` as "20-day pullback risk vs history" beside the `-14.36%` IHSG band so `"Calm"` is not misread at IHSG `5,151.5`.
  2. Handle `null` values in early `ihsg.series` `exp_macro_band` rows (`2005-04..2005-05`) and label it explicitly as "Experimental 60-day macro floor (1-in-10)".
  3. Type `ihsg.spot` vs `ihsg.series` `"close"` and `worst_case_level_rp` vs `worst_case_level_pts` cleanly; lead Proof tab with `S1.3` adjudication (`0` at `p < 0.05`); do not alert on discontinued `id_cpi_m` (`2025-04-01`); label base-rate windows explicitly (`2000-2026` live vs `2005-2025` OOS).

---

## Slice `S2.1` - Plain-English Web App Review & Isolated Tier 2 Audit (`feat/s21-risk-pulse-ui` @ `1f1a7f6`)

- **Reviewers:** `@orchestrator` (Layer 1) + Isolated Tier 2 `research` Subagent (`3dc711ec-5fc8-4839-b10e-3fd61086f893`, fresh read-only context)
- **Date:** `2026-12-30`
- **Verdict:** **`PASS` (Zero Blocking Defects; Merged to Local `main` @ `1f1a7f6`; Ready for User Review & `S2.2` Polish / Vercel Hobby `$0` Deploy)**
- **Independent Gate Verification:**
  - `python3 scripts/verify_colab_proof.py`: `PASS` (`7` receipts)
  - `pytest -q --tb=short`: `PASS` (`26/26`, zero Phase 1 / `S2.0` regressions)
  - `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`, zero suppressions, zero em/en dashes, zero `/home/` leaks)
  - `web/` static, test & build gates: `npm run typecheck` (`PASS`), `npm run lint` (`PASS`, `0` errors/warnings), `npm test` (`PASS`, `6/6` Vitest suites), `npm run build` (`PASS`, `1.10s`), `web/dist/data/risk_snapshot.json` bit-identical SHA-256 (`530259e39068...`) to `data/live/risk_snapshot.json`, local `vite preview` HTTP `200` verified on `/` (`1,549 B`) and `/data/risk_snapshot.json` (`272,451 B`).
  - Visual inspection of `/tmp/risk_pulse_s21.png` (`1440x900`) and `@swe` `playwright-cli` desktop/mobile (`375x812`) break-test report: warm alabaster Editorial Financial Instrument tokens verified verbatim against `DESIGN.md`, `0` console errors, `0` clickable divs, `0` SVG `NaN` paths, working experimental overlay toggle + amber banner, `localStorage` exposure calculator + Reset + Undo, and offline/fetch-error bundled snapshot fallback + Retry.
  - `colab usage`: `Active assignments: 0`, `199.91 CU` remaining; sibling `id-macrofinancial-regimes` untouched (`f089ca8`).
- **Contract & Caveat Verification (`6/6` `S2.0` UX Caveats + Zero-Jargon Law `PASS`):**
  - Zero internal IDs or econometric jargon visible across all `3` default tabs; technical audit ledger gated strictly inside collapsed `"Methodology & Audit Details"` accordion.
  - All `5` killed targets excluded from Risk Pulse forecasts and disclosed exclusively in `"What Failed Our Backtest"`; BI `EMP` enforces `is_forecast === false` with historical-only banner; IHSG `Calm` badge contextualized beside `1Y drawdown -43.6%` and `-14.36%` (`4,411.6` pts) floor; early-2005 IHSG nulls segmented cleanly; IHSG overlay labeled explicitly as 60-day macro floor; `id_cpi_m` triggers zero false stale alert.
- **Non-Blocking Polish Items Queued for `S2.2` (Before Public Vercel Deploy):**
  1. Clarify Proof tab monitor card (`5` 20-day monitors + `1` downgraded 60-day `fx_q90_60d` monitor labeled `"Downgraded 60-day monitor (not plotted)"`) so the `+7.3% to +12.2%` claim aligns strictly with the four 20-day tail bands.
  2. Make dynamic takeaway/sign copy future-snapshot-safe (`buildFxTakeaway`, `buildIhsgTakeaway`, `diff_vs_baseline_pp < 0`, negative `dm_nw_t` formatting in `TrackRecordView.tsx:430`).
  3. Add keyboard (`ArrowLeft`/`ArrowRight`) and touch inspection parity to `BiPressureView.tsx`, bump secondary mobile tap targets (`Refresh`, range pills, exposure presets, `Undo`) to `min-h-[44px]`, and match `ExposureStressCheck.tsx` live `onChange` upper clamps to `loadPreferences`.
  4. Switch `vercel.json` `installCommand` to `cd web && npm ci` (keeping Project Root Directory at `.`) and lazy-import `bundled_snapshot.json` inside the `catch` fallback of `useRiskSnapshot.ts` to trim initial JS payload by `~87 kB` gzip.

---

## Slice `S2.0b` - Forward 20-Day Probability Fan & Terminal Density Data (`feat/s20b-forward-fan-data` @ `ee12a5d`)

- **Reviewers:** `@orchestrator` (Layer 1) + Isolated Tier 2 `research` Subagent (`760a091d-0a64-4056-b2e9-8081e2a1975a`, fresh read-only context)
- **Date:** `2026-12-30`
- **Verdict:** **`PASS` (Zero Blocking Defects; Merged to Local `main` @ `ee12a5d`; `S2.2` Dark-First Terminal Redesign Unlocked for `@swe`)**
- **Independent Gate Verification:**
  - `python3 scripts/verify_colab_proof.py`: `PASS` (`7` passing receipts; twin `20261230T111141Z` & `20261230T111226Z` bit-identical across `OUT_SHA256_SNAPSHOT=610e72c1a293...` and `OUT_SHA256_BUNDLE=61150461369a...`, `40s`/`38s`, `active_assignments_after: 0`)
  - `pytest -q --tb=short`: `PASS` (`27/27`), `ruff check scripts/ tests/`: `PASS`, `mypy --strict scripts/ tests/`: `PASS` (`10` files), `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`)
  - `colab usage`: `Active assignments: 0`, `199.91 CU` remaining; Phase 1 sealed files and `id-macrofinancial-regimes` (`f089ca8`) untouched.
- **Verified Forward Fan Math:**
  - Strict causality verified (`i + h <= last_t0` across `h = 1..20`, counterfactual mutation bit-identical), monotonic `p05..p95` across all `21` steps (`0..20`), exact `0.0` Rp parity on `usd_idr` (`p90 = 18705.2`, `p95 = 18802.4`), `16`-bin `terminal_distribution` summing to `99.99%` (`usd_idr`, `n=6866`) and `100.02%` (`ihsg`, `n=6482`), total snapshot `283,130` bytes (`< 400 KB`).
- **Non-Blocking Schema/UI Caveats Routed to `@swe` (`S2.2`):**
  1. Compute user-facing `%` change fan tooltips from simple `(level / spot - 1) * 100` (not raw log-return `p*_pct`) so IHSG percentages match exact arithmetic against `spot`.
  2. Style/label outer bins (`0` and `15`) of `terminal_distribution` as open-ended tails (`<= low` / `>= high`) since `1%` extreme tails fold into the edge bins.
  3. Label IHSG's `forward_fan` explicitly as **20-Day Terminal Close Fan (`p05` `4,575.8`)** vs horizontal **Worst Intra-20d Drawdown Floor (`1-in-20` `4,411.6`)**, and format forward x-axis steps cleanly as **`+5d`, `+10d`, `+15d`, `+20d` trading days** (weekday stepping does not skip local market holidays).

---

## Slice `S2.0c` - Macro Vitals, Cross-Market Links, Crisis Analogs & 2026 Breach Replay (`main` @ `8f45b16`)

- **Reviewers:** `@orchestrator` (Layer 1) + Isolated Tier 2 `research` Subagent (`79eb74f4-aa60-41e8-abe2-2005b32cb54e`, fresh read-only context)
- **Date:** `2026-12-30`
- **Verdict:** **`PASS` (Zero Blocking Defects; Merged to Local `main` @ `8f45b16`; `S2.3a` Open-Canvas Rebuild Unlocked for `@swe`)**
- **Independent Gate Verification:**
  - `python3 scripts/verify_colab_proof.py`: `PASS` (`7` receipts; twin `20261230T121413Z` & `20261230T121455Z` bit-identical across `OUT_SHA256_SNAPSHOT=67a28be4f5e8...` and `OUT_SHA256_BUNDLE=bd34c1c6fc81...`, `script_sha256=a2bfe72be643...`, `active_assignments_after: 0`)
  - `pytest -q --tb=short`: `PASS` (`28/28`), `ruff check scripts/ tests/`: `PASS`, `mypy --strict scripts/ tests/`: `PASS` (`10` files), `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`, `net_logic_loc=394`, `risk_paths=[]`)
  - `data/live/risk_snapshot.json`: `316,392` bytes (`< 400,000`), `schema_version: 1`, all `10` prior top-level keys identical to `main` (`2fbbff2`), `4` additive blocks (`macro_vitals`, `cross_market`, `crisis_analogs`, `live_2026_replay`), `id_cpi_m` excluded from `macro_vitals`.
  - Phase 1 sealed files (`data/raw/*`, `data/processed/*`) and sibling `id-macrofinancial-regimes` untouched.
- **Verified Key Outputs & Non-Blocking UX Caveats Routed to `@swe` (`S2.3a`/`S2.3b`):**
  1. `live_2026_replay[asset].rows` column order is `[date, px, band_1in10, band_1in20, exp_macro_band, breach_1in20, breach_1in10]` - indices `2,3` are `(1-in-10, 1-in-20)` while indices `5,6` are `(1-in-20, 1-in-10)`. Map explicitly so UI never swaps breach flags.
  2. `id_us_spread_10y` pairs monthly average ID 10Y (`2026-11-01`, `7.28%`) with daily US 10Y (`2026-12-28`, `5.04%`), while `spread_pct_60m` (`18.3%`) uses month-end US 10Y. Surface both dates clearly.
  3. `eido_vs_ihsg` compares EIDO US close (`2026-12-29`, `America/New_York`) with IHSG IDX close (`2026-12-30`, `Asia/Jakarta`). Show date context subtly.
  4. `bi_reserves` (`TRESEGIDM052N`, `$135.66 bn`, `2026-10`) excludes gold and uses simple MoM (`+0.8%`). Label accurately as ex-gold reserves.
  5. `live_2026_replay` evaluates IHSG intra-20d drawdown floor (`hit_1in10: 35.2%`, `hit_1in20: 23.3%` during `-41.11%` YTD selloff) vs USD/IDR close-to-close (`12.8%` / `4.3%`). Contrast explicitly against `ihsg.forward_fan` (`close_to_close_fhs_ewma`).
  6. `cross_market` (`-0.34 / -0.37 / -0.38`, `n=5,296`) compares ECB fixing (~`19:15-20:15 WIB`) vs IDX `16:00 WIB` close - label as descriptive same-date link, not predictive lead.
  7. `crisis_analogs` X-axis is asset-own trading days from episode peak/trough (`gfc_2008`, `taper_2013`, `covid_2020`, `curr_2026`); note `curr_2026` anchor is hindsight Q1 extreme.

---

## Slice `S2.3a` - Open-Canvas v2 Shell, Typed Schema & 3-Mode Hero Stage (`main` @ `e8b8f7b`)

- **Reviewers:** `@orchestrator` (Layer 1) + Isolated Tier 2 Audit (Round 1 flagged 2 blocking defects on `c4c3bd4`, both fixed in Round 2 commit `a0fce81`)
- **Date:** `2026-12-30`
- **Verdict:** **`PASS` (Zero Blocking Defects; Merged to Local `main` @ `e8b8f7b`; `S2.3b` Unlocked for `@swe`)**
- **Independent Gate Verification (`a0fce81`):**
  - `python3 scripts/verify_colab_proof.py`: `PASS`
  - `cd web && npm run typecheck`: `PASS` (`0` errors, synced `sha256=67a28be4f5e8`)
  - `cd web && npm run lint`: `PASS` (`0` errors, `0` warnings)
  - `cd web && npm test`: `PASS` (`9/9` Vitest tests, including open-ended tail bin regression test)
  - `cd web && npm run build`: `PASS` (`1.57s`, lazy `snapshot-*.js` chunk `99.85 kB` gzip kept out of initial bundle)
  - `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`, `net_logic_loc=4294`, `risk_paths=[]`)
- **Round 2 Blocking Fixes Verified:**
  1. Open-ended `terminal_distribution` bin labels/tooltips in `HeroFanChart.tsx` fixed to `<= firstBin.high` (bin 0) and `>= lastBin.low` (bin 15), matching `scripts/build_live_risk_snapshot.py` clamping.
  2. Mobile tap targets in `TopBar.tsx` (theme toggles, Retry) and `HeroStage.tsx` (`1M/3M/6M/1Y`) bumped to `min-h-[40px]`.
- **Remaining Work Routed to `@swe` (`S2.3b`):**
  - Replace temporary lower tabbed bridge in `App.tsx` with the 4 inline card-free open-canvas bands (`Macro Vitals`, `Stress Simulator`, `BI Currency Pressure`, `Accountability & BS-Detector`), delete 3 zero-importer legacy components (`HeaderNav.tsx`, `HeroRiskCards.tsx`, `DownsideBandChart.tsx`), update `vercel.json` to `cd web && npm ci`, and run full desktop/mobile dark+light Playwright visual break-testing.

---

## Slice `S2.3b` - Inline Open-Canvas v2 Lower Bands, Cleanup & Visual Verification (`main` @ `5dc4393`)

- **Reviewers:** `@orchestrator` (Layer 1 + visual inspection of 3 full-page screenshots) + Isolated Tier 2 `research` Subagent (`6e54ab51-7b2d-4bed-b8c3-03c9a0bc17b9`, fresh read-only context)
- **Date:** `2026-12-30`
- **Verdict:** **`PASS` (Zero Blocking Defects; Merged to Local `main` @ `5dc4393`; Ready for Final `intent-grill` Before Push/Deploy)**
- **Independent Gate Verification (`5bd6598`):**
  - `python3 scripts/verify_colab_proof.py`: `PASS`
  - `cd web && npm run typecheck`: `PASS` (`0` errors, synced `sha256=67a28be4f5e8`)
  - `cd web && npm run lint`: `PASS` (`0` errors, `0` warnings)
  - `cd web && npm test`: `PASS` (`13/13` Vitest tests)
  - `cd web && npm run build`: `PASS` (`1.80s`, lazy `snapshot-*.js` chunk `99.85 kB` gzip kept out of initial bundle)
  - `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`, `net_logic_loc=4509`, `risk_paths=[]`)
  - Playwright headless dark/light/mobile checks (`0` console errors/warnings, `0` horizontal overflow, `0` SVG `NaN` paths, `0` clickable divs, Undo & theme persistence & offline fallback verified).
- **Non-Blocking Polish Notes Surfaced for Final `intent-grill`:**
  1. Mobile `375px` `TrackRecordView` tables horizontally scroll inside `overflow-x-auto`, hiding `OBSERVED VS TARGET` and `WHY IT FAILED` until swiped.
  2. FX invoice cost delta `+Rp 33,080,000` pairs red (`--down`, adverse cost) with `+` right below green `+1.8%` USD/IDR rate move.
  3. `formatRp` negative-zero / `+Rp 0` edge case (`format.ts:69-77`).
  4. `MacroVitalsBand` `eido_vs_ihsg` footnote omits explicit IHSG close date (`30 Dec 2026`).
  5. `TrackRecordView` KPI tile wording (`6` monitors vs `4` plotted 20d bands), hardcoded `"five"` / `(+1.96%)` / `maxCalX` only checking `replay.ihsg`.
  6. `BiPressureView` `onPointerLeave` should guard `pointerType === 'mouse'` for touch stickiness.
  7. Light-mode `--up` (`#008a3e` on `#ffffff`) is `4.46:1` (0.04 below AA `4.5:1`); stale `OKLCH` reference in `docs/FEATURE_MAP.md:21`.

---

## Slice `S2.3c` - Approved Pre-Push Polish (`1A` + `2A` + Mobile Readability + AA Contrast) (`main` @ `7e63ee8`)

- **Reviewer:** `@orchestrator` (Layer 1 diff & visual verification of light desktop + dark mobile screenshots)
- **Date:** `2026-12-30`
- **Verdict:** **`PASS` (Zero Blocking Defects; Merged to Local `main` @ `7e63ee8`; Ready for Unified Monorepo Integration into `id-macrofinancial-regimes`)**
- **Independent Gate Verification (`2bf95b4`):**
  - `python3 scripts/verify_colab_proof.py`: `PASS`
  - `cd web && npm run typecheck`: `PASS` (`0` errors)
  - `cd web && npm run lint`: `PASS` (`0` errors, `0` warnings)
  - `cd web && npm test`: `PASS` (`14/14` Vitest tests)
  - `cd web && npm run build`: `PASS` (`1.50s`, lazy `snapshot-*.js` chunk `99.85 kB` gzip kept out of initial bundle)
  - `verify-hygiene.sh --base main --json .`: `PASS` (`6/6`, `net_logic_loc=278`, `risk_paths=[]`)
- **All 7 Polish Items Verified Fixed:**
  1. Mobile `375px` `TrackRecordView` renders stacked hairline rows (`md:hidden`) for both Surviving Monitors (`8`) and Killed Claims (`5`), zero horizontal swipe required.
  2. `ExposureStressCheck` FX invoice delta displays `Rp 33,080,000 higher bill` in red (`--down`) without leading `+` clash under green `+1.8%`.
  3. `formatRp` rounds scaled absolute value before checking zero (never `-Rp 0` / `+Rp 0`).
  4. `MacroVitalsBand` `eido_vs_ihsg` displays both EIDO (`29 Dec 2026`) and IHSG (`30 Dec 2026`) close dates.
  5. `TrackRecordView` KPI line, `fx_q90_60d` skill, `killedClaims.length`, and `maxCalX` derived dynamically from `proof.models` / all plotted dots.
  6. `BiPressureView` `onPointerLeave` guarded with `e.pointerType === 'mouse'` for mobile touch stickiness.
  7. Light-mode `--up` updated from `#008a3e` to `#00823a` (`4.94:1` AA on `#ffffff`) in both `web/src/index.css` and `DESIGN.md`.
- **Cleanup:** Rejected unmerged branch `feat/s22-dark-terminal-fan` deleted (`ede73f5`).

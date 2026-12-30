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

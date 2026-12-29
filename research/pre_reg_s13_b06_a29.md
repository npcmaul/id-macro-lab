# Pre-Registration Protocol: Wave 1 Slice `S1.3` (`B06` + `A29`)

Locked by `@orchestrator` on `2026-12-29` BEFORE downloading any benchmark or inflation-forecast series.
Operator decisions: `Q1: A` (run `S1.3` now), `Q2: A` (3 free benchmarks, `|r| >= 0.30` kept), `Q3: A` (3-way causal ex-ante check).
All downloads and estimates run strictly on **Google Colab CPU** via `bash scripts/run_on_colab.sh`.
Zero observations dated `>= 2026-01-01` may be saved, inspected, or modeled (`B09` stays sealed); truncate in memory before any write.

---

## 0. Scope Split (Same Pattern As `S1.2a` / `S1.2b`)

- **`S1.3a` (this dispatch):** fetch + compute + tests + processed outputs + receipts (`<= 380` net logic LoC).
- **`S1.3b` (later dispatch):** append results to `notebooks/id_macrofinancial_regimes.ipynb` under `research/notebook_contract_s12b.md` rules.
- Results text is written only from `data/processed/s13_summary.json`, never from memory.

---

## 1. Track `B06` - External Stress Benchmarks

### Question, Locked Rule, Stop Rule (`riset-lanjutan.csv` `B06`)

- **Question:** Does the locked Index 1.0 (`data/raw/index_1_0_baseline.csv`, sign convention: higher = worse conditions) move with independent market-stress gauges?
- **Prior failure (`A03`, `K06`):** stocks `-0.24` / `-0.26`, reserves `0.01` / `-0.02`; label "financial stress index" banned.
- **Pass rule per benchmark:** Pearson `r >= +0.30` (expected sign positive) in BOTH the full sample and the ex-`1997Q3-1999Q4` sample.
- **Slice verdict:** label upgrade is allowed only if `>= 2` of 3 benchmarks pass. Otherwise `B06` closes and "Macro Conditions Index" becomes permanent.
- **Stop rule:** this is attempt 2 (attempt 1 = `A03`). A fail here is final; no third benchmark hunt, no lowered threshold.
- **Descriptive only:** report `r`, `N`, window; no p-values (house rule).

### Pre-Registered Benchmarks (Exact Sign, Window, Source)

1. **`fx_rv` - Realized USD/IDR volatility (expected `r > 0`):**
   - Primary: BIS daily USD exchange rates (`WS_XRU_D`, Indonesia, rupiah per USD); quarterly realized vol = `sqrt(sum(daily_log_return^2))` within the quarter.
   - Fallback (only if BIS daily does not cover `1991Q1`): within-quarter std of monthly log changes from IMF IFS monthly IDR/USD end-of-period, flagged `fx_rv_source = monthly_fallback` in the summary.
   - Window: `1991Q1-2025Q4` (`N=140`) and ex-AFC (`N=130`).
2. **`bond_spread` - Indonesia 10Y minus US 10Y (expected `r > 0`):**
   - Primary: FRED `IRLTLT01IDM156N` minus FRED `GS10`, quarterly means.
   - If no free Indonesia 10Y series exists: mark `BLOCKED`, count as FAIL, never substitute a short-rate or EMBI proxy.
   - Window: first full quarter available to `2025Q4`; if it starts after `1999Q4`, full and ex-AFC samples are identical and MUST be labeled so.
   - Minimum `N = 40` quarters, else `UNTESTABLE` = FAIL.
3. **`crisis_dummy` - IMF Laeven-Valencia (2020) systemic crisis quarters (expected `r > 0`, point-biserial):**
   - Dummy = 1 in quarters inside any Indonesia banking, currency, or sovereign crisis year listed in the published database; record the exact source rows.
   - If the dummy is constant (all 0) in the ex-AFC sample: `UNTESTABLE` = FAIL in that sample.

### Mechanical-Overlap Diagnostic (Locked Before Seeing Data)

- `fx_rv` shares information with the `kurs` ingredient; `bond_spread` shares it with `bunga`.
- Recompute each correlation against the 4-indicator leave-overlap index (same construction, overlap ingredient removed, weights `0.25`).
- A benchmark counts as an **independent pass** only if it also clears `r >= 0.30` in both samples on the leave-overlap index.
- The label upgrade requires `>= 2` independent passes; plain passes alone get the caveat "mechanical overlap".

---

## 2. Track `A29` - Ex-Ante Real-Rate Check (Inflation-Weight Reversal)

### Question & Known Problem

- **Problem (`A29`, `K22`):** ex-post `interest_rate_real = bunga - infl` gives inflation a net weight of `-0.032127/pp` in `real__locked`, so the 2022 inflation spike pulls the index down and the `2020Q1` recovery shortens to `9Q`.
- **Prior check was not causal:** the `A29` audit proxy used `infl_{t+4}` (perfect foresight). It may be reported only as an "oracle upper bound", never as a result.
- **Question:** Does the reversal and the `9Q` recovery survive causal (no look-ahead) measures of expected inflation?

### Three Pre-Registered Variants (Only `interest_rate_real` Or The Ingredient Set Changes)

1. **`exante_ar1`:** recursive direct 4-quarter-ahead AR(1) forecast of YoY CPI inflation, re-estimated each quarter `t` on data through `t` only.
   - Training history from IMF CPI Indonesia (earliest available, target `>= 1981Q1`) so `1991Q1` has a real burn-in.
   - If pre-1991 CPI is unavailable: expanding window from `1991Q1`, first 12 quarters flagged `burn_in`, disclosed.
   - Real rate = `bunga_t - E_t[infl_{t+4}]`.
2. **`no_infl_4ind`:** drop the separate `infl` ingredient; keep `pdb`, `kurs`, `kredit`, ex-post real rate; weights `0.25`.
3. **`weo_forecast`:** IMF WEO Historical Forecasts database, Indonesia CPI inflation.
   - For quarter `t`, use the latest vintage published on or before the last month of `t`; expected inflation = that vintage's forecast for calendar year `year(t) + 1`.
   - Annual, step-wise, non-quarterly: disclose. Quarters without a vintage are `NA` and reported as coverage, not filled.
   - Cross-check only: it never overrides variants 1-2.

### Construction & Outputs

- Rebuild each variant with exactly the `real__*` construction in `scripts/run_canonical_core.py` (3 credit versions: locked, flipped, removed); nothing else changes.
- Report per variant x credit version: net inflation weight per `+1 pp` (analytic, same formula as `net_infl_coef_per_1pp`), `2020Q1` recovery quarters (B14 rule: 8Q baseline, 2 consecutive quarters), top-10 peak overlap with `2005Q4-2006Q3`, safe core `K2`, `K3a` (`1998Q3`), `K3b` (`2020Q2`).

### Reading Rules (Fixed In Advance)

1. **Reversal "resolved"** only if net inflation weight `>= 0` in `>= 2` of 3 variants for `real__locked`.
2. **`K22` "specification artifact"** if `2020Q1` recovery differs from `9Q` by `> 2` quarters in `>= 2` of 3 variants; otherwise "`9Q` survives causal checks".
3. Safe core break in any variant is reported as a headline, not buried.
4. Never write "true real rate" or "expectations-anchored"; write "causal proxy for expected inflation".

---

## 3. Execution & Gates

- `scripts/fetch_s13_inputs.py` (1 Colab receipt) -> `data/raw/s13_benchmarks_1991_2025.csv`, `data/raw/s13_inflation_forecasts_1991_2025.csv`, entries in `data/MANIFEST.json` (URL, HTTP status, SHA-256, coverage).
- `scripts/run_s13_b06_a29.py` (2 Colab receipts, bit-identical output bundle) -> `data/processed/b06_external_benchmarks.csv`, `data/processed/a29_exante_real_rate.csv`, `data/processed/s13_summary.json`.
- `tests/test_s13_b06_a29.py`: thresholds `0.30`, sign, windows, zero `>= 2026` rows, no look-ahead (forecast at `t` unchanged when data after `t` is perturbed), summary-to-CSV consistency.
- Generic `User-Agent` (`macro-data-fetch/1.0`); max 4 Colab sessions; on `HTTP 503` / `outcome: 5` stop at once; `colab stop --all` after every session.
- Gates: `pytest -q`, `ruff`, `mypy --strict`, `python3 scripts/verify_colab_proof.py`, `scripts/verify-hygiene.sh --base origin/main`.
- Any later change to Sections 0-3 is an Amendment (`A3`, ...) appended below, stating what was known when it was written.

---

## Amendment A3 - Fetch Outcomes & Source Deviations (2026-12-29, Before Compute)

Recorded after Colab CPU fetch receipt `data/colab_runs/20261229T091510Z-fetch_s13_inputs_.json` (`exit_code: 0`, `active_assignments_after: 0`) and before writing or executing `scripts/run_s13_b06_a29.py`. No `B06` correlations or `A29` regressions had been computed when this amendment was written.

1. **`fx_rv` fallback (`fx_rv_source = monthly_fallback_fred`):** BIS daily `WS_XRU` (`D.ID.IDR.A`) returned `HTTP 503` (zero retries per rule), and legacy IMF IFS SDMX 2.1 returned `HTTP 404`. Monthly fallback used FRED `CCUSMA02IDM618N` (`HTTP 200`, 140/140 quarters, `1991Q1-2025Q4`). Realized vol is computed as the within-quarter sample standard deviation of monthly log changes.
2. **`bond_spread` (`BLOCKED` = FAIL):** FRED `IRLTLT01IDM156N` returned `HTTP 404`. No proxy or short-rate substitute is used. `FRED GS10` returned `HTTP 200` and is stored for provenance, while `bond_spread` stays blank and counts as `BLOCKED` / `FAIL`.
3. **`crisis_dummy` (`BLOCKED` = FAIL):** Both automated raw CSV endpoints (`lv_2020_github` and `lv_2020_imf` `GMD.csv`) returned `HTTP 404`. Because no machine-readable source rows were retrieved on Colab, `crisis_dummy` is left all-0 (`lv_raw_rows_count = 0`) and explicitly flagged `BLOCKED` / `FAIL` rather than hardcoded without downloaded source rows. Published Laeven-Valencia (2020) Indonesia banking crisis dates (`1997-2001`) are noted qualitatively only and never scored as a pass.
4. **`imf_cpi_m` (OK):** IMF SDMX 2.1 `CPI/IDN.CPI._T.IX.M` returned `HTTP 200`, covering `1980Q1-2025Q4` (184 quarters; YoY `1981Q1-2025Q4`, 40-quarter pre-1991 burn-in for `exante_ar1`). FRED `IDNCPIALLMINMEI` (`HTTP 200`) was fetched alongside as provenance backup.
5. **`weo_forecast` (`UNAVAILABLE` / `BLOCKED`):** IMF WEO historical `.ashx` bulk URLs (`2007-2008` April/October) returned `HTTP 404` on 4 consecutive endpoints; the loop halted early per non-retry hygiene. `weo_quarters_covered = 0`; no values are filled or interpolated. Track `A29` evaluates the 2 available causal variants (`exante_ar1`, `no_infl_4ind`). Section 2 reading rules keep the exact `>= 2` threshold: reversal is `"resolved"` only if both available variants have net inflation weight `>= 0` in `real__locked`, and `K22` is `"specification artifact"` only if both available variants differ from `9Q` by `> 2` quarters.

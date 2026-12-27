# Pre-Registration Protocol: Wave 1 Slice `S1.2a` (`B11` + `B08`)

Locked by `@orchestrator` on `2026-12-26` BEFORE fetching external global-factor series or live vintage snapshots.
All data downloads, transformations, and estimations execute strictly on **Google Colab CPU** (`scripts/run_s12_b11_b08.py` via `bash scripts/run_on_colab.sh`, `Active assignments: 0`).
Zero observations dated `>= 2026-01-01` may be saved, inspected, or modeled (`B09` holdout remains strictly sealed until official `2026Q4` GDP release).

---

## 1. Track `B11` - Global vs. Domestic Variance Share (Q1: A, Q2: A)

### Research Question & Null/Stop Boundary

- **Question:** How much of the variance in Indonesia's 9-version macro-conditions composite (`1991Q1-2025Q4`) and its 5 constituent indicators (`infl`, `pdb`, `kurs`, `kredit`, `bunga`) co-moves with pre-registered external global factors?
- **Non-Causal Boundary:** Descriptive variance decomposition only. Never interpret `R^2` or Shapley shares as causal structural shocks (`K14`).
- **Crisis-Dependence Criterion (`riset-lanjutan.csv` `B11`):** If full-sample `R^2` drops by `> 0.20` (20 percentage points) when excluding `1997Q3-1999Q4`, explicitly report "crisis-driven global variance share" as a headline finding.

### Pre-Registered 4-Factor Open-Data Regressors (`1991Q1-2025Q4`, Truncated `<= 2025Q4`)

All 4 factors are fetched from free public endpoints (FRED CSV) on Google Colab CPU, strictly truncated at `<= 2025-12-31`, aggregated to quarterly frequency (`1991Q1-2025Q4`, `N=140`), and logged with exact URL, HTTP status, and SHA-256 in `data/MANIFEST.json`:

1. **`us_10y_rate` (US 10Y Treasury Yield):** FRED `GS10` (quarterly mean of monthly percent level; fallback `DGS10` quarterly mean).
2. **`vix_level` (Global Risk Aversion):** FRED `VIXCLS` (quarterly mean of daily CBOE VIX; logged as level and checked for zero missing quarters over `1991Q1-2025Q4`).
3. **`global_comm_yoy` (Global Commodity Price YoY):** FRED `PALLFNFINDEXQ` (IMF Global Price Index of All Commodities, quarterly YoY log/pct change `100 * ln(P_t / P_{t-4})`; pre-registered fallback if FRED series starts after `1990Q1`: `PPIACO` US Producer Price Index All Commodities quarterly mean YoY, with exact fallback disclosed in summary JSON).
4. **`partner_gdp_yoy` (Trade-Weighted Partner Real GDP Growth YoY):** Quarterly YoY log/pct real GDP growth across Indonesia's 3 major macro anchors:
   - US: FRED `GDPC1` (weight `0.40`)
   - Japan: FRED `JPNRGDPEXP` (fallback `NAEXKP01JPQ661S`, weight `0.30`)
   - China: FRED `CHNGDPNQDSMEI` (fallback `NGDPRXDCCNA` or quarterly YoY over available spans, weight `0.30`)
   - **Pre-registered missing-span rule:** For early quarters where a partner series is unavailable before its official start date (e.g., China quarterly GDP before 1992-1993), re-normalize partner weights proportionally over available partners and log the exact coverage start quarter per partner in `s12_b11_b08_summary.json` so zero rows are silently dropped.

### Estimation & Inference Specification

- **Dependent Series (`14` total):** All `9` index specifications from `data/processed/index_9versions_1991_2025.csv` plus all `5` core indicators (`infl`, `pdb`, `kurs`, `kredit`, `bunga`).
- **Sample Windows:**
  1. **Full Sample:** `1991Q1-2025Q4` (`N=140`; `N=133` for `gap__*` where first 7 quarters are blank).
  2. **Ex-AFC Sample:** Full sample excluding `1997Q3-1999Q4` (`10` quarters removed).
  3. **Rolling `40Q` Causal Windows:** Backward-looking windows `[t-39 .. t]` (`N=40` each) across the series so zero future quarters enter window `t`.
- **Statistical Primitives (100% Deterministic):**
  - OLS regression with intercept + Newey-West HAC standard errors (`maxlags=4` for quarterly data).
  - Exact `2^4 = 16`-subset **Shapley / LMG `R^2` decomposition** across the 4 global factors, verifying `abs(sum(shapley_j) - r2) < 1e-10`.
  - **Moving-Block Bootstrap `90%` Confidence Intervals:** Block length `L=4` quarters, `B=500` deterministic replicates with pinned seed `20261226`, reporting `(p05, median, p95)` for both `R^2` and `adj_R^2`.

---

## 2. Track `B08` - Quarterly Data Vintage & SHA-256 Revision Tracker (Q3: A)

### Research Question & Acceptance Rule

- **Question:** Do live public FRED/IMF/BIS data revisions (vs. the frozen `2025-12` archive snapshot in `data/raw/`) alter `K05` (ex-1997-99 correlation `>= 0.90`), `K07` (credit-sign sensitivity), or the safe-core invariants (`K2` `1997-99 > 2020-21` mean, `K3a` `1998Q3` peak, `K3b` `2020Q2` peak) across the 9-version specification curve?
- **Acceptance Criterion (`riset-lanjutan.csv` `B08`):** Report exact SHA-256 diffs, max absolute and max `%` revisions per series, flag any series with `> 5%` revision drift (contextualizing the historical 25% credit revision), and verify whether `K05`, `K07`, and `K2/K3a/K3b` keep direction across the fresh vintage `v1`.

### Hard Quarantine & Transparency Rules

- **Strict `<= 2025Q4` Ingest Filter:** Fetch public FRED/BIS/IMF series listed in `research/paket-riset-archive/5-UNTUK-AGENT-AI/rancangan-riset/kode-inti/unduh.sh` + `QIDPAM770A` strictly on Google Colab CPU. Immediately filter out every row with year `>= 2026` BEFORE saving snapshots under `data/vintages/v1_2026_12/`. Assert `zero_2026_rows == true` across every saved vintage CSV.
- **Zero Fabrication on Upstream Errors:** If any public endpoint returns HTTP 4xx/5xx or timeout, stop retrying after 1 clean attempt, log exact status in `s12_b11_b08_summary.json`, and run vintage comparison across all verified fetched series without inventing missing series.
- **Two-Stage Colab Execution Pattern:**
  1. Fetch & quarantine `<= 2025Q4` global factors (`data/raw/global_factors_1991_2025.csv`) and vintage snapshots (`data/vintages/v1_2026_12/`) on Google Colab CPU (`--fetch-quarantine`).
  2. Run deterministic compute (`--payload-hex`) **2x on Google Colab CPU** via `bash scripts/run_on_colab.sh scripts/run_s12_b11_b08.py --payload-hex "$HEX"` (with `sleep 2` between runs) proving bit-identical output SHA-256 bundles and `Active assignments: 0`.

---

## 3. Amendment `A1` (2026-12-26, before any `B11` or `B08` estimate was computed)

**State of knowledge when written:** factor inputs and vintage snapshots had been fetched and inspected; no `R^2`, Shapley share, or revision figure had been computed (the only compute attempt stopped at a Colab `HTTP 503`). Sections 1-2 above are kept unedited as the audit trail. Where they conflict with this section, `A1` wins.

### `A1.1` Correction of an `@orchestrator` error: China GDP series was nominal

- **Error:** Section 1 named FRED `CHNGDPNQDSMEI` as real GDP. FRED titles it "Current Prices" (nominal, yuan) and it stops at `2023Q3`. It made the composite jump from `4.29` (`1992Q4`) to `13.07` (`1993Q1`), which is Chinese inflation plus a change in country mix, not partner demand.
- **Fix (constant weights in all 140 quarters, no re-normalization):**
  - US `0.40`: FRED `GDPC1`, quarterly YoY.
  - Japan `0.30`: FRED `JPNRGDPEXP` quarterly YoY from `1995Q1`; `1991Q1-1994Q4` uses World Bank `NY.GDP.MKTP.KD.ZG` (`JPN`), same annual value in each quarter.
  - China `0.30`: World Bank `NY.GDP.MKTP.KD.ZG` (`CHN`), same annual value in each quarter (`1991-2025` coverage confirmed: 35 of 35 years).
  - Annual percent `g` is converted to log growth `100 * ln(1 + g / 100)` so units match the quarterly series.
- **Disclosure 1:** weights are round, pre-set numbers. They are NOT measured trade shares; never write "trade-weighted". Use "fixed-weight partner growth composite".
- **Disclosure 2:** an annual value placed in `Q1-Q3` contains later quarters of the same year. Rolling windows are backward-looking in window membership, but `partner_gdp_yoy` carries up to 3 quarters of within-year information. Never call the rolling result real-time.

### `A1.2` Commodity proxy label

`PALLFNFINDEXQ` YoY only starts `1993Q1`, so the locked fallback `PPIACO` applies. `PPIACO` is a US producer price index. Report it as "US producer prices, all commodities (pre-registered proxy)", never as a global commodity index.

### `A1.3` Two sensitivity specifications (`spec` column: `primary`, `imf_commodity`, `us_growth`)

- `imf_commodity`: replaces `PPIACO` with `PALLFNFINDEXQ` YoY, `1993Q1-2025Q4`.
- `us_growth`: replaces the partner composite with US `GDPC1` YoY (removes the weight choice and the annual step).
- Both run on all 14 dependent series and both samples. The rolling table stays `primary` only.

### `A1.4` Chance benchmark for persistent series

Interest rates, growth, and VIX are strongly autocorrelated, so 4 regressors can reach a high `R^2` by chance (Granger and Newbold 1974; Phillips 1986). For each dependent series and sample, refit after circularly shifting the whole 4-factor block by `s = 8..132` quarters on the 140-quarter ring (125 shifts, no random numbers), then apply the sample filter. Report `ar1_dep`, `r2_placebo_p50`, `r2_placebo_p95`, and `exceeds_placebo_p95`. This is a descriptive benchmark, not a p-value.

### `A1.5` Reading rules fixed in advance

1. A global share is called "above chance" only if `r2 > r2_placebo_p95` in the full sample.
2. "Crisis-driven" keeps the locked `> 0.20` drop rule. It is called "robust" only if the flag is identical in all three `spec` values.
3. Drop HAC p-values from every output (112 or more uncorrected tests invite misuse). Keep HAC SE and t-statistics as descriptive scale.
4. Bootstrap intervals of `R^2` are biased upward in small samples and may exclude the point estimate. Report them next to `adj_r2` and say so.

### `A1.6` `B08` hash semantics

Upstream files now contain 2026 rows, so a changed whole-file SHA-256 is expected and does NOT prove a historical revision. Revision verdicts come only from value comparisons on overlapping quarters `<= 2025Q4`. Set `sha_changed = na` where the frozen and upstream formats differ (`QIDPAM770A`, `CRDQIDAPABIS` if only the repo copy exists).

### `A1.7` Execution

- Split fetch and compute into `scripts/fetch_s12_inputs.py` (1 receipt) and `scripts/run_s12_b11_b08.py` (2 receipts), so fetched data keep their own proof.
- HTTP `User-Agent` must be generic (`macro-data-fetch/1.0`), never the project or user name.
- Maximum 4 Colab sessions for this slice. On `HTTP 503` stop at once; no probing sessions.

---

## 4. Amendment `A2` (2026-12-27, written AFTER all `B11` and `B08` results were known)

**Status:** correction of interpretation, not a new pre-registered rule. No number in `data/processed/` changes. Where Sections 1-3 conflict with this section on `B08`, `A2` wins.

### `A2.1` Correction of an `@orchestrator` error: the frozen snapshot is not from `2025-12`

- **Error:** Section 2 calls the frozen files "the frozen `2025-12` archive snapshot". `2025-12` (`2025Q4`) is the last quarter kept, not the download date.
- **Fact:** the frozen raw files were downloaded on 2026-12-25 (`kode-inti/SHA256SUMS-25des2026`, `kode-inti/README.md`; BIS copies `accessed_utc` 2026-12-25T22:41Z). Vintage `v1` was fetched on 2026-12-27 (receipt `20261227T092059Z`). The two downloads are about 2 days apart.
- **Evidence that both are the same release:** 18 of 20 raw files are byte-identical to the frozen files (`sha_changed = no`), `QIDPAM770A` has zero value difference, and all 6 rebuilt indicators differ only by 6-decimal rounding. `IMF_CPI_IDN_M` is the only file with `sha_changed = yes`; its rebuilt indicator also matches to rounding.

### `A2.2` What `B08` may and may not claim

1. **Allowed:** the download-to-indicator pipeline reproduces the frozen indicators, and the 5 verdicts, from an independent re-download of the same release.
2. **Not allowed:** "conclusions survive data revisions", "robust to vintages", "invariant to fresh data", or any wording that implies a revision was observed.
3. **`RQ4` status:** NOT YET ANSWERED. `B08` stays open. `v1` is the baseline for later comparisons.
4. **Closing rule (from `riset-lanjutan.csv` `B08`):** conclusions keep direction on 2 new versions. A version counts as new only if at least one core input series has a changed value on overlapping quarters `<= 2025Q4`. Rows `>= 2026` stay sealed (`B09`).
5. **Context to report:** the archive records an earlier credit revision of about 25 percent within 6 months, so a real revision can be large.

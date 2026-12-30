# Final Research Conclusion Lock (`Wave 1` / `S1.5`)

Date: `2026-12-30`
Anchor Commit: `c2b341a3e9aba5f1a7c32c1f3d012ef233bf0585` (`S1.1` through `S1.4b` merged on `main`)
Audit Gate: **PASS** - Tier 2 isolated audits (`S1.1`-`S1.4b`) + Tier 3 cross-vendor audit (`opencode/deepseek-v4.1-flash-free` in read-only detached worktree, `0` critical, `0` major, `3` minor) + parallel fresh-context Wave 1 audit (`0` critical, `3` docs-only SSoT findings remediated in `S1.5`).

This document is the single locked research conclusion contract for thesis/manuscript writing and Wave 2 (`S2.1`) product design.
Every claim below is tied to executed Colab CPU artifacts with SHA-256 receipts in `data/colab_runs/`.

---

## 1. Locked Findings Surviving All Falsification Tests

1. **Core 9-Version Invariants (`RQ1`, `S1.1`, `canonical_summary.json`):**
   - `K2` (`1997-1999` mean `>` `2020-2021` mean), `K3a` (`1998Q3` peak), and `K3b` (`2020Q2` peak) hold across all `9/9` grid versions (`3` rate definitions x `3` credit modes).
   - `level__locked` reproduces `index_1_0_baseline.csv` within `5e-5` (4-decimal rounding); one-sided banded `LDL^T` HP max linear residual is `5.96e-08` (`< 1e-7`).
   - **Mandatory `A29` qualification on `K3a`:** When inflation is dropped altogether (`no_infl_4ind` in `A29`), the `1997Q3-1999Q4` peak shifts from `1998Q3` to `1998Q1` in `flipped` and `no_credit` modes (`K2` and `K3b` still hold `6/6` across all available `A29` causal variants).
2. **Measurement Sensitivity & Recovery Spells (`RQ2`, `B05`, `B07`, `B14`):**
   - **Credit sign (`B05`):** Only `4/9` benchmark conclusions (`C1`, `C2`, `C3a`, `C3b`) hold across all 3 credit modes (`locked`, `flipped`, `no_credit`); `5/9` (`C4-C8`) fail or flip (`C6` in `locked` is `undecided`).
   - **Interest-rate definition (`B07`):** Verdict is `changes` (`K5`, `K6` flip across rate modes); ex-post `real__locked` embeds a negative net inflation weight of `-0.032127` per `+1 pp` (`-0.0321` rounded in `B07` audit).
   - **Recovery durations (`B14`):** `level__locked` recovers in `29/29/28` quarters (`4/8/12Q` baselines) after `1997Q3` and `18/>=24/18` after `2020Q1`. `8Q` censoring in `2020Q1` hinges on a `+0.004458` margin in `2024Q4` (`+0.004425` / `0.0044` on the 4-decimal rounded baseline, vs index SD `0.64`, caveat `A15`), and shifting post-2023 spliced rates by `-0.50 pp` flips `2020Q1` (`8Q`) from `>=24Q` to `18Q` (caveat `A28`).
   - **Placebo & FX recovery (`B14`):** `8Q` 3-pool Kaplan-Meier `q90` verdicts (`40` series-shock cells, descriptive only, zero p-values): `20 ordinary`, `19 undecided`, `1 unusual` (`2013Q3` index). `kurs_cumulative` (`8Q`) is censored in `3/4` shocks (`1997Q3 >=114Q`, `2013Q3 >=50Q`, `2020Q1 >=24Q`) and recovered in `7Q` after `2008Q3`.
   - **Credit-to-GDP Gap & LMDI (`B05`):** One-sided HP gap (`lambda=400000`) vs model-free `delta_20q_pp` disagrees on `21/140` signs and `40/139` 1-quarter moves. Basel `>10 pp` fires in `20.83%` of 12Q pre-shock quarters vs `25.00%` outside (`>2 pp`: `58.33%` vs `38.04%`). The `1997Q2-1998Q2` `+80.8 pp` jump (`83.2% -> 164.0%`) decomposes via LMDI into nominal credit `+114.8605 pp` and implied GDP `-34.0605 pp` (log real GDP YoY `-13.4689%`).
3. **Global Co-Movement (`RQ3`, `B11`, Amendment `A1`, `s12_b11_b08_summary.json`):**
   - `0/9` composite versions clear the 125-shift persistence-adjusted `p95` circular-shift chance benchmark in the full sample; only `1/14` total series (`bunga`, by `+0.000621`: `0.343048` vs `0.342426`, `ar1=0.8977`) exceeds `p95`.
   - `0/14` series trigger the `crisis_driven` rule (`> 0.20` `R^2` drop ex-`1997-99`) across all 3 specs (`primary`, `imf_commodity`, `us_growth`); `ex_1997_99` `R^2` rises on `13/14` primary series (only `kredit` declines).
   - Shapley decomposition max residual is `1.11e-16`; moving-block bootstrap `R^2` median exceeds point `R^2` on `84/84` rows (disclosed small-sample upward bias; always read next to `adj_r2`).
4. **Same-Release Pipeline Reproduction (`B08` `v1`, Amendment `A2`):**
   - Frozen raw files (`2026-12-25`) and `v1` (`2026-12-27`, ~2 days apart) represent the same release (`18/20` byte-identical, `1` `sha_changed=yes` `IMF_CPI_IDN_M` XML header/format diff, `1` `na` `QIDPAM770A` with `0.0` value diff; `6/6` rebuilt core indicators match within `4.9978e-07`; `5/5` verdicts `K05`, `K07`, `K2`, `K3a`, `K3b` reproduced).
   - This proves pipeline reproduction only; `RQ4` (historical revision robustness) remains **unanswered** under Amendment `A2`.
5. **External Stress Benchmarks (`B06` Final Attempt 2, Amendment `A3`, `s13_summary.json`):**
   - `1/3` independent passes (`< 2` required): `fx_rv` (`CCUSMA02IDM618N` monthly average fallback: `r_full=+0.648574` `N=140`, `r_ex_afc=+0.390199` `N=130`, leave-overlap dropping `kurs`: `+0.468391` / `+0.349081`); `bond_spread` (`HTTP 404`) and `crisis_dummy` (`HTTP 404`) are `BLOCKED` / `FAIL` with zero proxies.
   - Permanent locked label: **`Macro Conditions Index (permanent)`** (`upgrade_allowed: false`).
6. **Causal Ex-Ante Real-Rate Check (`A29`, Amendment `A3`, `s13_summary.json`):**
   - `exante_ar1` (recursive direct 4Q-ahead AR(1), strict no-lookahead guard) restores a positive net inflation weight (`+0.023423/pp` `locked`/`flipped`, `+0.029278/pp` `no_credit`, positive across all `140` quarterly `beta_t` values `[+0.014444, +0.035603]`), while `no_infl_4ind` yields negative net inflation weight (`-0.070053/pp` `locked`/`flipped`, `-0.093405/pp` `no_credit`); `weo_forecast` is `BLOCKED`; `oracle_infl_t_plus_4` is strictly excluded as an oracle upper bound only.
   - **Reading Rule 1 (inflation-weight reversal):** **`unresolved`** (`1/2` causal variants).
   - **Reading Rule 2 (`K22` `9Q` recovery):** **`9Q survives causal checks`** (`1/2` causal variants).
   - **Counterfactual `2020Q1` censoring finding:** `exante_ar1__locked` stays `censored (>=24Q)` even when `ar1_rr` is rescaled down to `sd = 3.5687` pp (`sd(expost_rr)`), because `ar1_rr` declines much less than `expost_rr` during the `2022` inflation spike (`2022Q2`: `-1.17` vs `-2.52` pp; `2022Q3`: `-0.94` vs `-3.53` pp relative to `2018Q1-2019Q4` baseline).
7. **External Policy Concordance (`B01`, Amendment `A4`, `s14_summary.json`):**
   - `32` pre-2026 episodes evaluated (`P33`/`P34` quarantined); `S35` IMF SRD (`1973-2014`) and `S38` Cobham (`1974-2023`) `OK`; `S37` (downloadable `HTTP 200` xlsx, non-row-keyed layout unparsed), `S29` (`HTTP 403`), and `S28` (`HTTP 404`) `BLOCKED`.
   - Locked primary `ex_p16` (`P16` flagged as prior-inspection leak): **`5/9` (`55.56%`)**, failing both `>= 10` comparable episodes and `>= 80%` agreement (`inclusive`: `6/10` = `60.0%`; `sepakat_ex_p16`: `5/8` = `62.5%`; `diperdebatkan_ex_p16`: `0/1` = `0.0%`; diagnostic `ex_p16_ex_p20`: `4/8` = `50.0%`).
   - Locked verdict: **`context_only`** (`pass_bar_met: false`). Policy codes serve strictly as descriptive historical context, never as validated covariates or causal indicators.
8. **Primary Indonesian Legal Verification Ledger (`B03`, Amendment `A4`, `s14_summary.json`):**
   - **`0/12`** pre-2026 non-`Verified` targets upgraded (`11` `blocked_by_portal_waf` with `peraturan.bpk.go.id` `12/12` `HTTP 403` and `jdih.kemenkeu.go.id` `11/11` `/search?` SPA shells; `1` `P29` `official_source_not_found_automated` on `setkab.go.id` press release; `peraturan.go.id` `8/8` `URLError`; `www.bi.go.id` `3/3` `ConnectionResetError`; `P33` `EXCLUDED_2026` with `0` HTTP requests).
9. **Literature Gap Audit (`B02` + `A13`, `research/a13_fulltext_audit.md`):**
   - **`0/9`** opened full texts (`6` with `1997-1999` AFC in sample including `B074`, `3` post-AFC including `B073`) report crisis-removal re-estimation of an Indonesia regime/index model. `52` remaining screened studies (including paywalled/WAF-blocked `B070`, `B147`, `B156`) remain `not_seen` (not claimed absent).

---

## 2. Permanently Killed & Banned Claims (Hard Kill List)

Do NOT reintroduce any of the following in manuscripts, thesis drafts, notebooks, or Wave 2 (`S2.1`) UI copy:

- `HMM` regime classifier (`K03`).
- `"financial stress index"` / `"financial-stress index"` label for `Index 1.0` (`K06` / `B06` permanent lock).
- `AR(1)` crisis predictor or early-warning forecast claim (`K08`).
- Single-country policy-transition hypothesis tests (`K11`).
- Causal policy impact claims (`K14`) or cabinet performance rankings.
- `"first cross-domain dataset"` novelty claim (`A10`).
- Frequentist p-values or `"statistically significant"` language on `B14`, `B11`, `B06`, or `B01`.
- `"trade-weighted"` partner composite or `"global commodity index"` for `PPIACO` (`A1`).
- `"robust to data revisions"` or `"survives fresh vintages"` for `B08` `v1` (`A2`).
- `"true real rate"`, `"expectations-anchored"`, or citing `oracle_infl_t_plus_4` as a substantive result (`A3`).
- `"policy codes are validated"` / `"policy_episodes_v1.csv is verified"` (`A4`).
- Presenting `K1` (`C1`) as strong confirming evidence (`A25`: holds under `29/32` sign combinations).

---

## 3. Qualified / Weakened Findings & Explicitly Open Items

- **Qualified findings:** `bunga` `p95` pass (`+0.000621` margin, `A28` post-2023 splice caveat); `B11` rolling `40Q` (full-sample z-scores + non-real-time WB annual repeats); `B01` `P20` (`1996` pre-crisis `DOMFIN_PRIV_NUM` driver, `1998` `PRIV`/`ENTRY` cancel, `1999` `SUP` lag) and `P13` (`1973` floor censoring); `K09` Krippendorff's alpha (`0.882/0.749/0.605`: dual-LLM agreement only, not human coders); `K18` (YoY GDP growth non-recovery vs GDP level recovery `2002Q2`); `ex_1997_99` HAC/MBB gap splice across `1997Q2 -> 2000Q1`.
- **Explicitly open items:**
  1. **`RQ4` / `B08` (genuine revision robustness):** Open until `2` future releases contain actual value changes on quarters `<= 2025Q4`.
  2. **`A13` residual (`B070`, `B147`, `B156`):** `3/5` priority studies blocked by publisher paywall or repository WAF (`not_seen`).
  3. **Manual `B03` primary legal verification:** `12` pre-2026 non-`Verified` rows require manual official-text inspection (including PDF texts).
  4. **Blocked external series:** `S37` (`Anchor_monthly_1946-2025.xlsx` layout), `S29`, `S28`, `bond_spread`, `crisis_dummy`, `weo_forecast`, and daily BIS FX (`HTTP 503`).
  5. **Sealed `B09` holdout:** Remains closed until full official `2026Q4` GDP release.
  6. **Interactive browser OAuth check:** Private-repo "Open In Colab" flow remains unverified in headless CLI mode.

---

## 4. Academic Readiness & Wave 2 (`S2.1`) Handoff

- **Undergraduate thesis (`skripsi`):** **`GO`** - complete, reproducible, and pre-registered across `B14`, `B05`, `B07`, `B11`, `B06`, `A29`, `B01`, and `B03`.
- **Master's thesis (`tesis`):** **`GO (with explicit disclosures)`** - all `Q2ABC` extensions and Tier 3 cross-vendor audit completed; explicitly frame `RQ4`/`B08`, `A13` (`3/5` access-blocked), and manual `B03` as open limitations.
- **Scopus Q1/Q2 journal article:** **`ASPIRING`** - requires closing genuine multi-release `B08` revisions, manual `B03` / `A13` access-blocked checks, and human/external validation beyond automated free sources.
- **Wave 2 (`S2.1`, `@swe`):** Ready to re-grill `Q3` deployment surface (static specification-curve observatory vs interactive Marimo/Colab vs API) strictly grounded in Section 1-3 boundaries upon operator approval.

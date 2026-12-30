# Notebook Contract `S1.4b`: Appending `B01` & `B03` Results

Target: `notebooks/id_macrofinancial_regimes.ipynb` (extending `research/notebook_contract_s12b.md` and `research/notebook_contract_s13b.md` without breaking any existing `S1.2b` or `S1.3b` chapter, figure, table, or test).
Standard: Scopus-grade replication notebook where a reader who runs nothing can audit every `B01` and `B03` decision, formula, figure, runtime number, portal outcome, and limit.

---

## 1. Structural Integration (Preserves Chapters `0-9` Ordering)

Append two full 6-part analytical subchapters inside Chapter 7 (right after `7.5`, before Chapter 8 Discussion) so all empirical results precede Discussion and Reproducibility:

- Update Chapter 7 header to `# Chapter 7: Results III: data revisions (`B08`), stress benchmarks (`B06`), causal real-rate check (`A29`), and policy/legal validation (`B01`, `B03`)`.
- **`## 7.6 External policy stance validation (`B01`)`** (6-part contract: `#### Question`, `#### Decision point` table with lock status `Pre-registered 2026-12-29; Amendment A4 before compute`, `#### Method` with LaTeX agreement-rate formula, `+/- 1` yr matching rules, `ex-P16` leakage exclusion, and `>= 10` & `>= 80%` pass bar, `#### Evidence` code cell loading `data/processed/b01_policy_validation.csv` / `s14_summary.json` / `data/raw/s14_imf_srd_idn.csv` / `data/raw/s14_cobham_idn.csv` / `data/raw/policy_episodes_v1.csv`, runtime `#### Reading`, and `#### Limit`).
- **`## 7.7 Primary Indonesian legal text verification ledger (`B03`)`** (6-part contract: `#### Question`, `#### Decision point` table with lock status `Pre-registered 2026-12-29; Amendment A4 before compute`, `#### Method` describing the `<= 3` official-portal automated check, strict evidence-driven upgrade criteria requiring `HTTP 200` + valid SHA-256 + instrument ID + date + `Pasal` excerpt, rejection of SPA search shells / press releases / WAF errors, and `B09` `2026` quarantine on `P33`/`P34`, `#### Evidence` code cell loading `data/processed/b03_legal_text_verification.csv` / `s14_summary.json` / `data/raw/s14_b03_legal_fetch.json`, runtime `#### Reading`, and `#### Limit`).
- Keep every existing `S1.2b` and `S1.3b` chapter (`0-9`), subchapter (`0.1-7.5`, `8.1-9.6`), figure (`F1-F11`), table (`T1-T7`), and required wording (`within S1.2, only the B11 and B08 rules...`, `B06` permanent label, `A29` `K3a` break headline, `A29` counterfactual `sd` checks) intact.

## 2. Figures & Tables Added (`F12-F13`, `T8-T9`)

Follow all `S1.2b`/`S1.3b` figure rules (matplotlib only, colour-blind-safe palette, greyscale-readable, labelled units, source note, runtime caption stating the finding, markdown `Alt text (F12):` / `Alt text (F13):`, zero dual axes, zero hardcoded empirical counts in labels/captions):

- **`F12` (`7.6`):** Two-panel `B01` external policy validation figure:
  - Panel (a): Breakdown of all `32` pre-2026 policy episodes by outcome (`agree`, `disagree`, `out_of_benchmark_window`, `untestable_source_blocked`) with clear annotations for source availability (`S35` IMF SRD `1973-2014`, `S38` Cobham `1974-2023`, `S37`/`S29`/`S28` `BLOCKED`), `P16` prior-inspection leak, and `P33`/`P34` quarantined (`B09`).
  - Panel (b): Horizontal bar chart of agreement percentages against the pre-registered `80%` threshold (vertical dashed line) for locked primary `ex_p16` (`5/9`, `55.56%`), `inclusive` (`6/10`, `60.0%`), `sepakat_ex_p16` (`5/8`, `62.5%`), `diperdebatkan_ex_p16` (`0/1`, `0.0%`), and diagnostic sensitivity `ex_p16_ex_p20` (`4/8`, `50.0%`), explicitly annotating `n_comp` vs the `>= 10` pass bar and the `"context_only"` verdict.
- **`F13` (`7.7`):** Clean `B03` portal verification audit figure (portal-by-outcome matrix or grouped horizontal bars) displaying all `12` pre-2026 legal targets plus `P33` (`EXCLUDED_2026`, `0` HTTP requests) across the official portals (`peraturan.bpk.go.id` `HTTP 403`, `peraturan.go.id` `URLError`, `www.bi.go.id` `ConnectionResetError`, `jdih.kemenkeu.go.id` `HTTP 200` `spa_search_shell`, `setkab.go.id` & `www.kemenkeu.go.id` `HTTP 200` `official_press_release`), visually demonstrating why `0/12` targets upgraded to `Verified`.
- **`T8` (`7.6`):** Dynamic `B01` comparable-episode and summary table rendered at run time from `data/processed/b01_policy_validation.csv` and `s14_summary.json` (all `10` comparable episodes with `effective_year`, `sikap_makro`, `status_sikap_makro`, `leaked_prior_inspection`, `ext_source`, `ext_indicator_or_regime`, `ext_year_matched`, `ext_delta`, `match_outcome`, and key diagnostic notes, plus summary rows for `ex_p16`, `inclusive`, `ex_p16_ex_p20`, and blocked sources).
- **`T9` (`7.7`):** Dynamic `B03` legal verification ledger rendered at run time from `data/processed/b03_legal_text_verification.csv` and `s14_summary.json` (all `13` rows: `12` pre-2026 targets + `P33` `EXCLUDED_2026`, showing `original_status`, `portals_checked`, `best_http_host`, `all_http_statuses`, `response_kind`, `instrument_confirmed`, `date_confirmed`, `new_status`, and `verification_outcome`).

## 3. Mandatory Analytical & Tier 2 Disclosures

All empirical numbers MUST be rendered at run time via `IPython.display.Markdown` (zero hand-typed empirical decimals or counts in markdown cells):

1. **Primary verdict & diagnostic framing (`B01`):** State locked primary `ex_p16` (`5/9`, `55.56%`, `pass_bar_met: false` -> `"context_only"`) and `inclusive` (`6/10`, `60.0%`) first; show `ex_p16_ex_p20` (`4/8`, `50.0%`) explicitly as a diagnostic sensitivity alongside `P20`'s exact SRD attribution (`DOMFIN_PRIV_NUM(1996)=+1.000000` driving `DOMFIN_OVL_NUM(1996)=+0.055556`; `1998` `PRIV(-1.0)`/`ENTRY(+1.0)` cancellation; `DOMFIN_SUP_NUM` jump `+1.0` only in `1999`).
2. **Boundary & censoring caveats (`B01`):** Explicitly disclose `P13` (`1974`) mechanical floor-censoring (`DOMFIN_CREDIT_NUM[1973] == 0.0`, no `1972` base year), `P26` (`2011`) post-enactment tie-break to `2012` (`+1.0`), `P27` (`2016` BI 7-Day RR) `-1` yr Cobham boundary match to `2015`, and `P19` (`1997`) / `P22` (`1999`) symmetric Cobham boundary misses (with prose citations noted only in `note`, never overriding boundary scoring).
3. **Source blockage precision (`B01`):** Distinguish `S37` (`Anchor_monthly_1946-2025.xlsx`, `HTTP 200`, downloadable but `BLOCKED` due to non-row-keyed layout not auto-parsed in `S1.4a`) from `S29` (`HTTP 403`) and `S28` (`HTTP 404`) access blocks; zero proxies substituted.
4. **Portal verification limits (`B03`):** Report exact portal counts (`peraturan.bpk.go.id` `12/12` `HTTP 403`, `peraturan.go.id` `8/8` `URLError`, `www.bi.go.id` `3/3` `ConnectionResetError`, `jdih.kemenkeu.go.id` `11/11` `/search?` SPA shells returning generic PMK entries, `P29` `setkab.go.id` & `www.kemenkeu.go.id` `HTTP 200` non-primary press releases), `0/12` upgraded, `P33` `EXCLUDED_2026` (`0` HTTP requests), and the limit that automated HTML extraction does not parse PDF primary legal texts.
5. **Bans & framing:** Zero p-values; zero causal policy claims; zero cabinet rankings; never claim `policy_episodes_v1.csv` is "validated" or "verified" beyond its actual ledger state; keep `P33`/`P34` strictly quarantined (`0` post-2025 observation rows).

## 4. Cross-Chapter Synchronization

Update existing summary/governance cells coherently without breaking any `S1.2b` or `S1.3b` assertions:

- **`0.1` Abstract & `1.2`/`1.3`:** Add concise `S1.4` pre-registration lock note (`2026-12-29`, Amendment `A4`) alongside the preserved `S1.2` and `S1.3` lock sentences; render `B01` `context_only` verdict and `B03` `0/12` upgrade ledger dynamically.
- **`3.1`/`3.6` Data & Sealed `2026` Holdout:** Include `S1.4a` raw artifacts (`s14_imf_srd_idn.csv`, `s14_cobham_idn.csv`, `s14_b03_legal_fetch.json`, `s14_fetch_meta.json`, `policy_episodes_v1.csv`) in lineage/assertions, asserting `S14["zero_2026_rows"] is True`, `S14["b03"]["p33_http_requests"] == 0`, and `S14["b01"]["quarantined_excluded"] == ["P33", "P34"]`.
- **`8.1` Answers, `8.2` Threats (`T5`), `8.3` Policy Implications, `8.4` Next Studies:** Reflect closed `B01` (`context_only`, policy codes remain contextual narrative only, never causal or predictive covariates) and closed automated `B03` (`0/12` upgraded due to WAF/SPA/press-release blocks; manual primary legal verification remains open), leaving `A13` (5 priority studies full-text check), `B08` (`RQ4` awaiting genuine future revisions), and sealed `B09` (`post-2026Q4`) as remaining next studies.
- **`9.1` SHA-256 & Receipts, `9.2` Guard Checks, `9.3` Decision Log (`T4`), `9.4` Deviations, `9.5` Checklist:** Include `S1.4a` fetch + twin compute receipts (`20261229T103722Z`, `20261229T104252Z`, `20261229T112320Z`), verify `S14` `input_hashes` & `output_hashes` dynamically, add `T4` rows for `B01`/`B03` (`2026-12-29`), and log Amendment `A4` (both initial fetch + Round 2 fetch refresh) under `9.4`.

## 5. Engineering, Runner & Tests

- Do **NOT** modify `scripts/fetch_s14_inputs.py`, `scripts/run_s14_b01_b03.py`, `data/raw/*`, `data/processed/*`, or `research/paket-riset-archive/*`.
- Update `scripts/run_s12b_notebook.py` (`RAW_NEEDED`, `SCRIPTS_NEEDED`) to pack `data/raw/policy_episodes_v1.csv`, `data/raw/s14_imf_srd_idn.csv`, `data/raw/s14_cobham_idn.csv`, `data/raw/s14_b03_legal_fetch.json`, `data/raw/s14_fetch_meta.json`, `scripts/fetch_s14_inputs.py`, and `scripts/run_s14_b01_b03.py`.
- Execute strictly on **Google Colab CPU** via `bash scripts/run_on_colab.sh scripts/run_s12b_notebook.py` (cap: `<= 2` Colab sessions; stop immediately on `HTTP 503` / `outcome: 5`; `colab stop --all`; remove superseded `S1.3b` `20261229T095857Z-run_s12b_notebook_.json` receipt so only the passing `S1.4b` receipt remains for that script).
- Keep total `.ipynb` size `< 3 MB` (`nbformat` 4.5, sequential `execution_count`, strictly alternating markdown/code cells, zero error outputs, zero em/en dashes).
- Extend `tests/test_notebook_contract.py` to enforce `7.6`, `7.7`, `F12-F13`, `T8-T9`, dynamic `s14_summary.json` runtime token parity (`context_only`, `5/9`, `55.56%`, `6/10`, `60.0%`, `4/8`, `50.0%`, `0/12`, `11`, `1`, `P33`/`P34` quarantine, `p33_http_requests == 0`), `P20`/`P13`/`P26`/`P27` disclosures, `S37`/`S29`/`S28` blockage distinctions, `peraturan.go.id` `8/8`, Amendment `A4` in `9.3`/`9.4`, and strict zero `>= 2026` observation-data tokens (keeping `2026-12-29` lock date and `cutoff_exclusive` / `Issues/2026/03/06/` allowed only in explicit metadata context).

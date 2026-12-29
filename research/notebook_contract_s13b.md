# Notebook Contract `S1.3b`: Appending `B06` & `A29` Results

Target: `notebooks/id_macrofinancial_regimes.ipynb` (extending `research/notebook_contract_s12b.md` without breaking any existing `S1.2b` chapter, figure, table, or test).
Standard: Scopus-grade replication notebook where a reader who runs nothing can audit every `B06` and `A29` decision, formula, figure, runtime number, and limit.

---

## 1. Structural Integration (Preserves Chapters `0-9` Ordering)

Append two full 6-part analytical subchapters inside Chapter 7 (right after `7.3`, before Chapter 8 Discussion) so all empirical results precede Discussion and Reproducibility:

- Update Chapter 7 header to `# Chapter 7: Results III: data revisions (B08), stress benchmarks (B06), and causal real-rate check (A29)`.
- **`## 7.4 External stress benchmarks (B06)`** (6-part contract: `#### Question`, `#### Decision point` table with lock status `Pre-registered 2026-12-29; Amendment A3 before compute`, `#### Method` with LaTeX Pearson `r` and leave-overlap composite equations, `#### Evidence` code cell calling `data/processed/b06_external_benchmarks.csv` / `s13_summary.json` / `data/raw/s13_benchmarks_1991_2025.csv`, runtime `#### Reading`, and `#### Limit`).
- **`## 7.5 Causal ex-ante real-rate check (A29)`** (6-part contract: `#### Question`, `#### Decision point` table with lock status `Pre-registered 2026-12-29; Amendment A3 before compute`, `#### Method` with LaTeX direct 4Q-ahead recursive AR(1) and analytic net inflation weight equations, `#### Evidence` code cell loading `data/processed/a29_exante_real_rate.csv` / `s13_summary.json` / `scripts/run_s13_b06_a29.py`, runtime `#### Reading`, and `#### Limit`).
- Keep every existing `S1.2b` chapter (`0-9`), subchapter (`0.1-9.6`), figure (`F1-F9`), table (`T1-T5`), and required `S1.2` wording (`within S1.2, only the B11 and B08 rules...`) intact.

## 2. Figures & Tables Added (`F10-F11`, `T6-T7`)

Follow all `S1.2b` figure rules (matplotlib only, colour-blind-safe palette, greyscale-readable, labelled units, source note, runtime caption stating the finding, markdown `Alt text (F10):` / `Alt text (F11):`, zero dual axes):

- **`F10` (`7.4`):** Two-panel B06 benchmark figure: (a) time series / standardized comparison of locked Index 1.0 vs monthly-fallback `fx_rv` (`1991Q1-2025Q4`, `1997Q3-1999Q4` shaded), and (b) horizontal bar chart of full vs ex-AFC and leave-overlap (`kurs` dropped) Pearson `r` against the pre-registered `+0.30` threshold, explicitly showing `bond_spread` and `crisis_dummy` as `BLOCKED` / `FAIL`.
- **`F11` (`7.5`):** Two-panel A29 causal real-rate figure: (a) net inflation weight per `+1 pp` across `exante_ar1`, `no_infl_4ind` (by credit mode), ex-post `real__locked` baseline, and `oracle_infl_t_plus_4` (clearly visually separated as `oracle upper bound - NOT a result`), and (b) `2020Q1` recovery durations (8Q baseline, censored `>=24Q` drawn distinctly) plus recursive `beta_t` trajectory annotation noting the `1998Q3` outlier.
- **`T6` (`7.4`):** Dynamic B06 benchmark ledger rendered from `data/processed/b06_external_benchmarks.csv` and `s13_summary.json` (status, source flag, explicit `ex 1997Q3-1999Q4` window label, `N`, plain `r`, leave-overlap `r`, pass flags, permanent label verdict).
- **`T7` (`7.5`):** Dynamic A29 variant x credit-mode matrix rendered from `data/processed/a29_exante_real_rate.csv` and `s13_summary.json` (`net_infl_coef_per_1pp`, `2020Q1` recovery/censoring, top-10 `2005Q4-2006Q3` overlap, safe core `K2`/`K3a`/`K3b`, with `weo_forecast` shown as `BLOCKED` and `oracle_infl_t_plus_4` in a clearly separated footnote/row labeled `oracle upper bound (NOT a result)`).

## 3. Mandatory Analytical & Tier 2 Disclosures

All empirical values MUST be rendered at run time via `IPython.display.Markdown` (zero hand-typed empirical decimals in markdown cells):

1. **Permanent label verdict (`B06`):** `1` independent pass (`fx_rv`) < `2` required; Attempt 2 stop rule triggered; `"Macro Conditions Index (permanent)"` is final; zero p-values; `bond_spread` (`HTTP 404`) and `crisis_dummy` (`HTTP 404`) honestly `BLOCKED` / `FAIL` with zero proxies or hardcoded crisis dates.
2. **Monthly-average FX smoothing (`B06` Tier 2 disclosure):** FRED `CCUSMA02IDM618N` is a monthly average (not end-of-period), which slightly smooths within-quarter FX volatility relative to daily BIS returns (`HTTP 503`).
3. **Explicit ex-AFC window label (`B06` Tier 2 disclosure):** Label `n_ex_afc` explicitly as `1991Q1-2025Q4 (ex 1997Q3-1999Q4)` in prose and `T6`.
4. **A29 Reading Rules & Safe-Core Break Headline:** State Reading Rule 1 (`unresolved`), Reading Rule 2 (`9Q survives causal checks`), and surface the `K3a` safe-core break (`1998Q3` peak shifts to `1998Q1` in `no_infl_4ind` flipped and no-credit modes) as a headline in `0.1`, `7.5`, and `8.1`.
5. **Recursive AR(1) `1998Q3` outlier (`A29` Tier 2 disclosure):** Compute and print from `recursive_ar1()` at runtime the `1998Q3` `beta_t` dip, resulting negative expected inflation and extreme real rate spike, inflated `sd(real_rate)`, its role in `exante_ar1__locked` `2020Q1` censoring, and the fact that the `net_infl_coef_per_1pp` sign stays strictly positive across all quarterly `beta_t` values.
6. **Bans & framing:** Never write `"true real rate"`, `"expectations-anchored"`, `"financial stress index"` (except in explicit refusal/guard text), or p-values; use `"causal proxy for expected inflation"`.

## 4. Cross-Chapter Synchronization

Update existing summary/governance cells coherently without dropping any existing `S1.2b` assertions:

- **`0.1` Abstract & `1.2`/`1.3`:** Add concise `S1.3` pre-registration lock note (`2026-12-29`, Amendment `A3`) alongside the preserved `S1.2` sentence; render `B06` permanent label and `A29` outcomes + `K3a` break dynamically.
- **`8.1` Answers, `8.2` Threats (`T5`), `8.3` Policy Implications, `8.4` Next Studies:** Reflect closed `B06` (attempt 2 final) and `A29` (causal proxy mixed + `K3a` break), leaving `B01`, `B03`, `A13`, and sealed `B09` as remaining next studies.
- **`9.1` SHA-256 & Receipts, `9.2` No-Look-Ahead, `9.3` Decision Log (`T4`), `9.4` Deviations, `9.5` Checklist:** Include `S1.3a` fetch + twin compute receipts, `A29` recursive AR(1) counterfactual perturbation check, `T4` rows for `B06`/`A29` (`2026-12-29`), and Amendment `A3` under `9.4`.

## 5. Engineering, Runner & Tests

- Update `scripts/run_s12b_notebook.py` (`RAW_NEEDED`, `SCRIPTS_NEEDED`) to pack `s13_benchmarks_1991_2025.csv`, `s13_cpi_history_1980_2025.csv`, `s13_inflation_forecasts_1991_2025.csv`, `s13_fetch_meta.json`, `scripts/fetch_s13_inputs.py`, and `scripts/run_s13_b06_a29.py`.
- Execute strictly on **Google Colab CPU** via `bash scripts/run_on_colab.sh scripts/run_s12b_notebook.py` (cap: `<= 2` Colab sessions; stop immediately on `HTTP 503` / `outcome: 5`; `colab stop --all`; remove superseded S1.2b `run_s12b_notebook` receipt so only the passing S1.3b receipt remains for that script).
- Keep total `.ipynb` size `< 3 MB` (`nbformat` 4.5, sequential `execution_count`, zero error outputs).
- Extend `tests/test_notebook_contract.py` to enforce `7.4`, `7.5`, `F10-F11`, `T6-T7`, dynamic `s13_summary.json` runtime token parity, `K3a` break headline, `oracle_infl_t_plus_4` guard, Amendment `A3` in `9.3`/`9.4`, and zero `>= 2026` data tokens (while keeping `2026-12-29` lock date allowed only as explicit metadata).

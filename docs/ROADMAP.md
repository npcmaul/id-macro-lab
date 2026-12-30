# Slice Roadmap (`docs/ROADMAP.md`)

Keep this roadmap compact (`<= 60` lines). Locked by `@orchestrator` after `intent-grill` (`Q1A` Wave 2 deferred, `Q2ABC`, `Q3` deferred, `Q4` complete self-contained mirror in repo so external `paket-riset` can be deleted after push).

## Active Milestone: `Wave 1 - Self-Contained CRISP-DM Research Engine & Full Q2ABC Extensions`

- **Real-World Reference:** OWID deterministic ETL + Chicago Fed NFCI + `specr`/Boba specification-curve analysis
- **Walking Skeleton Status:** `PASS` (`Wave 1 S1.1`-`S1.5` locked -> `Wave 2 S2.1` ready for `Q3` re-grill)
- **Slice Cap & Concurrency:** `<= 400` net logic LoC per slice; sequential `1` L2 bot (`@ds`) per turn; all compute on Google Colab CPU (`colab stop --all`, `0` leaked sessions); `kode-inti/arsip/` and 2026 data strictly sealed (`B09`).

| ID | Wave | Branch | Slice | Depends On | Est. Scope | Status |
|---|---|---|---|---|---|---|
| `S1.1` | `W1` | `@ds` | Self-contained repo (`research/paket-riset-archive/` full mirror + `data/raw/` & `MANIFEST.json`, `scripts/run_canonical_core.py` parity vs. B14/B05/B07, thin 6-stage CRISP-DM `.ipynb`) | `-` | `<= 380` LoC | `PASS` |
| `S1.1g` | `W1` | `@ds` | Project Glossary (`docs/GLOSSARY.md`: 4 bounded contexts, bilingual crosswalk, ID disambiguator, negative definitions) + drift-guard `tests/test_glossary_sync.py` | `S1.1` | `<= 150` LoC | `PASS` |
| `S1.2a` | `W1` | `@ds` | `Q2A` Compute Engine: Pre-registered `B11` (4-factor global vs. domestic variance share: OLS/HAC, Shapley/LMG, rolling 40Q, block-bootstrap 90% CI) + `B08` (Colab vintage `v1` `<= 2025Q4` SHA-256 diff & `K05`/`K07`/9-version invariance); Amendment `A1` (real China GDP, chance benchmark, 2 sensitivity specs); Amendment `A2`: `v1` is the same release as the frozen data, so `RQ4`/`B08` stays open | `S1.1g` | `<= 380` LoC | `PASS` |
| `S1.2b` | `W1` | `@ds` | Global/Scopus-Standard Colab Notebook (`notebooks/id_macrofinancial_regimes.ipynb`): Chapters 0-9 per `research/notebook_contract_s12b.md` (question, decision point, method, evidence, reading, limit in every analytical subchapter; `F1-F9`, `T1-T5`; Amendment `A2` same-release framing; `RQ4` open) | `S1.2a` | `<= 350` LoC | `PASS` |
| `S1.3a` | `W1` | `@ds` | `Q2B` Compute Engine per `research/pre_reg_s13_b06_a29.md` (Amendment `A3`): `B06` 3 free benchmarks (`fx_rv` pass, `bond_spread`/`crisis_dummy` `BLOCKED` -> permanent `Macro Conditions Index`) + `A29` causal variants (`exante_ar1`, `no_infl_4ind`, `weo_forecast` `BLOCKED`; Rule 1 `unresolved`, Rule 2 `9Q survives`, `K3a` break in `no_infl_4ind` flipped/no-credit) | `S1.2b` | `<= 380` LoC | `PASS` |
| `S1.3b` | `W1` | `@ds` | `Q2B` Notebook Append per `research/notebook_contract_s13b.md`: append `B06` + `A29` (6-part analytical subchapters `7.4-7.5`, figures `F10-F11`, tables `T6-T7`, Amendment `A3` + Tier 2 counterfactual disclosures) to `notebooks/id_macrofinancial_regimes.ipynb` | `S1.3a` | `<= 350` LoC | `PASS` |
| `S1.4a` | `W1` | `@ds` | `Q2C` Compute & Legal Ledger per `research/pre_reg_s14_b01_b03.md` (Amendment `A4`): `B01` external policy validation (`ex_p16` `5/9` = `55.56%`, `S37`/`S29`/`S28` `BLOCKED` -> `context_only`) + `B03` 12 pre-2026 official legal texts (`0/12` upgraded, `P33`/`P34` quarantined) | `S1.3b` | `<= 380` LoC | `PASS` |
| `S1.4b` | `W1` | `@ds` | `Q2C` Notebook Append per `research/notebook_contract_s14b.md`: append `B01` + `B03` (6-part subchapters `7.6-7.7`, `F12-F13`, `T8-T9`, Amendment `A4` disclosures) to `notebooks/id_macrofinancial_regimes.ipynb` | `S1.4a` | `<= 350` LoC | `PASS` |
| `S1.5` | `W1` | `@orchestrator` | `A13` full-text audit (`2/5` OA PDFs opened, `0/9` total; `3/5` access-blocked) + Tier 3 cross-vendor audit (`opencode/deepseek-v4.1-flash-free` `PASS`) + SSoT docs sync + Final Research Conclusion Lock | `S1.4b` | Audit | `PASS` |
| `S2.1` | `W2` | `@swe` | Re-grill `Q3` deployment surface + lock `DESIGN.md` + ship max-potential production observatory from final `S1.5` conclusions | `S1.5` | `<= 350` LoC | `DEFERRED` |

## Operator Decisions & Guardrails

- **Q1A:** Wave 1 `@ds` research engine first; Wave 2 `@swe` explicitly `DEFERRED` until `S1.5` conclusions lock max opportunity.
- **Q2ABC:** Execute all three extensions sequentially (`S1.2` -> `S1.3` -> `S1.4`), each pre-registered before data download/modeling.
- **Q3:** Deployment surface (Vercel static explorer vs. Marimo/Colab vs. API) deferred until post-`S1.5` re-grill.
- **Q4 (Self-Contained Repo Mirror):** Copy `paket-riset` completely into `research/paket-riset-archive/` (copying `arsip/` opaquely without opening) + build clean English SSoT in repo root; user will delete `~/Downloads/paket-riset` right after GitHub push.

## Status Legend

- `TODO` - Queued; pre-registration rules locked before dispatch
- `BUILDING` - Assigned Layer 2 branch executing on active workspace
- `AUDITING` - `@orchestrator` running independent recomputation & hygiene/Colab gates
- `PASS` - `@orchestrator PASS` recorded in `handoff/REVIEW.md`
- `DEFERRED` - Parked until `S1.5` final research conclusions

# Feature Map (`docs/FEATURE_MAP.md`)

Materialized technical memory for `id-macrofinancial-regimes` (Wave 1 Slices `S1.1`, `S1.1g`, and `S1.2a` under Amendment `A1`).
Strategic decisions live in `handoff/BRIEF.md` and `docs/ROADMAP.md`.

## 1. DX Foundations & Deterministic Bootstrap

- **Self-contained archive mirror:** `research/paket-riset-archive/` (complete read-only mirror including Word/Excel thesis originals, audit registries, and an opaque unopened copy of the sealed 2026 holdout subfolder (`B09`)).
- **Canonical raw inputs:** `data/raw/` (8 verified artifacts indexed in `data/MANIFEST.json` with SHA-256, bytes, row count, period coverage, `source_label`, and explicit flags `used_in_s11_numeric_core`, `numeric_series_ends_le_2025`, and `contains_2026_metadata`). The first 7 artifacts are archive-parity raw files; the 8th is the fetched `data/raw/global_factors_1991_2025.csv` (`used_in_s11_numeric_core: false`, `numeric_series_ends_le_2025: true`, `contains_2026_metadata: false`, non-archive source label). `policy_episodes_v1.csv` carries `P34` (`2026-06-17`, UU 4/2026) marked `sepakat` and `literature_screening.csv` carries 55 `2026` metadata rows; both are excluded from numeric modeling, and `P34` MUST be excluded before `S1.4`.
- **S1.2a fetch/quarantine on Colab CPU:** `bash scripts/run_on_colab.sh scripts/fetch_s12_inputs.py --fetch-quarantine` uses generic `User-Agent: macro-data-fetch/1.0`, one clean attempt per endpoint (no retries), drops every observation dated `>= 2026-01-01` before emit, and prints `===BEGIN_FILE===` blocks. Local unpack is `python3 scripts/fetch_s12_inputs.py --unpack-log <log-file> [--root DIR]`; it accepts only generated snapshots/manifest/global factors/processed outputs and rejects unexpected, absolute, or parent-traversal paths.
- **S1.2a deterministic compute on Colab CPU:** pack inputs with `run_s12_b11_b08.pack_payload_hex(Path("."))` and run `bash scripts/run_on_colab.sh scripts/run_s12_b11_b08.py --payload-hex "$HEX"` twice with `sleep 2` between runs. The compute script performs no network fetch or unpacking; two independent runs must emit bit-identical `OUT_SHA256_*` and `OUT_SHA256_BUNDLE`.
- **Colab CPU execution:** `bash scripts/run_on_colab.sh scripts/run_canonical_core.py --payload-hex "$HEX"` (default CPU runtime, stops on HTTP 503 / `outcome: 5`, verifies `Active assignments: 0`, writes receipt under `data/colab_runs/`).
- **Payload packer helpers:** `run_canonical_core.pack_raw_payload_hex(Path("data/raw"))` preserves UTF-8 BOM and CRLF byte-exactly; `run_s12_b11_b08.pack_payload_hex(Path("."))` packs static inputs plus top-level `data/vintages/v1_2026_12/` snapshots as compressed JSON hex.
- **Deterministic verification gates:**
  - `python3 scripts/verify_colab_proof.py`
  - `pytest`
  - `ruff check scripts tests && mypy --strict scripts/run_canonical_core.py scripts/fetch_s12_inputs.py scripts/run_s12_b11_b08.py scripts/verify_colab_proof.py tests`
  - `bash <agent-stack-dir>/scripts/verify-hygiene.sh --base origin/main .`

## 2. Surface Topology

| Surface / Artifact | Entry Point / Location | Key Flags / Format | Observable Outcome |
|---|---|---|---|
| Canonical Core Pipeline | `scripts/run_canonical_core.py` | `--payload-hex` or `--data-dir` / `--out-dir` / `--emit-files` | Emits 4 deterministic files in `data/processed/` + 13 SHA-256/verdict lines |
| 9-Version Index Series | `data/processed/index_9versions_1991_2025.csv` | 140 rows (`1991Q1-2025Q4`), 3 rates x 3 credit modes | `level__locked` matches `index_1_0_baseline` within `5e-5` |
| Recovery Matrix | `data/processed/recovery_matrix_b14_b05_b07.csv` | 228 rows (`120` B14 + `108` 9-version x 4 shocks x 3 baselines) | Exact `recovered` / `censored` / `did_not_worsen` + 3-pool KM 8Q verdicts |
| Credit-to-GDP HP Gap | `data/processed/credit_to_gdp_gap_1991_2025.csv` | 140 rows, recursive 1-sided banded `LDL^T` (`lambda=400000`) | HP linear residual `< 1e-7`; zero look-ahead leakage |
| Audit Summary JSON | `data/processed/canonical_summary.json` | Sorted keys, zero timestamps | B14/B05/B07 verdicts, `C1-C8`, `K1-K6`, standardization scope, input/output SHA-256 |
| S1.2a Fetch/Quarantine | `scripts/fetch_s12_inputs.py` | `--fetch-quarantine` or `--unpack-log` / `--root` | Emits 20 vintage snapshots + `VINTAGE_MANIFEST.json`, 8 `global_inputs/` snapshots, 140-row `global_factors_1991_2025.csv`; zero 2026 observations |
| S1.2a Global Factors | `data/raw/global_factors_1991_2025.csv` | 140 rows `1991Q1-2025Q4`; columns `us_10y_rate`, `vix_level`, `global_comm_yoy`, `partner_gdp_yoy`, `us_gdp_yoy`, `imf_comm_yoy` | `imf_comm_yoy` blank before `1993Q1`, populated `1993Q1-2025Q4`; no dropped candidate series |
| B11 Global Variance Share | `scripts/run_s12_b11_b08.py`, `data/processed/b11_global_variance_share.csv` | 84 rows = 14 series x 2 samples x 3 `spec` (`primary`, `imf_commodity`, `us_growth`) | Shapley shares sum to `r2` within `1e-10`; HAC SE/t and `adj_r2`; chance benchmark columns on `primary` rows only; zero p-value columns |
| B11 Rolling 40Q Variance | `data/processed/b11_rolling_40q_variance.csv` | `primary` specification only; 9 index versions; 40-quarter backward windows (`N=888`: 6x101 + 3x94 gap burn-in) | Rolling rows use primary fixed-weight partner composite and `PPIACO`; no future-quarter leakage; `rolling_40q` range in summary |
| B08 Vintage Revision Ledger | `data/processed/b08_vintage_revision_ledger.csv` | 26 rows = 20 `raw_vintage` + 6 `reconstructed_indicator` | `sha_changed = na` where formats differ or only a repo copy exists (`QIDPAM770A`, and `CRDQIDAPABIS` if applicable); revision comparisons use overlapping quarters `<= 2025Q4` only |
| S1.2a Summary JSON | `data/processed/s12_b11_b08_summary.json` | Sorted keys; `b11_headline`, `b08_invariance`, hashes, disclosures | Per-series `above_chance_full`, per-spec `crisis_driven`, `crisis_driven_robust`, rolling range, provenance, B08 K05/K07/K2/K3a/K3b invariance verdicts |
| CRISP-DM Colab Facade | `notebooks/id_macrofinancial_regimes.ipynb` | `nbformat` v4.5, 6 CRISP-DM stages | Fresh Colab bootstrap + non-destructive temp-dir run via `scripts/run_canonical_core.py` |
| Parity & Leakage Tests | `tests/test_canonical_parity.py` | `pytest` | Verifies 7 archive artifacts plus 8th fetched global-factors artifact, zero 2026 rows, golden values, archive cross-check, interior leakage, BOM/CRLF round-trip |
| S1.2a Tests | `tests/test_s12_b11_b08.py` | `pytest` (synthetic-only compute; saved-output parity when present) | Shapley sum, independent Newey-West/Shapley/chance checks, partner composite recomputation, `+9e6`/`-9e6` look-ahead guard, zero-2026 and summary hash parity, deterministic 2x recomputation |
| Colab Proof Validator | `scripts/verify_colab_proof.py` | CLI returning `0` (PASS) or `2` (FAIL) | Fails closed if any `scripts/*.py` lacks a valid current-SHA Colab receipt |
| Project Glossary & Crosswalk | `docs/GLOSSARY.md` | 4 bounded contexts, 4-column tables | Defines domain caveats, bilingual crosswalk, ID namespaces, and governance terms |
| Glossary Drift-Guard Test | `tests/test_glossary_sync.py` | `pytest` (read-only) | Fails on missing canonical columns/enums, em/en dashes, or line-budget drift |

## 3. Critical Edge Cases, Invariants & Methodological Caveats

- **Zero 2026 leakage (`B09` sealed):** `parse_fred` and `load_inputs` fail closed on any year `>= 2026`; no repo script, test, or notebook may read the sealed 2026 holdout subfolder (`B09`). The S1.2a fetch, compute, and unpack paths also reject 2026 observations/date tokens before saving.
- **A1 partner composite (`partner_gdp_yoy`):** fixed weights `0.40` US + `0.30` Japan + `0.30` China in all 140 quarters (no re-normalization). US uses FRED `GDPC1` quarterly YoY; Japan uses FRED `JPNRGDPEXP` quarterly YoY from `1995Q1` and World Bank `NY.GDP.MKTP.KD.ZG` (`JPN`) for `1991Q1-1994Q4`; China uses World Bank `NY.GDP.MKTP.KD.ZG` (`CHN`) all years. Annual percent `g` converts to `100*ln(1+g/100)` and repeats in all 4 quarters of its year.
- **A1 disclosure 1:** weights are round pre-set numbers, not measured trade shares. Use the label `fixed-weight partner growth composite`.
- **A1 disclosure 2:** World Bank annual values repeated in `Q1-Q3` carry up to 3 quarters of within-year information. Rolling 40Q windows are backward-looking in membership but not real-time.
- **A1 commodity proxy:** primary `global_comm_yoy` uses `PPIACO`; label it `US producer prices, all commodities (pre-registered proxy)`. The fallback triggered because `PALLFNFINDEXQ` YoY starts `1993Q1`, after the locked `1990Q1` trigger.
- **A1 sensitivity specs:** `imf_commodity` replaces `PPIACO` with `PALLFNFINDEXQ` YoY (`1993Q1-2025Q4`); `us_growth` replaces the partner composite with US `GDPC1` YoY. Both run across all 14 series and both samples; rolling output stays `primary` only.
- **A1 chance benchmark:** for each dependent series/sample, refit after 125 deterministic circular shifts `s=8..132` of the 4-factor block on the 140-quarter ring, then apply the sample filter. Report `ar1_dep`, `r2_placebo_p50`, `r2_placebo_p95`, and `exceeds_placebo_p95` (`primary` rows only). `above_chance_full` requires `r2 > r2_placebo_p95` in the full sample; this is a descriptive benchmark, not a p-value.
- **A1 crisis-driven flags:** `crisis_driven` keeps the locked `> 0.20` full-minus-ex-1997-99 `R^2` drop rule per spec. `crisis_driven_robust` is a boolean true iff the flag is identical across all three spec values (all true or all false).
- **A1 inference disclosure:** HAC p-values are dropped from all outputs; keep HAC SE and t-statistics as descriptive scale. Moving-block bootstrap `R^2` intervals are biased upward in small samples and may exclude the point estimate; read them beside `adj_r2`.
- **A1 B08 hash semantics:** whole-file SHA-256 changes can reflect appended 2026 rows or format differences and are not proof of a historical revision. `sha_changed = na` where frozen/upstream formats differ or only a repo copy exists; revision verdicts and max differences use only overlapping-quarter value comparisons `<= 2025Q4`.
- **Causal vs. full-sample boundary (`no_lookahead_guard`):** `check_no_lookahead` probes all 140 one-sided HP offsets with `+9e6` and `-9e6`, all trailing 20Q rate-gap quarters (`min_periods=8`) with `+9e6` and `-9e6`, and actual `eval_spell()` pre-shock baselines on future-mutated series. Composite `index_9versions_1991_2025.csv` z-scores use full-sample `1991Q1-2025Q4` `mu`/`std` (`ddof=0`), recorded explicitly as `zscore_standardization_scope: "full_sample_1991_2025"`.
- **S1.2a rolling look-ahead guard:** `lookahead_ok()` mutates future dependent and 4-factor values with `+9e6`/`-9e6`; all rolling windows must stay bit-identical.
- **2x Colab determinism:** Two independent Colab CPU runs produce bit-identical `OUT_SHA256_*` digests and `bundle_sha256` with `active_assignments_after: 0`.
- **Archive checksum lock:** All 11 files listed in `research/paket-riset-archive/5-UNTUK-AGENT-AI/rancangan-riset/agen/kunci.json` remain byte-identical; `.gitattributes` disables whitespace flagging on mirrored archives and `data/raw/`.
- **Key methodological facts (S1.1):** `B05` `C6["locked"] == "undecided"` (censored 2020Q1); `B07` verdict is `"changes"` (`K5`, `K6`), with net inflation weight `-0.032127` per `+1 pp` (reported as `-0.0321` in `B07` audit) in the ex-post real-rate version.
- **Archive caveat `A15` (baseline sensitivity):** `2020Q1` `level__locked` recovers in `18Q` across `11/13` baseline lengths (`4..16Q`) and is censored (`>=24Q`) only at `8Q` and `9Q` due to a `0.0044` margin in `2024Q4` (vs. index SD `0.64`).
- **Archive caveat `A25` (near-tautological `C1`/`K1`):** `1997-99` peak > `2020-21` peak holds across `29/32` indicator sign combinations (`C2` `16/32`, `C3a` `2/32`, `C3b` `8/32`), so `K1` is excluded from primary `B07` verdict criteria.
- **Archive caveat `A28` (rate-splice sensitivity):** Shifting the post-2023 spliced policy rate (`2024Q1-2025Q4`) by `-0.50` pp flips `level__locked` `2020Q1` (`8Q` baseline) from `>=24Q` to `18Q` (`+0.79` pp makes all `4/8/12Q` baselines `>=24Q`), flagging `K5` splice sensitivity.

## 4. Gotchas & Error Recovery

- **Do NOT create `scripts/__init__.py`:** `scripts/verify_colab_proof.py` scans `scripts/**/*.py` and requires a Colab receipt for every `.py` file except itself. Tests and the notebook load scripts via `importlib.util.spec_from_file_location`.
- **Sleep between consecutive Colab runs:** Receipt filenames use second-precision UTC stamps (`%Y%m%dT%H%M%SZ`). Always `sleep 2` between Run 1 and Run 2 so both receipts survive distinctly in `data/colab_runs/`.
- **Colab allocation failure:** On HTTP 503 or `outcome: 5`, stop at once, remove only the failed receipt, and return ready work; do not retry, probe, switch runtime, or run B11/B08 locally.
- **Fetch failure boundary:** FRED/World Bank endpoint failures are reported, not substituted beyond A1; no 2026 observation may be saved. `scripts/fetch_s12_inputs.py` removes failed/empty observations before emitting and validates exact paths on unpack.
- **Zero external folder dependence:** All code and tests read strictly from `data/raw/`, `data/processed/`, and `research/paket-riset-archive/` (never external downloads directories).
- **Hygiene rules:** Keep `ruff` line length `<= 100`, zero `# type: ignore` or `# noqa`, zero skipped tests, zero personal home-directory paths, and plain `-` dashes in all `.md` files.

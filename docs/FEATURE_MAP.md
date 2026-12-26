# Feature Map (`docs/FEATURE_MAP.md`)

Materialized technical memory for `id-macrofinancial-regimes` (Wave 1 Slices `S1.1` & `S1.1g`).
Strategic decisions live in `handoff/BRIEF.md` and `docs/ROADMAP.md`.

## 1. DX Foundations & Deterministic Bootstrap

- **Self-contained archive mirror:** `research/paket-riset-archive/` (complete read-only mirror including Word/Excel thesis originals, audit registries, and an opaque unopened copy of the sealed 2026 holdout subfolder (`B09`)).
- **Canonical raw inputs:** `data/raw/` (7 verified artifacts indexed in `data/MANIFEST.json` with SHA-256, bytes, row count, period coverage, repo-relative `source_label`, and explicit flags `used_in_s11_numeric_core`, `numeric_series_ends_le_2025`, and `contains_2026_metadata`). Note that `policy_episodes_v1.csv` carries `P34` (`2026-06-17`, UU 4/2026) marked `sepakat` and `literature_screening.csv` carries 55 `2026` metadata rows; both are excluded from `S1.1` numeric modeling, and `P34` MUST be excluded before `S1.4`.
- **Colab CPU execution:** `bash scripts/run_on_colab.sh scripts/run_canonical_core.py --payload-hex "$HEX"` (default CPU runtime, stops on HTTP 503 / `outcome: 5`, verifies `Active assignments: 0`, writes receipt under `data/colab_runs/`).
- **Payload packer helper:** `python3 -c 'import importlib.util; from pathlib import Path; s = importlib.util.spec_from_file_location("run_canonical_core", "scripts/run_canonical_core.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); print(m.pack_raw_payload_hex(Path("data/raw")))'` (pure byte-exact base64 + zlib packing preserving UTF-8 BOM and CRLF).
- **Deterministic verification gates:**
  - `python3 scripts/verify_colab_proof.py`
  - `pytest`
  - `ruff check scripts tests && mypy --strict scripts/run_canonical_core.py scripts/verify_colab_proof.py tests`
  - `bash <agent-stack-dir>/scripts/verify-hygiene.sh --base origin/main .`

## 2. Surface Topology

| Surface / Artifact | Entry Point / Location | Key Flags / Format | Observable Outcome |
|---|---|---|---|
| Canonical Core Pipeline | `scripts/run_canonical_core.py` | `--payload-hex` or `--data-dir` / `--out-dir` / `--emit-files` | Emits 4 deterministic files in `data/processed/` + 13 SHA-256/verdict lines |
| 9-Version Index Series | `data/processed/index_9versions_1991_2025.csv` | 140 rows (`1991Q1-2025Q4`), 3 rates x 3 credit modes | `level__locked` matches `index_1_0_baseline` within `5e-5` |
| Recovery Matrix | `data/processed/recovery_matrix_b14_b05_b07.csv` | 228 rows (`120` B14 + `108` 9-version x 4 shocks x 3 baselines) | Exact `recovered` / `censored` / `did_not_worsen` + 3-pool KM 8Q verdicts |
| Credit-to-GDP HP Gap | `data/processed/credit_to_gdp_gap_1991_2025.csv` | 140 rows, recursive 1-sided banded `LDL^T` (`lambda=400000`) | HP linear residual `< 1e-7`; zero look-ahead leakage |
| Audit Summary JSON | `data/processed/canonical_summary.json` | Sorted keys, zero timestamps | B14/B05/B07 verdicts, `C1-C8`, `K1-K6`, standardization scope, input/output SHA-256 |
| CRISP-DM Colab Facade | `notebooks/id_macrofinancial_regimes.ipynb` | `nbformat` v4.5, 6 CRISP-DM stages | Fresh Colab bootstrap + non-destructive temp-dir run via `scripts/run_canonical_core.py` |
| Parity & Leakage Tests | `tests/test_canonical_parity.py` | `pytest` | Verifies MANIFEST, zero 2026 rows, golden values, archive cross-check, interior leakage, BOM/CRLF round-trip |
| Colab Proof Validator | `scripts/verify_colab_proof.py` | CLI returning `0` (PASS) or `2` (FAIL) | Fails closed if any `scripts/*.py` lacks a valid current-SHA Colab receipt |
| Project Glossary & Crosswalk | `docs/GLOSSARY.md` | 4 bounded contexts, 4-column tables | Defines domain caveats, bilingual crosswalk, ID namespaces, and governance terms |
| Glossary Drift-Guard Test | `tests/test_glossary_sync.py` | `pytest` (read-only) | Fails on missing canonical columns/enums, em/en dashes, or line-budget drift |

## 3. Critical Edge Cases, Invariants & Methodological Caveats

- **Zero 2026 leakage (`B09` sealed):** `parse_fred` and `load_inputs` fail closed on any year `>= 2026`; no repo script, test, or notebook may read the sealed 2026 holdout subfolder (`B09`).
- **Causal vs. full-sample boundary (`no_lookahead_guard`):** `check_no_lookahead` probes all 140 one-sided HP offsets with `+9e6` and `-9e6`, all trailing 20Q rate-gap quarters (`min_periods=8`) with `+9e6` and `-9e6`, and actual `eval_spell()` pre-shock baselines on future-mutated series. Composite `index_9versions_1991_2025.csv` z-scores use full-sample `1991Q1-2025Q4` `mu`/`std` (`ddof=0`), recorded explicitly as `zscore_standardization_scope: "full_sample_1991_2025"`.
- **2x Colab determinism:** Two independent Colab CPU runs produce bit-identical `OUT_SHA256_*` digests and `bundle_sha256` with `active_assignments_after: 0`.
- **Archive checksum lock:** All 11 files listed in `research/paket-riset-archive/5-UNTUK-AGENT-AI/rancangan-riset/agen/kunci.json` remain byte-identical; `.gitattributes` disables whitespace flagging on mirrored archives and `data/raw/`.
- **Key methodological facts:** `B05` `C6["locked"] == "undecided"` (censored 2020Q1); `B07` verdict is `"changes"` (`K5`, `K6`), with net inflation weight `-0.032127` per `+1 pp` (reported as `-0.0321` in `B07` audit) in the ex-post real-rate version.
- **Archive caveat `A15` (baseline sensitivity):** `2020Q1` `level__locked` recovers in `18Q` across `11/13` baseline lengths (`4..16Q`) and is censored (`>=24Q`) only at `8Q` and `9Q` due to a `0.0044` margin in `2024Q4` (vs. index SD `0.64`).
- **Archive caveat `A25` (near-tautological `C1`/`K1`):** `1997-99` peak > `2020-21` peak holds across `29/32` indicator sign combinations (`C2` `16/32`, `C3a` `2/32`, `C3b` `8/32`), so `K1` is excluded from primary `B07` verdict criteria.
- **Archive caveat `A28` (rate-splice sensitivity):** Shifting the post-2023 spliced policy rate (`2024Q1-2025Q4`) by `-0.50` pp flips `level__locked` `2020Q1` (`8Q` baseline) from `>=24Q` to `18Q` (`+0.79` pp makes all `4/8/12Q` baselines `>=24Q`), flagging `K5` splice sensitivity.

## 4. Gotchas & Error Recovery

- **Do NOT create `scripts/__init__.py`:** `scripts/verify_colab_proof.py` scans `scripts/**/*.py` and requires a Colab receipt for every `.py` file except itself. Tests and the notebook load `scripts/run_canonical_core.py` via `importlib.util.spec_from_file_location`.
- **Sleep between consecutive Colab runs:** Receipt filenames use second-precision UTC stamps (`%Y%m%dT%H%M%SZ`). Always `sleep 2` between Run 1 and Run 2 so both receipts survive distinctly in `data/colab_runs/`.
- **Zero external folder dependence:** After `S1.1`, all code and tests read strictly from `data/raw/`, `data/processed/`, and `research/paket-riset-archive/` (never external downloads directories).
- **Hygiene rules:** Keep `ruff` line length `<= 100`, zero `# type: ignore` or `# noqa`, zero skipped tests, zero personal home-directory paths, and plain `-` dashes in all `.md` files.

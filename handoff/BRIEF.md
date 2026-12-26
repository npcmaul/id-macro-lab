# Strategic Brief (`handoff/BRIEF.md`)

## 1. Headline, 5-Part Filter & Real-World Reference

- **1-Line Headline:** Build a self-contained, pre-registered, CRISP-DM Indonesia Macrofinancial Specification-Curve Observatory (`1991-2025`) in `id-macrofinancial-regimes` (`@ds` Wave 1 research engine -> `@swe` Wave 2 product deferred until final conclusions).
- **5-Part Filter:** Real pain (`Y` - BI/IMF lack interactive multiverse sensitivity tools) | Reachable user (`Y` - macro researchers, thesis committee, analysts) | Manual workaround (`static SEKI/SSKI/FSR tables + single-spec papers`) | Willingness to pay (`N/A - open research + portfolio PoC`) | Small wedge (`<= 1 wk` per atomic Wave 1 slice)
- **Real-World Benchmark:** Our World in Data (deterministic ETL -> static artifacts) + Chicago Fed NFCI (transparent decomposition) + `specr`/Boba (specification-curve UX).
- **Measurable Outcome & Kill Criterion:** `0` parity mismatches vs. audited `B14/B05/B07` + pre-registered verdicts on `B11`, `B08`, `B06`, `B01`, `B03`, and Tier 3 cross-vendor audit; kill any predictive/causal claim that fails falsification (`K03`, `K08`, `K14`).

## 2. Strategy, Architecture & Constraints

- **Unique Value:** Separates measurement-invariant Indonesian macro facts (`1998Q3`/`2020Q2` peaks, `1997-99 > 2020-21` mean) from analyst-dependent artifacts across credit, rate, global, benchmark, vintage, and legal-policy dimensions.
- **Offer / Mode:** `Learning / Research PoC -> Deferred Static Observatory (Q3)` | **Trust Ladder:** `Rung 2 (Solo Evidence + Colab CPU Proof Gate)`
- **Single Active Constraint:** `Self-Contained Pipeline + Independent Audit` (mirror `paket-riset` cleanly into `research/paket-riset-archive/` once so external folder is never needed again, then close self-audit caveat).
- **Deterministic vs. LLM Scope:** `100%` deterministic Colab CPU Python scripts (`mypy --strict`, `ruff`, `pytest`, 2x SHA-256 receipts) imported by a thin 6-stage CRISP-DM `notebooks/id_macrofinancial_regimes.ipynb`; LLM only for orchestration, literature synthesis, and Tier 3 audit.
- **Hard Guardrails:** Mirror `paket-riset` once into `research/paket-riset-archive/` (copying `kode-inti/arsip/` opaquely without opening any 2026 file); after `S1.1`, never read external `~/Downloads/paket-riset`; no local heavy compute on 15 GiB host.

## 3. Branch Allocation & Execution Mode

- **Active Layer 2 Branches:** `[x] @ds (Wave 1: S1.1-S1.5)` | `[ ] @swe (Wave 2: DEFERRED until S1.5 final conclusions)` | `[ ] @harness (none)`
- **Wang Stage:** `2. Self-Contained Canonical Build + Full Wave 1 Extensions (Q2ABC)` -> `3. Tier 3 Audit` -> `4. Re-grill Q3 & Wave 2 @swe`

## 4. Health Scorecard (PoC min: A, B, C GREEN)

- **Gate A (Scope/Demand):** `GREEN` (Q1A Wave 2 deferred, Q2ABC, Q3 deferred, Q4 self-contained mirror locked)
- **Gate B (Data/Governance):** `GREEN` (`S1.1` full mirror, `11/11` `kunci.json` hashes, `MANIFEST.json` split 2026 flags, and canonical parity PASS)
- **Gate C (QA/Evals):** `YELLOW` (`S1.1` 2x Colab CPU proof + Tier 2 audit PASS; `S1.5` Tier 3 cross-vendor audit pending)
- **Gates D-H (Paid Production):** `N/A` (deferred to post-Wave 1 `Q3`)

## 5. Acceptance Checklist (Per Wave 1 Slice)

- [x] `intent-grill` confirmed (`Q1A` Wave 2 deferred, `Q2ABC`, `Q3` deferred, `Q4` full self-contained mirror into repo)
- [x] `S1.1` verified 2x bit-identical on Google Colab CPU (`0` active sessions; single-file LoC waived for standalone Colab bundle)
- [x] `S1.1` `pytest` (`13 passed`), `ruff`, `mypy --strict`, `verify-hygiene.sh --base origin/main` PASS
- [x] `S1.1` `@orchestrator` + Tier 2 isolated Verification-First Review recorded as `PASS` in `handoff/REVIEW.md` (`S1.5` Tier 3 cross-vendor audit queued)

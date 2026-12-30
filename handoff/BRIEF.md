# Strategic Brief (`handoff/BRIEF.md`)

## 1. Headline, 5-Part Filter & Real-World Reference

- **1-Line Headline:** Build a self-contained, pre-registered, CRISP-DM Indonesia Macrofinancial Specification-Curve Observatory (`1991-2025`) in `id-macrofinancial-regimes` (`@ds` Wave 1 research engine -> `@swe` Wave 2 product deferred until final conclusions).
- **5-Part Filter:** Real pain (`Y` - BI/IMF lack interactive multiverse sensitivity tools) | Reachable user (`Y` - macro researchers, thesis committee, analysts) | Manual workaround (`static SEKI/SSKI/FSR tables + single-spec papers`) | Willingness to pay (`N/A - open research + portfolio PoC`) | Small wedge (`<= 1 wk` per atomic Wave 1 slice)
- **Real-World Benchmark:** Our World in Data (deterministic ETL -> static artifacts) + Chicago Fed NFCI (transparent decomposition) + `specr`/Boba (specification-curve UX).
- **Measurable Outcome & Kill Criterion:** `0` parity mismatches vs. audited `B14/B05/B07` + pre-registered verdicts on `B11`, `B08`, `B06`, `A29`, `B01`, `B03`, `A13`, and Tier 3 cross-vendor audit; kill any predictive/causal claim that fails falsification (`K03`, `K08`, `K14`).

## 2. Strategy, Architecture & Constraints

- **Unique Value:** Separates measurement-invariant Indonesian macro facts (`1998Q3`/`2020Q2` peaks, `1997-99 > 2020-21` mean) from analyst-dependent artifacts across credit, rate, global, benchmark, vintage, and legal-policy dimensions.
- **Offer / Mode:** `Learning / Research PoC -> Deferred Static Observatory (Q3)` | **Trust Ladder:** `Rung 2 (Solo Evidence + Colab CPU Proof Gate)`
- **Single Active Constraint:** `Self-Contained Pipeline + Independent Audit` (mirror `paket-riset` cleanly into `research/paket-riset-archive/` once so external folder is never needed again, then close self-audit caveat).
- **Deterministic vs. LLM Scope:** `100%` deterministic Colab CPU Python scripts (`mypy --strict`, `ruff`, `pytest`, 2x SHA-256 receipts) imported by a thin 6-stage CRISP-DM `notebooks/id_macrofinancial_regimes.ipynb`; LLM only for orchestration, literature synthesis, and Tier 3 audit.
- **Hard Guardrails:** Mirror `paket-riset` once into `research/paket-riset-archive/` (copying `kode-inti/arsip/` opaquely without opening any 2026 file); after `S1.1`, never read external `~/Downloads/paket-riset`; no local heavy compute on 15 GiB host.

## 3. Branch Allocation & Execution Mode

- **Active Layer 2 Branches:** `[x] @ds (Wave 1: S1.1-S1.4b PASS)` | `[ ] @swe (Wave 2: S2.1 ready for Q3 re-grill after S1.5 merge)` | `[ ] @harness (none)`
- **Wang Stage:** `3. Tier 3 Cross-Vendor Audit & Final Research Conclusion Lock (S1.5 PASS)` -> `4. Re-grill Q3 & Wave 2 @swe`

## 4. Health Scorecard (PoC min: A, B, C GREEN)

- **Gate A (Scope/Demand):** `GREEN` (`Q1A`, `Q2ABC`, `Q3` deferred, `Q4` self-contained mirror locked; `research/final_research_conclusion_lock.md` sealed)
- **Gate B (Data/Governance):** `GREEN` (`11/11` `kunci.json` archive hashes, `16/16` `MANIFEST.json` artifacts, `P33`/`P34` quarantined, `B09` sealed, zero `>= 2026` observation rows)
- **Gate C (QA/Evals):** `GREEN` (`54/54` tests, `ruff`, `mypy --strict` 17 files, `12/12` Colab CPU receipts, Tier 2 audits `S1.1`-`S1.4b` PASS, Tier 3 cross-vendor DeepSeek V4.1 audit `S1.5` PASS)
- **Gates D-H (Paid Production):** `N/A` (deferred to post-Wave 1 `Q3`)

## 5. Acceptance Checklist (Wave 1 Complete)

- [x] `intent-grill` confirmed (`Q1A` Wave 2 deferred, `Q2ABC`, `Q3` deferred, `Q4` full self-contained mirror into repo)
- [x] `S1.1`-`S1.4b` verified with twin bit-identical Colab CPU compute receipts and executed `104`-cell notebook (`0` active sessions, `< 3 MB`)
- [x] Full local suite (`pytest 54/54`, `ruff`, `mypy --strict`, `verify_colab_proof.py`, `verify-hygiene.sh --base origin/main`) PASS
- [x] `S1.5` `A13` full-text audit (`research/a13_fulltext_audit.md`), Tier 3 cross-vendor audit (`handoff/REVIEW.md`), and `research/final_research_conclusion_lock.md` PASS

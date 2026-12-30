# Slice Roadmap (`docs/ROADMAP.md`)

Keep this roadmap compact (`<= 60` lines). Locked by `@orchestrator` after user confirmation (`Q1: A` Rupiah & IHSG Tail-Risk + BI `EMP`, `Q2: A` sibling repo with `Q2B-first` `<= 2025-12-31` walk-forward proof, `Q3: A` beat-baseline kill gate before UI).

## Active Milestone: `Phase 2 - Card-Free Open-Canvas Risk Dashboard & Live Macro Vitals (Vercel Hobby $0)`

- **Approved Visual Reference:** Card-free high-contrast `#050507` / `#ffffff` open canvas (`DESIGN.md` v2) with strict green/red trends, blue gradient accents only, 3 interactive chart modes, interpreted Macro Vitals, and zero noise.
- **Walking Skeleton Status:** `S2.0c PASS (8f45b16); S2.3a PASS (e8b8f7b); S2.3b PASS (5dc4393); S2.3c PASS (7e63ee8); ready for unified monorepo integration`
- **Slice Cap & Concurrency:** `<= 400` net logic LoC per slice; sequential `1` L2 bot per turn; all compute on Google Colab CPU (`active_assignments_after: 0`); Phase 1 `<= 2025-12-31` files remain 100% sealed.

| ID | Phase | Branch | Slice | Depends On | Est. Scope | Status |
|---|---|---|---|---|---|---|
| `S1.1` | `P1` | `@ds` | Pre-registered `<= 2025-12-31` data fetcher (`scripts/fetch_market_macro.py`) + causal daily/monthly features (`scripts/build_causal_features.py`) + twin Colab CPU proofs | `-` | `<= 380` LoC | `PASS` |
| `S1.2` | `P1` | `@ds` | Strictly expanding embargoed walk-forward backtest (`scripts/run_walkforward_eval.py`) under Amendments A1-A2 + twin Colab CPU proofs | `S1.1` | `<= 380` LoC | `PASS` |
| `S1.3` | `P1` | `@orchestrator` | Isolated Tier 2 re-audit + Target Survival Lock (`research/forecast_verdict_lock.md`) + Phase 1 merge to local `main` (`59aec01`) | `S1.2` | Audit | `PASS` |
| `S2.0` | `P2` | `@ds` | Isolated live `2026+` snapshot builder (`scripts/build_live_risk_snapshot.py` on Colab CPU -> `data/live/risk_snapshot.json`) | `S1.3` | `<= 380` LoC | `PASS` |
| `S2.1` | `P2` | `@swe` | Initial v1 plain-English web app (`web/`) verifying schema sync, zero-jargon law, Undo, offline fallback (superseded) | `S2.0` | `<= 380` LoC | `PASS` |
| `S2.0b` | `P2` | `@ds` | Extend `scripts/build_live_risk_snapshot.py` on Colab CPU with causal `21`-step `forward_fan` and `16`-bin `terminal_distribution` | `S2.0` | `<= 250` LoC | `PASS` |
| `S2.2` | `P2` | `@swe` | Terminal split-pane redesign (`feat/s22-dark-terminal-fan`, `ede73f5`) - rejected by user as boxed terminal layout | `S2.0b` | `<= 400` LoC | `SUPERSEDED` |
| `S2.0c` | `P2` | `@ds` | Additive `risk_snapshot.json` enrichment on Colab CPU (twin bit-identical runs): `macro_vitals` (`EIDO`, `VIX`, `US 10Y`, `ID 10Y` carry spread, `BI Reserves`), `cross_market` correlations, `crisis_analogs` (`2008/2013/2020/2026`), and `live_2026_replay` breach flags | `S2.0b` | `<= 400` LoC | `PASS` |
| `S2.3a` | `P2` | `@swe` | Open-canvas v2 shell (`#050507`/`#ffffff`, zero cards, Dark/Light), typed `S2.0b/S2.0c` schema + lazy fallback, 2 hairline market tabs (`6px` blue-gradient range bar), 3-mode Hero Chart (`20d Fan` + `16`-bin histogram, `2026 Live Breach Replay`, `Crisis Analog Replay`), Right Hairline Rail | `S2.0c` | `<= 400` LoC | `PASS` |
| `S2.3b` | `P2` | `@swe` | Zero-noise Macro Vitals (`EIDO`, `VIX`, `ID-US 10Y`, `BI Reserves` + correlation), Stress Simulator + Undo, BI Pressure (historical-only), Accountability Dot Plot + BS-Detector + collapsed Methodology, `vercel.json` `npm ci`, Vitest & desktop/mobile browser verification | `S2.3a` | `<= 400` LoC | `PASS` |
| `S2.3c` | `P2` | `@swe` | Pre-push polish: mobile stacked `TrackRecordView` rows, `2A` FX bill wording without `+`, `formatRp` `-0` guard, explicit IHSG date on `EIDO`, dynamic KPI/count/`maxCalX`, touch stickiness, light `--up` `#00823a` (`4.94:1` AA) | `S2.3b` | `<= 280` LoC | `PASS` |

## Operator Decisions & Guardrails

- **Q1-Q3 + Option 1 + v2 Open Canvas Approved (`2026-12-30`):** Phase 1 `<= 2025-12-31` zone sealed; zero paid APIs; zero noise without interpretation; final `intent-grill` + GitHub/Vercel Hobby (`$0`) push queued strictly after `S2.3b` passes audit.

## Status Legend

- `TODO` - Pre-registered and queued
- `BUILDING` - Assigned Layer 2 branch executing
- `AUDITING` - `@orchestrator` isolated verification
- `PASS` - Verified and merged
- `SUPERSEDED` - Rejected/replaced, kept unmerged for reference

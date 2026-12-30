# Slice Roadmap (`docs/ROADMAP.md`)

Keep this roadmap compact (`<= 60` lines). Locked by `@orchestrator` after user confirmation (`Q1: A` Rupiah & IHSG Tail-Risk + BI `EMP`, `Q2: A` sibling repo with `Q2B-first` `<= 2025-12-31` walk-forward proof, `Q3: A` beat-baseline kill gate before UI).

## Active Milestone: `Phase 2 - Live 2026+ Snapshot & Honest Plain-English Risk Monitor (Vercel Hobby $0)`

- **Real-World Reference:** Dark-first financial risk terminal (TradingView readability + Dark/Light switch) grounded in causal `FHS-EWMA` `t+1..t+20` forward probability fans + `DESIGN.md`
- **Walking Skeleton Status:** `S2.1 PASS (light editorial v1); Pivoting to Dark-First Terminal + Real 20d Forward Fan Chart: S2.0b Fan Data DISPATCHED (@ds) -> S2.2 Terminal UI Redesign (@swe)`
- **Slice Cap & Concurrency:** `<= 400` net logic LoC per slice; sequential `1` L2 bot per turn; all compute on Google Colab CPU (`active_assignments_after: 0`); Phase 1 `<= 2025-12-31` files remain 100% sealed.

| ID | Phase | Branch | Slice | Depends On | Est. Scope | Status |
|---|---|---|---|---|---|---|
| `S1.1` | `P1` | `@ds` | Pre-registered `<= 2025-12-31` data fetcher (`scripts/fetch_market_macro.py`) + causal daily/monthly feature matrix (`scripts/build_causal_features.py`) + twin Colab CPU proofs | `-` | `<= 380` LoC | `PASS` |
| `S1.2` | `P1` | `@ds` | Strictly expanding embargoed walk-forward backtest (`scripts/run_walkforward_eval.py`) under Amendments A1-A2 + twin Colab CPU proofs | `S1.1` | `<= 380` LoC | `PASS` |
| `S1.3` | `P1` | `@orchestrator` | Isolated Tier 2 re-audit + Target Survival Lock (`research/forecast_verdict_lock.md`) + Phase 1 merge to local `main` (`59aec01`) | `S1.2` | Audit | `PASS` |
| `S2.0` | `P2` | `@ds` | Isolated live `2026+` snapshot builder (`scripts/build_live_risk_snapshot.py` on Colab CPU -> `data/live/risk_snapshot.json`) with own-calendar `FHS-EWMA` bands, `2` experimental overlays, lagged BI `EMP`, and `2005-2025` proof ledger | `S1.3` | `<= 380` LoC | `PASS` |
| `S2.1` | `P2` | `@swe` | Initial v1 plain-English web app (`web/`) verifying schema sync, zero-jargon law, calculator + Undo, offline fallback (`PASS`, superseded by user terminal redesign) | `S2.0` | `<= 380` LoC | `PASS` |
| `S2.0b` | `P2` | `@ds` | Extend `scripts/build_live_risk_snapshot.py` on Colab CPU (twin bit-identical runs) with real causal `FHS-EWMA` `h=0..20` `forward_fan` quantiles (`p05,p10,p25,p50,p75,p90,p95`) and `terminal_distribution` density bins for `USD/IDR` & `IHSG` | `S2.0` | `<= 250` LoC | `BUILDING` |
| `S2.2` | `P2` | `@swe` | Full Dark-First Financial Terminal redesign (TradingView-grade readability, Dark/Light switch, split chart-first workspace, translucent `t+1..t+20` forward fan + right-edge density profile + right price axis callouts, all `S2.1` Tier 2 polish items, `playwright-cli` dark+light verification) | `S2.0b` | `<= 400` LoC | `TODO` |

## Operator Decisions & Guardrails

- **Q1-Q3 + Option 1 Approved (`2026-12-30`):** Phase 1 merged to local `main` (`59aec01`); live `2026+` feeds unlocked strictly under `data/live/` (Phase 1 `<= 2025-12-31` zone sealed); UI serves proven 20-day `EWMA`/`HAR-RV` risk bands + optional experimental overlays (`fx_q95_20d`, `ihsg_q10_60d`) + lagged historical BI `EMP` context, permanently excluding all `5` killed targets.

## Status Legend

- `TODO` - Pre-registered and queued
- `BUILDING` - Assigned Layer 2 branch executing
- `AUDITING` - `@orchestrator` isolated verification
- `PASS` - Verified and merged
- `DEFERRED` - Parked until `S1.3` verdict lock

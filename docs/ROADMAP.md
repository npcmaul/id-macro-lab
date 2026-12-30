# Slice Roadmap (`docs/ROADMAP.md`)

Keep this roadmap compact (`<= 60` lines). Locked by `@orchestrator` after user confirmation (`Q1: A` Rupiah & IHSG Tail-Risk + BI `EMP`, `Q2: A` sibling repo with `Q2B-first` `<= 2025-12-31` walk-forward proof, `Q3: A` beat-baseline kill gate before UI).

## Active Milestone: `Phase 2 - Live 2026+ Snapshot & Honest Plain-English Risk Monitor (Vercel Hobby $0)`

- **Real-World Reference:** Editorial financial risk monitor grounded in Phase 1 verified `FHS-EWMA` / `HAR-RV` 20-day tail bands + `DESIGN.md`
- **Walking Skeleton Status:** `S2.0 & S2.1 PASS & merged to local main (1f1a7f6); S2.2 Polish & Vercel Hobby ($0) Deploy READY FOR USER GO-AHEAD`
- **Slice Cap & Concurrency:** `<= 400` net logic LoC per slice; sequential `1` L2 bot per turn; all compute on Google Colab CPU (`active_assignments_after: 0`); Phase 1 `<= 2025-12-31` files remain 100% sealed.

| ID | Phase | Branch | Slice | Depends On | Est. Scope | Status |
|---|---|---|---|---|---|---|
| `S1.1` | `P1` | `@ds` | Pre-registered `<= 2025-12-31` data fetcher (`scripts/fetch_market_macro.py`) + causal daily/monthly feature matrix (`scripts/build_causal_features.py`) + twin Colab CPU proofs | `-` | `<= 380` LoC | `PASS` |
| `S1.2` | `P1` | `@ds` | Strictly expanding embargoed walk-forward backtest (`scripts/run_walkforward_eval.py`) under Amendments A1-A2 + twin Colab CPU proofs | `S1.1` | `<= 380` LoC | `PASS` |
| `S1.3` | `P1` | `@orchestrator` | Isolated Tier 2 re-audit + Target Survival Lock (`research/forecast_verdict_lock.md`) + Phase 1 merge to local `main` (`59aec01`) | `S1.2` | Audit | `PASS` |
| `S2.0` | `P2` | `@ds` | Isolated live `2026+` snapshot builder (`scripts/build_live_risk_snapshot.py` on Colab CPU -> `data/live/risk_snapshot.json`) computing current 20-day `EWMA`/`HAR-RV` bands, 20d event gauges, `2` optional experimental overlays, lagged BI `EMP` context, and verified `2005-2025` proof ledger (zero edits to Phase 1 `<= 2025` files) | `S1.3` | `<= 380` LoC | `PASS` |
| `S2.1` | `P2` | `@swe` | Zero-jargon plain-English **Rupiah & IHSG Risk Pulse** web app in `web/` (Vite + React + TS + Tailwind per `DESIGN.md`, consuming `data/live/risk_snapshot.json`) with `impeccable-product` -> `motion-craft` -> `browser-verify-cli` break-tests (`375px`/`1440px`, offline/error/Undo) | `S2.0` | `<= 380` LoC | `PASS` |
| `S2.2` | `P2` | `@swe` | Tier 2 polish items (Proof monitor wording, BI EMP keyboard/touch parity, `44px` secondary tap targets, lazy fallback chunk, `npm ci`), GitHub repo push, and Vercel Hobby (`$0`) deployment + live smoke verification | `S2.1` | `<= 250` LoC | `TODO` |

## Operator Decisions & Guardrails

- **Q1-Q3 + Option 1 Approved (`2026-12-30`):** Phase 1 merged to local `main` (`59aec01`); live `2026+` feeds unlocked strictly under `data/live/` (Phase 1 `<= 2025-12-31` zone sealed); UI serves proven 20-day `EWMA`/`HAR-RV` risk bands + optional experimental overlays (`fx_q95_20d`, `ihsg_q10_60d`) + lagged historical BI `EMP` context, permanently excluding all `5` killed targets.

## Status Legend

- `TODO` - Pre-registered and queued
- `BUILDING` - Assigned Layer 2 branch executing
- `AUDITING` - `@orchestrator` isolated verification
- `PASS` - Verified and merged
- `DEFERRED` - Parked until `S1.3` verdict lock

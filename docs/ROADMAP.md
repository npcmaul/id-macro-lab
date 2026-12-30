# Slice Roadmap (`docs/ROADMAP.md`)

Keep this roadmap compact (`<= 60` lines). Locked by `@orchestrator` after user confirmation (`Q1: A` Rupiah & IHSG Tail-Risk + BI `EMP`, `Q2: A` sibling repo with `Q2B-first` `<= 2025-12-31` walk-forward proof, `Q3: A` beat-baseline kill gate before UI).

## Active Milestone: `Phase 1 - Strictly Causal Walk-Forward Proof (<= 2025-12-31)`

- **Real-World Reference:** IMF Growth-at-Risk quantile framework + Bank Indonesia `EMP` / `FSSI` + HAR-RV / EWMA volatility forecasting
- **Walking Skeleton Status:** `Phase 1 COMPLETE (S1.1-S1.3 PASS @ 2c46f42); Target Lock written (2 PROVISIONAL_PASS, 6 MONITOR, 5+1 KILL); Phase 2 awaiting user Go/No-Go`
- **Slice Cap & Concurrency:** `<= 400` net logic LoC per slice; sequential `1` L2 bot per turn; all compute on Google Colab CPU (`active_assignments_after: 0`); strict `<= 2025-12-31` cutoff in Phase 1.

| ID | Phase | Branch | Slice | Depends On | Est. Scope | Status |
|---|---|---|---|---|---|---|
| `S1.1` | `P1` | `@ds` | Pre-registered `<= 2025-12-31` data fetcher (`scripts/fetch_market_macro.py`: ECB `EXR/D.IDR+USD.EUR.SP00.A` per Amendment A1, Yahoo `^JKSE`, `EIDO` + FRED `DGS10`, `VIXCLS`, `INDIRLTLT01STM`, `TRESEGIDM052N`, `IDNCPIALLMINMEI`) + strictly causal daily/monthly feature matrix (`scripts/build_causal_features.py`) + `MANIFEST.json` + `+9e6`/`-9e6` no-lookahead & `2x` Colab CPU determinism tests | `-` | `<= 380` LoC | `PASS` |
| `S1.2` | `P1` | `@ds` | Strictly expanding walk-forward backtest (`scripts/run_walkforward_eval.py`) for 3 targets under Amendments A1-A2: (1) 20d/60d Rupiah `FX-at-Risk`, (2) 20d/60d `IHSG` Drawdown-at-Risk, (3) Monthly BI `EMP` Stress; benchmarked against `B1` constant, `B2` EWMA/own-vol, `B3` HAR-RV via Pinball Loss, Brier Score, AUROC, and calibration; emits `PASS / DEMOTE / KILL` table | `S1.1` | `<= 380` LoC | `PASS` |
| `S1.3` | `P1` | `@orchestrator` | Independent Tier 2 isolated audit of `S1.1`-`S1.2`, target survival lock (`research/forecast_verdict_lock.md`), and go/no-go decision on live `2026+` feed unlock + Phase 2 plain-English PRD | `S1.2` | Audit | `PASS` |
| `S2.1` | `P2` | `@swe` | Zero-jargon prototype sign-off + `DESIGN.md` lock + thin live screen on Vercel Hobby (`$0`) serving ONLY verified passing forecast targets and honest descriptive monitors | `S1.3` | `<= 350` LoC | `DEFERRED` |
| `S2.2` | `P2` | `@swe` | Remaining plain-English product screens, automated live `2026+` refresh pipeline (if unlocked at `S1.3`), browser break-tests, and production deploy | `S2.1` | `<= 350` LoC | `DEFERRED` |

## Operator Decisions & Guardrails

- **Q1 (A):** Primary targets = Rupiah `FX-at-Risk` (`20d`/`60d`), `IHSG` Drawdown-at-Risk (`20d`/`60d`), and Monthly BI `EMP` Stress.
- **Q2 (A + Q2B-First):** Clean sibling repo (`id-macro-risk-forecast`) keeping `id-macrofinancial-regimes` (`B09` sealed) 100% untouched; Phase 1 enforces strict `<= 2025-12-31` cutoff to prove out-of-sample skill before live `2026+` feeds.
- **Q3 (A):** Anti-delusion kill gate - NO forecasting UI until `@ds` proves beat-the-baseline skill out-of-sample on Google Colab CPU.

## Status Legend

- `TODO` - Pre-registered and queued
- `BUILDING` - Assigned Layer 2 branch executing
- `AUDITING` - `@orchestrator` isolated verification
- `PASS` - Verified and merged
- `DEFERRED` - Parked until `S1.3` verdict lock

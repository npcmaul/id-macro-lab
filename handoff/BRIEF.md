# Strategic Brief (`handoff/BRIEF.md`)

## 1. Headline, 5-Part Filter & Real-World Reference

- **1-Line Headline:** Build a strictly causal, out-of-sample verified **Indonesia Macrofinancial Risk Forecasting Engine & Plain-English Risk Monitor** (`FX-at-Risk`, `IHSG Drawdown-at-Risk`, and `Bank Indonesia Exchange Market Pressure`) in a clean sibling repo, proving forecasting skill on `<= 2025-12-31` walk-forward backtests BEFORE unlocking live `2026+` feeds or UI.
- **5-Part Filter:** Real pain (`Y` - FX/equity risk managers and macro analysts lack free, calibrated Indonesian tail-risk and currency-defense monitors) | Reachable user (`Y` - Indonesian treasury teams, investors, economists, policy analysts) | Manual workaround (`ad-hoc TradingView charts, delayed BI/BPS PDFs, uncalibrated rules of thumb`) | Willingness to pay (`N/A - open portfolio & research-backed tool`) | Small wedge (`S1.1`-`S1.2` Colab backtest first -> `S2.1` plain-English web wedge only on passing targets)
- **Empirical Inheritance (`id-macrofinancial-regimes` Wave 1):** Transfers 6 locked lessons from the frozen `1991-2025` study: (1) FX volatility is the strongest real stress link (`r = +0.65`), (2) drop Basel `+10 pp` Credit-to-GDP (`25%` false alarms), (3) shift from 4 rare quarterly crises to `50+` recurring daily/monthly tail events, (4) enforce strict causal zero-lookahead features, (5) keep policy events as context only, (6) use verified `$0` FRED + Yahoo endpoints (`ID-US 10Y` spread replaces paywalled 5Y CDS).
- **Real-World Benchmark:** IMF Global Financial Stability Report (`Growth-at-Risk` / quantile risk), Bank Indonesia Financial Stability Review (`EMP` / `FSSI`), and HAR-RV / EWMA volatility engines.
- **Hard Kill Criterion (Anti-Delusion Gate):** Any forecast target that fails to beat simple causal baselines (`Random Walk`, `EWMA`/`GARCH`, `HAR-RV`, historical base rate) on strictly out-of-sample Pinball Loss or Brier Score (`S1.2`) is **demoted to descriptive monitoring or killed** - never marketed as a working forecast.

## 2. Strategy, Architecture & Constraints

- **Unique Value:** Forecasts recurring, quantifiable Indonesian downside risks (`20`-day Rupiah drops, `20`-day IHSG drawdowns, and monthly BI currency-defense pressure) with honest out-of-sample calibration and zero academic jargon on user screens.
- **Offer / Mode:** `Phase 1: Causal Walk-Forward Proof (<= 2025-12-31) -> Phase 2: Live 2026+ Plain-English Web App (Vercel Hobby, $0)`
- **Single Active Constraint:** `Out-of-Sample Skill Proof Before UI` - zero frontend code until `@ds` proves beat-the-baseline performance on Google Colab CPU.
- **Deterministic vs. LLM Scope:** `100%` deterministic Colab CPU Python scripts (`mypy --strict`, `ruff`, `pytest`, `2x` bit-identical SHA-256 receipts, counterfactual `+9e6`/`-9e6` no-lookahead guard).
- **Hard Guardrails:** Zero `>= 2026` observations during Phase 1 (`Q2B-first`); zero local heavy compute on 15 GiB host; zero paid APIs; keep sibling `id-macrofinancial-regimes` 100% untouched.

## 3. Branch Allocation & Execution Mode

- **Active Layer 2 Branches:** `[x] @ds (Phase 1: S1.1 Data & Causal Features -> S1.2 Walk-Forward Backtest)` | `[ ] @swe (Phase 2: DEFERRED until S1.3 PASS)` | `[ ] @harness (none)`
- **Current Stage:** `Phase 1 COMPLETE (S1.1-S1.3 PASS) - Awaiting User Go/No-Go Decision for Phase 2 Honest 20-Day Risk Monitor Wedge`

## 4. Health Scorecard

- **Gate A (Scope/Demand):** `GREEN` (`Q1: A` FX/IHSG Tail-Risk + BI `EMP`, `Q2: A` clean sibling repo + `Q2B-first` `<= 2025` proof, `Q3: A` beat-baseline kill gate locked)
- **Gate B (Data/Governance):** `GREEN` (`S1.1` & `S1.2` Round 2 `PASS` @ `2c46f42`; `0` lookahead leakage, `0` post-2025 rows, bit-identical Colab CPU receipts, `id-macrofinancial-regimes` untouched)
- **Gate C (QA/Evals):** `GREEN` (`21/21` pytest, `ruff`, `mypy --strict`, hygiene `6/6`, isolated Tier 2 `PASS`; `S1.3` locked: `2 PROVISIONAL_PASS`, `6 DEMOTE_TO_MONITOR`, `5+1 KILL`; `0` DM `p<0.05` macro beats)

## 5. Acceptance Checklist (Phase 1)

- [x] Validate-first critique, live endpoint probe (`HTTP 200` on FRED + Yahoo), and user approval (`Q1: A, Q2: A + Q2B-first, Q3: A`)
- [x] `S1.1`: Deterministic `<= 2025-12-31` market + macro ingestion and causal feature matrix (`2x` bit-identical Colab CPU receipts, no-lookahead guard, Tier 2 `PASS`)
- [x] `S1.2`: Strictly expanding walk-forward backtest (`Pinball Loss`, `Brier Score`, calibration vs. baselines) under Amendments A1-A2 (`2x` bit-identical Colab CPU receipts, Tier 2 `PASS`)
- [x] `S1.3`: Isolated Tier 2 audit + Target Survival Lock (`research/forecast_verdict_lock.md`) completed; Phase 2 `@swe` & live `2026+` feed remain gated on user Go/No-Go

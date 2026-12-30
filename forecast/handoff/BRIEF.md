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

- **Active Layer 2 Branches:** `[ ] @swe (S2.1 PASS & Merged; S2.2 Polish & Deploy Queued)` | `[ ] @ds (S2.0 PASS & Merged)` | `[ ] @harness (none)`
- **Current Stage:** `Phase 2 / S2.1 PASS & Merged to local main (1f1a7f6) - awaiting user approval for S2.2 polish + Vercel Hobby ($0) deploy`

## 4. Health Scorecard

- **Gate A (Scope/Demand):** `GREEN` (`Option 1` approved: Honest 20-Day Rupiah & IHSG Risk Monitor + optional experimental overlays + historical BI `EMP` context; `5` killed targets excluded)
- **Gate B (Data/Governance):** `GREEN` (`S2.0` live `2026-12-30` snapshot merged to `main`; Phase 1 `<= 2025-12-31` zone sealed; `id-macrofinancial-regimes` untouched)
- **Gate C (QA/Evals):** `GREEN` (`26/26` pytest, `7/7` Colab receipts, `6/6` Vitest, `playwright-cli` desktop/mobile break-tests, isolated Tier 2 `PASS` on `S1.1`-`S2.1`)

## 5. Acceptance Checklist (Phase 1 & Phase 2)

- [x] Phase 1 (`S1.1`-`S1.3`): `<= 2025-12-31` causal data, embargoed walk-forward backtest, isolated Tier 2 `PASS`, Target Survival Lock, merged to local `main` (`59aec01`)
- [x] Phase 2 Contract Lock: `DESIGN.md` (`<= 120` lines) + updated `docs/ROADMAP.md` (`Option 1` zero-jargon product law)
- [x] `S2.0`: Live `2026-12-30` risk snapshot (`scripts/build_live_risk_snapshot.py` on Colab CPU -> `data/live/risk_snapshot.json`) + `26/26` tests + Tier 2 `PASS`
- [x] `S2.1`: Plain-English **Rupiah & IHSG Risk Pulse** web app (`web/`) + `6/6` Vitest + `playwright-cli` break-tests + isolated Tier 2 `PASS`, merged to local `main` (`1f1a7f6`)
- [ ] `S2.2`: Non-blocking Tier 2 polish + GitHub remote push + Vercel Hobby (`$0`) live deploy & smoke verification

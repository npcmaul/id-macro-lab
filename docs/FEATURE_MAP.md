# Feature Map (`docs/FEATURE_MAP.md`)

Materialized technical memory for `id-macro-risk-forecast` (Phase 1: Strictly Causal Walk-Forward Proof `<= 2025-12-31`).
Strategic brief lives in `handoff/BRIEF.md`; slice queue lives in `docs/ROADMAP.md`; pre-registration lives in `research/pre_reg_s11_s12_forecast.md`.

## 1. DX Foundations & Colab Proof Gate

- **Colab CPU runner:** `bash scripts/run_on_colab.sh <script.py> [args...]` (default CPU runtime, circuit breaker on HTTP 503 / `outcome: 5`, verifies `Active assignments: 0`, writes SHA-256 receipt to `data/colab_runs/`, redacts `--payload-hex`).
- **Colab proof validator:** `scripts/verify_colab_proof.py` + `tests/test_colab_proof.py` (fails closed if any `scripts/*.py` file lacks a passing current-SHA Colab receipt). Do NOT create `scripts/__init__.py`.
- **Static & hygiene gates:** `pytest`, `ruff check scripts/ tests/`, `mypy --strict scripts/ tests/`, `python3 scripts/verify_colab_proof.py`, and `verify-hygiene.sh`.

## 2. Surface Topology

| Surface / Artifact | Location | Status | Purpose |
|---|---|---|---|
| Pre-Registration Contract | `research/pre_reg_s11_s12_forecast.md` | `LOCKED` | Endpoints, targets, publication lags, embargo walk-forward rules, baselines, and kill criteria |
| Colab Runner & Proof Gate | `scripts/run_on_colab.sh`, `scripts/verify_colab_proof.py`, `tests/test_colab_proof.py` | `ACTIVE` | Enforces zero local heavy compute and verified Colab CPU SHA-256 receipts |
| S1.1 Data & Causal Features | `scripts/fetch_market_macro.py`, `scripts/build_causal_features.py`, `data/MANIFEST.json`, `data/processed/*`, `tests/test_s11_causal_features.py` | `DONE (feat/s11-causal-data-features)` | Fetches `8/8` `<= 2025-12-31` feeds: ECB official daily `USD/IDR` (`EXR/D.IDR+USD.EUR.SP00.A`), Yahoo `^JKSE`/`EIDO` parsed in `exchangeTimezoneName`, and `5` FRED series (`id_cpi_m` ends `2025-04-01`, unfabricated); builds bit-identical causal daily/monthly features with strict `< d` US-close causality (`vix_d`, `us10y_d`, `eido_d`), `m+1`/`m+2` monthly lag guards, zero `2026` rows, and twin Colab CPU receipts showing all `4` `OUT_SHA256_*` digests |
| S1.2 Walk-Forward Evaluator | `scripts/run_walkforward_eval.py`, `data/processed/walkforward_summary.json`, `data/processed/walkforward_oos_predictions.csv`, `tests/test_s12_walkforward_eval.py` | `PASS (feat/s12-walkforward-eval)` | Expanding embargoed walk-forward evaluation (`H`-day daily / `2`-month monthly embargo, Amendment A1 `fx_*` 1-row lag for `IHSG`, Amendment A2 observed-only causal standardization with `min_obs=504/24` + inner-CV mask parity + quantile-scaled `L1` grid + strict discrimination kill gate, `13` pre-registered sub-tasks + `1999-01` common-start `EMP` sensitivity, twin Colab CPU receipts showing all `3` `OUT_SHA256_*` digests) |
| S1.3 Target Survival Lock | `research/forecast_verdict_lock.md`, `handoff/REVIEW.md` | `PASS (main @ 59aec01)` | Isolated Tier 2 re-audit + Reality-Translator target lock (`2 PROVISIONAL_PASS` overlays, `6 DEMOTE_TO_MONITOR` 20d volatility monitors, `5+1 KILL`, `0` DM `p<0.05` macro beats) and Phase 2 product guardrails |
| Phase 2 Design Constitution | `DESIGN.md` | `LOCKED` | Editorial Financial Instrument OKLCH tokens, zero-jargon product law, 3 focused views, Undo/edge-state rules |
| S2.0 Live Risk Snapshot | `scripts/build_live_risk_snapshot.py`, `data/live/risk_snapshot.json`, `tests/test_s20_live_snapshot.py` | `PASS (feat/s20-live-risk-snapshot)` | Isolated live `2026+` Colab CPU snapshot builder (`272 KB`, zero edits to Phase 1 `<= 2025` sealed files) serving `web/` with own-calendar monotonic `FHS-EWMA` 20-day bands, `HAR-RV` reference, `2` non-significant experimental overlays, lagged BI `EMP` historical context, `2005-2025` proof ledger, `5` killed claims, and twin bit-identical Colab CPU receipts |
| Phase 2 Plain-English Web App | `web/`, `vercel.json` | `PASS (feat/s21-risk-pulse-ui)` | Plain-English **Rupiah & IHSG Risk Pulse** (Vite + React + TypeScript + Tailwind, Vercel Hobby `$0`) syncing `data/live/risk_snapshot.json` via `web/scripts/sync-snapshot.mjs`, implementing Editorial Financial Instrument OKLCH design, 3 focused views (`Risk Pulse`, `BI Currency Pressure` historical-only, `20-Year Track Record` with collapsed audit accordion), OFF-by-default experimental macro overlays, `localStorage` exposure calculator + Undo, offline/error fallback + Retry, `6/6` Vitest tests, and `playwright-cli` desktop/mobile verification |

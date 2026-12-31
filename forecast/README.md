<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../docs/assets/logo-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="../docs/assets/logo-light.svg" />
    <img src="../docs/assets/logo-dark.svg" alt="id-macro-lab logo" width="40" height="40" />
  </picture>
</p>

# Indonesia Macrofinancial Risk Forecast (`id-macro-risk-forecast`)

Sibling forecasting project built directly on the empirical lessons of `id-macrofinancial-regimes` (keeping that repository's `1991-2025` thesis archive and sealed `2026` holdout untouched).

## Architecture & Phase Gate

- **Phase 1 (`S1.1`-`S1.3`, Active):** Strictly causal `<= 2025-12-31` walk-forward proof on **Google Colab CPU** for three recurring Indonesian risk targets:
  1. **Rupiah Downside Tail Risk (`FX-at-Risk`, 20d & 60d)**
  2. **Indonesian Equity Drawdown Risk (`IHSG Drawdown-at-Risk`, 20d & 60d)**
  3. **Monthly Bank Indonesia Exchange Market Pressure (`EMP`, 1m ahead)**
- **Anti-Delusion Kill Gate:** Every candidate model is evaluated strictly out-of-sample (expanding window + horizon embargo) against `Random Walk`, `EWMA`/`GARCH`, `HAR-RV`, and rolling base-rate benchmarks. Any target that fails to beat the strongest baseline is demoted to descriptive monitoring or killed.
- **Phase 2 (`S2.1`-`S2.2`, Deferred until `S1.3 PASS`):** Plain-English, zero-jargon web risk monitor on Vercel Hobby (`$0`), unlocked ONLY for verified passing targets.

## Key Contracts

- Strategic brief: `handoff/BRIEF.md`
- Roadmap: `docs/ROADMAP.md`
- Pre-registration & kill criteria: `research/pre_reg_s11_s12_forecast.md`
- Technical map: `docs/FEATURE_MAP.md`
- Agent & Colab compute protocol: `AGENTS.md`

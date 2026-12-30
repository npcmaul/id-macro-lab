# Design Constitution (`DESIGN.md` - Rupiah & IHSG Risk Pulse)

```yaml
product: "Rupiah & IHSG Risk Pulse"
subtitle: "Indonesia 20-Day Risk, Crisis Context & Model Accountability Dashboard"
genre: "Card-Free High-Contrast Open Canvas (TradingView Dark/Light Palette Only, Zero Terminal Layout)"
default_theme: "dark"
taste_dials:
  design_variance: 6        # Open flat canvas + hairline rules; zero boxed card soup
  motion_intensity: 2       # Restrained 140-180ms ease-out transitions; zero bounce
  visual_density: 4         # Visual-first, high-contrast scannability; zero prose walls
colors_dark:                # Near-pure black default (high contrast)
  --bg: "#050507"
  --bg-subtle: "#0d0e13"
  --ink: "#f5f6f8"
  --ink-2: "#c8ccd4"
  --muted: "#848994"
  --line: "rgba(255, 255, 255, 0.11)"
  --up: "#00e066"           # Strict universal green = positive / uptrend
  --down: "#ff4242"         # Strict universal red = negative / downtrend
  --warn: "#f59e0b"         # Experimental macro / historical-only disclosures
  --accent-grad: "linear-gradient(90deg, #2563eb 0%, #38bdf8 100%)" # Dominant blue gradient ONLY
colors_light:               # Near-pure white 1-click switch (persisted in localStorage)
  --bg: "#ffffff"
  --bg-subtle: "#f5f6f8"
  --ink: "#08090c"
  --ink-2: "#24272f"
  --muted: "#5c626e"
  --line: "rgba(8, 9, 12, 0.12)"
  --up: "#00823a"
  --down: "#d92121"
  --warn: "#b45309"
  --accent-grad: "linear-gradient(90deg, #1d4ed8 0%, #0ea5e9 100%)"
typography:
  ui: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
  mono: "'IBM Plex Mono', ui-monospace, monospace" # Tabular numerals on all prices/axes
layout:
  max_width: "1440px"
  breakpoints: { mobile: "375px", tablet: "768px", desktop: "1440px" }
  banned:
    - "Card soup (rounded bordered boxes around every section)"
    - "Trading-terminal split chrome or fake toolbar icons"
    - "Raw ticker/pipeline status lists with zero user interpretation"
    - "Blue splashed on random text, badges, or borders (blue = gradient accent only)"
    - "Green/red direction reversals (always green = +, red = -; annotate USD/IDR)"
    - "Internal slice IDs, task keys, or raw econometrics on default views"
```

## 1. Visual-First & Zero-Noise Interpretation Law

- **Flat Open Canvas:** Zero rounded bordered card walls. Every zone sits on the `#050507` / `#ffffff` canvas separated by crisp `1px` hairlines and generous vertical rhythm.
- **Zero Noise Law (HARD GATE):** Every metric, chart, or row MUST answer one plain-English question AND display a 1-line interpretation (signal -> what it means). Never ship raw feed inventories, dev-roadmap tags (`Ready in S2.0c`), or decorative filler.
- **Strict Color Semantics:**
  - **Green = positive / uptrend** (`+`), **Red = negative / downtrend** (`-`) across both markets (`USD/IDR` displays `(+ = weaker Rp)` clearly in muted text).
  - **Blue gradient ONLY** for: active market/mode underlines, `6px` market range bars, translucent `90%/80%/50%` forward probability fan, and right-edge `16`-bin odds histogram.
- **Anti-Delusion Honesty Law:** Never claim AI predicts crashes or `p50` calls market direction. Distinguish IHSG's closing fan from its intra-20-day drawdown floor; label macro overlays `not p < 0.05`; keep BI `EMP` strictly historical-only; keep all `5` killed claims inside the Accountability / BS-Detector ledger.
- **Zero-Jargon Law:** Plain English on all primary screens; raw technical terms (`FHS-EWMA`, `HAR-RV`, `Pinball Loss`, `Newey-West`, `AUROC`) live strictly in a collapsed `"Methodology & Audit Details"` section.

## 2. Information Architecture (Single Open-Canvas Dashboard)

1. **Compact Sticky Topbar (`56px`):** Brand mark, title, live `Snapshot` date, 1-click `Dark / Light` switch (`localStorage`, default `dark`).
2. **Market Switcher Strip (2 flat hairline tabs, blue-gradient underline):** `IHSG` & `USD/IDR` with live spot, `20d / 60d / YTD` deltas, `1Y DD` (IHSG) or `Vol` (USD/IDR), and `6px` mini `20d` ending range bar.
3. **Hero Interactive Stage (Chart + Hairline Right Rail):**
   - **3 Chart Modes:**
     - `20-Day Forecast Fan` (`1M/3M/6M/1Y`, default `6M`, dynamic green/red trend line, translucent blue-gradient `90%/80%/50%` fan, dashed median, right-edge `16`-bin density histogram with red adverse tail, toggleable `HAR-RV` line & OFF-by-default `Macro Model` line, hover/touch/keyboard crosshair with simple-arithmetic `%`).
     - `2026 Live Breach Replay` (actual daily `2026` close vs causal rolling `1-in-10`/`1-in-20` bands + red breach dots showing exact `2026` hit rates vs `5%/10%` targets).
     - `Crisis Analog Replay` (normalized `Peak/Low = 100` comparing `2008 GFC`, `2013 Taper`, `2020 COVID`, and `2026 Current`).
   - **Right Hairline Rail:** `50%` most likely ending range + 5-rung odds ladder, `Dual-Speed Engine Tension` (`Fast vol` vs `Structural` vs `Macro`), and `2026 Live Accountability` jump-link straight into `2026 Replay`.
4. **Macro Vital Signs Band (Zero Noise - Interpreted Signals Only):** 4 live hairline metrics from already-fetched free feeds (`EIDO` overnight lead vs `IHSG`, `VIX` global fear percentile, `ID-US 10Y` carry spread, `BI FX Reserves` buffer) + compact `IHSG vs USD/IDR` rolling correlation (`60d / 1Y / 2005-2026`). Every item includes a 1-line plain-English takeaway.
5. **Scenario Stress Simulator Band:** Live portfolio (`IDR`) or invoice (`USD`) input, clickable scenarios (`Median`, `1-in-10`, `1-in-20`, `2020 COVID`, `2008 GFC`), exact Rupiah parity, `Reset defaults`, and reversible **Undo** toast (`aria-live="polite"`).
6. **BI Currency Pressure Band (Historical Only):** 5-year monthly z-score bar chart with `+1.0` defense line and honest disclosure (`AUROC 0.458`, not a forecast).
7. **Accountability Ledger & BS-Detector:** Compact visual expected-vs-actual calibration dot plot (`2005-2025` OOS + `2026` live), `5` permanently killed claims (why they failed), and collapsed `"Methodology & Audit Details"` accordion.

## 3. States, Accessibility & Performance

- **States:** Skeleton loading (`aria-busy="true"`), offline/error recovery banner with 1-click **Retry** + lazy-loaded bundled fallback snapshot, reversible **Undo** toast, zero false stale alert on discontinued `id_cpi_m`.
- **Accessibility & Craft:** Native `<button type="button">` only, `>= 40px` mobile tap targets, `:focus-visible` outlines, WCAG AA+ contrast in Dark and Light, `prefers-reduced-motion: reduce`, zero horizontal overflow at `375px` and `1440px`, zero SVG `NaN` paths.

# Design Constitution (`DESIGN.md` - Rupiah & IHSG Risk Pulse Terminal)

```yaml
product: "Rupiah & IHSG Risk Pulse"
subtitle: "20-Day Indonesia Market Probability Fan & Risk Terminal"
genre: "Modern Dark Financial Terminal (TradingView-Grade Readability) + Dark/Light Switch"
default_theme: "dark"
taste_dials:
  design_variance: 5        # Visual-first split terminal canvas; zero blog/SaaS card stacks
  motion_intensity: 2       # Restrained 140-200ms ease-out transitions; zero bounce
  visual_density: 4         # High-legibility terminal density; 70%+ viewport dedicated to charts
colors_dark_oklch:          # Default: Modern Dark Terminal (high contrast, zero neon purple slop)
  --bg: "oklch(0.145 0.014 255)"       # Deep obsidian terminal slate
  --surface: "oklch(0.175 0.015 255)"  # Chart pane canvas
  --surface-muted: "oklch(0.215 0.016 255)" # Toolbar / HUD / inset bar
  --ink: "oklch(0.935 0.008 250)"      # Crisp terminal foreground
  --ink-muted: "oklch(0.665 0.014 250)" # Axis labels & secondary metadata
  --border: "oklch(0.265 0.016 255)"   # Hairline 1px pane & grid dividers
  --accent: "oklch(0.69 0.14 235)"     # Clean cyan-blue active controls & spot markers
  --ok: "oklch(0.71 0.15 162)"         # Emerald upside / calm regime
  --warn: "oklch(0.77 0.15 78)"        # Amber 1-in-10 / experimental disclosure
  --danger: "oklch(0.65 0.20 24)"      # Crimson 1-in-20 downside / high stress
colors_light_oklch:         # 1-Click Light Mode Switch (persisted in localStorage)
  --bg: "oklch(0.975 0.005 85)"
  --surface: "oklch(0.996 0.002 85)"
  --surface-muted: "oklch(0.945 0.008 82)"
  --ink: "oklch(0.19 0.015 255)"
  --ink-muted: "oklch(0.45 0.015 255)"
  --border: "oklch(0.86 0.010 82)"
  --accent: "oklch(0.46 0.13 235)"
  --ok: "oklch(0.48 0.13 158)"
  --warn: "oklch(0.64 0.15 75)"
  --danger: "oklch(0.53 0.19 26)"
typography:
  ui: "'Plus Jakarta Sans', system-ui, sans-serif"
  mono: "'JetBrains Mono', ui-monospace, monospace" # Mandatory tabular-nums on all figures/axes
layout:
  max_width: "1600px"       # Full-bleed terminal workspace; zero narrow blog column
  breakpoints: { mobile: "375px", tablet: "768px", desktop: "1440px" }
  banned: ["AI-slop rounded prose card stacks", "purple/indigo gradients", "fake non-working TradingView buttons", "div-as-button hacks", "raw Inter"]
```

## 1. Visual-First Terminal Law, Single-Glance Readability & Fan Honesty

- **Single-Glance Functional Clarity (HARD GATE):** Every component on screen MUST announce what it does in `< 1` second with zero guesswork:
  - **Explicit Past vs. Forecast Split:** Every chart divides cleanly at a vertical **`TODAY`** line with subtle zone headers (`PAST PRICE` on the left vs. `NEXT 20 TRADING DAYS - FORECAST FAN` on a gently tinted forecast zone on the right).
  - **Zero Cryptic Icons or Unlabeled Lines:** Every toolbar control carries an explicit plain-English label (`Dark / Light`, `Split / Focus`, `Macro Overlay`, `Refresh`); every fan layer and right-axis price pill explicitly names what it represents (`NOW`, `50% Likely`, `80% Range`, `90% Extreme`, `1-in-10`, `1-in-20`, `20d Outcome Density`).
  - **High-Readability Visual Hierarchy:** WCAG AA+ contrast in BOTH Dark Terminal and Light themes, generous line-height/spacing around tabular numerals, zero overlapping axis labels, zero bloated paragraph cards.
- **Chart Is The Hero (`>= 70%` Above-The-Fold):** Open directly onto a split 2-pane interactive market terminal (`USD/IDR Rupiah` + `IHSG ^JKSE` side-by-side on desktop, 1-tap switcher or single-pane expand on mobile/focus) with inline spot/risk HUD headers and **right-aligned price axes with color-coded live price callout badges**. Zero verbose prose walls on the main terminal screen.
- **Real Forward `t+1 .. t+20` Probability Fan Chart (Strictly Causal `FHS-EWMA`):** Every asset pane plots historical price on the left, a crisp vertical **`TODAY`** divider at `as_of_date`, and a **layered low-opacity forward probability fan** extending `20` trading days into the future (`p25-p75` 50% core, `p10-p90` 80% band, `p05-p95` 90% outer cone, dashed `p50` median) plus a **right-edge horizontal 20-day probability density profile** docked to the price axis.
- **Anti-Delusion Honesty Rule:** Never pitch `p50` as a directional buy/sell crystal ball. The fan visually communicates what Phase 1 actually proved: near-flat median drift paired with genuinely predictable asymmetric 20-day volatility width and downside tail bounds (`+7.3%` to `+12.2%` OOS skill). For IHSG, plot the verified 20-day intra-window drawdown floors (`1-in-10` / `1-in-20`) distinctly from the close-to-close price fan.
- **Zero-Jargon Product Law:** Zero internal IDs (`S1.1`-`S2.2`, `Q2B`, `P1-P3`, `B1-B3`, `M1-M2`, task keys) or raw econometric terms (`Pinball Loss`, `Brier Skill Score`, `Koenker Dual LP`, `Newey-West`, `FHS-EWMA`, `HAR-RV`, `AUROC`) on any default view. Technical details live strictly inside a collapsed `"Methodology & Audit Details"` drawer/accordion on the `Track Record` view.
- **Permanently Excluded Forecasts:** All `5` killed targets remain excluded from every terminal pane and appear only inside `"What Failed Our Backtest"` on the `Track Record` view.

## 2. Information Architecture (Compact Terminal Header + 3 Views)

1. **`Terminal` (Default Landing View - Visual Focus):**
   - **Compact 48px Terminal Top Bar:** Brand mark, 3 view tabs (`Terminal`, `BI Pressure`, `Track Record`), range pills (`6M`, `1Y`, `3Y`, `5Y`, `All`), `Split / Focus` pane toggle, OFF-by-default `Macro Overlay` toggle, live freshness status + `Refresh`, and **1-click Dark / Light theme switch** (persisted in `localStorage`, defaulting to `dark`).
   - **Main Split Chart Workspace (`USD/IDR` | `IHSG ^JKSE`):** Each pane shows inline ticker strip (`Spot`, `5d/20d/60d`, `1Y DD` on IHSG, contextualized `20d risk vs 2000-2026` badge), historical line + optional historical trailing band toggle, crisp `NOW` boundary, **translucent layered 20-day forward fan (`t+1..t+20`)**, **right-edge horizontal outcome probability profile**, and **right-aligned price axis with colored level tags**. Interactive crosshair inspects both past dates AND future `t+1..t+20` fan probabilities.
   - **Compact Bottom Exposure Stress-Check Strip (`localStorage` + Undo):** Slim docked terminal strip (no giant form cards) computing instant `1-in-10` / `1-in-20` 20-day `Rp` cost/drawdown for USD invoices and IHSG portfolios, with presets, Reset, and **Undo** toast.
2. **`BI Pressure` (Historical Context Only):**
   - Terminal-styled lagged monthly Bank Indonesia `EMP` bar chart (`2000-2026`) with keyboard (`ArrowLeft`/`ArrowRight`) & touch inspection, right-aligned z-score axis, and non-negotiable amber banner (*"Historical Context Only - monthly reserve and currency pressure tracks past defense episodes and does not predict next-month crises."*).
3. **`Track Record` (Proof & Honesty Ledger):**
   - Terminal-styled `S1.3` adjudication strip (`0` macro models significant at `p < 0.05`, `2` experimental overlays, `5` active 20-day monitors + `1` downgraded 60-day FX monitor, `5` killed claims), `2005-2025` OOS calibration ledger, `"What Failed Our Backtest"` table, and collapsed `"Methodology & Audit Details"` accordion.

## 3. System State Clarity, Accessibility & Performance

- **States:** Accessible dark/light skeletons (`aria-busy="true"`), offline/fetch-error banner with 1-click **Retry** + lazy-loaded bundled snapshot fallback (`zero` dead-ends), **Undo** toast (`aria-live="polite"`), and zero false stale warning on discontinued `id_cpi_m`.
- **Accessibility & Craft:** Native `<button type="button">` only, `>= 44px` interactive tap targets on mobile, `:focus-visible` outlines, WCAG AA contrast in BOTH Dark Terminal and Light themes, `prefers-reduced-motion: reduce`, `60fps` SVG rendering with zero `NaN` paths.

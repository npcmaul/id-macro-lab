# Design Constitution (`DESIGN.md` - Rupiah & IHSG Risk Pulse)

```yaml
product: "Rupiah & IHSG Risk Pulse"
subtitle: "20-Day Indonesia Market Downside Monitor"
genre: "Editorial Financial Instrument (Warm Alabaster Paper, Ink Typography, Tabular Numerals)"
taste_dials:
  design_variance: 4        # Structured editorial clarity with asymmetric hero emphasis
  motion_intensity: 2       # Restrained 150-220ms ease-out state transitions; zero bounce
  visual_density: 3         # Scannable risk numbers with generous paper whitespace
colors_oklch:
  --bg: "oklch(0.985 0.006 85)"        # Warm alabaster paper
  --surface: "oklch(0.998 0.002 85)"   # Crisp elevated sheet
  --surface-muted: "oklch(0.955 0.008 82)"
  --ink: "oklch(0.20 0.015 255)"       # Deep editorial charcoal-navy
  --ink-muted: "oklch(0.46 0.015 255)" # Secondary metadata ink
  --border: "oklch(0.88 0.010 82)"     # Hairline rule
  --accent: "oklch(0.44 0.11 235)"     # Sovereign slate-teal (interactive controls)
  --ok: "oklch(0.52 0.12 155)"         # Calm / normal risk regime
  --warn: "oklch(0.66 0.14 75)"        # Elevated risk / experimental caveat
  --danger: "oklch(0.53 0.18 28)"      # High downside risk / breach alert
typography:
  display: "'Newsreader', 'Source Serif 4', Georgia, serif"
  ui: "'Plus Jakarta Sans', system-ui, sans-serif"
  mono: "'JetBrains Mono', ui-monospace, monospace" # Mandatory tabular-nums for all figures
layout:
  max_width: "1180px"
  breakpoints: { mobile: "375px", tablet: "768px", desktop: "1440px" }
  banned: ["purple/indigo defaults", "raw Inter", "neon dark-mode crypto aesthetics", "6-card uniform bento grids", "div-as-button hacks"]
```

## 1. Zero-Jargon Product Law (Hard Guardrail)

- **One Plain-English Question Per View:** Every screen and chart answers a direct decision question for Indonesian treasurers, investors, and macro analysts.
- **Strictly Forbidden on Main Views:** Internal workflow IDs (`S1.1`, `S1.2`, `S1.3`, `S2.0`, `S2.1`, `Q2B`, `P1/P2/P3`, `B1/B2/B3`, `M1/M2`), raw feature/task keys (`fx_q95_20d`, `ihsg_q10_60d`, `emp_prob_next_gt_q85`), or raw econometric jargon (`Pinball Loss`, `Brier Skill Score`, `Koenker Dual LP`, `Newey-West DM t-stat`). Technical details live ONLY inside a collapsed "Methodology & Audit Details" accordion on the Proof tab.
- **Permanently Excluded Forecasts (Killed at `S1.3`):** Never show forecasts for 60-day extreme Rupiah selloffs (`>5%` or `95th` pct), 60-day extreme IHSG crashes (`<-10%` or `5th` pct), or next-month Bank Indonesia `EMP` crisis probabilities.

## 2. Information Architecture (3 Focused Views, Shared Header)

1. **`Risk Pulse` (Default Landing View - "How rough could the Rupiah and IHSG get in the next 20 trading days?"):**
   - **Data Freshness Ribbon:** Exact `As of <date>` timestamp, source badges (`ECB`, `IDX/Yahoo`, `FRED`), and offline/error status (`aria-live="polite"`).
   - **Asymmetric Hero Pair:**
     - **Rupiah 20-Day Risk Card (`USD/IDR`):** Current spot rate, 1-in-10 and 1-in-20 worst-case 20-day Rupiah levels (`Rp` + `%`), 20-day sharp-drop (`>3%`) risk level (`Calm` / `Watch` / `High` vs historical base rate), and a 1-sentence plain-English takeaway.
     - **IHSG 20-Day Risk Card (`^JKSE`):** Current index level, 1-in-10 and 1-in-20 worst-case 20-day drawdown floor (points + `%`), 20-day pullback (`>5%`) risk level, and a 1-sentence plain-English takeaway.
   - **Interactive Downside Band Chart:** 1-tap switcher (`Rupiah` / `IHSG`) + range pills (`1Y` / `3Y` / `5Y` / `All`). Plots realized path vs causal volatility downside band. Includes an **OFF-by-default** toggle: `Show experimental macro overlay` (`fx_q95_20d` or `ihsg_q10_60d`), which MUST display a visible amber honesty banner (*"Experimental macro model - modest backtest edge, not statistically significant at p < 0.05"*).
   - **Personal Exposure Stress-Check (`localStorage` + Undo):** User enters a USD invoice or IHSG portfolio amount in `USD` or `Rp` -> immediately shows estimated 1-in-10 and 1-in-20 20-day Rupiah impact with a 1-click **Undo / Reset** bar.
2. **`BI Currency Pressure` (Historical Context Only):**
   - Plots lagged monthly Bank Indonesia Exchange Market Pressure (`EMP`) with a prominent non-negotiable label: *"Historical Context Only - monthly reserve and currency pressure tracks past defense episodes and does not predict next-month crises."*
3. **`20-Year Track Record` (Proof & Honesty Ledger):**
   - Plain-English calibration summary (`2005-2025`: observed `5.2%` vs `5.0%` target on Rupiah 1-in-20 band; `4.6%` vs `5.0%` on IHSG), why simple volatility bands beat 30-feature macro ML, and a transparent **"What Failed Our Backtest"** table listing the `5` killed targets.

## 3. System State Clarity, Reversibility & Edge States

- **Loading:** Accessible warm-paper skeletons matching final card geometry (`aria-busy="true"`).
- **Empty / Missing Series:** Plain-English explanation + fallback to verified `2005-2025` baseline snapshot (zero blank boxes).
- **Fetch / Parse Error & Offline:** Clear top banner with one-click **Retry** button and graceful cached/bundled snapshot fallback so the screen never crashes or dead-ends.
- **Reversibility (Undo):** Editing exposure calculator amounts, resetting preferences, or toggling overlays supports instant **Undo** toast (`aria-live="polite"`).

## 4. Ethical Habit-Forming Mechanics & Accessibility

- **Paved Path & Live-Value Onboarding:** Pre-populated default exposure (`$100,000` USD invoice / `Rp 500M` IHSG portfolio) renders real risk numbers immediately on load; mobile controls stay 1-tap and thumb-reachable (`>= 44px` tap targets).
- **Piggy Bank:** Persists user exposure scenarios and preferred currency/horizon in `localStorage` cleanly across visits.
- **Accessibility & Motion:** Native `<button type="button">` and semantic landmarks only, visible `:focus-visible` rings, WCAG AA contrast (`>= 4.5:1`), `prefers-reduced-motion: reduce` disables transitions, `60fps` budget with zero layout shift.

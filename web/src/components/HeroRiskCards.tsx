import { ArrowDownRight, ArrowUpRight } from 'lucide-react';
import {
  formatIndex,
  formatPct,
  formatRp,
  formatSignedPct,
  tierStyle,
} from '../lib/format';
import type { AssetRiskSummary } from '../types/snapshot';

interface HeroRiskCardsProps {
  fx: AssetRiskSummary;
  ihsg: AssetRiskSummary;
  onInspectAsset: (asset: 'usd_idr' | 'ihsg') => void;
}

function buildFxTakeaway(fx: AssetRiskSummary): string {
  const oddsComparison =
    fx.prob_tail_20d_pct <= fx.base_rate_20d_pct
      ? `well below the ${formatPct(fx.base_rate_20d_pct, 1)} 2000-2026 historical average`
      : `above the ${formatPct(fx.base_rate_20d_pct, 1)} 2000-2026 historical average`;
  return `Recent Rupiah swings are ${fx.risk_tier.toLowerCase()}, putting a 1-in-20 20-day drop near ${formatRp(fx.band_1in20_20d_level, 0)} (${formatSignedPct(fx.band_1in20_20d_pct, 2)}) with sharp-drop odds ${oddsComparison}.`;
}

function buildIhsgTakeaway(ihsg: AssetRiskSummary): string {
  const ddAbs = Math.abs(ihsg.dd_252d_pct).toFixed(1);
  return `IHSG remains ${ddAbs}% below its 1-year high, yet 20-day pullback odds (${formatPct(ihsg.prob_tail_20d_pct, 1)}) sit near the ${formatPct(ihsg.base_rate_20d_pct, 1)} 2000-2026 average with a 1-in-20 20-day floor at ${formatIndex(ihsg.band_1in20_20d_level, 1)} pts (${formatSignedPct(ihsg.band_1in20_20d_pct, 2)}).`;
}

export function HeroRiskCards({
  fx,
  ihsg,
  onInspectAsset,
}: HeroRiskCardsProps) {
  const fxTier = tierStyle(fx.risk_tier);
  const ihsgTier = tierStyle(ihsg.risk_tier);

  return (
    <section
      aria-labelledby="hero-question-heading"
      className="space-y-4"
    >
      <div className="flex flex-col gap-1 sm:flex-row sm:items-baseline sm:justify-between">
        <h2
          id="hero-question-heading"
          className="font-display text-xl font-medium sm:text-2xl"
        >
          How rough could the Rupiah and IHSG get in the next 20 trading days?
        </h2>
        <span
          className="text-xs"
          style={{ color: 'var(--ink-muted)' }}
        >
          Primary bands powered by rolling 20-day market volatility
        </span>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1.06fr_0.94fr]">
        {/* Rupiah USD/IDR Hero Card */}
        <article className="paper-sheet flex flex-col justify-between rounded-lg p-5 sm:p-6">
          <div>
            <div className="flex flex-wrap items-start justify-between gap-3 border-b pb-4" style={{ borderColor: 'var(--border)' }}>
              <div>
                <div className="flex items-center gap-2">
                  <span
                    className="text-xs font-semibold tracking-[0.1em] uppercase"
                    style={{ color: 'var(--ink-muted)' }}
                  >
                    Rupiah 20-Day Risk
                  </span>
                  <span
                    className="font-mono-num text-xs"
                    style={{ color: 'var(--ink-muted)' }}
                  >
                    USD/IDR
                  </span>
                </div>
                <div className="mt-1.5 flex items-baseline gap-2.5">
                  <p className="font-mono-num text-3xl font-semibold tracking-tight sm:text-4xl">
                    {formatRp(fx.spot, 2)}
                  </p>
                  <span
                    className="font-mono-num text-xs"
                    style={{ color: 'var(--ink-muted)' }}
                  >
                    Spot {fx.as_of_date}
                  </span>
                </div>
              </div>

              <div
                className="inline-flex items-center gap-2 rounded-md px-2.5 py-1.5 text-xs font-medium"
                style={{
                  backgroundColor: fxTier.bg,
                  color: fxTier.text,
                  border: `1px solid ${fxTier.border}`,
                }}
              >
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: fxTier.dot }}
                  aria-hidden="true"
                />
                <span>
                  <strong>{fx.risk_tier}</strong> - 20-day sharp-drop risk vs
                  2000-2026 history
                </span>
              </div>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="paper-inset rounded-md p-3.5">
                <p
                  className="text-xs font-medium"
                  style={{ color: 'var(--ink-muted)' }}
                >
                  1-in-10 worst-case (20 trading days)
                </p>
                <p className="font-mono-num mt-1 text-xl font-semibold">
                  {formatRp(fx.band_1in10_20d_level, 1)}
                </p>
                <p
                  className="font-mono-num mt-0.5 inline-flex items-center gap-1 text-xs font-medium"
                  style={{ color: 'var(--warn-ink)' }}
                >
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                  {formatSignedPct(fx.band_1in10_20d_pct, 2)} weaker Rupiah
                </p>
              </div>

              <div className="paper-inset rounded-md p-3.5">
                <p
                  className="text-xs font-medium"
                  style={{ color: 'var(--ink-muted)' }}
                >
                  1-in-20 worst-case (20 trading days)
                </p>
                <p className="font-mono-num mt-1 text-xl font-semibold">
                  {formatRp(fx.band_1in20_20d_level, 1)}
                </p>
                <p
                  className="font-mono-num mt-0.5 inline-flex items-center gap-1 text-xs font-medium"
                  style={{ color: 'var(--danger)' }}
                >
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                  {formatSignedPct(fx.band_1in20_20d_pct, 2)} weaker Rupiah
                </p>
              </div>
            </div>

            <div
              className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-md border px-3.5 py-2.5 text-xs"
              style={{ borderColor: 'var(--border)' }}
            >
              <div>
                <span style={{ color: 'var(--ink-muted)' }}>
                  20-day sharp-drop chance (&gt;3% weaker):{' '}
                </span>
                <strong className="font-mono-num">
                  {formatPct(fx.prob_tail_20d_pct, 1)}
                </strong>
                <span style={{ color: 'var(--ink-muted)' }}>
                  {' '}
                  vs{' '}
                  <span className="font-mono-num">
                    {formatPct(fx.base_rate_20d_pct, 1)}
                  </span>{' '}
                  (2000-2026 base rate)
                </span>
              </div>
              <div
                className="font-mono-num flex items-center gap-3 text-[11px]"
                style={{ color: 'var(--ink-muted)' }}
              >
                <span>5d {formatSignedPct(fx.ret_5d_pct, 2)}</span>
                <span>20d {formatSignedPct(fx.ret_20d_pct, 2)}</span>
                <span>60d {formatSignedPct(fx.ret_60d_pct, 2)}</span>
              </div>
            </div>
          </div>

          <div className="mt-4 flex flex-col gap-3 border-t pt-3.5 sm:flex-row sm:items-center sm:justify-between" style={{ borderColor: 'var(--border)' }}>
            <p className="text-sm leading-relaxed" style={{ color: 'var(--ink)' }}>
              {buildFxTakeaway(fx)}
            </p>
            <button
              type="button"
              onClick={() => onInspectAsset('usd_idr')}
              className="min-h-[44px] shrink-0 cursor-pointer rounded-md px-3 py-2 text-xs font-semibold transition-colors duration-150"
              style={{
                color: 'var(--accent)',
                backgroundColor: 'var(--accent-soft)',
              }}
            >
              Chart Rupiah
            </button>
          </div>
        </article>

        {/* IHSG ^JKSE Hero Card */}
        <article className="paper-sheet flex flex-col justify-between rounded-lg p-5 sm:p-6">
          <div>
            <div className="flex flex-wrap items-start justify-between gap-3 border-b pb-4" style={{ borderColor: 'var(--border)' }}>
              <div>
                <div className="flex items-center gap-2">
                  <span
                    className="text-xs font-semibold tracking-[0.1em] uppercase"
                    style={{ color: 'var(--ink-muted)' }}
                  >
                    IHSG 20-Day Risk
                  </span>
                  <span
                    className="font-mono-num text-xs"
                    style={{ color: 'var(--ink-muted)' }}
                  >
                    ^JKSE
                  </span>
                </div>
                <div className="mt-1.5 flex flex-wrap items-baseline gap-2.5">
                  <p className="font-mono-num text-3xl font-semibold tracking-tight sm:text-4xl">
                    {formatIndex(ihsg.spot, 2)}
                  </p>
                  <span
                    className="font-mono-num rounded px-2 py-0.5 text-xs font-semibold"
                    style={{
                      backgroundColor: 'var(--danger-soft)',
                      color: 'var(--danger)',
                    }}
                  >
                    1Y drawdown {formatSignedPct(ihsg.dd_252d_pct, 1)}
                  </span>
                </div>
              </div>

              <div
                className="inline-flex items-center gap-2 rounded-md px-2.5 py-1.5 text-xs font-medium"
                style={{
                  backgroundColor: ihsgTier.bg,
                  color: ihsgTier.text,
                  border: `1px solid ${ihsgTier.border}`,
                }}
              >
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: ihsgTier.dot }}
                  aria-hidden="true"
                />
                <span>
                  <strong>{ihsg.risk_tier}</strong> - 20-day pullback risk vs
                  2000-2026 history
                </span>
              </div>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="paper-inset rounded-md p-3.5">
                <p
                  className="text-xs font-medium"
                  style={{ color: 'var(--ink-muted)' }}
                >
                  1-in-10 drawdown floor (20 trading days)
                </p>
                <p className="font-mono-num mt-1 text-xl font-semibold">
                  {formatIndex(ihsg.band_1in10_20d_level, 1)}{' '}
                  <span className="text-xs font-normal" style={{ color: 'var(--ink-muted)' }}>
                    pts
                  </span>
                </p>
                <p
                  className="font-mono-num mt-0.5 inline-flex items-center gap-1 text-xs font-medium"
                  style={{ color: 'var(--warn-ink)' }}
                >
                  <ArrowDownRight className="h-3.5 w-3.5" aria-hidden="true" />
                  {formatSignedPct(ihsg.band_1in10_20d_pct, 2)} from close
                </p>
              </div>

              <div className="paper-inset rounded-md p-3.5">
                <p
                  className="text-xs font-medium"
                  style={{ color: 'var(--ink-muted)' }}
                >
                  1-in-20 drawdown floor (20 trading days)
                </p>
                <p className="font-mono-num mt-1 text-xl font-semibold">
                  {formatIndex(ihsg.band_1in20_20d_level, 1)}{' '}
                  <span className="text-xs font-normal" style={{ color: 'var(--ink-muted)' }}>
                    pts
                  </span>
                </p>
                <p
                  className="font-mono-num mt-0.5 inline-flex items-center gap-1 text-xs font-medium"
                  style={{ color: 'var(--danger)' }}
                >
                  <ArrowDownRight className="h-3.5 w-3.5" aria-hidden="true" />
                  {formatSignedPct(ihsg.band_1in20_20d_pct, 2)} from close
                </p>
              </div>
            </div>

            <div
              className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-md border px-3.5 py-2.5 text-xs"
              style={{ borderColor: 'var(--border)' }}
            >
              <div>
                <span style={{ color: 'var(--ink-muted)' }}>
                  20-day pullback chance (&lt;-5% drop):{' '}
                </span>
                <strong className="font-mono-num">
                  {formatPct(ihsg.prob_tail_20d_pct, 1)}
                </strong>
                <span style={{ color: 'var(--ink-muted)' }}>
                  {' '}
                  vs{' '}
                  <span className="font-mono-num">
                    {formatPct(ihsg.base_rate_20d_pct, 1)}
                  </span>{' '}
                  (2000-2026 base rate)
                </span>
              </div>
              <div
                className="font-mono-num flex items-center gap-3 text-[11px]"
                style={{ color: 'var(--ink-muted)' }}
              >
                <span>5d {formatSignedPct(ihsg.ret_5d_pct, 2)}</span>
                <span>20d {formatSignedPct(ihsg.ret_20d_pct, 2)}</span>
                <span>60d {formatSignedPct(ihsg.ret_60d_pct, 2)}</span>
              </div>
            </div>
          </div>

          <div className="mt-4 flex flex-col gap-3 border-t pt-3.5 sm:flex-row sm:items-center sm:justify-between" style={{ borderColor: 'var(--border)' }}>
            <p className="text-sm leading-relaxed" style={{ color: 'var(--ink)' }}>
              {buildIhsgTakeaway(ihsg)}
            </p>
            <button
              type="button"
              onClick={() => onInspectAsset('ihsg')}
              className="min-h-[44px] shrink-0 cursor-pointer rounded-md px-3 py-2 text-xs font-semibold transition-colors duration-150"
              style={{
                color: 'var(--accent)',
                backgroundColor: 'var(--accent-soft)',
              }}
            >
              Chart IHSG
            </button>
          </div>
        </article>
      </div>
    </section>
  );
}

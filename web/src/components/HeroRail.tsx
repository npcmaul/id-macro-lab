import { ArrowRight } from 'lucide-react';
import {
  formatDayMonth,
  formatLevel,
  formatSignedPct,
  pctFromSpot,
  signClass,
} from '../lib/format';
import type {
  AssetKey,
  AssetRiskSummary,
  Live2026ReplayAsset,
} from '../types/snapshot';

interface HeroRailProps {
  assetKey: AssetKey;
  asset: AssetRiskSummary;
  replay: Live2026ReplayAsset;
  showMacro: boolean;
  onJumpToReplay: () => void;
}

export function HeroRail({
  assetKey,
  asset,
  replay,
  showMacro,
  onJumpToReplay,
}: HeroRailProps) {
  const isIhsg = assetKey === 'ihsg';
  const f20 = asset.forward_fan[asset.forward_fan.length - 1];
  if (!f20) return null;

  const medPct = pctFromSpot(f20.p50, asset.spot);
  const p05Pct = pctFromSpot(f20.p05, asset.spot);
  const p95Pct = pctFromSpot(f20.p95, asset.spot);
  const basisLabel = isIhsg ? 'worst 20d dip' : 'close-to-close';
  const hit20Bad = replay.hit_1in20_pct > 10;
  const hit10Warn = replay.hit_1in10_pct > 15;

  const headline = isIhsg
    ? `Normal 20-day band spans ${formatSignedPct(p05Pct)} to ${formatSignedPct(p95Pct)}.`
    : `90% ending Rupiah range runs ${formatSignedPct(p05Pct)} to ${formatSignedPct(p95Pct)}.`;

  const meaning = isIhsg
    ? `Median close sits at ${formatSignedPct(medPct)} (${formatLevel(assetKey, f20.p50, true)}); intra-month 1-in-20 dip risk reaches ${formatLevel(assetKey, asset.band_1in20_20d_level, true)}.`
    : `Median points to ${formatSignedPct(medPct)} (${formatLevel(assetKey, f20.p50)}); positive moves mean a weaker Rupiah and higher USD bill costs.`;

  const rungs = isIhsg
    ? [
        { lbl: 'p95 upside', val: f20.p95 },
        { lbl: 'p75 upper quartile', val: f20.p75 },
        { lbl: 'p50 median close', val: f20.p50 },
        { lbl: 'p25 lower quartile', val: f20.p25 },
        { lbl: 'p05 downside', val: f20.p05 },
      ]
    : [
        { lbl: 'p95 weaker Rp', val: f20.p95 },
        { lbl: 'p75 upper quartile', val: f20.p75 },
        { lbl: 'p50 median close', val: f20.p50 },
        { lbl: 'p25 lower quartile', val: f20.p25 },
        { lbl: 'p05 stronger Rp', val: f20.p05 },
      ];

  const fastLevel = asset.band_1in10_20d_level;
  const slowLevel = asset.band_1in10_har_level;
  const engineDiffPct = pctFromSpot(slowLevel, fastLevel);

  return (
    <aside className="rp-stage-rail" aria-live="polite">
      {/* Plain-English 20-day takeaway */}
      <div>
        <div
          className="text-[11px] font-semibold tracking-[0.06em] uppercase"
          style={{ color: 'var(--muted)' }}
        >
          20-day takeaway
        </div>
        <p
          className="mt-1 text-[14px] leading-snug font-semibold"
          style={{ color: 'var(--ink)' }}
        >
          {headline}
        </p>
        <p
          className="mt-1 text-[12.5px] leading-snug"
          style={{ color: 'var(--muted)' }}
        >
          {meaning}
        </p>
      </div>

      {/* 50% likely ending range + 5-rung odds ladder */}
      <div
        className="border-t pt-4"
        style={{ borderColor: 'var(--line-soft)' }}
      >
        <div
          className="text-[11px] font-semibold tracking-[0.06em] uppercase"
          style={{ color: 'var(--muted)' }}
        >
          50% most likely ending range (+20d)
        </div>
        <div
          className="font-mono-num mt-1 text-[24px] leading-[1.15] font-bold tracking-[-0.025em]"
          style={{ color: 'var(--ink)' }}
        >
          {formatLevel(assetKey, f20.p25, true)} -{' '}
          {formatLevel(assetKey, f20.p75, true)}
        </div>
        <div className="mt-0.5 text-[12px]" style={{ color: 'var(--muted)' }}>
          Through {formatDayMonth(f20.date)} (simple % vs spot)
        </div>

        <div className="mt-2.5">
          {rungs.map((r) => {
            const p = pctFromSpot(r.val, asset.spot);
            return (
              <div
                key={r.lbl}
                className="flex items-baseline justify-between border-b py-1.5 text-[12.5px] last:border-b-0"
                style={{ borderColor: 'var(--line-soft)' }}
              >
                <span style={{ color: 'var(--muted)' }}>{r.lbl}</span>
                <span
                  className="font-mono-num text-right font-semibold"
                  style={{ color: 'var(--ink)' }}
                >
                  {formatLevel(assetKey, r.val, isIhsg)}
                  <span
                    className={`ml-2 text-[11.5px] font-medium ${signClass(p)}`}
                  >
                    {formatSignedPct(p)}
                  </span>
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Fast vs Slow Engine Check */}
      <div
        className="border-t pt-4"
        style={{ borderColor: 'var(--line-soft)' }}
      >
        <div
          className="text-[11px] font-semibold tracking-[0.06em] uppercase"
          style={{ color: 'var(--muted)' }}
        >
          Fast vs slow engine check
        </div>
        <div className="mt-1.5">
          <div
            className="flex items-baseline justify-between border-b py-1.5 text-[12.5px]"
            style={{ borderColor: 'var(--line-soft)' }}
          >
            <span style={{ color: 'var(--muted)' }}>Fast recent-vol (1/10)</span>
            <strong
              className="font-mono-num font-semibold"
              style={{ color: 'var(--ink)' }}
            >
              {formatLevel(assetKey, fastLevel, isIhsg)}
            </strong>
          </div>
          <div
            className="flex items-baseline justify-between border-b py-1.5 text-[12.5px]"
            style={{ borderColor: 'var(--line-soft)' }}
          >
            <span style={{ color: 'var(--muted)' }}>Structural band (1/10)</span>
            <strong
              className="font-mono-num font-semibold"
              style={{ color: 'var(--ink)' }}
            >
              {formatLevel(assetKey, slowLevel, isIhsg)}
            </strong>
          </div>
          {showMacro ? (
            <div className="flex items-baseline justify-between py-1.5 text-[12.5px]">
              <span style={{ color: 'var(--warn)' }}>
                Macro test ({isIhsg ? '60d' : '20d'}, unproven)
              </span>
              <strong
                className="font-mono-num font-semibold"
                style={{ color: 'var(--warn)' }}
              >
                {formatLevel(assetKey, asset.exp_macro_level, isIhsg)}
              </strong>
            </div>
          ) : null}
        </div>
        <p className="mt-1.5 text-[11.5px]" style={{ color: 'var(--muted)' }}>
          {Math.abs(engineDiffPct) < 1
            ? 'Fast and slow engines closely agree on 1-in-10 stress risk.'
            : `Slow structural band sits ${formatSignedPct(engineDiffPct)} from fast recent-vol estimate.`}
        </p>
      </div>

      {/* 2026 Accountability callout */}
      <div
        className="border-t pt-4"
        style={{ borderColor: 'var(--line-soft)' }}
      >
        <div
          className="text-[11px] font-semibold tracking-[0.06em] uppercase"
          style={{ color: 'var(--muted)' }}
        >
          2026 accountability ({basisLabel})
        </div>

        <div className="mt-2 space-y-1.5 text-[12.5px]">
          <div className="flex items-center justify-between gap-2">
            <span style={{ color: 'var(--muted)' }}>
              1-in-20 hit rate (target 5%)
            </span>
            <span
              className="font-mono-num rounded-full px-2 py-0.5 text-[11.5px] font-semibold"
              style={{
                color: hit20Bad ? 'var(--down)' : 'var(--up)',
                backgroundColor: hit20Bad ? 'var(--down-bg)' : 'var(--up-bg)',
              }}
            >
              {replay.hit_1in20_pct.toFixed(1)}%
            </span>
          </div>
          <div className="flex items-center justify-between gap-2">
            <span style={{ color: 'var(--muted)' }}>
              1-in-10 hit rate (target 10%)
            </span>
            <span
              className="font-mono-num rounded-full px-2 py-0.5 text-[11.5px] font-semibold"
              style={{
                color: hit10Warn ? 'var(--warn)' : 'var(--up)',
                backgroundColor: hit10Warn ? 'var(--warn-bg)' : 'var(--up-bg)',
              }}
            >
              {replay.hit_1in10_pct.toFixed(1)}%
            </span>
          </div>
        </div>

        <button
          type="button"
          onClick={onJumpToReplay}
          className="mt-3 inline-flex min-h-[40px] w-full cursor-pointer items-center justify-between border-t pt-2.5 text-[12.5px] font-semibold transition-opacity hover:opacity-80"
          style={{
            borderColor: 'var(--line-soft)',
            color: 'var(--ink)',
          }}
        >
          <span>Inspect every 2026 breach</span>
          <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      </div>
    </aside>
  );
}

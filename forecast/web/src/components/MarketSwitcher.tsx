import {
  formatLevel,
  formatSignedPct,
  formatSpot,
  signClass,
} from '../lib/format';
import type {
  AssetKey,
  AssetRiskSummary,
  Live2026Replay,
} from '../types/snapshot';

interface MarketSwitcherProps {
  selectedAsset: AssetKey;
  onSelectAsset: (asset: AssetKey) => void;
  ihsg: AssetRiskSummary;
  fx: AssetRiskSummary;
  replay: Live2026Replay;
}

interface MarketTabSpec {
  key: AssetKey;
  name: string;
  subtitle: string;
  summary: AssetRiskSummary;
  ytdPct: number;
}

export function MarketSwitcher({
  selectedAsset,
  onSelectAsset,
  ihsg,
  fx,
  replay,
}: MarketSwitcherProps) {
  const tabs: MarketTabSpec[] = [
    {
      key: 'ihsg',
      name: 'IHSG',
      subtitle: 'Indonesia Stock Index',
      summary: ihsg,
      ytdPct: replay.ihsg.ytd_pct,
    },
    {
      key: 'usd_idr',
      name: 'USD/IDR',
      subtitle: 'Rupiah per US dollar (+ = weaker Rp)',
      summary: fx,
      ytdPct: replay.usd_idr.ytd_pct,
    },
  ];

  return (
    <section className="rp-market-strip" aria-label="Choose market">
      {tabs.map((tab) => {
        const active = selectedAsset === tab.key;
        const a = tab.summary;
        const f20 = a.forward_fan[a.forward_fan.length - 1];
        if (!f20) return null;

        const lo = Math.min(f20.p05, a.spot);
        const hi = Math.max(f20.p95, a.spot);
        const pad = (hi - lo) * 0.08 || 1;
        const minV = lo - pad;
        const maxV = hi + pad;
        const span = maxV - minV || 1;
        const pctPos = (v: number) => `${(((v - minV) / span) * 100).toFixed(2)}%`;
        const pctW = (x: number, y: number) =>
          `${Math.max(1.5, ((y - x) / span) * 100).toFixed(2)}%`;

        return (
          <button
            key={tab.key}
            type="button"
            className="rp-market-tab"
            aria-pressed={active}
            onClick={() => onSelectAsset(tab.key)}
          >
            <div className="min-w-0">
              <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                <span
                  className="text-[15px] font-bold tracking-[-0.01em]"
                  style={{ color: active ? 'var(--ink)' : 'var(--ink-2)' }}
                >
                  {tab.name}
                </span>
                <span className="text-[12.5px]" style={{ color: 'var(--muted)' }}>
                  {tab.subtitle}
                </span>
              </div>

              <div
                className="font-mono-num mt-1 text-[28px] leading-[1.1] font-bold tracking-[-0.03em] sm:text-[32px]"
                style={{ color: 'var(--ink)' }}
              >
                {formatSpot(tab.key, a.spot)}
              </div>

              <div
                className="mt-1.5 flex flex-wrap gap-x-3.5 gap-y-1 text-[12.5px]"
                style={{ color: 'var(--muted)' }}
              >
                <span>
                  20d{' '}
                  <strong
                    className={`font-mono-num font-semibold ${signClass(a.ret_20d_pct)}`}
                  >
                    {formatSignedPct(a.ret_20d_pct)}
                  </strong>
                </span>
                <span>
                  60d{' '}
                  <strong
                    className={`font-mono-num font-semibold ${signClass(a.ret_60d_pct)}`}
                  >
                    {formatSignedPct(a.ret_60d_pct)}
                  </strong>
                </span>
                <span>
                  YTD{' '}
                  <strong
                    className={`font-mono-num font-semibold ${signClass(tab.ytdPct)}`}
                  >
                    {formatSignedPct(tab.ytdPct)}
                  </strong>
                </span>
                {tab.key === 'ihsg' ? (
                  <span>
                    1Y DD{' '}
                    <strong className="font-mono-num delta-down font-semibold">
                      {formatSignedPct(a.dd_252d_pct)}
                    </strong>
                  </span>
                ) : (
                  <span>
                    20d Vol{' '}
                    <strong
                      className="font-mono-num font-semibold"
                      style={{ color: 'var(--ink)' }}
                    >
                      {a.ewma_ann_vol_pct.toFixed(1)}%
                    </strong>
                  </span>
                )}
              </div>
            </div>

            <div className="w-full text-left sm:w-auto sm:min-w-[200px] sm:text-right">
              <div
                className="text-[11px] font-medium tracking-[0.05em] uppercase"
                style={{ color: 'var(--muted)' }}
              >
                20-day ending range (90%)
              </div>
              <div
                className="font-mono-num mt-0.5 text-[13.5px] font-semibold"
                style={{ color: 'var(--ink)' }}
              >
                {formatLevel(tab.key, f20.p05, true)} -{' '}
                {formatLevel(tab.key, f20.p95, true)}
              </div>
              <div className="rp-range-bar" aria-hidden="true">
                <div className="rp-range-track" />
                <div
                  className="rp-range-outer"
                  style={{
                    left: pctPos(f20.p05),
                    width: pctW(f20.p05, f20.p95),
                  }}
                />
                <div
                  className="rp-range-core"
                  style={{
                    left: pctPos(f20.p25),
                    width: pctW(f20.p25, f20.p75),
                  }}
                />
                <div
                  className="rp-range-dot"
                  style={{ left: pctPos(a.spot) }}
                />
              </div>
            </div>
          </button>
        );
      })}
    </section>
  );
}

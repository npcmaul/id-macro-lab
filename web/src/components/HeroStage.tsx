import { useEffect, useRef, useState } from 'react';
import type { FanRange } from '../lib/chartMath';
import type {
  AssetKey,
  AssetRiskSummary,
  CrisisAnalogSet,
  Live2026ReplayAsset,
} from '../types/snapshot';
import { HeroAnalogChart } from './HeroAnalogChart';
import { HeroFanChart } from './HeroFanChart';
import { HeroRail } from './HeroRail';
import { HeroReplayChart } from './HeroReplayChart';

export type ChartMode = 'fan' | 'replay' | 'analog';

interface HeroStageProps {
  assetKey: AssetKey;
  asset: AssetRiskSummary;
  replay: Live2026ReplayAsset;
  analogs: CrisisAnalogSet;
  mode: ChartMode;
  onSelectMode: (mode: ChartMode) => void;
  range: FanRange;
  onSelectRange: (range: FanRange) => void;
  showStructural: boolean;
  onToggleStructural: () => void;
  showMacro: boolean;
  onToggleMacro: () => void;
}

const MODES: Array<{ id: ChartMode; label: string }> = [
  { id: 'fan', label: '20-Day Forecast Fan' },
  { id: 'replay', label: '2026 Live Breach Replay' },
  { id: 'analog', label: 'Crisis Analog Replay' },
];

const RANGES: FanRange[] = ['1M', '3M', '6M', '1Y'];

export function HeroStage({
  assetKey,
  asset,
  replay,
  analogs,
  mode,
  onSelectMode,
  range,
  onSelectRange,
  showStructural,
  onToggleStructural,
  showMacro,
  onToggleMacro,
}: HeroStageProps) {
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const [chartWidth, setChartWidth] = useState<number>(860);

  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;

    const update = () => {
      const next = Math.max(300, Math.floor(el.clientWidth));
      setChartWidth(next);
    };
    update();

    if (typeof ResizeObserver === 'undefined') {
      window.addEventListener('resize', update);
      return () => window.removeEventListener('resize', update);
    }

    const observer = new ResizeObserver(update);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const chartHeight = chartWidth < 560 ? 320 : 410;

  const handleJumpToReplay = () => {
    onSelectMode('replay');
    if (wrapRef.current && typeof wrapRef.current.scrollIntoView === 'function') {
      wrapRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  };

  return (
    <section
      id="hero-stage"
      aria-label="Interactive risk chart and 20-day summary"
      className="rp-stage"
    >
      <div className="rp-stage-main">
        {/* Controls bar separated by crisp hairline */}
        <div
          className="flex flex-wrap items-center justify-between gap-3 border-b pb-1"
          style={{ borderColor: 'var(--line-soft)' }}
        >
          <nav className="flex flex-wrap gap-x-5 gap-y-1" aria-label="Chart view">
            {MODES.map((item) => (
              <button
                key={item.id}
                type="button"
                className="rp-mode-btn"
                aria-pressed={mode === item.id}
                onClick={() => onSelectMode(item.id)}
              >
                {item.label}
              </button>
            ))}
          </nav>

          <div className="flex flex-wrap items-center gap-2 pb-1.5">
            {mode === 'fan' ? (
              <>
                <div
                  role="group"
                  aria-label="History range"
                  className="inline-flex gap-0.5"
                >
                  {RANGES.map((r) => (
                    <button
                      key={r}
                      type="button"
                      aria-pressed={range === r}
                      onClick={() => onSelectRange(r)}
                      className="min-h-[36px] min-w-[40px] cursor-pointer px-2 text-[12px] font-medium transition-colors"
                      style={{
                        borderRadius: '4px',
                        backgroundColor:
                          range === r ? 'var(--bg-subtle)' : 'transparent',
                        color: range === r ? 'var(--ink)' : 'var(--muted)',
                        fontWeight: range === r ? 600 : 500,
                      }}
                    >
                      {r}
                    </button>
                  ))}
                </div>

                <button
                  type="button"
                  role="switch"
                  aria-checked={showStructural}
                  aria-pressed={showStructural}
                  onClick={onToggleStructural}
                  className="rp-toggle-chip"
                >
                  Structural band
                </button>
              </>
            ) : null}

            {mode !== 'analog' ? (
              <button
                type="button"
                role="switch"
                aria-checked={showMacro}
                aria-pressed={showMacro}
                onClick={onToggleMacro}
                className="rp-toggle-chip rp-toggle-chip-warn"
              >
                Macro test (unproven)
              </button>
            ) : (
              <span className="text-[12px]" style={{ color: 'var(--muted)' }}>
                Trading days from episode {assetKey === 'ihsg' ? 'peak' : 'low'}
              </span>
            )}
          </div>
        </div>

        {showMacro && mode !== 'analog' ? (
          <div
            role="note"
            className="mt-3 border-l-2 px-3 py-2 text-[12px]"
            style={{
              borderColor: 'var(--warn)',
              backgroundColor: 'var(--warn-bg)',
              color: 'var(--warn)',
            }}
          >
            Experimental macro model - modest backtest edge, not statistically
            significant at p &lt; 0.05. Shown strictly for comparison.
          </div>
        ) : null}

        <div ref={wrapRef} className="w-full min-w-0">
          {mode === 'fan' ? (
            <HeroFanChart
              assetKey={assetKey}
              asset={asset}
              range={range}
              showStructural={showStructural}
              showMacro={showMacro}
              width={chartWidth}
              height={chartHeight}
            />
          ) : mode === 'replay' ? (
            <HeroReplayChart
              assetKey={assetKey}
              replay={replay}
              showMacro={showMacro}
              width={chartWidth}
              height={chartHeight}
            />
          ) : (
            <HeroAnalogChart
              assetKey={assetKey}
              analogs={analogs}
              width={chartWidth}
              height={chartHeight}
            />
          )}
        </div>
      </div>

      <HeroRail
        assetKey={assetKey}
        asset={asset}
        replay={replay}
        showMacro={showMacro}
        onJumpToReplay={handleJumpToReplay}
      />
    </section>
  );
}

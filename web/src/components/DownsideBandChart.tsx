import { AlertTriangle } from 'lucide-react';
import { AnimatePresence, m } from 'motion/react';
import { useMemo, useState } from 'react';
import {
  buildSegmentedPath,
  filterSeriesByRange,
  type AssetKey,
  type ChartRange,
} from '../lib/exposure';
import {
  formatIndex,
  formatPct,
  formatRp,
  formatShortDate,
  formatSignedPct,
} from '../lib/format';
import {
  extractSeriesPoints,
  type AssetRiskSummary,
  type FxMacroOverlay,
  type IhsgMacroOverlay,
  type ParsedSeriesPoint,
} from '../types/snapshot';

interface DownsideBandChartProps {
  selectedAsset: AssetKey;
  onSelectAsset: (asset: AssetKey) => void;
  range: ChartRange;
  onSelectRange: (range: ChartRange) => void;
  showExperimental: boolean;
  onToggleExperimental: () => void;
  fx: AssetRiskSummary;
  ihsg: AssetRiskSummary;
  fxOverlay: FxMacroOverlay;
  ihsgOverlay: IhsgMacroOverlay;
}

const RANGES: ChartRange[] = ['1Y', '3Y', '5Y', 'All'];
const VIEW_W = 920;
const VIEW_H = 340;
const PAD = { top: 20, right: 20, bottom: 34, left: 74 };

export function DownsideBandChart({
  selectedAsset,
  onSelectAsset,
  range,
  onSelectRange,
  showExperimental,
  onToggleExperimental,
  fx,
  ihsg,
  fxOverlay,
  ihsgOverlay,
}: DownsideBandChartProps) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const isFx = selectedAsset === 'usd_idr';
  const activeAsset = isFx ? fx : ihsg;

  const allPoints = useMemo(
    () => extractSeriesPoints(activeAsset.series),
    [activeAsset.series],
  );

  const visiblePoints = useMemo(
    () => filterSeriesByRange(allPoints, range),
    [allPoints, range],
  );

  const chartGeometry = useMemo(() => {
    if (visiblePoints.length === 0) {
      return null;
    }

    let minVal = Number.POSITIVE_INFINITY;
    let maxVal = Number.NEGATIVE_INFINITY;

    for (const pt of visiblePoints) {
      minVal = Math.min(minVal, pt.level, pt.band1in10, pt.band1in20);
      maxVal = Math.max(maxVal, pt.level, pt.band1in10, pt.band1in20);
      if (showExperimental && pt.expMacroBand !== null) {
        minVal = Math.min(minVal, pt.expMacroBand);
        maxVal = Math.max(maxVal, pt.expMacroBand);
      }
    }

    const span = Math.max(maxVal - minVal, 1);
    const yMin = minVal - span * 0.06;
    const yMax = maxVal + span * 0.06;

    const plotW = VIEW_W - PAD.left - PAD.right;
    const plotH = VIEW_H - PAD.top - PAD.bottom;

    const xFor = (idx: number) =>
      visiblePoints.length <= 1
        ? PAD.left + plotW / 2
        : PAD.left + (idx / (visiblePoints.length - 1)) * plotW;

    const yFor = (v: number) =>
      PAD.top + ((yMax - v) / (yMax - yMin)) * plotH;

    const levelPath = buildSegmentedPath(
      visiblePoints.map((pt, i) => ({ x: xFor(i), y: yFor(pt.level) })),
    );
    const band10Path = buildSegmentedPath(
      visiblePoints.map((pt, i) => ({ x: xFor(i), y: yFor(pt.band1in10) })),
    );
    const band20Path = buildSegmentedPath(
      visiblePoints.map((pt, i) => ({ x: xFor(i), y: yFor(pt.band1in20) })),
    );
    const expPath = showExperimental
      ? buildSegmentedPath(
          visiblePoints.map((pt, i) => ({
            x: xFor(i),
            y: pt.expMacroBand === null ? null : yFor(pt.expMacroBand),
          })),
        )
      : '';

    // Shaded corridor between spot/close and 1-in-20 volatility band
    const upperCoords = visiblePoints.map((pt, i) => `${xFor(i).toFixed(1)},${yFor(pt.level).toFixed(1)}`);
    const lowerCoords = [...visiblePoints]
      .reverse()
      .map((pt, revIdx) => {
        const i = visiblePoints.length - 1 - revIdx;
        return `${xFor(i).toFixed(1)},${yFor(pt.band1in20).toFixed(1)}`;
      });
    const bandAreaPath = `M${upperCoords.join(' L')} L${lowerCoords.join(' L')} Z`;

    const yTicks = Array.from({ length: 5 }, (_, i) => {
      const val = yMin + ((yMax - yMin) * i) / 4;
      return { val, y: yFor(val) };
    });

    const xTickCount = Math.min(5, visiblePoints.length);
    const xTicks = Array.from({ length: xTickCount }, (_, i) => {
      const idx =
        xTickCount <= 1
          ? 0
          : Math.round((i * (visiblePoints.length - 1)) / (xTickCount - 1));
      const pt = visiblePoints[idx];
      return pt ? { idx, x: xFor(idx), label: pt.date.slice(0, 7) } : null;
    }).filter((t): t is { idx: number; x: number; label: string } => t !== null);

    return {
      plotW,
      plotH,
      xFor,
      yFor,
      levelPath,
      band10Path,
      band20Path,
      expPath,
      bandAreaPath,
      yTicks,
      xTicks,
    };
  }, [visiblePoints, showExperimental]);

  const activeIndex =
    hoverIdx !== null && hoverIdx >= 0 && hoverIdx < visiblePoints.length
      ? hoverIdx
      : visiblePoints.length - 1;
  const inspectedPoint: ParsedSeriesPoint | undefined =
    visiblePoints[activeIndex];

  const handlePointerMove = (clientX: number, rect: DOMRect) => {
    if (visiblePoints.length === 0) return;
    const relX = ((clientX - rect.left) / rect.width) * VIEW_W;
    const plotW = VIEW_W - PAD.left - PAD.right;
    const ratio = Math.max(0, Math.min(1, (relX - PAD.left) / plotW));
    const idx = Math.round(ratio * (visiblePoints.length - 1));
    setHoverIdx(idx);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (visiblePoints.length === 0) return;
    if (e.key === 'ArrowLeft') {
      e.preventDefault();
      setHoverIdx(Math.max(0, activeIndex - 1));
    } else if (e.key === 'ArrowRight') {
      e.preventDefault();
      setHoverIdx(Math.min(visiblePoints.length - 1, activeIndex + 1));
    }
  };

  const formatLevel = (val: number) =>
    isFx ? formatRp(val, 0) : `${formatIndex(val, 1)} pts`;

  const expLegendLabel = isFx
    ? 'Experimental 20-day macro band (1-in-20)'
    : 'Experimental 60-day macro floor (1-in-10)';

  return (
    <section
      id="downside-band-chart"
      aria-labelledby="band-chart-heading"
      className="paper-sheet rounded-lg p-5 sm:p-6"
    >
      <div className="flex flex-col gap-4 border-b pb-4 lg:flex-row lg:items-center lg:justify-between" style={{ borderColor: 'var(--border)' }}>
        <div>
          <h2
            id="band-chart-heading"
            className="font-display text-xl font-medium"
          >
            {isFx
              ? 'Rupiah (USD/IDR) 20-Day Downside Risk Band'
              : 'IHSG (^JKSE) 20-Day Drawdown Floor'}
          </h2>
          <p className="mt-0.5 text-xs" style={{ color: 'var(--ink-muted)' }}>
            {isFx
              ? 'Higher bands show weaker Rupiah risk above spot (20 trading days ahead).'
              : 'Lower bands show potential IHSG drawdown floors below close (20 trading days ahead).'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            role="group"
            aria-label="Select market"
            className="inline-flex rounded-md p-0.5"
            style={{
              backgroundColor: 'var(--surface-muted)',
              border: '1px solid var(--border)',
            }}
          >
            <button
              type="button"
              aria-pressed={isFx}
              onClick={() => {
                setHoverIdx(null);
                onSelectAsset('usd_idr');
              }}
              className="min-h-[40px] cursor-pointer rounded px-3 py-1.5 text-xs font-semibold transition-colors duration-150"
              style={{
                backgroundColor: isFx ? 'var(--surface)' : 'transparent',
                color: isFx ? 'var(--ink)' : 'var(--ink-muted)',
                boxShadow: isFx ? '0 1px 2px oklch(0.2 0.015 255 / 0.08)' : 'none',
              }}
            >
              Rupiah
            </button>
            <button
              type="button"
              aria-pressed={!isFx}
              onClick={() => {
                setHoverIdx(null);
                onSelectAsset('ihsg');
              }}
              className="min-h-[40px] cursor-pointer rounded px-3 py-1.5 text-xs font-semibold transition-colors duration-150"
              style={{
                backgroundColor: !isFx ? 'var(--surface)' : 'transparent',
                color: !isFx ? 'var(--ink)' : 'var(--ink-muted)',
                boxShadow: !isFx ? '0 1px 2px oklch(0.2 0.015 255 / 0.08)' : 'none',
              }}
            >
              IHSG
            </button>
          </div>

          <div
            role="group"
            aria-label="Select chart range"
            className="inline-flex rounded-md p-0.5"
            style={{
              backgroundColor: 'var(--surface-muted)',
              border: '1px solid var(--border)',
            }}
          >
            {RANGES.map((r) => {
              const active = range === r;
              return (
                <button
                  key={r}
                  type="button"
                  aria-pressed={active}
                  onClick={() => {
                    setHoverIdx(null);
                    onSelectRange(r);
                  }}
                  className="min-h-[40px] min-w-[42px] cursor-pointer rounded px-2.5 py-1.5 font-mono-num text-xs font-medium transition-colors duration-150"
                  style={{
                    backgroundColor: active ? 'var(--ink)' : 'transparent',
                    color: active ? 'var(--surface)' : 'var(--ink-muted)',
                  }}
                >
                  {r}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Experimental overlay toggle row */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs">
          <span className="inline-flex items-center gap-1.5">
            <span
              className="inline-block h-0.5 w-4"
              style={{ backgroundColor: 'var(--ink)' }}
            />
            {isFx ? 'Spot (USD/IDR)' : 'IHSG Close'}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span
              className="inline-block h-0.5 w-4"
              style={{ backgroundColor: 'var(--accent)' }}
            />
            1-in-10 20d band
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span
              className="inline-block h-0.5 w-4"
              style={{ backgroundColor: 'var(--danger)' }}
            />
            1-in-20 20d band
          </span>
          {showExperimental ? (
            <span className="inline-flex items-center gap-1.5 font-medium" style={{ color: 'var(--warn-ink)' }}>
              <span
                className="inline-block h-0.5 w-4 border-t-2 border-dashed"
                style={{ borderColor: 'var(--warn)' }}
              />
              {expLegendLabel}
            </span>
          ) : null}
        </div>

        <button
          type="button"
          role="switch"
          aria-checked={showExperimental}
          onClick={onToggleExperimental}
          className="inline-flex min-h-[44px] cursor-pointer items-center gap-2.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors duration-150"
          style={{
            backgroundColor: showExperimental
              ? 'var(--warn-soft)'
              : 'var(--surface-muted)',
            color: showExperimental ? 'var(--warn-ink)' : 'var(--ink)',
            border: showExperimental
              ? '1px solid oklch(0.66 0.14 75 / 0.5)'
              : '1px solid var(--border)',
          }}
        >
          <span
            aria-hidden="true"
            className="relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors duration-150"
            style={{
              backgroundColor: showExperimental
                ? 'var(--warn)'
                : 'var(--border)',
            }}
          >
            <span
              className="inline-block h-3.5 w-3.5 rounded-full bg-white transition-transform duration-150"
              style={{
                transform: showExperimental
                  ? 'translateX(18px)'
                  : 'translateX(3px)',
              }}
            />
          </span>
          <span>Show experimental macro overlay</span>
        </button>
      </div>

      {/* Amber disclosure banner when experimental overlay is ON */}
      <AnimatePresence initial={false}>
        {showExperimental ? (
          <m.div
            key="exp-banner"
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.18, ease: [0.22, 1, 0.36, 1] }}
            role="note"
            className="mt-3 flex items-start gap-2.5 rounded-md px-3.5 py-2.5 text-xs leading-relaxed"
            style={{
              backgroundColor: 'var(--warn-soft)',
              color: 'var(--warn-ink)',
              border: '1px solid oklch(0.66 0.14 75 / 0.45)',
            }}
          >
            <AlertTriangle
              className="mt-0.5 h-4 w-4 shrink-0"
              aria-hidden="true"
            />
            <div>
              <p className="font-semibold">
                Experimental macro model - modest backtest edge, not
                statistically significant at p &lt; 0.05.
              </p>
              <p className="mt-0.5">
                {isFx
                  ? `Latest 20-day experimental level: ${formatRp(fxOverlay.worst_case_level_rp, 0)} (${formatSignedPct(fxOverlay.worst_case_pct, 2)}, ${formatSignedPct(fxOverlay.diff_vs_baseline_pp, 2).replace('%', ' pp')} wider than the primary volatility band).`
                  : `Latest ${expLegendLabel}: ${formatIndex(ihsgOverlay.worst_case_level_pts, 1)} pts (${formatSignedPct(ihsgOverlay.worst_case_pct, 2)}). Note: this uses a 60-trading-day horizon (not 20-day) and trailed simple volatility bands during 2021-2025.`}
              </p>
            </div>
          </m.div>
        ) : null}
      </AnimatePresence>

      {/* Live readout strip for hovered / latest date */}
      {inspectedPoint ? (
        <div
          className="paper-inset mt-4 grid grid-cols-2 gap-3 rounded-md px-3.5 py-2.5 text-xs sm:grid-cols-5"
          aria-live="polite"
        >
          <div>
            <span className="block text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              Date
            </span>
            <span className="font-mono-num font-semibold">
              {formatShortDate(inspectedPoint.date)}
            </span>
          </div>
          <div>
            <span className="block text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              {isFx ? 'Rupiah Spot' : 'IHSG Close'}
            </span>
            <span className="font-mono-num font-semibold">
              {formatLevel(inspectedPoint.level)}
            </span>
          </div>
          <div>
            <span className="block text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              1-in-10 20d Band
            </span>
            <span
              className="font-mono-num font-semibold"
              style={{ color: 'var(--accent)' }}
            >
              {formatLevel(inspectedPoint.band1in10)}
            </span>
          </div>
          <div>
            <span className="block text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              1-in-20 20d Band
            </span>
            <span
              className="font-mono-num font-semibold"
              style={{ color: 'var(--danger)' }}
            >
              {formatLevel(inspectedPoint.band1in20)} (
              {formatSignedPct(inspectedPoint.band1in20Pct, 2)})
            </span>
          </div>
          <div className="col-span-2 sm:col-span-1">
            <span className="block text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              {showExperimental
                ? isFx
                  ? 'Exp. 20d Macro'
                  : 'Exp. 60d Macro Floor'
                : '20d Tail Risk Odds'}
            </span>
            <span
              className="font-mono-num font-semibold"
              style={{
                color: showExperimental ? 'var(--warn-ink)' : 'var(--ink)',
              }}
            >
              {showExperimental
                ? inspectedPoint.expMacroBand !== null
                  ? formatLevel(inspectedPoint.expMacroBand)
                  : 'Unavailable (early 2005)'
                : formatPct(inspectedPoint.probTailPct, 1)}
            </span>
          </div>
        </div>
      ) : null}

      {/* Responsive SVG chart or defensive empty state */}
      {chartGeometry && inspectedPoint ? (
        <div
          tabIndex={0}
          role="img"
          aria-label={`${isFx ? 'Rupiah' : 'IHSG'} historical level and 20-day downside risk bands. Use left and right arrow keys to inspect individual dates.`}
          onKeyDown={handleKeyDown}
          onMouseLeave={() => setHoverIdx(null)}
          onMouseMove={(e) =>
            handlePointerMove(e.clientX, e.currentTarget.getBoundingClientRect())
          }
          onTouchMove={(e) => {
            const touch = e.touches[0];
            if (touch) {
              handlePointerMove(
                touch.clientX,
                e.currentTarget.getBoundingClientRect(),
              );
            }
          }}
          className="mt-3 w-full cursor-crosshair select-none rounded-md border"
          style={{
            backgroundColor: 'var(--surface)',
            borderColor: 'var(--border)',
          }}
        >
          <svg
            viewBox={`0 0 ${VIEW_W} ${VIEW_H}`}
            className="block h-auto w-full"
            preserveAspectRatio="xMidYMid meet"
          >
            {/* Horizontal grid lines */}
            {chartGeometry.yTicks.map((tick, idx) => (
              <g key={idx}>
                <line
                  x1={PAD.left}
                  x2={VIEW_W - PAD.right}
                  y1={tick.y}
                  y2={tick.y}
                  stroke="var(--border)"
                  strokeWidth={1}
                  strokeDasharray={idx === 0 ? undefined : '2 4'}
                />
                <text
                  x={PAD.left - 8}
                  y={tick.y + 4}
                  textAnchor="end"
                  fill="var(--ink-muted)"
                  fontSize={11}
                  fontFamily="var(--font-mono)"
                >
                  {isFx
                    ? `${Math.round(tick.val).toLocaleString('en-US')}`
                    : `${Math.round(tick.val).toLocaleString('en-US')}`}
                </text>
              </g>
            ))}

            {/* X-axis ticks */}
            {chartGeometry.xTicks.map((tick, idx) => (
              <text
                key={tick.idx}
                x={tick.x}
                y={VIEW_H - 10}
                textAnchor={
                  idx === 0
                    ? 'start'
                    : idx === chartGeometry.xTicks.length - 1
                      ? 'end'
                      : 'middle'
                }
                fill="var(--ink-muted)"
                fontSize={11}
                fontFamily="var(--font-mono)"
              >
                {tick.label}
              </text>
            ))}

            {/* Downside band corridor fill */}
            <path
              d={chartGeometry.bandAreaPath}
              fill="oklch(0.53 0.18 28 / 0.08)"
            />

            {/* Experimental macro overlay path (null-safe segmented) */}
            {showExperimental && chartGeometry.expPath ? (
              <path
                d={chartGeometry.expPath}
                fill="none"
                stroke="var(--warn)"
                strokeWidth={1.6}
                strokeDasharray="5 4"
              />
            ) : null}

            {/* 1-in-20 volatility band */}
            <path
              d={chartGeometry.band20Path}
              fill="none"
              stroke="var(--danger)"
              strokeWidth={1.5}
              strokeOpacity={0.85}
            />

            {/* 1-in-10 volatility band */}
            <path
              d={chartGeometry.band10Path}
              fill="none"
              stroke="var(--accent)"
              strokeWidth={1.4}
              strokeOpacity={0.85}
            />

            {/* Primary realized level */}
            <path
              d={chartGeometry.levelPath}
              fill="none"
              stroke="var(--ink)"
              strokeWidth={2}
            />

            {/* Active crosshair */}
            <line
              x1={chartGeometry.xFor(activeIndex)}
              x2={chartGeometry.xFor(activeIndex)}
              y1={PAD.top}
              y2={VIEW_H - PAD.bottom}
              stroke="var(--ink-muted)"
              strokeWidth={1}
              strokeDasharray="3 3"
            />
            <circle
              cx={chartGeometry.xFor(activeIndex)}
              cy={chartGeometry.yFor(inspectedPoint.level)}
              r={4}
              fill="var(--ink)"
              stroke="var(--surface)"
              strokeWidth={1.5}
            />
            <circle
              cx={chartGeometry.xFor(activeIndex)}
              cy={chartGeometry.yFor(inspectedPoint.band1in20)}
              r={3.5}
              fill="var(--danger)"
              stroke="var(--surface)"
              strokeWidth={1.5}
            />
            {showExperimental && inspectedPoint.expMacroBand !== null ? (
              <circle
                cx={chartGeometry.xFor(activeIndex)}
                cy={chartGeometry.yFor(inspectedPoint.expMacroBand)}
                r={3.5}
                fill="var(--warn)"
                stroke="var(--surface)"
                strokeWidth={1.5}
              />
            ) : null}
          </svg>
        </div>
      ) : (
        <div
          className="paper-inset mt-4 flex flex-col items-center justify-center rounded-md px-6 py-12 text-center"
          role="status"
        >
          <p className="text-sm font-medium">
            No market observations match the selected range.
          </p>
          <p className="mt-1 text-xs" style={{ color: 'var(--ink-muted)' }}>
            Switch back to the full verified history to inspect the downside
            bands.
          </p>
          <button
            type="button"
            onClick={() => onSelectRange('All')}
            className="mt-3 min-h-[44px] cursor-pointer rounded-md px-4 py-2 text-xs font-semibold"
            style={{
              backgroundColor: 'var(--ink)',
              color: 'var(--surface)',
            }}
          >
            Show all history
          </button>
        </div>
      )}
    </section>
  );
}

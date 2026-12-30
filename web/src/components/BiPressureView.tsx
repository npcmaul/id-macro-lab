import { Info } from 'lucide-react';
import { useMemo, useState } from 'react';
import { filterEmpByRange, type EmpRange } from '../lib/exposure';
import { formatShortDate, formatSignedPct, tierStyle } from '../lib/format';
import type { EmpContext, EmpSeriesPoint } from '../types/snapshot';

interface BiPressureViewProps {
  emp: EmpContext;
}

const EMP_RANGES: EmpRange[] = ['5Y', '10Y', 'All'];
const VIEW_W = 920;
const VIEW_H = 310;
const PAD = { top: 20, right: 20, bottom: 34, left: 56 };

export function BiPressureView({ emp }: BiPressureViewProps) {
  const [range, setRange] = useState<EmpRange>('All');
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const visible = useMemo(
    () => filterEmpByRange(emp.series, range),
    [emp.series, range],
  );

  const latestTier = tierStyle(emp.latest_regime);

  const geometry = useMemo(() => {
    if (visible.length === 0) return null;

    let minZ = -1.5;
    let maxZ = 2.0;
    for (const pt of visible) {
      minZ = Math.min(minZ, pt.emp_z);
      maxZ = Math.max(maxZ, pt.emp_z);
    }
    const yMin = Math.floor(minZ - 0.3);
    const yMax = Math.ceil(maxZ + 0.3);

    const plotW = VIEW_W - PAD.left - PAD.right;
    const plotH = VIEW_H - PAD.top - PAD.bottom;
    const yFor = (z: number) => PAD.top + ((yMax - z) / (yMax - yMin)) * plotH;
    const zeroY = yFor(0);
    const barSlot = plotW / visible.length;
    const barW = Math.max(1.5, Math.min(10, barSlot * 0.72));

    const bars = visible.map((pt, idx) => {
      const cx = PAD.left + (idx + 0.5) * barSlot;
      const yVal = yFor(pt.emp_z);
      const top = Math.min(zeroY, yVal);
      const height = Math.max(1, Math.abs(yVal - zeroY));
      const fill =
        pt.emp_z >= 1.5
          ? 'var(--danger)'
          : pt.emp_z >= 0.85
            ? 'var(--warn)'
            : pt.emp_z >= 0
              ? 'var(--accent)'
              : 'oklch(0.52 0.12 155 / 0.65)';
      return { idx, cx, top, height, fill, pt };
    });

    const yTicks = [-2, -1, 0, 1, 2, 3, 4].filter(
      (v) => v >= yMin && v <= yMax,
    );
    const xTickCount = Math.min(6, visible.length);
    const xTicks = Array.from({ length: xTickCount }, (_, i) => {
      const idx =
        xTickCount <= 1
          ? 0
          : Math.round((i * (visible.length - 1)) / (xTickCount - 1));
      const pt = visible[idx];
      return pt
        ? { idx, x: PAD.left + (idx + 0.5) * barSlot, label: pt.month }
        : null;
    }).filter((t): t is { idx: number; x: number; label: string } => t !== null);

    return { yFor, zeroY, barW, bars, yTicks, xTicks };
  }, [visible]);

  const activeIndex =
    hoverIdx !== null && hoverIdx >= 0 && hoverIdx < visible.length
      ? hoverIdx
      : visible.length - 1;
  const inspected: EmpSeriesPoint | undefined = visible[activeIndex];

  const handlePointerMove = (clientX: number, rect: DOMRect) => {
    if (visible.length === 0) return;
    const relX = ((clientX - rect.left) / rect.width) * VIEW_W;
    const plotW = VIEW_W - PAD.left - PAD.right;
    const ratio = Math.max(0, Math.min(1, (relX - PAD.left) / plotW));
    setHoverIdx(Math.min(visible.length - 1, Math.floor(ratio * visible.length)));
  };

  return (
    <div className="space-y-6">
      <section aria-labelledby="emp-heading" className="space-y-4">
        <div>
          <h2 id="emp-heading" className="font-display text-2xl font-medium">
            Has Bank Indonesia faced unusual currency defense pressure lately?
          </h2>
          <p className="mt-1 text-sm" style={{ color: 'var(--ink-muted)' }}>
            Monthly composite of Rupiah moves and official foreign-exchange
            reserve changes from {emp.series[0]?.month ?? '2000-02'} through{' '}
            {emp.latest_month}.
          </p>
        </div>

        {/* Non-negotiable historical-only disclosure banner */}
        <div
          role="note"
          className="flex items-start gap-3 rounded-lg px-4 py-3.5 text-sm"
          style={{
            backgroundColor: 'var(--warn-soft)',
            color: 'var(--warn-ink)',
            border: '1px solid oklch(0.66 0.14 75 / 0.5)',
          }}
        >
          <Info className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
          <div>
            <p className="font-semibold">
              Historical Context Only - monthly reserve and currency pressure
              tracks past defense episodes and does not predict next-month
              crises.
            </p>
            <p className="mt-1 text-xs leading-relaxed">
              In our 20-year out-of-sample test, next-month crisis alerts scored
              no better than a coin flip and were permanently removed. No
              forward forecast is displayed on this page.
            </p>
          </div>
        </div>

        {/* Latest lagged reading */}
        <div className="paper-sheet grid grid-cols-1 gap-4 rounded-lg p-5 sm:grid-cols-4">
          <div>
            <span className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Latest official month (lagged)
            </span>
            <p className="font-mono-num mt-1 text-2xl font-semibold">
              {formatShortDate(emp.latest_month)}
            </p>
            <span
              className="mt-1.5 inline-flex items-center gap-1.5 rounded px-2 py-0.5 text-xs font-medium"
              style={{
                backgroundColor: latestTier.bg,
                color: latestTier.text,
                border: `1px solid ${latestTier.border}`,
              }}
            >
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: latestTier.dot }}
              />
              {emp.latest_regime} historical regime
            </span>
          </div>

          <div className="paper-inset rounded-md p-3.5">
            <span className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Pressure score (std dev)
            </span>
            <p className="font-mono-num mt-1 text-xl font-semibold">
              {emp.latest_emp_z >= 0 ? '+' : ''}
              {emp.latest_emp_z.toFixed(2)}
            </p>
            <span className="text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              Above +1.5 marks past stress spikes
            </span>
          </div>

          <div className="paper-inset rounded-md p-3.5">
            <span className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Monthly Rupiah move
            </span>
            <p className="font-mono-num mt-1 text-xl font-semibold">
              {formatSignedPct(emp.latest_usdidr_mom_pct, 2)}
            </p>
            <span className="text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              Positive = weaker Rupiah
            </span>
          </div>

          <div className="paper-inset rounded-md p-3.5">
            <span className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Official FX reserves change
            </span>
            <p className="font-mono-num mt-1 text-xl font-semibold">
              {formatSignedPct(emp.latest_reserves_mom_pct, 2)}
            </p>
            <span className="text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              Negative = reserve drawdown
            </span>
          </div>
        </div>
      </section>

      {/* Monthly historical chart */}
      <section className="paper-sheet rounded-lg p-5 sm:p-6">
        <div
          className="flex flex-col gap-3 border-b pb-4 sm:flex-row sm:items-center sm:justify-between"
          style={{ borderColor: 'var(--border)' }}
        >
          <div>
            <h3 className="font-display text-lg font-medium">
              Monthly Currency &amp; Reserve Pressure History (2000-2026)
            </h3>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Lagged monthly readings ({emp.series.length} months). Higher bars
              combine Rupiah weakening with reserve drawdowns.
            </p>
          </div>

          <div
            role="group"
            aria-label="Select history span"
            className="inline-flex rounded-md p-0.5"
            style={{
              backgroundColor: 'var(--surface-muted)',
              border: '1px solid var(--border)',
            }}
          >
            {EMP_RANGES.map((r) => {
              const active = range === r;
              return (
                <button
                  key={r}
                  type="button"
                  aria-pressed={active}
                  onClick={() => {
                    setHoverIdx(null);
                    setRange(r);
                  }}
                  className="min-h-[40px] min-w-[46px] cursor-pointer rounded px-2.5 py-1.5 font-mono-num text-xs font-medium"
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

        {inspected ? (
          <div className="paper-inset mt-4 grid grid-cols-2 gap-3 rounded-md px-3.5 py-2.5 text-xs sm:grid-cols-4">
            <div>
              <span className="block text-[11px]" style={{ color: 'var(--ink-muted)' }}>
                Month
              </span>
              <span className="font-mono-num font-semibold">
                {formatShortDate(inspected.month)}
              </span>
            </div>
            <div>
              <span className="block text-[11px]" style={{ color: 'var(--ink-muted)' }}>
                Pressure Score
              </span>
              <span className="font-mono-num font-semibold">
                {inspected.emp_z >= 0 ? '+' : ''}
                {inspected.emp_z.toFixed(2)} ({inspected.regime})
              </span>
            </div>
            <div>
              <span className="block text-[11px]" style={{ color: 'var(--ink-muted)' }}>
                Rupiah Monthly Move
              </span>
              <span className="font-mono-num font-semibold">
                {formatSignedPct(inspected.usdidr_mom_pct, 2)}
              </span>
            </div>
            <div>
              <span className="block text-[11px]" style={{ color: 'var(--ink-muted)' }}>
                FX Reserves Move
              </span>
              <span className="font-mono-num font-semibold">
                {formatSignedPct(inspected.reserves_mom_pct, 2)}
              </span>
            </div>
          </div>
        ) : null}

        {geometry && inspected ? (
          <div
            tabIndex={0}
            role="img"
            aria-label="Historical monthly Bank Indonesia currency and reserve pressure chart from 2000 to 2026"
            onMouseLeave={() => setHoverIdx(null)}
            onMouseMove={(e) =>
              handlePointerMove(
                e.clientX,
                e.currentTarget.getBoundingClientRect(),
              )
            }
            className="mt-3 w-full cursor-crosshair select-none rounded-md border"
            style={{
              backgroundColor: 'var(--surface)',
              borderColor: 'var(--border)',
            }}
          >
            <svg
              viewBox={`0 0 ${VIEW_W} ${VIEW_H}`}
              className="block h-auto w-full"
            >
              {geometry.yTicks.map((v) => (
                <g key={v}>
                  <line
                    x1={PAD.left}
                    x2={VIEW_W - PAD.right}
                    y1={geometry.yFor(v)}
                    y2={geometry.yFor(v)}
                    stroke={v === 0 ? 'var(--ink-muted)' : 'var(--border)'}
                    strokeWidth={v === 0 ? 1.2 : 1}
                    strokeDasharray={v === 0 ? undefined : '2 4'}
                  />
                  <text
                    x={PAD.left - 8}
                    y={geometry.yFor(v) + 4}
                    textAnchor="end"
                    fill="var(--ink-muted)"
                    fontSize={11}
                    fontFamily="var(--font-mono)"
                  >
                    {v > 0 ? `+${v}` : `${v}`}
                  </text>
                </g>
              ))}

              {/* Historical stress reference guide at +1.5 */}
              <line
                x1={PAD.left}
                x2={VIEW_W - PAD.right}
                y1={geometry.yFor(1.5)}
                y2={geometry.yFor(1.5)}
                stroke="var(--danger)"
                strokeWidth={1}
                strokeDasharray="4 4"
                strokeOpacity={0.65}
              />

              {geometry.bars.map((bar) => (
                <rect
                  key={bar.pt.month}
                  x={bar.cx - geometry.barW / 2}
                  y={bar.top}
                  width={geometry.barW}
                  height={bar.height}
                  fill={bar.fill}
                  opacity={bar.idx === activeIndex ? 1 : 0.78}
                />
              ))}

              {geometry.xTicks.map((tick, idx) => (
                <text
                  key={tick.idx}
                  x={tick.x}
                  y={VIEW_H - 10}
                  textAnchor={
                    idx === 0
                      ? 'start'
                      : idx === geometry.xTicks.length - 1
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
            </svg>
          </div>
        ) : null}
      </section>
    </div>
  );
}

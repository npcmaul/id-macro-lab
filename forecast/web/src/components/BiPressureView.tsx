import { useMemo, useState, type KeyboardEvent } from 'react';
import { filterEmpByRange, type EmpRange } from '../lib/exposure';
import {
  formatShortDate,
  formatSignedNumber,
  formatSignedPct,
  signClass,
  tierStyle,
} from '../lib/format';
import type { EmpContext, EmpSeriesPoint, KilledClaim } from '../types/snapshot';

interface BiPressureViewProps {
  emp: EmpContext;
  empKilled?: KilledClaim;
}

const EMP_RANGES: EmpRange[] = ['5Y', '10Y', 'All'];
const VIEW_W = 920;
const VIEW_H = 260;
const PAD = { top: 20, right: 20, bottom: 32, left: 52 };

export function BiPressureView({ emp, empKilled }: BiPressureViewProps) {
  const [range, setRange] = useState<EmpRange>('5Y');
  const [activeIdx, setActiveIdx] = useState<number | null>(null);

  const visible = useMemo(
    () => filterEmpByRange(emp.series, range),
    [emp.series, range],
  );

  const latestTier = tierStyle(emp.latest_regime);
  const rankingScore = empKilled?.cand_auroc ?? 0.458;

  const geometry = useMemo(() => {
    if (visible.length === 0) return null;

    let minZ = -1.5;
    let maxZ = 2.0;
    for (const pt of visible) {
      if (Number.isFinite(pt.emp_z)) {
        minZ = Math.min(minZ, pt.emp_z);
        maxZ = Math.max(maxZ, pt.emp_z);
      }
    }
    const yMin = Math.floor(minZ - 0.3);
    const yMax = Math.ceil(maxZ + 0.3);

    const plotW = VIEW_W - PAD.left - PAD.right;
    const plotH = VIEW_H - PAD.top - PAD.bottom;
    const yFor = (z: number) => PAD.top + ((yMax - z) / (yMax - yMin)) * plotH;
    const zeroY = yFor(0);
    const barSlot = plotW / visible.length;
    const barW = Math.max(1.8, Math.min(11, barSlot * 0.72));

    const bars = visible.map((pt, idx) => {
      const cx = PAD.left + (idx + 0.5) * barSlot;
      const yVal = yFor(pt.emp_z);
      const top = Math.min(zeroY, yVal);
      const height = Math.max(1.5, Math.abs(yVal - zeroY));
      const fill =
        pt.emp_z >= 1.5
          ? 'var(--down)'
          : pt.emp_z >= 1.0
            ? 'var(--warn)'
            : pt.emp_z >= 0
              ? 'var(--muted)'
              : 'var(--up)';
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

  const resolvedIndex =
    activeIdx !== null && activeIdx >= 0 && activeIdx < visible.length
      ? activeIdx
      : visible.length - 1;
  const inspected: EmpSeriesPoint | undefined = visible[resolvedIndex];
  const activeBar = geometry?.bars[resolvedIndex];

  const handlePointerAt = (clientX: number, rect: DOMRect) => {
    if (visible.length === 0 || rect.width <= 0) return;
    const relX = ((clientX - rect.left) / rect.width) * VIEW_W;
    const plotW = VIEW_W - PAD.left - PAD.right;
    const ratio = Math.max(0, Math.min(1, (relX - PAD.left) / plotW));
    setActiveIdx(
      Math.min(visible.length - 1, Math.floor(ratio * visible.length)),
    );
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (visible.length === 0) return;
    if (e.key === 'ArrowLeft') {
      e.preventDefault();
      setActiveIdx(Math.max(0, resolvedIndex - 1));
    } else if (e.key === 'ArrowRight') {
      e.preventDefault();
      setActiveIdx(Math.min(visible.length - 1, resolvedIndex + 1));
    } else if (e.key === 'Home') {
      e.preventDefault();
      setActiveIdx(0);
    } else if (e.key === 'End') {
      e.preventDefault();
      setActiveIdx(visible.length - 1);
    }
  };

  return (
    <section aria-labelledby="emp-heading" className="rp-band">
      <div className="rp-band-head">
        <div>
          <p
            className="text-[11px] font-semibold tracking-[0.06em] uppercase"
            style={{ color: 'var(--muted)' }}
          >
            BI Currency Pressure (Historical Only)
          </p>
          <h2 id="emp-heading" className="rp-band-title mt-0.5">
            Has Bank Indonesia faced unusual currency defense pressure lately?
          </h2>
        </div>

        <div
          role="group"
          aria-label="Select history span"
          className="flex flex-wrap gap-1"
        >
          {EMP_RANGES.map((r) => {
            const active = range === r;
            return (
              <button
                key={r}
                type="button"
                aria-pressed={active}
                onClick={() => {
                  setActiveIdx(null);
                  setRange(r);
                }}
                className="min-h-[40px] min-w-[46px] cursor-pointer px-2.5 font-mono-num text-[12px] font-medium transition-colors"
                style={{
                  borderRadius: '4px',
                  backgroundColor: active ? 'var(--bg-subtle)' : 'transparent',
                  color: active ? 'var(--ink)' : 'var(--muted)',
                  border: active ? '1px solid var(--line)' : '1px solid transparent',
                }}
              >
                {r}
              </button>
            );
          })}
        </div>
      </div>

      {/* Honest historical-only disclosure strip */}
      <p
        role="note"
        className="mb-5 border-l-2 pl-3 text-[12.5px] leading-snug"
        style={{
          borderColor: 'var(--warn)',
          color: 'var(--ink-2)',
        }}
      >
        <strong style={{ color: 'var(--warn)' }}>Historical Context Only:</strong>{' '}
        This lagged monthly pressure index tracks past defense episodes and is{' '}
        <strong>not</strong> a next-month forecast. Out-of-sample crisis alerts
        scored {rankingScore.toFixed(3)} ranking accuracy (below a 0.500 coin
        flip) and were permanently removed.
      </p>

      {/* Hairline summary strip */}
      <div
        className="mb-5 grid grid-cols-2 gap-4 border-y py-4 sm:grid-cols-4"
        style={{ borderColor: 'var(--line-soft)' }}
      >
        <div>
          <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
            Latest lagged month
          </span>
          <p
            className="font-mono-num mt-0.5 text-[20px] font-bold"
            style={{ color: 'var(--ink)' }}
          >
            {formatShortDate(emp.latest_month)}
          </p>
          <span
            className="mt-1 inline-flex items-center gap-1.5 text-[11.5px] font-semibold"
            style={{ color: latestTier.text }}
          >
            <span
              className="h-1.5 w-1.5 rounded-full"
              style={{ backgroundColor: latestTier.dot }}
            />
            {emp.latest_regime} regime
          </span>
        </div>

        <div>
          <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
            Pressure score (z-score)
          </span>
          <p
            className="font-mono-num mt-0.5 text-[20px] font-bold"
            style={{
              color: emp.latest_emp_z >= 1.0 ? 'var(--warn)' : 'var(--ink)',
            }}
          >
            {formatSignedNumber(emp.latest_emp_z, 2)}
          </p>
          <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
            Above +1.0 = defense stress
          </span>
        </div>

        <div>
          <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
            Monthly Rupiah move
          </span>
          <p
            className={`font-mono-num mt-0.5 text-[20px] font-bold ${signClass(emp.latest_usdidr_mom_pct)}`}
          >
            {formatSignedPct(emp.latest_usdidr_mom_pct, 2)}
          </p>
          <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
            + = weaker Rp
          </span>
        </div>

        <div>
          <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
            Ex-gold FX reserves MoM
          </span>
          <p
            className={`font-mono-num mt-0.5 text-[20px] font-bold ${signClass(emp.latest_reserves_mom_pct)}`}
          >
            {formatSignedPct(emp.latest_reserves_mom_pct, 2)}
          </p>
          <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
            Negative = reserve draw
          </span>
        </div>
      </div>

      {/* Inspected month readout */}
      {inspected ? (
        <div
          aria-live="polite"
          className="mb-2 flex flex-wrap items-baseline gap-x-6 gap-y-1 text-[12px]"
          style={{ color: 'var(--muted)' }}
        >
          <span>
            Selected:{' '}
            <strong className="font-mono-num" style={{ color: 'var(--ink)' }}>
              {formatShortDate(inspected.month)}
            </strong>
          </span>
          <span>
            Score:{' '}
            <strong className="font-mono-num" style={{ color: 'var(--ink)' }}>
              {formatSignedNumber(inspected.emp_z, 2)} ({inspected.regime})
            </strong>
          </span>
          <span>
            Rupiah:{' '}
            <strong
              className={`font-mono-num ${signClass(inspected.usdidr_mom_pct)}`}
            >
              {formatSignedPct(inspected.usdidr_mom_pct, 2)}
            </strong>
          </span>
          <span>
            Reserves:{' '}
            <strong
              className={`font-mono-num ${signClass(inspected.reserves_mom_pct)}`}
            >
              {formatSignedPct(inspected.reserves_mom_pct, 2)}
            </strong>
          </span>
          <span className="ml-auto text-[11px]">
            Hover, touch, or use Left/Right arrows
          </span>
        </div>
      ) : null}

      {/* Monthly bar chart directly on open canvas */}
      {geometry && inspected ? (
        <div
          tabIndex={0}
          role="region"
          aria-label="Bank Indonesia monthly currency defense pressure history. Use left and right arrow keys to inspect each month."
          onKeyDown={handleKeyDown}
          onPointerLeave={(e) => {
            if (e.pointerType === 'mouse') {
              setActiveIdx(null);
            }
          }}
          onPointerDown={(e) =>
            handlePointerAt(e.clientX, e.currentTarget.getBoundingClientRect())
          }
          onPointerMove={(e) =>
            handlePointerAt(e.clientX, e.currentTarget.getBoundingClientRect())
          }
          className="w-full cursor-crosshair select-none focus-visible:outline-2"
          style={{ touchAction: 'pan-y' }}
        >
          <svg
            viewBox={`0 0 ${VIEW_W} ${VIEW_H}`}
            className="block h-auto w-full"
            role="img"
            aria-label={`${range} monthly Bank Indonesia currency pressure z-score bars with dashed +1.0 defense line`}
          >
            {geometry.yTicks.map((v) => (
              <g key={v}>
                <line
                  x1={PAD.left}
                  x2={VIEW_W - PAD.right}
                  y1={geometry.yFor(v)}
                  y2={geometry.yFor(v)}
                  stroke={v === 0 ? 'var(--muted)' : 'var(--line-soft)'}
                  strokeWidth={v === 0 ? 1 : 1}
                />
                <text
                  x={PAD.left - 8}
                  y={geometry.yFor(v) + 4}
                  textAnchor="end"
                  fill="var(--muted)"
                  fontSize={10.5}
                  fontFamily="var(--font-mono)"
                >
                  {v > 0 ? `+${v}` : `${v}`}
                </text>
              </g>
            ))}

            {/* Dashed +1.0 defense threshold line */}
            <line
              x1={PAD.left}
              x2={VIEW_W - PAD.right}
              y1={geometry.yFor(1.0)}
              y2={geometry.yFor(1.0)}
              stroke="var(--warn)"
              strokeWidth={1.25}
              strokeDasharray="5 4"
            />
            <text
              x={VIEW_W - PAD.right}
              y={geometry.yFor(1.0) - 5}
              textAnchor="end"
              fill="var(--warn)"
              fontSize={10.5}
              fontFamily="var(--font-mono)"
              fontWeight={600}
            >
              +1.0 defense line
            </text>

            {/* Active crosshair line */}
            {activeBar ? (
              <line
                x1={activeBar.cx}
                x2={activeBar.cx}
                y1={PAD.top}
                y2={VIEW_H - PAD.bottom}
                stroke="var(--ink)"
                strokeOpacity={0.28}
                strokeWidth={1}
              />
            ) : null}

            {geometry.bars.map((bar) => (
              <rect
                key={bar.pt.month}
                x={bar.cx - geometry.barW / 2}
                y={bar.top}
                width={geometry.barW}
                height={bar.height}
                fill={bar.fill}
                opacity={bar.idx === resolvedIndex ? 1 : 0.72}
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
                fill="var(--muted)"
                fontSize={10.5}
                fontFamily="var(--font-mono)"
              >
                {tick.label}
              </text>
            ))}
          </svg>
        </div>
      ) : null}
    </section>
  );
}

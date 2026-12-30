import { useMemo, useState, type KeyboardEvent, type PointerEvent } from 'react';
import {
  buildBandPolygonPath,
  buildPolylinePath,
  clamp,
  makeTicks,
} from '../lib/chartMath';
import {
  formatLevel,
  formatMonthYear,
  formatSignedPct,
  formatSpot,
  pctFromSpot,
  signClass,
} from '../lib/format';
import {
  extractReplayPoints,
  type AssetKey,
  type Live2026ReplayAsset,
} from '../types/snapshot';

interface HeroReplayChartProps {
  assetKey: AssetKey;
  replay: Live2026ReplayAsset;
  showMacro: boolean;
  width: number;
  height: number;
}

export function HeroReplayChart({
  assetKey,
  replay,
  showMacro,
  width,
  height,
}: HeroReplayChartProps) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const isNarrow = width < 560;
  const isIhsg = assetKey === 'ihsg';
  const assetName = isIhsg ? 'IHSG' : 'USD/IDR';
  const basisLabel = isIhsg ? 'worst 20-day dip' : 'close-to-close';

  // Explicit column-order guard via extractReplayPoints
  const points = useMemo(() => extractReplayPoints(replay), [replay]);
  const trendColor = replay.ytd_pct >= 0 ? 'var(--up)' : 'var(--down)';

  const padL = 8;
  const padT = 24;
  const padB = 30;
  const axisW = isNarrow ? 68 : 78;
  const plotW = Math.max(160, width - padL - axisW - 4);
  const plotH = Math.max(160, height - padT - padB);

  const xOf = (i: number) =>
    padL + (i / Math.max(1, points.length - 1)) * plotW;

  const bounds = useMemo(() => {
    let lo = Infinity;
    let hi = -Infinity;
    for (const pt of points) {
      const vals = [
        pt.price,
        pt.band1in10,
        pt.band1in20,
        showMacro ? pt.expMacroBand : null,
      ];
      for (const v of vals) {
        if (v !== null && Number.isFinite(v)) {
          if (v < lo) lo = v;
          if (v > hi) hi = v;
        }
      }
    }
    if (!Number.isFinite(lo) || !Number.isFinite(hi) || lo === hi) {
      lo = 0;
      hi = 100;
    }
    const pad = (hi - lo) * 0.06 || 1;
    return { yMin: lo - pad, yMax: hi + pad };
  }, [points, showMacro]);

  const yOf = (val: number) =>
    padT + ((bounds.yMax - val) / (bounds.yMax - bounds.yMin || 1)) * plotH;

  const yTicks = useMemo(
    () =>
      makeTicks(bounds.yMin, bounds.yMax, isNarrow ? 5 : 6).filter((t) => {
        const y =
          padT + ((bounds.yMax - t) / (bounds.yMax - bounds.yMin || 1)) * plotH;
        return y >= padT + 6 && y <= padT + plotH - 6;
      }),
    [bounds.yMax, bounds.yMin, isNarrow, plotH],
  );

  const bandPath = buildBandPolygonPath(
    points.map((pt, i) => ({ x: xOf(i), y: yOf(pt.price) })),
    points.map((pt, i) => ({ x: xOf(i), y: yOf(pt.band1in20) })),
  );
  const line1in10 = buildPolylinePath(
    points.map((pt, i) => ({ x: xOf(i), y: yOf(pt.band1in10) })),
  );
  const line1in20 = buildPolylinePath(
    points.map((pt, i) => ({ x: xOf(i), y: yOf(pt.band1in20) })),
  );
  const macroLine = showMacro
    ? buildPolylinePath(
        points.map((pt, i) => ({
          x: xOf(i),
          y: pt.expMacroBand !== null ? yOf(pt.expMacroBand) : null,
        })),
      )
    : '';
  const actualLine = buildPolylinePath(
    points.map((pt, i) => ({ x: xOf(i), y: yOf(pt.price) })),
  );

  const handlePointer = (e: PointerEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const idx = clamp(
      Math.round(((x - padL) / Math.max(1, plotW)) * (points.length - 1)),
      0,
      Math.max(0, points.length - 1),
    );
    setHoverIdx(idx);
  };

  const handleKeyDown = (e: KeyboardEvent<SVGSVGElement>) => {
    if (e.key === 'Escape') {
      setHoverIdx(null);
      return;
    }
    if (
      e.key !== 'ArrowLeft' &&
      e.key !== 'ArrowRight' &&
      e.key !== 'Home' &&
      e.key !== 'End'
    ) {
      return;
    }
    e.preventDefault();
    if (e.key === 'Home') setHoverIdx(0);
    else if (e.key === 'End') setHoverIdx(points.length - 1);
    else {
      const curr = hoverIdx ?? points.length - 1;
      setHoverIdx(
        clamp(curr + (e.key === 'ArrowRight' ? 1 : -1), 0, points.length - 1),
      );
    }
  };

  const inspected = hoverIdx !== null ? points[hoverIdx] : undefined;
  const cx = hoverIdx !== null ? xOf(hoverIdx) : null;
  const tooltipLeft =
    cx !== null && cx + 14 + 220 > width
      ? Math.max(8, cx - 228)
      : (cx ?? 0) + 14;

  const tickCount = isNarrow ? 3 : 6;
  const xTickIndices = Array.from({ length: tickCount + 1 }, (_, i) =>
    Math.floor((i / tickCount) * Math.max(0, points.length - 1)),
  );

  return (
    <div>
      <div className="mt-3">
        <h1
          className="text-[17px] font-semibold tracking-[-0.015em]"
          style={{ color: 'var(--ink)' }}
        >
          2026 Live Breach Replay - {assetName} (
          <span className={`font-mono-num ${signClass(replay.ytd_pct)}`}>
            {formatSignedPct(replay.ytd_pct)}
          </span>{' '}
          YTD)
        </h1>
        <div
          className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1 text-[12px]"
          style={{ color: 'var(--muted)' }}
        >
          <span className="inline-flex items-center gap-1.5">
            <i
              className="inline-block h-[2px] w-4"
              style={{ backgroundColor: trendColor }}
            />
            Actual 2026 close
          </span>
          <span className="inline-flex items-center gap-1.5">
            <i
              className="inline-block h-[9px] w-5 rounded-[2px] opacity-65"
              style={{ background: 'var(--accent-grad)' }}
            />
            Causal rolling 1-in-10 / 1-in-20 band
          </span>
          <span className="inline-flex items-center gap-1.5">
            <i
              className="inline-block h-2 w-2 rounded-full"
              style={{ backgroundColor: 'var(--down)' }}
            />
            Broke 1-in-20 ({replay.hit_1in20_pct.toFixed(1)}% vs 5.0% target)
          </span>
          <span style={{ color: 'var(--ink-2)' }}>
            Basis: <strong>{basisLabel}</strong>
          </span>
        </div>
      </div>

      {/* Compact inline hit-rate strip (flat hairlines, zero card soup) */}
      <div
        className="mt-3 grid grid-cols-2 gap-4 border-y py-2.5 text-[12.5px] sm:grid-cols-3"
        style={{ borderColor: 'var(--line-soft)' }}
      >
        <div>
          <span className="block text-[11px] uppercase" style={{ color: 'var(--muted)' }}>
            1-in-10 breach rate (target 10.0%)
          </span>
          <strong
            className="font-mono-num text-[16px] font-semibold"
            style={{
              color:
                replay.hit_1in10_pct > 15 ? 'var(--down)' : 'var(--ink)',
            }}
          >
            {replay.hit_1in10_pct.toFixed(1)}%
          </strong>
        </div>
        <div>
          <span className="block text-[11px] uppercase" style={{ color: 'var(--muted)' }}>
            1-in-20 breach rate (target 5.0%)
          </span>
          <strong
            className="font-mono-num text-[16px] font-semibold"
            style={{
              color: replay.hit_1in20_pct > 10 ? 'var(--down)' : 'var(--up)',
            }}
          >
            {replay.hit_1in20_pct.toFixed(1)}%
          </strong>
        </div>
        <div className="col-span-2 sm:col-span-1">
          <span className="block text-[11px] uppercase" style={{ color: 'var(--muted)' }}>
            Evaluated trading days
          </span>
          <strong
            className="font-mono-num text-[16px] font-semibold"
            style={{ color: 'var(--ink)' }}
          >
            {replay.n_eval} days ({basisLabel})
          </strong>
        </div>
      </div>

      <div className="relative mt-2 w-full" style={{ height: `${height - 46}px` }}>
        <svg
          width={width}
          height={height - 46}
          viewBox={`0 0 ${width} ${height - 46}`}
          role="img"
          tabIndex={0}
          aria-label={`2026 live breach replay for ${assetName} on ${basisLabel} basis. Use arrow keys to inspect daily points.`}
          className="block h-full w-full cursor-crosshair outline-none"
          style={{ touchAction: 'pan-y' }}
          onPointerMove={handlePointer}
          onPointerDown={handlePointer}
          onPointerLeave={() => setHoverIdx(null)}
          onKeyDown={handleKeyDown}
        >
          <defs>
            <linearGradient
              id={`rp-replay-grad-${assetKey}`}
              x1="0"
              y1="0"
              x2="1"
              y2="0"
            >
              <stop offset="0%" stopColor="var(--fan-start)" />
              <stop offset="100%" stopColor="var(--fan-end)" />
            </linearGradient>
          </defs>

          {yTicks.map((tick) => {
            const y = yOf(tick);
            return (
              <g key={tick}>
                <line
                  x1={padL}
                  y1={y}
                  x2={width - axisW}
                  y2={y}
                  stroke="var(--line-soft)"
                  strokeWidth={1}
                />
                <text
                  x={width - axisW + 8}
                  y={y + 4}
                  fill="var(--muted)"
                  fontSize={11}
                  fontFamily="var(--font-mono)"
                >
                  {formatLevel(assetKey, tick, true)}
                </text>
              </g>
            );
          })}

          {bandPath ? (
            <path
              d={bandPath}
              fill={`url(#rp-replay-grad-${assetKey})`}
              fillOpacity={0.16}
            />
          ) : null}
          {line1in10 ? (
            <path
              d={line1in10}
              fill="none"
              stroke="var(--fan-end)"
              strokeOpacity={0.62}
              strokeDasharray="3 3"
              strokeWidth={1.15}
            />
          ) : null}
          {line1in20 ? (
            <path
              d={line1in20}
              fill="none"
              stroke="var(--fan-start)"
              strokeOpacity={0.85}
              strokeWidth={1.35}
            />
          ) : null}
          {macroLine ? (
            <path
              d={macroLine}
              fill="none"
              stroke="var(--warn)"
              strokeDasharray="5 3"
              strokeWidth={1.35}
            />
          ) : null}
          {actualLine ? (
            <path
              d={actualLine}
              fill="none"
              stroke={trendColor}
              strokeWidth={2}
              strokeLinejoin="round"
            />
          ) : null}

          {points.map((pt, i) =>
            pt.breach1in20 === 1 ? (
              <circle
                key={pt.date}
                cx={xOf(i)}
                cy={yOf(pt.price)}
                r={2.8}
                fill="var(--down)"
              />
            ) : null,
          )}

          {xTickIndices.map((idx, i) => {
            const pt = points[idx];
            if (!pt) return null;
            return (
              <text
                key={`${pt.date}-${i}`}
                x={xOf(idx)}
                y={height - 46 - 8}
                textAnchor={
                  i === 0 ? 'start' : i === xTickIndices.length - 1 ? 'end' : 'middle'
                }
                fill="var(--muted)"
                fontSize={11}
                fontFamily="var(--font-mono)"
              >
                {formatMonthYear(pt.date)}
              </text>
            );
          })}

          <line
            x1={padL}
            y1={padT + plotH}
            x2={width - axisW}
            y2={padT + plotH}
            stroke="var(--line)"
            strokeWidth={1}
          />

          {inspected && cx !== null ? (
            <g pointerEvents="none">
              <line
                x1={cx}
                y1={padT}
                x2={cx}
                y2={padT + plotH}
                stroke="var(--muted)"
                strokeDasharray="3 3"
                strokeWidth={1}
              />
              <circle
                cx={cx}
                cy={yOf(inspected.price)}
                r={4}
                fill="var(--ink)"
                stroke="var(--bg)"
                strokeWidth={1.5}
              />
            </g>
          ) : null}
        </svg>

        {inspected ? (
          <div
            className="rp-tooltip"
            style={{
              left: `${Math.round(tooltipLeft)}px`,
              top: `${padT + 8}px`,
            }}
          >
            <div className="mb-1 font-semibold" style={{ color: 'var(--ink)' }}>
              {inspected.date}
            </div>
            <div className="flex justify-between gap-3">
              <span style={{ color: 'var(--muted)' }}>Actual</span>
              <strong className="font-mono-num">
                {formatSpot(assetKey, inspected.price)}
              </strong>
            </div>
            <div className="flex justify-between gap-3">
              <span style={{ color: 'var(--muted)' }}>1-in-10 band</span>
              <strong className="font-mono-num">
                {formatLevel(assetKey, inspected.band1in10, true)} (
                {formatSignedPct(pctFromSpot(inspected.band1in10, inspected.price))})
              </strong>
            </div>
            <div className="flex justify-between gap-3">
              <span style={{ color: 'var(--muted)' }}>1-in-20 band</span>
              <strong className="font-mono-num">
                {formatLevel(assetKey, inspected.band1in20, true)} (
                {formatSignedPct(pctFromSpot(inspected.band1in20, inspected.price))})
              </strong>
            </div>
            <div className="mt-1 flex justify-between gap-3 border-t pt-1" style={{ borderColor: 'var(--line-soft)' }}>
              <span style={{ color: 'var(--muted)' }}>Next 20d</span>
              <strong
                style={{
                  color:
                    inspected.breach1in20 === 1
                      ? 'var(--down)'
                      : inspected.breach1in10 === 1
                        ? 'var(--warn)'
                        : inspected.breach1in20 === null
                          ? 'var(--muted)'
                          : 'var(--up)',
                }}
              >
                {inspected.breach1in20 === 1
                  ? 'Broke 1-in-20'
                  : inspected.breach1in10 === 1
                    ? 'Broke 1-in-10'
                    : inspected.breach1in20 === null
                      ? 'Pending (<20d)'
                      : 'Held inside'}
              </strong>
            </div>
          </div>
        ) : null}
      </div>

      <p className="mt-2.5 text-[12.5px]" style={{ color: 'var(--muted)' }}>
        {isIhsg ? (
          <>
            Honest 2026 check ({replay.n_eval} days,{' '}
            <strong style={{ color: 'var(--ink)' }}>worst 20-day dip</strong>{' '}
            basis): during a {formatSignedPct(replay.ytd_pct)} selloff, the
            fast 1-in-10 floor broke {replay.hit_1in10_pct.toFixed(1)}% of the
            time (target 10.0%) and 1-in-20 broke{' '}
            {replay.hit_1in20_pct.toFixed(1)}% (target 5.0%). Trailing
            volatility bands underestimate prolonged, trending crashes.
          </>
        ) : (
          <>
            Honest 2026 check ({replay.n_eval} days,{' '}
            <strong style={{ color: 'var(--ink)' }}>close-to-close</strong>{' '}
            basis): during a {formatSignedPct(replay.ytd_pct)} Rupiah slide, the
            1-in-10 ceiling broke {replay.hit_1in10_pct.toFixed(1)}% (target
            10.0%) and 1-in-20 held closely at{' '}
            {replay.hit_1in20_pct.toFixed(1)}% (target 5.0%).
          </>
        )}
      </p>
    </div>
  );
}

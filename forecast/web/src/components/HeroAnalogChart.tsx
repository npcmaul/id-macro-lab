import { useMemo, useState, type KeyboardEvent, type PointerEvent } from 'react';
import { buildPolylinePath, clamp, makeTicks } from '../lib/chartMath';
import { formatSignedPct, signClass } from '../lib/format';
import type {
  AnalogKey,
  AssetKey,
  CrisisAnalogSet,
} from '../types/snapshot';

interface HeroAnalogChartProps {
  assetKey: AssetKey;
  analogs: CrisisAnalogSet;
  width: number;
  height: number;
}

interface EpisodeStyle {
  key: AnalogKey;
  color: string;
  width: number;
  dash: string;
}

export function HeroAnalogChart({
  assetKey,
  analogs,
  width,
  height,
}: HeroAnalogChartProps) {
  const [visible, setVisible] = useState<Record<AnalogKey, boolean>>({
    gfc_2008: true,
    taper_2013: true,
    covid_2020: true,
    curr_2026: true,
  });
  const [hoverDay, setHoverDay] = useState<number | null>(null);

  const isNarrow = width < 560;
  const isIhsg = assetKey === 'ihsg';
  const assetName = isIhsg ? 'IHSG' : 'USD/IDR';

  const episodes: EpisodeStyle[] = [
    {
      key: 'gfc_2008',
      color: 'var(--analog-2008)',
      width: 1.6,
      dash: '4 3',
    },
    {
      key: 'taper_2013',
      color: 'var(--analog-2013)',
      width: 1.6,
      dash: '4 3',
    },
    {
      key: 'covid_2020',
      color: 'var(--analog-2020)',
      width: 1.8,
      dash: '',
    },
    {
      key: 'curr_2026',
      color: isIhsg ? 'var(--down)' : 'var(--up)',
      width: 2.6,
      dash: '',
    },
  ];

  const activeEpisodes = episodes.filter((ep) => visible[ep.key]);

  const toggleEpisode = (key: AnalogKey) => {
    setVisible((prev) => {
      const nextCount =
        Object.entries(prev).filter(([k, v]) => (k === key ? !v : v)).length;
      if (nextCount === 0) return prev;
      return { ...prev, [key]: !prev[key] };
    });
  };

  const padL = 8;
  const padT = 24;
  const padB = 30;
  const axisW = isNarrow ? 50 : 60;
  const plotW = Math.max(160, width - padL - axisW - 4);
  const plotH = Math.max(160, height - padT - padB);
  const maxDays = 365;

  const bounds = useMemo(() => {
    let lo = 100;
    let hi = 100;
    for (const ep of activeEpisodes) {
      for (const [day, val] of analogs[ep.key].points) {
        if (day <= maxDays) {
          if (val < lo) lo = val;
          if (val > hi) hi = val;
        }
      }
    }
    const pad = (hi - lo) * 0.08 || 5;
    return { yMin: lo - pad, yMax: hi + pad };
  }, [activeEpisodes, analogs]);

  const xOf = (day: number) =>
    padL + (clamp(day, 0, maxDays) / maxDays) * plotW;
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

  const sampleAtDay = (key: AnalogKey, day: number) => {
    const pts = analogs[key].points;
    let best = pts[0];
    let bestDist = Infinity;
    for (const pt of pts) {
      if (pt[0] > maxDays) continue;
      const d = Math.abs(pt[0] - day);
      if (d < bestDist) {
        bestDist = d;
        best = pt;
      }
    }
    return best;
  };

  const handlePointer = (e: PointerEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const day = clamp(
      Math.round(((x - padL) / Math.max(1, plotW)) * maxDays),
      0,
      maxDays,
    );
    setHoverDay(day);
  };

  const handleKeyDown = (e: KeyboardEvent<SVGSVGElement>) => {
    if (e.key === 'Escape') {
      setHoverDay(null);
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
    if (e.key === 'Home') setHoverDay(0);
    else if (e.key === 'End') setHoverDay(maxDays);
    else {
      const curr = hoverDay ?? 180;
      setHoverDay(clamp(curr + (e.key === 'ArrowRight' ? 10 : -10), 0, maxDays));
    }
  };

  const cx = hoverDay !== null ? xOf(hoverDay) : null;
  const tooltipLeft =
    cx !== null && cx + 14 + 210 > width
      ? Math.max(8, cx - 218)
      : (cx ?? 0) + 14;

  const curr = analogs.curr_2026;

  return (
    <div>
      <div className="mt-3">
        <h1
          className="text-[17px] font-semibold tracking-[-0.015em]"
          style={{ color: 'var(--ink)' }}
        >
          Crisis Analog Replay - {assetName} (Indexed {isIhsg ? 'Peak' : 'Low'}{' '}
          = 100)
        </h1>

        <div
          className="mt-2 flex flex-wrap gap-2"
          role="group"
          aria-label="Toggle crisis episodes"
        >
          {episodes.map((ep) => {
            const item = analogs[ep.key];
            const on = visible[ep.key];
            return (
              <button
                key={ep.key}
                type="button"
                aria-pressed={on}
                onClick={() => toggleEpisode(ep.key)}
                className="rp-toggle-chip inline-flex items-center gap-1.5"
              >
                <i
                  className="inline-block h-[3px] w-3.5"
                  style={{
                    backgroundColor: ep.color,
                    opacity: on ? 1 : 0.3,
                  }}
                />
                <span>{item.label}</span>
                <span className={`font-mono-num ${signClass(item.pct_move)}`}>
                  {formatSignedPct(item.pct_move)}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="relative mt-2 w-full" style={{ height: `${height - 16}px` }}>
        <svg
          width={width}
          height={height - 16}
          viewBox={`0 0 ${width} ${height - 16}`}
          role="img"
          tabIndex={0}
          aria-label={`Normalized crisis analog comparison for ${assetName} anchored at 100 over asset-own trading days.`}
          className="block h-full w-full cursor-crosshair outline-none"
          style={{ touchAction: 'pan-y' }}
          onPointerMove={handlePointer}
          onPointerDown={handlePointer}
          onPointerLeave={() => setHoverDay(null)}
          onKeyDown={handleKeyDown}
        >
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
                  {tick.toFixed(0)}
                </text>
              </g>
            );
          })}

          <line
            x1={padL}
            y1={yOf(100)}
            x2={width - axisW}
            y2={yOf(100)}
            stroke="var(--line)"
            strokeDasharray="3 3"
            strokeWidth={1.2}
          />

          {activeEpisodes.map((ep) => {
            const pts = analogs[ep.key].points.filter(([d]) => d <= maxDays);
            if (pts.length === 0) return null;
            const path = buildPolylinePath(
              pts.map(([d, v]) => ({ x: xOf(d), y: yOf(v) })),
            );
            const last = pts[pts.length - 1];
            return (
              <g key={ep.key}>
                <path
                  d={path}
                  fill="none"
                  stroke={ep.color}
                  strokeWidth={ep.width}
                  strokeDasharray={ep.dash || undefined}
                  strokeLinejoin="round"
                />
                {last ? (
                  <circle
                    cx={xOf(last[0])}
                    cy={yOf(last[1])}
                    r={ep.key === 'curr_2026' ? 4.5 : 3}
                    fill={ep.color}
                  />
                ) : null}
              </g>
            );
          })}

          {[0, 90, 180, 270, 365].map((day, idx, arr) => (
            <text
              key={day}
              x={xOf(day)}
              y={height - 16 - 8}
              textAnchor={
                idx === 0 ? 'start' : idx === arr.length - 1 ? 'end' : 'middle'
              }
              fill="var(--muted)"
              fontSize={11}
              fontFamily="var(--font-mono)"
            >
              {day === 0 ? (isIhsg ? 'Peak' : 'Low') : `+${day}d`}
            </text>
          ))}

          <line
            x1={padL}
            y1={padT + plotH}
            x2={width - axisW}
            y2={padT + plotH}
            stroke="var(--line)"
            strokeWidth={1}
          />

          {hoverDay !== null && cx !== null ? (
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
              {activeEpisodes.map((ep) => {
                const pt = sampleAtDay(ep.key, hoverDay);
                if (!pt) return null;
                return (
                  <circle
                    key={ep.key}
                    cx={xOf(pt[0])}
                    cy={yOf(pt[1])}
                    r={3.5}
                    fill={ep.color}
                    stroke="var(--bg)"
                    strokeWidth={1.2}
                  />
                );
              })}
            </g>
          ) : null}
        </svg>

        {hoverDay !== null ? (
          <div
            className="rp-tooltip"
            style={{
              left: `${Math.round(tooltipLeft)}px`,
              top: `${padT + 8}px`,
            }}
          >
            <div className="mb-1 font-semibold" style={{ color: 'var(--ink)' }}>
              Trading day +{hoverDay}
            </div>
            {activeEpisodes.map((ep) => {
              const item = analogs[ep.key];
              const pt = sampleAtDay(ep.key, hoverDay);
              if (!pt) return null;
              const delta = pt[1] - 100;
              return (
                <div key={ep.key} className="flex justify-between gap-3">
                  <span style={{ color: ep.color }}>{item.label}</span>
                  <strong className={`font-mono-num ${signClass(delta)}`}>
                    {pt[1].toFixed(1)} ({formatSignedPct(delta)})
                  </strong>
                </div>
              );
            })}
          </div>
        ) : null}
      </div>

      <p className="mt-2.5 text-[12.5px]" style={{ color: 'var(--muted)' }}>
        <strong style={{ color: 'var(--warn)' }}>Hindsight anchor note:</strong>{' '}
        the 2026 Current baseline ({curr.anchor_date} to {curr.extreme_date},{' '}
        {formatSignedPct(curr.pct_move)}) uses the Q1 extreme chosen in
        hindsight for fair episode comparison, not a real-time signal. Horizontal
        axis counts each asset&apos;s own trading days from episode{' '}
        {isIhsg ? 'peak' : 'trough'}.
      </p>
    </div>
  );
}

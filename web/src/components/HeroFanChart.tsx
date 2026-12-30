import { useMemo, useState, type KeyboardEvent, type PointerEvent } from 'react';
import {
  buildBandPolygonPath,
  buildPolylinePath,
  clamp,
  FAN_RANGE_DAYS,
  makeTicks,
  type FanRange,
} from '../lib/chartMath';
import {
  formatDayMonth,
  formatLevel,
  formatLevelPrecise,
  formatMonthYear,
  formatSignedPct,
  formatSpot,
  pctFromSpot,
  signClass,
} from '../lib/format';
import {
  extractSeriesPoints,
  type AssetKey,
  type AssetRiskSummary,
  type ForwardFanStep,
  type TerminalDistributionBin,
} from '../types/snapshot';

interface HeroFanChartProps {
  assetKey: AssetKey;
  asset: AssetRiskSummary;
  range: FanRange;
  showStructural: boolean;
  showMacro: boolean;
  width: number;
  height: number;
}

type InspectState =
  | { kind: 'hist'; index: number }
  | { kind: 'fan'; step: number }
  | { kind: 'bin'; index: number }
  | null;

export function HeroFanChart({
  assetKey,
  asset,
  range,
  showStructural,
  showMacro,
  width,
  height,
}: HeroFanChartProps) {
  const [inspect, setInspect] = useState<InspectState>(null);

  const isNarrow = width < 560;
  const assetName = assetKey === 'ihsg' ? 'IHSG' : 'USD/IDR';
  const isIhsg = assetKey === 'ihsg';

  const hist = useMemo(() => {
    const all = extractSeriesPoints(asset.series);
    return all.slice(-FAN_RANGE_DAYS[range]);
  }, [asset.series, range]);

  const fan = asset.forward_fan;
  const bins = asset.terminal_distribution.bins;
  const f20: ForwardFanStep | undefined = fan[fan.length - 1];
  const firstHist = hist[0];
  const lastHist = hist[hist.length - 1];
  const periodPct =
    firstHist && lastHist ? pctFromSpot(lastHist.level, firstHist.level) : 0;

  const padL = 8;
  const padT = 28;
  const padB = 30;
  const axisW = isNarrow ? 74 : 88;
  const distW = isNarrow ? 42 : 88;
  const plotR = Math.max(padL + 160, width - axisW - distW - 10);
  const plotW = plotR - padL;
  const histEndX = padL + plotW * (isNarrow ? 0.52 : 0.61);
  const fanStartX = histEndX;
  const fanEndX = plotR;
  const distX0 = plotR + 8;
  const plotH = Math.max(160, height - padT - padB);

  const nHist = hist.length;
  const nFan = Math.max(1, fan.length - 1);

  const xHist = (i: number) =>
    nHist <= 1 ? histEndX : padL + (i / (nHist - 1)) * (histEndX - padL);
  const xFan = (step: number) => fanStartX + (step / nFan) * (fanEndX - fanStartX);

  const bounds = useMemo(() => {
    let lo = Infinity;
    let hi = -Infinity;
    for (const pt of hist) {
      if (pt.level < lo) lo = pt.level;
      if (pt.level > hi) hi = pt.level;
    }
    for (const step of fan) {
      if (step.p05 < lo) lo = step.p05;
      if (step.p95 > hi) hi = step.p95;
    }
    if (isIhsg) {
      lo = Math.min(lo, asset.band_1in20_20d_level);
    } else {
      hi = Math.max(hi, asset.band_1in20_20d_level);
    }
    if (showStructural) {
      lo = Math.min(lo, asset.band_1in10_har_level);
      hi = Math.max(hi, asset.band_1in10_har_level);
    }
    if (showMacro) {
      lo = Math.min(lo, asset.exp_macro_level);
      hi = Math.max(hi, asset.exp_macro_level);
    }
    const firstBin = bins[0];
    const lastBin = bins[bins.length - 1];
    if (firstBin) lo = Math.min(lo, firstBin.low);
    if (lastBin) hi = Math.max(hi, lastBin.high);
    if (!Number.isFinite(lo) || !Number.isFinite(hi) || lo === hi) {
      lo = asset.spot * 0.95;
      hi = asset.spot * 1.05;
    }
    const pad = (hi - lo) * 0.08 || 1;
    return { yMin: lo - pad, yMax: hi + pad };
  }, [asset, bins, fan, hist, isIhsg, showMacro, showStructural]);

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

  const histLine = buildPolylinePath(
    hist.map((pt, i) => ({ x: xHist(i), y: yOf(pt.level) })),
  );
  const histArea =
    hist.length > 0
      ? `${histLine} L${xHist(nHist - 1).toFixed(1)},${(padT + plotH).toFixed(1)} L${xHist(0).toFixed(1)},${(padT + plotH).toFixed(1)} Z`
      : '';

  const band90 = buildBandPolygonPath(
    fan.map((s) => ({ x: xFan(s.step), y: yOf(s.p95) })),
    fan.map((s) => ({ x: xFan(s.step), y: yOf(s.p05) })),
  );
  const band80 = buildBandPolygonPath(
    fan.map((s) => ({ x: xFan(s.step), y: yOf(s.p90) })),
    fan.map((s) => ({ x: xFan(s.step), y: yOf(s.p10) })),
  );
  const band50 = buildBandPolygonPath(
    fan.map((s) => ({ x: xFan(s.step), y: yOf(s.p75) })),
    fan.map((s) => ({ x: xFan(s.step), y: yOf(s.p25) })),
  );
  const medianPath = buildPolylinePath(
    fan.map((s) => ({ x: xFan(s.step), y: yOf(s.p50) })),
  );
  const adverseEdgePath = buildPolylinePath(
    fan.map((s) => ({
      x: xFan(s.step),
      y: yOf(isIhsg ? s.p05 : s.p95),
    })),
  );

  const maxBinProb = Math.max(...bins.map((b) => b.prob_pct), 1);

  const pillH = 18;
  const rawPills = [
    {
      key: 'spot',
      label: isNarrow
        ? formatLevel(assetKey, asset.spot, true)
        : `Now ${formatLevel(assetKey, asset.spot, true)}`,
      y: clamp(yOf(asset.spot), padT + pillH / 2, padT + plotH - pillH / 2),
      bg: 'var(--ink)',
      fg: 'var(--bg)',
    },
    ...(f20
      ? [
          {
            key: 'med',
            label: `Med ${formatLevel(assetKey, f20.p50, true)}`,
            y: clamp(yOf(f20.p50), padT + pillH / 2, padT + plotH - pillH / 2),
            bg: 'var(--fan-start)',
            fg: '#ffffff',
          },
        ]
      : []),
    {
      key: 'b20',
      label: `1/20 ${formatLevel(assetKey, asset.band_1in20_20d_level, true)}`,
      y: clamp(
        yOf(asset.band_1in20_20d_level),
        padT + pillH / 2,
        padT + plotH - pillH / 2,
      ),
      bg: 'var(--down)',
      fg: '#ffffff',
    },
  ].sort((a, b) => a.y - b.y);

  for (let i = 1; i < rawPills.length; i += 1) {
    const prev = rawPills[i - 1];
    const curr = rawPills[i];
    if (prev && curr && curr.y - prev.y < pillH + 2) {
      const shift = (pillH + 2 - (curr.y - prev.y)) / 2;
      prev.y = clamp(prev.y - shift, padT + pillH / 2, padT + plotH - pillH / 2);
      curr.y = clamp(curr.y + shift, padT + pillH / 2, padT + plotH - pillH / 2);
    }
  }

  const trendColor = periodPct >= 0 ? 'var(--up)' : 'var(--down)';
  const firstBin = bins[0];
  const lastBin = bins[bins.length - 1];
  const edgeLoY = firstBin ? yOf(firstBin.low) : padT + plotH;
  const edgeHiY = lastBin ? yOf(lastBin.high) : padT;

  const handlePointer = (e: PointerEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    if (x >= distX0 - 2 && x <= distX0 + distW && y >= padT && y <= padT + plotH) {
      let bestIdx = 0;
      let bestDist = Infinity;
      bins.forEach((b, idx) => {
        const d = Math.abs(yOf(b.mid) - y);
        if (d < bestDist) {
          bestDist = d;
          bestIdx = idx;
        }
      });
      setInspect({ kind: 'bin', index: bestIdx });
      return;
    }

    if (x < padL || x > fanEndX + 10) {
      setInspect(null);
      return;
    }
    if (x <= histEndX) {
      const idx = clamp(
        Math.round(((x - padL) / Math.max(1, histEndX - padL)) * (nHist - 1)),
        0,
        Math.max(0, nHist - 1),
      );
      setInspect({ kind: 'hist', index: idx });
    } else {
      const step = clamp(
        Math.round(((x - fanStartX) / Math.max(1, fanEndX - fanStartX)) * nFan),
        1,
        nFan,
      );
      setInspect({ kind: 'fan', step });
    }
  };

  const handleKeyDown = (e: KeyboardEvent<SVGSVGElement>) => {
    if (e.key === 'Escape') {
      setInspect(null);
      return;
    }
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight' && e.key !== 'Home' && e.key !== 'End') {
      return;
    }
    e.preventDefault();
    const totalPositions = nHist + nFan;
    if (e.key === 'Home') {
      setInspect({ kind: 'hist', index: 0 });
      return;
    }
    if (e.key === 'End') {
      setInspect({ kind: 'fan', step: nFan });
      return;
    }
    const currPos =
      inspect === null
        ? nHist - 1
        : inspect.kind === 'hist'
          ? inspect.index
          : inspect.kind === 'fan'
            ? nHist - 1 + inspect.step
            : totalPositions - 1;
    const nextPos = clamp(
      currPos + (e.key === 'ArrowRight' ? 1 : -1),
      0,
      totalPositions - 1,
    );
    if (nextPos < nHist) {
      setInspect({ kind: 'hist', index: nextPos });
    } else {
      setInspect({ kind: 'fan', step: nextPos - (nHist - 1) });
    }
  };

  const inspectedHist =
    inspect?.kind === 'hist' ? hist[inspect.index] : undefined;
  const inspectedFan =
    inspect?.kind === 'fan' ? fan[inspect.step] : undefined;
  const inspectedBin: TerminalDistributionBin | undefined =
    inspect?.kind === 'bin' ? bins[inspect.index] : undefined;

  const crosshairX =
    inspect?.kind === 'hist' && inspectedHist
      ? xHist(inspect.index)
      : inspectedFan
        ? xFan(inspectedFan.step)
        : null;
  const crosshairY = inspectedHist
    ? yOf(inspectedHist.level)
    : inspectedFan
      ? yOf(inspectedFan.p50)
      : null;

  const tooltipLeft = (() => {
    if (inspect?.kind === 'bin') {
      return Math.max(8, distX0 - 220);
    }
    if (crosshairX === null) return 8;
    return crosshairX + 14 + 220 > width
      ? Math.max(8, crosshairX - 228)
      : crosshairX + 14;
  })();

  const xAxisY = height - 8;

  return (
    <div>
      <div className="mt-3">
        <h1
          className="text-[17px] font-semibold tracking-[-0.015em]"
          style={{ color: 'var(--ink)' }}
        >
          {assetName} ({range}:{' '}
          <span className={`font-mono-num ${signClass(periodPct)}`}>
            {formatSignedPct(periodPct)}
          </span>
          ) -&gt; next 20 trading days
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
            Actual close ({periodPct >= 0 ? 'uptrend' : 'downtrend'})
          </span>
          <span className="inline-flex items-center gap-1.5">
            <i
              className="inline-block h-[9px] w-5 rounded-[2px] opacity-65"
              style={{ background: 'var(--accent-grad)' }}
            />
            90% / 80% / 50% close fan
          </span>
          <span className="inline-flex items-center gap-1.5">
            <i
              className="inline-block h-0 w-4 border-t-2 border-dashed"
              style={{ borderColor: 'var(--median)' }}
            />
            Median path
          </span>
          {showStructural ? (
            <span className="inline-flex items-center gap-1.5">
              <i
                className="inline-block h-0 w-4 border-t border-dashed"
                style={{ borderColor: 'var(--muted)' }}
              />
              Structural band (1-in-10)
            </span>
          ) : null}
          {showMacro ? (
            <span
              className="inline-flex items-center gap-1.5"
              style={{ color: 'var(--warn)' }}
            >
              <i
                className="inline-block h-[2px] w-4"
                style={{ backgroundColor: 'var(--warn)' }}
              />
              Macro test (unproven)
            </span>
          ) : null}
        </div>
      </div>

      <div
        className="relative mt-2 w-full"
        style={{ height: `${height}px` }}
      >
        <svg
          width={width}
          height={height}
          viewBox={`0 0 ${width} ${height}`}
          role="img"
          tabIndex={0}
          aria-label={`${assetName} ${range} history and 20-day forward close probability fan. Use left and right arrow keys to inspect values.`}
          className="block h-full w-full cursor-crosshair outline-none"
          style={{ touchAction: 'pan-y' }}
          onPointerMove={handlePointer}
          onPointerDown={handlePointer}
          onPointerLeave={() => setInspect(null)}
          onKeyDown={handleKeyDown}
        >
          <defs>
            <linearGradient id={`rp-fan-grad-${assetKey}`} x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="var(--fan-start)" />
              <stop offset="100%" stopColor="var(--fan-end)" />
            </linearGradient>
            <linearGradient id={`rp-hist-grad-${assetKey}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={trendColor} stopOpacity="0.13" />
              <stop offset="100%" stopColor={trendColor} stopOpacity="0" />
            </linearGradient>
          </defs>

          <rect
            x={fanStartX}
            y={padT}
            width={Math.max(0, distX0 + distW - fanStartX)}
            height={plotH}
            fill="var(--zone)"
          />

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

          <text
            x={padL}
            y={16}
            fill="var(--muted)"
            fontSize={10.5}
            fontWeight={600}
            letterSpacing="0.06em"
          >
            PAST {range}
          </text>
          <text
            x={fanStartX + 8}
            y={16}
            fill="var(--ink)"
            fontSize={10.5}
            fontWeight={600}
            letterSpacing="0.06em"
          >
            NEXT 20 TRADING DAYS
          </text>
          {!isNarrow ? (
            <text
              x={distX0 + distW / 2}
              y={16}
              textAnchor="middle"
              fill="var(--muted)"
              fontSize={10}
              fontWeight={600}
              letterSpacing="0.05em"
            >
              ODDS (16 BINS)
            </text>
          ) : null}

          {histArea ? (
            <path d={histArea} fill={`url(#rp-hist-grad-${assetKey})`} />
          ) : null}
          {histLine ? (
            <path
              d={histLine}
              fill="none"
              stroke={trendColor}
              strokeWidth={2}
              strokeLinejoin="round"
              strokeLinecap="round"
            />
          ) : null}

          {band90 ? (
            <path
              d={band90}
              fill={`url(#rp-fan-grad-${assetKey})`}
              fillOpacity={0.16}
            />
          ) : null}
          {band80 ? (
            <path
              d={band80}
              fill={`url(#rp-fan-grad-${assetKey})`}
              fillOpacity={0.22}
            />
          ) : null}
          {band50 ? (
            <path
              d={band50}
              fill={`url(#rp-fan-grad-${assetKey})`}
              fillOpacity={0.34}
            />
          ) : null}

          {adverseEdgePath ? (
            <path
              d={adverseEdgePath}
              fill="none"
              stroke="var(--down)"
              strokeOpacity={0.85}
              strokeWidth={1.4}
            />
          ) : null}

          {medianPath ? (
            <path
              d={medianPath}
              fill="none"
              stroke="var(--median)"
              strokeWidth={2}
              strokeDasharray="5 4"
            />
          ) : null}

          {showStructural ? (
            <g>
              <line
                x1={fanStartX}
                y1={yOf(asset.band_1in10_har_level)}
                x2={fanEndX}
                y2={yOf(asset.band_1in10_har_level)}
                stroke="var(--muted)"
                strokeDasharray="4 3"
                strokeWidth={1.2}
              />
              {!isNarrow ? (
                <text
                  x={fanEndX - 4}
                  y={
                    isIhsg
                      ? yOf(asset.band_1in10_har_level) + 13
                      : yOf(asset.band_1in10_har_level) - 5
                  }
                  textAnchor="end"
                  fill="var(--muted)"
                  fontSize={10}
                >
                  Structural 1/10 (
                  {formatLevel(assetKey, asset.band_1in10_har_level, true)})
                </text>
              ) : null}
            </g>
          ) : null}

          {showMacro ? (
            <g>
              <line
                x1={fanStartX}
                y1={yOf(asset.exp_macro_level)}
                x2={distX0}
                y2={yOf(asset.exp_macro_level)}
                stroke="var(--warn)"
                strokeDasharray="6 3"
                strokeWidth={1.5}
              />
              {!isNarrow ? (
                <text
                  x={fanStartX + 6}
                  y={yOf(asset.exp_macro_level) - 5}
                  fill="var(--warn)"
                  fontSize={10.5}
                  fontWeight={600}
                >
                  Macro test (
                  {isIhsg ? '60d floor' : '20d ceiling'}:{' '}
                  {formatLevel(assetKey, asset.exp_macro_level, true)})
                </text>
              ) : null}
            </g>
          ) : null}

          {/* Explicit horizontal worst 20-day dip floor for IHSG */}
          {isIhsg ? (
            <g>
              <line
                x1={fanStartX}
                y1={yOf(asset.band_1in20_20d_level)}
                x2={distX0}
                y2={yOf(asset.band_1in20_20d_level)}
                stroke="var(--down)"
                strokeOpacity={0.78}
                strokeDasharray="3 3"
                strokeWidth={1.25}
              />
              {!isNarrow ? (
                <text
                  x={fanStartX + 6}
                  y={yOf(asset.band_1in20_20d_level) - 5}
                  fill="var(--down)"
                  fontSize={10}
                  fontWeight={500}
                >
                  Worst 20d dip floor 1/20 (
                  {formatLevelPrecise(assetKey, asset.band_1in20_20d_level, true)}
                  )
                </text>
              ) : null}
            </g>
          ) : null}

          {/* 16-bin terminal density histogram */}
          {bins.map((b, idx) => {
            const yt = yOf(b.high);
            const yb = yOf(b.low);
            const bh = Math.max(2, yb - yt - 1.2);
            const bw = Math.max(2, (b.prob_pct / maxBinProb) * (distW - 6));
            const isTail = f20
              ? isIhsg
                ? b.mid <= f20.p10
                : b.mid >= f20.p90
              : false;
            const isEdge = idx === 0 || idx === bins.length - 1;
            const isHovered = inspect?.kind === 'bin' && inspect.index === idx;
            return (
              <rect
                key={`${b.low}-${b.high}`}
                x={distX0}
                y={yt + 0.6}
                width={bw}
                height={bh}
                rx={1.5}
                fill={isTail ? 'var(--down)' : `url(#rp-fan-grad-${assetKey})`}
                fillOpacity={isHovered ? 1 : isTail ? 0.8 : 0.66}
                stroke={isEdge ? 'var(--muted)' : isHovered ? 'var(--ink)' : 'none'}
                strokeDasharray={isEdge ? '2 2' : undefined}
                strokeWidth={isEdge || isHovered ? 1 : 0}
              />
            );
          })}
          {!isNarrow && firstBin && lastBin ? (
            <>
              <text
                x={distX0 + 2}
                y={Math.min(padT + plotH - 2, edgeLoY + 11)}
                fill="var(--muted)"
                fontSize={9}
                fontFamily="var(--font-mono)"
              >
                &lt;= {formatLevel(assetKey, firstBin.low, true)}
              </text>
              <text
                x={distX0 + 2}
                y={Math.max(padT + 9, edgeHiY - 4)}
                fill="var(--muted)"
                fontSize={9}
                fontFamily="var(--font-mono)"
              >
                &gt;= {formatLevel(assetKey, lastBin.high, true)}
              </text>
            </>
          ) : null}

          <line
            x1={distX0}
            y1={padT}
            x2={distX0}
            y2={padT + plotH}
            stroke="var(--line)"
            strokeWidth={1}
          />
          <line
            x1={fanStartX}
            y1={padT}
            x2={fanStartX}
            y2={padT + plotH}
            stroke="var(--line)"
            strokeDasharray="4 3"
            strokeWidth={1}
          />

          <circle
            cx={fanStartX}
            cy={yOf(asset.spot)}
            r={4.5}
            fill="var(--ink)"
            stroke="var(--bg)"
            strokeWidth={2}
          />
          {f20 ? (
            <circle
              cx={fanEndX}
              cy={yOf(f20.p50)}
              r={3.5}
              fill="var(--median)"
              stroke="var(--bg)"
              strokeWidth={1.5}
            />
          ) : null}

          {/* Collision-free right-axis pills */}
          {rawPills.map((p) => (
            <g key={p.key}>
              <rect
                x={width - axisW + 3}
                y={p.y - pillH / 2}
                width={Math.max(66, axisW - 6)}
                height={pillH}
                rx={3}
                fill={p.bg}
              />
              <text
                x={width - axisW + 8}
                y={p.y + 3.5}
                fill={p.fg}
                fontSize={10}
                fontWeight={600}
                fontFamily="var(--font-mono)"
              >
                {p.label}
              </text>
            </g>
          ))}

          {/* X-axis */}
          {isNarrow ? (
            firstHist ? (
              <text
                x={padL}
                y={xAxisY}
                fill="var(--muted)"
                fontSize={10.5}
                fontFamily="var(--font-mono)"
              >
                {formatMonthYear(firstHist.date)}
              </text>
            ) : null
          ) : (
            [0, 1, 2, 3].map((i) => {
              const idx = Math.floor((i / 4) * Math.max(0, nHist - 1));
              const pt = hist[idx];
              if (!pt) return null;
              return (
                <text
                  key={pt.date}
                  x={xHist(idx)}
                  y={xAxisY}
                  textAnchor={i === 0 ? 'start' : 'middle'}
                  fill="var(--muted)"
                  fontSize={11}
                  fontFamily="var(--font-mono)"
                >
                  {formatMonthYear(pt.date)}
                </text>
              );
            })
          )}
          <text
            x={fanStartX}
            y={xAxisY}
            textAnchor="middle"
            fill="var(--ink)"
            fontSize={11}
            fontWeight={600}
          >
            Today
          </text>
          {(isNarrow ? [20] : [5, 10, 15, 20]).map((step) => (
            <text
              key={step}
              x={xFan(step)}
              y={xAxisY}
              textAnchor={step === 20 ? 'end' : 'middle'}
              fill="var(--muted)"
              fontSize={11}
              fontFamily="var(--font-mono)"
            >
              +{step}d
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

          {crosshairX !== null && crosshairY !== null ? (
            <g pointerEvents="none">
              <line
                x1={crosshairX}
                y1={padT}
                x2={crosshairX}
                y2={padT + plotH}
                stroke="var(--muted)"
                strokeDasharray="3 3"
                strokeWidth={1}
              />
              <circle
                cx={crosshairX}
                cy={crosshairY}
                r={4}
                fill="var(--ink)"
                stroke="var(--bg)"
                strokeWidth={1.5}
              />
            </g>
          ) : null}
        </svg>

        {inspectedHist || inspectedFan || inspectedBin ? (
          <div
            className="rp-tooltip"
            style={{
              left: `${Math.round(tooltipLeft)}px`,
              top: `${padT + 10}px`,
            }}
          >
            {inspectedHist ? (
              <>
                <div
                  className="mb-1 font-semibold"
                  style={{ color: 'var(--ink)' }}
                >
                  {formatDayMonth(inspectedHist.date)} (actual close)
                </div>
                <div className="flex justify-between gap-3">
                  <span style={{ color: 'var(--muted)' }}>Close</span>
                  <strong className="font-mono-num">
                    {formatSpot(assetKey, inspectedHist.level)}
                  </strong>
                </div>
                <div className="flex justify-between gap-3">
                  <span style={{ color: 'var(--muted)' }}>Move to today</span>
                  <strong
                    className={`font-mono-num ${signClass(pctFromSpot(asset.spot, inspectedHist.level))}`}
                  >
                    {formatSignedPct(pctFromSpot(asset.spot, inspectedHist.level))}
                  </strong>
                </div>
              </>
            ) : null}

            {inspectedFan ? (
              <>
                <div
                  className="mb-1 font-semibold"
                  style={{ color: 'var(--ink)' }}
                >
                  +{inspectedFan.step}d trading day ({formatDayMonth(inspectedFan.date)})
                </div>
                <div className="flex justify-between gap-3">
                  <span style={{ color: 'var(--muted)' }}>p95 high</span>
                  <strong className="font-mono-num">
                    {formatLevel(assetKey, inspectedFan.p95, true)} (
                    {formatSignedPct(pctFromSpot(inspectedFan.p95, asset.spot))})
                  </strong>
                </div>
                <div className="flex justify-between gap-3">
                  <span style={{ color: 'var(--muted)' }}>50% range</span>
                  <strong className="font-mono-num">
                    {formatLevel(assetKey, inspectedFan.p25, true)} -{' '}
                    {formatLevel(assetKey, inspectedFan.p75, true)}
                  </strong>
                </div>
                <div className="flex justify-between gap-3">
                  <span style={{ color: 'var(--muted)' }}>Median (p50)</span>
                  <strong className="font-mono-num">
                    {formatLevel(assetKey, inspectedFan.p50, true)} (
                    {formatSignedPct(pctFromSpot(inspectedFan.p50, asset.spot))})
                  </strong>
                </div>
                <div className="flex justify-between gap-3">
                  <span style={{ color: 'var(--muted)' }}>p05 low</span>
                  <strong className="font-mono-num">
                    {formatLevel(assetKey, inspectedFan.p05, true)} (
                    {formatSignedPct(pctFromSpot(inspectedFan.p05, asset.spot))})
                  </strong>
                </div>
              </>
            ) : null}

            {inspectedBin && inspect?.kind === 'bin' ? (
              <>
                <div
                  className="mb-1 font-semibold"
                  style={{ color: 'var(--ink)' }}
                >
                  {inspect.index === 0
                    ? `<= ${formatLevel(assetKey, inspectedBin.low, true)} (open tail)`
                    : inspect.index === bins.length - 1
                      ? `>= ${formatLevel(assetKey, inspectedBin.high, true)} (open tail)`
                      : `${formatLevel(assetKey, inspectedBin.low, true)} - ${formatLevel(assetKey, inspectedBin.high, true)}`}
                </div>
                <div className="flex justify-between gap-3">
                  <span style={{ color: 'var(--muted)' }}>Day-20 odds</span>
                  <strong className="font-mono-num">
                    {inspectedBin.prob_pct.toFixed(2)}%
                  </strong>
                </div>
                <div className="flex justify-between gap-3">
                  <span style={{ color: 'var(--muted)' }}>vs spot</span>
                  <strong
                    className={`font-mono-num ${signClass(pctFromSpot(inspectedBin.mid, asset.spot))}`}
                  >
                    {formatSignedPct(pctFromSpot(inspectedBin.mid, asset.spot))}
                  </strong>
                </div>
              </>
            ) : null}
          </div>
        ) : null}
      </div>

      <p className="mt-2.5 text-[12.5px]" style={{ color: 'var(--muted)' }}>
        {isIhsg && f20 ? (
          <>
            <strong style={{ color: 'var(--ink)' }}>
              Two different risk floors:
            </strong>{' '}
            the 20-day terminal close fan puts the 1-in-20 closing level at{' '}
            <span className="font-mono-num" style={{ color: 'var(--ink)' }}>
              {formatLevelPrecise(assetKey, f20.p05, true)}
            </span>{' '}
            ({formatSignedPct(pctFromSpot(f20.p05, asset.spot))}), while the
            horizontal worst 20-day dip floor (1-in-20) sits lower at{' '}
            <span className="font-mono-num" style={{ color: 'var(--down)' }}>
              {formatLevelPrecise(assetKey, asset.band_1in20_20d_level, true)}
            </span>{' '}
            ({formatSignedPct(pctFromSpot(asset.band_1in20_20d_level, asset.spot))})
            because intra-month selloffs can dip below day 20 before bouncing.
          </>
        ) : f20 ? (
          <>
            Higher USD/IDR means a weaker Rupiah and higher local cost for USD
            bills. The red outer edge shows the 1-in-20 day-20 close at{' '}
            <span className="font-mono-num" style={{ color: 'var(--down)' }}>
              {formatLevelPrecise(assetKey, f20.p95)}
            </span>{' '}
            ({formatSignedPct(pctFromSpot(f20.p95, asset.spot))}). Outer histogram
            bins are open-ended (&lt;= lowest / &gt;= highest bin).
          </>
        ) : null}
      </p>
    </div>
  );
}

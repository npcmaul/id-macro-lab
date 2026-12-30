import { ChevronDown } from 'lucide-react';
import {
  formatPct,
  formatSignedNumber,
  formatSignedPct,
  formatSignedPp,
  plainBaselineName,
  plainKilledReason,
  plainModelStatusLabel,
  signClass,
  technicalBaselineName,
  technicalCandidateName,
} from '../lib/format';
import type {
  DataFreshness,
  FxMacroOverlay,
  KilledClaim,
  Live2026Replay,
  ProofLedger,
} from '../types/snapshot';

interface TrackRecordViewProps {
  proof: ProofLedger;
  killedClaims: KilledClaim[];
  freshness: DataFreshness;
  replay: Live2026Replay;
  fxOverlay?: FxMacroOverlay;
}

const DOT_W = 860;
const DOT_H = 192;
const DOT_PAD = { top: 26, right: 28, bottom: 28, left: 162 };

function killedSkillDisplay(claim: KilledClaim): {
  value: number | null;
  suffix: string;
} {
  if (claim.cand_skill_vs_b1_pct !== undefined) {
    return { value: claim.cand_skill_vs_b1_pct, suffix: 'vs flat avg' };
  }
  if (claim.cand_skill_vs_bl_pct !== undefined) {
    return { value: claim.cand_skill_vs_bl_pct, suffix: 'vs vol base' };
  }
  return { value: null, suffix: '' };
}

export function TrackRecordView({
  proof,
  killedClaims,
  freshness,
  replay,
  fxOverlay,
}: TrackRecordViewProps) {
  const experimentalCount = proof.models.filter(
    (m) => m.s13_status === 'PROVISIONAL_PASS',
  ).length;
  const monitorModels = proof.models.filter(
    (m) => m.s13_status === 'DEMOTE_TO_MONITOR',
  );
  const monitorCount = monitorModels.length;
  const monitor20dCount = monitorModels.filter((m) =>
    m.task_key.endsWith('_20d') || m.task_key.includes('_20d_'),
  ).length;
  const monitor60dCount = monitorModels.filter((m) =>
    m.task_key.endsWith('_60d') || m.task_key.includes('_60d_'),
  ).length;
  const significantCount = proof.models.filter((m) => m.dm_p_lt_005).length;

  const fxQ95 = proof.models.find((m) => m.task_key === 'fx_q95_20d');
  const fxQ90 = proof.models.find((m) => m.task_key === 'fx_q90_20d');
  const fxQ9060d = proof.models.find((m) => m.task_key === 'fx_q90_60d');
  const ihsgQ05 = proof.models.find((m) => m.task_key === 'ihsg_q05_20d');
  const ihsgQ10 = proof.models.find((m) => m.task_key === 'ihsg_q10_20d');
  const empKilled = killedClaims.find(
    (c) => c.task_key === 'emp_prob_next_gt_q85',
  );

  const plotted20dSkills = [fxQ90, fxQ95, ihsgQ05, ihsgQ10]
    .map((m) => m?.bl_skill_vs_b1_pct)
    .filter((v): v is number => v !== undefined && Number.isFinite(v));
  const minPlottedSkill = plotted20dSkills.length > 0 ? Math.min(...plotted20dSkills) : 7.3;
  const maxPlottedSkill = plotted20dSkills.length > 0 ? Math.max(...plotted20dSkills) : 12.2;
  const fxQ9060dSkillText =
    fxQ9060d !== undefined
      ? formatSignedPct(fxQ9060d.bl_skill_vs_b1_pct, 2)
      : 'n/a';

  const calRows = [
    {
      label: '5% target (1-in-20)',
      target: 5,
      points: [
        {
          id: 'fx-oos-5',
          name: 'USD/IDR 2005-2025',
          value: fxQ95?.bl_observed_tail_pct ?? 5.19,
          color: 'var(--ink)',
          shape: 'circle' as const,
          dy: -14,
          anchor: 'start' as const,
          dx: 9,
        },
        {
          id: 'fx-26-5',
          name: 'USD/IDR 2026 live',
          value: replay.usd_idr.hit_1in20_pct,
          color: 'var(--muted)',
          shape: 'diamond' as const,
          dy: 0,
          anchor: 'end' as const,
          dx: -9,
        },
        {
          id: 'ihsg-oos-5',
          name: 'IHSG 2005-2025',
          value: ihsgQ05?.bl_observed_tail_pct ?? 4.61,
          color: 'var(--up)',
          shape: 'circle' as const,
          dy: 14,
          anchor: 'start' as const,
          dx: 9,
        },
        {
          id: 'ihsg-26-5',
          name: 'IHSG 2026 live (dip)',
          value: replay.ihsg.hit_1in20_pct,
          color: 'var(--down)',
          shape: 'diamond' as const,
          dy: 0,
          anchor: 'end' as const,
          dx: -9,
        },
      ],
    },
    {
      label: '10% target (1-in-10)',
      target: 10,
      points: [
        {
          id: 'fx-oos-10',
          name: 'USD/IDR 2005-2025',
          value: fxQ90?.bl_observed_tail_pct ?? 8.53,
          color: 'var(--ink)',
          shape: 'circle' as const,
          dy: -13,
          anchor: 'end' as const,
          dx: -9,
        },
        {
          id: 'ihsg-oos-10',
          name: 'IHSG 2005-2025',
          value: ihsgQ10?.bl_observed_tail_pct ?? 10.24,
          color: 'var(--up)',
          shape: 'circle' as const,
          dy: 13,
          anchor: 'start' as const,
          dx: 9,
        },
        {
          id: 'fx-26-10',
          name: 'USD/IDR 2026 live',
          value: replay.usd_idr.hit_1in10_pct,
          color: 'var(--muted)',
          shape: 'diamond' as const,
          dy: 0,
          anchor: 'start' as const,
          dx: 9,
        },
        {
          id: 'ihsg-26-10',
          name: 'IHSG 2026 live (dip)',
          value: replay.ihsg.hit_1in10_pct,
          color: 'var(--down)',
          shape: 'diamond' as const,
          dy: 0,
          anchor: 'end' as const,
          dx: -9,
        },
      ],
    },
  ];

  const allPlottedValues = calRows.flatMap((row) =>
    row.points.map((pt) => pt.value),
  );
  const maxDotVal = allPlottedValues.length > 0 ? Math.max(...allPlottedValues) : 40;
  const maxCalX = Math.max(40, Math.ceil(maxDotVal / 5) * 5);
  const plotW = DOT_W - DOT_PAD.left - DOT_PAD.right;
  const xFor = (pct: number) =>
    DOT_PAD.left + (Math.max(0, Math.min(maxCalX, pct)) / maxCalX) * plotW;
  const xTicks = Array.from({ length: Math.floor(maxCalX / 5) + 1 }, (_, i) => i * 5);

  return (
    <section aria-labelledby="track-record-heading" className="rp-band">
      <div className="rp-band-head">
        <div>
          <p
            className="text-[11px] font-semibold tracking-[0.06em] uppercase"
            style={{ color: 'var(--muted)' }}
          >
            Accountability Ledger &amp; BS-Detector
          </p>
          <h2 id="track-record-heading" className="rp-band-title mt-0.5">
            Why should I trust these risk bands - and what failed?
          </h2>
        </div>
        <p className="rp-band-sub">
          Strict walk-forward test through {proof.max_oos_date} vs live 2026
          replay.
        </p>
      </div>

      {/* 4-column hairline summary strip */}
      <div
        className="mb-6 grid grid-cols-2 gap-4 border-y py-4 sm:grid-cols-4"
        style={{ borderColor: 'var(--line-soft)' }}
      >
        <div>
          <p
            className="font-mono-num text-[28px] leading-none font-bold"
            style={{ color: 'var(--ink)' }}
          >
            {significantCount}
          </p>
          <p className="mt-1.5 text-[12px] font-semibold" style={{ color: 'var(--ink)' }}>
            Macro models at p &lt; 0.05
          </p>
          <p className="mt-0.5 text-[11.5px]" style={{ color: 'var(--muted)' }}>
            Zero beat volatility bands with statistical significance.
          </p>
        </div>

        <div>
          <p
            className="font-mono-num text-[28px] leading-none font-bold"
            style={{ color: 'var(--warn)' }}
          >
            {experimentalCount}
          </p>
          <p className="mt-1.5 text-[12px] font-semibold" style={{ color: 'var(--ink)' }}>
            Experimental overlays
          </p>
          <p className="mt-0.5 text-[11.5px]" style={{ color: 'var(--muted)' }}>
            Kept OFF by default with amber disclosure.
          </p>
        </div>

        <div>
          <p
            className="font-mono-num text-[28px] leading-none font-bold"
            style={{ color: 'var(--up)' }}
          >
            {monitorCount}
          </p>
          <p className="mt-1.5 text-[12px] font-semibold" style={{ color: 'var(--ink)' }}>
            Proven volatility monitors
          </p>
          <p className="mt-0.5 text-[11.5px]" style={{ color: 'var(--muted)' }}>
            {monitor20dCount} 20d monitors + {monitor60dCount} 60d reference; 4
            plotted bands {formatSignedPct(minPlottedSkill, 1)} to{' '}
            {formatSignedPct(maxPlottedSkill, 1)}.
          </p>
        </div>

        <div>
          <p
            className="font-mono-num text-[28px] leading-none font-bold"
            style={{ color: 'var(--down)' }}
          >
            {killedClaims.length}
          </p>
          <p className="mt-1.5 text-[12px] font-semibold" style={{ color: 'var(--ink)' }}>
            Killed forecast claims
          </p>
          <p className="mt-0.5 text-[11.5px]" style={{ color: 'var(--muted)' }}>
            Permanently banned from every forecast screen.
          </p>
        </div>
      </div>

      {/* Expected-vs-Actual Calibration Dot Plot */}
      <div className="mb-8">
        <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="text-[14px] font-bold" style={{ color: 'var(--ink)' }}>
            Expected vs Actual Tail Breach Rates (2005-2025 vs 2026 Live)
          </h3>
          <div
            className="flex flex-wrap gap-x-4 gap-y-1 text-[11.5px]"
            style={{ color: 'var(--muted)' }}
          >
            <span className="inline-flex items-center gap-1.5">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: 'var(--ink)' }}
              />
              USD/IDR 2005-2025
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: 'var(--up)' }}
              />
              IHSG 2005-2025
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span
                className="h-2 w-2 rotate-45"
                style={{ backgroundColor: 'var(--muted)' }}
              />
              USD/IDR 2026 live (close)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span
                className="h-2 w-2 rotate-45"
                style={{ backgroundColor: 'var(--down)' }}
              />
              IHSG 2026 live (intra-20d dip)
            </span>
          </div>
        </div>

        <div className="w-full overflow-x-auto">
          <svg
            viewBox={`0 0 ${DOT_W} ${DOT_H}`}
            className="block h-auto w-full min-w-[540px]"
            role="img"
            aria-label="Calibration dot plot comparing 5 percent and 10 percent targets against 2005-2025 out-of-sample hit rates and 2026 live replay hit rates"
          >
            {xTicks.map((t) => (
              <g key={t}>
                <line
                  x1={xFor(t)}
                  x2={xFor(t)}
                  y1={DOT_PAD.top - 4}
                  y2={DOT_H - DOT_PAD.bottom}
                  stroke="var(--line-soft)"
                  strokeWidth={1}
                />
                <text
                  x={xFor(t)}
                  y={DOT_H - 8}
                  textAnchor="middle"
                  fill="var(--muted)"
                  fontSize={10.5}
                  fontFamily="var(--font-mono)"
                >
                  {t}%
                </text>
              </g>
            ))}

            {calRows.map((row, rowIdx) => {
              const cy = rowIdx === 0 ? 64 : 130;
              return (
                <g key={row.label}>
                  <text
                    x={0}
                    y={cy + 4}
                    fill="var(--ink)"
                    fontSize={12}
                    fontWeight={600}
                  >
                    {row.label}
                  </text>
                  <line
                    x1={DOT_PAD.left}
                    x2={DOT_W - DOT_PAD.right}
                    y1={cy}
                    y2={cy}
                    stroke="var(--line)"
                    strokeWidth={1}
                  />
                  {/* Target dashed line */}
                  <line
                    x1={xFor(row.target)}
                    x2={xFor(row.target)}
                    y1={cy - 24}
                    y2={cy + 24}
                    stroke="var(--ink)"
                    strokeWidth={1.25}
                    strokeDasharray="3 3"
                    strokeOpacity={0.65}
                  />
                  <text
                    x={xFor(row.target)}
                    y={cy - 29}
                    textAnchor="middle"
                    fill="var(--muted)"
                    fontSize={9.5}
                    fontFamily="var(--font-mono)"
                  >
                    target {row.target}%
                  </text>

                  {row.points.map((pt) => {
                    const px = xFor(pt.value);
                    const py = cy + pt.dy;
                    return (
                      <g key={pt.id}>
                        <title>
                          {pt.name}: {pt.value.toFixed(1)}%
                        </title>
                        {pt.shape === 'circle' ? (
                          <circle
                            cx={px}
                            cy={py}
                            r={5}
                            fill={pt.color}
                            stroke="var(--bg)"
                            strokeWidth={1.5}
                          />
                        ) : (
                          <polygon
                            points={`${px},${py - 5.5} ${px + 5.5},${py} ${px},${py + 5.5} ${px - 5.5},${py}`}
                            fill={pt.color}
                            stroke="var(--bg)"
                            strokeWidth={1.2}
                          />
                        )}
                        <text
                          x={px + pt.dx}
                          y={py + 3.5}
                          textAnchor={pt.anchor}
                          fill={pt.color}
                          fontSize={10}
                          fontFamily="var(--font-mono)"
                          fontWeight={600}
                        >
                          {pt.value.toFixed(1)}%
                        </text>
                      </g>
                    );
                  })}
                </g>
              );
            })}
          </svg>
        </div>

        <p
          className="mt-2 border-l-2 pl-3 text-[12px] leading-snug"
          style={{ borderColor: 'var(--line)', color: 'var(--muted)' }}
        >
          Why IHSG 2026 live replay ({replay.ihsg.hit_1in20_pct.toFixed(1)}% /{' '}
          {replay.ihsg.hit_1in10_pct.toFixed(1)}%) sits above target: it tests
          the worst intra-20-day drawdown floor during a{' '}
          {formatSignedPct(replay.ihsg.ytd_pct, 1)} selloff, whereas USD/IDR (
          {replay.usd_idr.hit_1in20_pct.toFixed(1)}% /{' '}
          {replay.usd_idr.hit_1in10_pct.toFixed(1)}%) tests close-to-close moves.
        </p>
      </div>

      {/* 2005-2025 Out-of-Sample Calibration Ledger */}
      <div className="mb-8">
        <h3 className="mb-2 text-[14px] font-bold" style={{ color: 'var(--ink)' }}>
          2005-2025 Surviving Risk Monitors &amp; Overlays
        </h3>
        {/* Mobile (< md) stacked hairline rows for immediate readability without swiping */}
        <div
          className="divide-y md:hidden"
          style={{ borderColor: 'var(--line-soft)' }}
        >
          {proof.models.map((model) => {
            const isExp = model.s13_status === 'PROVISIONAL_PASS';
            const calibrationText =
              model.nominal_tail_rate_pct !== undefined &&
              model.bl_observed_tail_pct !== undefined
                ? `${formatPct(model.bl_observed_tail_pct, 1)} vs ${formatPct(model.nominal_tail_rate_pct, 1)}`
                : model.base_rate_pct !== undefined
                  ? `${formatPct(model.base_rate_pct, 1)} event rate`
                  : '-';
            const decisionNote = isExp
              ? `Not p < 0.05 (${formatSignedPct(model.cand_skill_vs_bl_pct, 2)} vs vol)`
              : model.task_key === 'fx_q90_60d'
                ? '60d reference only (not plotted on 20d fan)'
                : `${plainBaselineName(model.best_baseline)} preferred`;

            return (
              <article
                key={model.task_key}
                className="space-y-1.5 py-3"
                style={{ borderColor: 'var(--line-soft)' }}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <p className="text-[13px] font-semibold" style={{ color: 'var(--ink)' }}>
                    {model.plain_name}
                  </p>
                  <span
                    className="inline-block rounded-full px-2 py-0.5 text-[10.5px] font-semibold whitespace-nowrap"
                    style={{
                      backgroundColor: isExp ? 'var(--warn-bg)' : 'var(--up-bg)',
                      color: isExp ? 'var(--warn)' : 'var(--up)',
                    }}
                  >
                    {plainModelStatusLabel(model)}
                  </span>
                </div>
                <div className="flex flex-wrap gap-x-4 gap-y-1 text-[12px]">
                  <span>
                    <span style={{ color: 'var(--muted)' }}>Edge: </span>
                    <span
                      className={`font-mono-num font-semibold ${signClass(model.bl_skill_vs_b1_pct)}`}
                    >
                      {formatSignedPct(model.bl_skill_vs_b1_pct, 2)}
                    </span>
                  </span>
                  <span>
                    <span style={{ color: 'var(--muted)' }}>Observed: </span>
                    <span className="font-mono-num" style={{ color: 'var(--ink)' }}>
                      {calibrationText}
                    </span>
                  </span>
                  <span>
                    <span style={{ color: 'var(--muted)' }}>Samples: </span>
                    <span className="font-mono-num" style={{ color: 'var(--ink-2)' }}>
                      {model.n_oos.toLocaleString('en-US')}
                    </span>
                  </span>
                </div>
                <p className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
                  {decisionNote}
                </p>
              </article>
            );
          })}
        </div>

        {/* Desktop (>= md) multi-column hairline table */}
        <div className="hidden overflow-x-auto md:block">
          <table className="rp-ledger min-w-[660px]">
            <thead>
              <tr>
                <th>Risk Measure</th>
                <th>Role in App</th>
                <th className="rp-num">Samples</th>
                <th className="rp-num">Edge vs Flat Avg</th>
                <th>Observed vs Target</th>
                <th>Decision Note</th>
              </tr>
            </thead>
            <tbody>
              {proof.models.map((model) => {
                const isExp = model.s13_status === 'PROVISIONAL_PASS';
                const calibrationText =
                  model.nominal_tail_rate_pct !== undefined &&
                  model.bl_observed_tail_pct !== undefined
                    ? `${formatPct(model.bl_observed_tail_pct, 1)} vs ${formatPct(model.nominal_tail_rate_pct, 1)}`
                    : model.base_rate_pct !== undefined
                      ? `${formatPct(model.base_rate_pct, 1)} event rate`
                      : '-';

                return (
                  <tr key={model.task_key}>
                    <td className="font-medium" style={{ color: 'var(--ink)' }}>
                      {model.plain_name}
                    </td>
                    <td>
                      <span
                        className="inline-block rounded-full px-2 py-0.5 text-[11px] font-semibold whitespace-nowrap"
                        style={{
                          backgroundColor: isExp ? 'var(--warn-bg)' : 'var(--up-bg)',
                          color: isExp ? 'var(--warn)' : 'var(--up)',
                        }}
                      >
                        {plainModelStatusLabel(model)}
                      </span>
                    </td>
                    <td className="rp-num">{model.n_oos.toLocaleString('en-US')}</td>
                    <td className={`rp-num font-semibold ${signClass(model.bl_skill_vs_b1_pct)}`}>
                      {formatSignedPct(model.bl_skill_vs_b1_pct, 2)}
                    </td>
                    <td className="font-mono-num whitespace-nowrap">
                      {calibrationText}
                    </td>
                    <td style={{ color: 'var(--muted)' }}>
                      {isExp
                        ? `Not p < 0.05 (${formatSignedPct(model.cand_skill_vs_bl_pct, 2)} vs vol)`
                        : model.task_key === 'fx_q90_60d'
                          ? '60d reference only (not plotted on 20d fan)'
                          : `${plainBaselineName(model.best_baseline)} preferred`}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* What Failed Our Backtest (Killed Claims) */}
      <div className="mb-6">
        <h3
          className="mb-1 text-[13px] font-bold tracking-[0.04em] uppercase"
          style={{ color: 'var(--down)' }}
        >
          What Failed Our Backtest ({killedClaims.length} Permanently Killed)
        </h3>
        <p className="mb-3 text-[12px]" style={{ color: 'var(--muted)' }}>
          These {killedClaims.length} forecast targets failed out-of-sample
          checks and are permanently excluded from all forecast views.
        </p>

        {/* Mobile (< md) stacked hairline rows */}
        <div
          className="divide-y md:hidden"
          style={{ borderColor: 'var(--line-soft)' }}
        >
          {killedClaims.map((claim) => {
            const skill = killedSkillDisplay(claim);
            return (
              <article
                key={claim.task_key}
                className="space-y-1 py-3"
                style={{ borderColor: 'var(--line-soft)' }}
              >
                <p className="text-[13px] font-semibold" style={{ color: 'var(--ink)' }}>
                  {claim.plain_name}
                </p>
                <div className="flex flex-wrap gap-x-4 gap-y-0.5 text-[12px]">
                  <span>
                    <span style={{ color: 'var(--muted)' }}>OOS skill: </span>
                    <span
                      className={`font-mono-num font-semibold ${
                        skill.value !== null ? signClass(skill.value) : ''
                      }`}
                    >
                      {skill.value !== null
                        ? `${formatSignedPct(skill.value, 2)} ${skill.suffix}`
                        : '-'}
                    </span>
                  </span>
                  <span>
                    <span style={{ color: 'var(--muted)' }}>Samples: </span>
                    <span className="font-mono-num" style={{ color: 'var(--ink-2)' }}>
                      {claim.n_oos.toLocaleString('en-US')}
                    </span>
                  </span>
                </div>
                <p className="text-[12px] leading-snug" style={{ color: 'var(--muted)' }}>
                  {plainKilledReason(claim)}
                </p>
              </article>
            );
          })}
        </div>

        {/* Desktop (>= md) multi-column hairline table */}
        <div className="hidden overflow-x-auto md:block">
          <table className="rp-ledger min-w-[600px]">
            <thead>
              <tr>
                <th>Excluded Forecast</th>
                <th className="rp-num">Samples</th>
                <th className="rp-num">OOS Skill</th>
                <th>Why It Failed</th>
              </tr>
            </thead>
            <tbody>
              {killedClaims.map((claim) => {
                const skill = killedSkillDisplay(claim);
                return (
                  <tr key={claim.task_key}>
                    <td className="font-medium" style={{ color: 'var(--ink)' }}>
                      {claim.plain_name}
                    </td>
                    <td className="rp-num">{claim.n_oos.toLocaleString('en-US')}</td>
                    <td
                      className={`rp-num font-semibold ${
                        skill.value !== null ? signClass(skill.value) : ''
                      }`}
                    >
                      {skill.value !== null ? (
                        <>
                          {formatSignedPct(skill.value, 2)}{' '}
                          <span
                            className="text-[10.5px] font-normal"
                            style={{ color: 'var(--muted)' }}
                          >
                            {skill.suffix}
                          </span>
                        </>
                      ) : (
                        '-'
                      )}
                    </td>
                    <td style={{ color: 'var(--muted)' }}>
                      {plainKilledReason(claim)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Collapsed-by-default native <details> Methodology & Audit Details */}
      <details
        className="rp-methodology border-t pt-2"
        style={{ borderColor: 'var(--line)' }}
      >
        <summary className="flex min-h-[48px] cursor-pointer list-none items-center justify-between gap-3 py-2 text-left">
          <div>
            <span className="text-[13.5px] font-semibold" style={{ color: 'var(--ink)' }}>
              Methodology &amp; Audit Details
            </span>
            <span className="mt-0.5 block text-[12px]" style={{ color: 'var(--muted)' }}>
              Technical model identifiers, statistical tests, and upstream data
              provenance (collapsed by default).
            </span>
          </div>
          <ChevronDown
            className="rp-details-chevron h-4 w-4 shrink-0 transition-transform duration-150"
            aria-hidden="true"
            style={{ color: 'var(--muted)' }}
          />
        </summary>

        <div
          className="mt-2 space-y-4 border-t pt-4 text-[12px] leading-relaxed"
          style={{ borderColor: 'var(--line-soft)', color: 'var(--muted)' }}
        >
          <p>
            Expanding embargoed walk-forward evaluation through{' '}
            <span className="font-mono-num">{proof.eval_cutoff}</span> using
            Pinball Loss for quantile bands and Brier Skill Score plus AUROC for
            tail event probabilities. Mechanical scoreboard before significance
            adjudication:{' '}
            <span className="font-mono-num">
              PASS={proof.counts_primary_13.PASS}
            </span>
            ,{' '}
            <span className="font-mono-num">
              DEMOTE_TO_MONITOR={proof.counts_primary_13.DEMOTE_TO_MONITOR}
            </span>
            ,{' '}
            <span className="font-mono-num">
              KILL={proof.counts_primary_13.KILL}
            </span>
            . Because zero candidates cleared Newey-West Diebold-Mariano p &lt;
            0.05 (|t| &gt;= 1.96), both surviving macro overlays stay
            experimental and OFF by default.
          </p>

          <p>
            <strong>Plotted 20-day bands vs downgraded 60-day monitor:</strong>{' '}
            The {formatSignedPct(minPlottedSkill, 1)} to{' '}
            {formatSignedPct(maxPlottedSkill, 1)} volatility edge refers strictly
            to the 4 plotted 20-day tail bands (
            <span className="font-mono-num">fx_q90_20d</span>,{' '}
            <span className="font-mono-num">fx_q95_20d</span>,{' '}
            <span className="font-mono-num">ihsg_q05_20d</span>,{' '}
            <span className="font-mono-num">ihsg_q10_20d</span> driven by
            FHS-EWMA and HAR-RV baselines). The fragile 60-day monitor{' '}
            <span className="font-mono-num">fx_q90_60d</span> (
            {fxQ9060dSkillText} baseline skill, not plotted) is tracked
            separately in the ledger above.
            Bank Indonesia EMP historical context enforces{' '}
            <span className="font-mono-num">is_forecast === false</span> (next-month
            crisis alert scored AUROC{' '}
            <span className="font-mono-num">
              {(empKilled?.cand_auroc ?? 0.458).toFixed(3)}
            </span>{' '}
            and was killed).
            {fxOverlay ? (
              <>
                {' '}
                FX experimental overlay delta vs FHS-EWMA:{' '}
                <span className="font-mono-num">
                  {formatSignedPp(fxOverlay.diff_vs_baseline_pp, 2)}
                </span>
                .
              </>
            ) : null}
          </p>

          <div className="overflow-x-auto">
            <table className="rp-ledger min-w-[640px] font-mono-num text-[11px]">
              <thead>
                <tr>
                  <th>Task Key</th>
                  <th>Baseline</th>
                  <th>Candidate</th>
                  <th className="rp-num">Cand vs BL</th>
                  <th className="rp-num">DM_NW t</th>
                  <th>AUROC / Cov Err</th>
                </tr>
              </thead>
              <tbody>
                {proof.models.map((m) => (
                  <tr key={m.task_key}>
                    <td>{m.task_key}</td>
                    <td>{technicalBaselineName(m.best_baseline)}</td>
                    <td>{technicalCandidateName(m.best_candidate)}</td>
                    <td className={`rp-num ${signClass(m.cand_skill_vs_bl_pct)}`}>
                      {formatSignedPct(m.cand_skill_vs_bl_pct, 2)}
                    </td>
                    <td className="rp-num">
                      {m.dm_nw_t !== null ? formatSignedNumber(m.dm_nw_t, 2) : '-'}
                    </td>
                    <td>
                      {m.bl_auroc !== undefined
                        ? `AUROC ${m.bl_auroc.toFixed(3)} / ${m.cand_auroc?.toFixed(3) ?? '-'}`
                        : `Cov err ${m.bl_coverage_error_pp?.toFixed(2) ?? '-'} pp`}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <ul className="list-disc space-y-1 pl-4">
            <li>
              USD/IDR daily spot: {freshness.sources.usdidr_d.source} (
              {freshness.sources.usdidr_d.series}, latest{' '}
              {freshness.sources.usdidr_d.latest_date}).
            </li>
            <li>
              IHSG daily close: {freshness.sources.ihsg_d.source} (
              {freshness.sources.ihsg_d.series}, latest{' '}
              {freshness.sources.ihsg_d.latest_date}).
            </li>
            <li>
              US close feeds (VIX, US 10Y, EIDO) are joined strictly prior to
              Jakarta trading dates to prevent cross-timezone lookahead.
            </li>
            <li>
              Upstream monthly Indonesia CPI ({freshness.sources.id_cpi_m.series}
              ) ended {freshness.sources.id_cpi_m.latest_date} at FRED and is
              excluded from live vital signs rather than fabricated.
            </li>
          </ul>
        </div>
      </details>
    </section>
  );
}

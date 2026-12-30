import { ChevronDown, ShieldCheck, XCircle } from 'lucide-react';
import { useState } from 'react';
import {
  formatPct,
  formatSignedPct,
  plainBaselineName,
  plainKilledReason,
  plainModelStatusLabel,
  technicalBaselineName,
  technicalCandidateName,
} from '../lib/format';
import type {
  DataFreshness,
  KilledClaim,
  ProofLedger,
} from '../types/snapshot';

interface TrackRecordViewProps {
  proof: ProofLedger;
  killedClaims: KilledClaim[];
  freshness: DataFreshness;
}

export function TrackRecordView({
  proof,
  killedClaims,
  freshness,
}: TrackRecordViewProps) {
  const [showMethodology, setShowMethodology] = useState(false);

  const experimentalCount = proof.models.filter(
    (m) => m.s13_status === 'PROVISIONAL_PASS',
  ).length;
  const monitorCount = proof.models.filter(
    (m) => m.s13_status === 'DEMOTE_TO_MONITOR',
  ).length;
  const significantCount = proof.models.filter((m) => m.dm_p_lt_005).length;

  return (
    <div className="space-y-6">
      {/* Honest adjudication headline */}
      <section aria-labelledby="track-record-heading" className="space-y-4">
        <div>
          <h2
            id="track-record-heading"
            className="font-display text-2xl font-medium"
          >
            Why should I trust these risk bands - and what failed?
          </h2>
          <p className="mt-1 text-sm" style={{ color: 'var(--ink-muted)' }}>
            Strict walk-forward out-of-sample test across 2005-2025 (zero future
            data peeking). Live historical base rates on Risk Pulse cover the
            full 2000-2026 history.
          </p>
        </div>

        {/* Final Adjudication Summary Strip - NOT raw PASS: 3 */}
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="paper-sheet rounded-lg p-4">
            <p className="font-mono-num text-3xl font-semibold">
              {significantCount}
            </p>
            <p className="mt-1 text-xs font-semibold">
              Macro models significant at p &lt; 0.05
            </p>
            <p className="mt-0.5 text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              Zero macro models cleared classical statistical significance over
              volatility baselines.
            </p>
          </div>

          <div className="paper-sheet rounded-lg p-4">
            <p
              className="font-mono-num text-3xl font-semibold"
              style={{ color: 'var(--warn-ink)' }}
            >
              {experimentalCount}
            </p>
            <p className="mt-1 text-xs font-semibold">
              Experimental macro overlays
            </p>
            <p className="mt-0.5 text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              Kept OFF by default with amber disclosure; modest edge only.
            </p>
          </div>

          <div className="paper-sheet rounded-lg p-4">
            <p
              className="font-mono-num text-3xl font-semibold"
              style={{ color: 'var(--ok)' }}
            >
              {monitorCount}
            </p>
            <p className="mt-1 text-xs font-semibold">
              Proven 20-day volatility monitors
            </p>
            <p className="mt-0.5 text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              Beat a flat average by +7.3% to +12.2% across all 2005-2025
              regimes.
            </p>
          </div>

          <div className="paper-sheet rounded-lg p-4">
            <p
              className="font-mono-num text-3xl font-semibold"
              style={{ color: 'var(--danger)' }}
            >
              {killedClaims.length}
            </p>
            <p className="mt-1 text-xs font-semibold">
              Killed forecast claims
            </p>
            <p className="mt-0.5 text-[11px]" style={{ color: 'var(--ink-muted)' }}>
              Permanently excluded from every Risk Pulse forecast view.
            </p>
          </div>
        </div>

        {/* Plain-English takeaway card */}
        <article className="paper-sheet flex items-start gap-3 rounded-lg p-5">
          <ShieldCheck
            className="mt-0.5 h-5 w-5 shrink-0"
            style={{ color: 'var(--ok)' }}
            aria-hidden="true"
          />
          <div className="space-y-2 text-sm leading-relaxed">
            <p className="font-semibold">
              Why simple 20-day volatility bands beat 30-feature macro machine
              learning
            </p>
            <p style={{ color: 'var(--ink)' }}>
              Across 2005-2025 out-of-sample tests, simple rolling volatility
              bands adapted to market turbulence faster than lagged monthly
              macro releases. On the Rupiah 1-in-20 band, actual breaches
              occurred <strong>5.2%</strong> of the time against the{' '}
              <strong>5.0%</strong> target; on IHSG 1-in-20, actual breaches
              occurred <strong>4.6%</strong> of the time against the{' '}
              <strong>5.0%</strong> target.
            </p>
            <p className="text-xs" style={{ color: 'var(--ink-muted)' }}>
              Window distinction: calibration numbers below come strictly from
              the 2005-2025 out-of-sample evaluation cutoff ({proof.eval_cutoff}
              ), while live base rates on the Risk Pulse page span the full
              2000-2026 market history.
            </p>
          </div>
        </article>
      </section>

      {/* Plain-English 2005-2025 Out-of-Sample Calibration Table */}
      <section
        aria-labelledby="calibration-table-heading"
        className="paper-sheet overflow-hidden rounded-lg"
      >
        <div
          className="border-b px-5 py-4"
          style={{ borderColor: 'var(--border)' }}
        >
          <h3
            id="calibration-table-heading"
            className="font-display text-lg font-medium"
          >
            2005-2025 Out-of-Sample Calibration &amp; Accuracy Ledger
          </h3>
          <p className="mt-0.5 text-xs" style={{ color: 'var(--ink-muted)' }}>
            All 8 surviving risk monitors and optional experimental overlays
            tested strictly out-of-sample through {proof.max_oos_date}.
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[680px] border-collapse text-left text-xs">
            <thead>
              <tr
                className="border-b"
                style={{
                  backgroundColor: 'var(--surface-muted)',
                  borderColor: 'var(--border)',
                  color: 'var(--ink-muted)',
                }}
              >
                <th className="px-4 py-3 font-semibold">Risk Measure</th>
                <th className="px-4 py-3 font-semibold">Role in App</th>
                <th className="px-4 py-3 font-semibold">2005-2025 Samples</th>
                <th className="px-4 py-3 font-semibold">
                  Volatility Edge vs Flat Avg
                </th>
                <th className="px-4 py-3 font-semibold">
                  Observed Rate vs Target
                </th>
                <th className="px-4 py-3 font-semibold">
                  Macro Significance
                </th>
              </tr>
            </thead>
            <tbody>
              {proof.models.map((model) => {
                const isExp = model.s13_status === 'PROVISIONAL_PASS';
                const calibrationText =
                  model.nominal_tail_rate_pct !== undefined &&
                  model.bl_observed_tail_pct !== undefined
                    ? `${formatPct(model.bl_observed_tail_pct, 1)} vs ${formatPct(model.nominal_tail_rate_pct, 1)} target`
                    : model.base_rate_pct !== undefined
                      ? `${formatPct(model.base_rate_pct, 1)} historical event rate`
                      : '-';

                return (
                  <tr
                    key={model.task_key}
                    className="border-b last:border-b-0"
                    style={{ borderColor: 'var(--border)' }}
                  >
                    <td className="px-4 py-3 font-medium">
                      {model.plain_name}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className="inline-block rounded px-2 py-0.5 text-[11px] font-medium"
                        style={{
                          backgroundColor: isExp
                            ? 'var(--warn-soft)'
                            : 'var(--ok-soft)',
                          color: isExp ? 'var(--warn-ink)' : 'var(--ok)',
                        }}
                      >
                        {plainModelStatusLabel(model)}
                      </span>
                    </td>
                    <td className="font-mono-num px-4 py-3">
                      {model.n_oos.toLocaleString('en-US')}
                    </td>
                    <td
                      className="font-mono-num px-4 py-3 font-semibold"
                      style={{ color: 'var(--ok)' }}
                    >
                      {formatSignedPct(model.bl_skill_vs_b1_pct, 2)}
                    </td>
                    <td className="font-mono-num px-4 py-3">
                      {calibrationText}
                    </td>
                    <td
                      className="px-4 py-3"
                      style={{ color: 'var(--ink-muted)' }}
                    >
                      {isExp
                        ? `Not significant (p >= 0.05; ${formatSignedPct(model.cand_skill_vs_bl_pct, 2)} edge)`
                        : `${plainBaselineName(model.best_baseline)} preferred`}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* What Failed Our Backtest (5 Killed Claims) */}
      <section
        aria-labelledby="failed-backtest-heading"
        className="paper-sheet overflow-hidden rounded-lg"
      >
        <div
          className="flex items-start gap-2.5 border-b px-5 py-4"
          style={{ borderColor: 'var(--border)' }}
        >
          <XCircle
            className="mt-0.5 h-5 w-5 shrink-0"
            style={{ color: 'var(--danger)' }}
            aria-hidden="true"
          />
          <div>
            <h3
              id="failed-backtest-heading"
              className="font-display text-lg font-medium"
            >
              What Failed Our Backtest ({killedClaims.length} Permanently
              Excluded)
            </h3>
            <p className="mt-0.5 text-xs" style={{ color: 'var(--ink-muted)' }}>
              These 5 forecast targets failed our pre-registered out-of-sample
              standards and are permanently banned from Risk Pulse forecasts.
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[600px] border-collapse text-left text-xs">
            <thead>
              <tr
                className="border-b"
                style={{
                  backgroundColor: 'var(--surface-muted)',
                  borderColor: 'var(--border)',
                  color: 'var(--ink-muted)',
                }}
              >
                <th className="px-4 py-3 font-semibold">Excluded Forecast</th>
                <th className="px-4 py-3 font-semibold">2005-2025 Samples</th>
                <th className="px-4 py-3 font-semibold">Decision</th>
                <th className="px-4 py-3 font-semibold">Why It Was Removed</th>
              </tr>
            </thead>
            <tbody>
              {killedClaims.map((claim) => (
                <tr
                  key={claim.task_key}
                  className="border-b last:border-b-0"
                  style={{ borderColor: 'var(--border)' }}
                >
                  <td className="px-4 py-3 font-medium">{claim.plain_name}</td>
                  <td className="font-mono-num px-4 py-3">
                    {claim.n_oos.toLocaleString('en-US')}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className="inline-block rounded px-2 py-0.5 text-[11px] font-semibold"
                      style={{
                        backgroundColor: 'var(--danger-soft)',
                        color: 'var(--danger)',
                      }}
                    >
                      Excluded
                    </span>
                  </td>
                  <td className="px-4 py-3" style={{ color: 'var(--ink-muted)' }}>
                    {plainKilledReason(claim)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Collapsed-by-default Methodology & Audit Details Accordion */}
      <section className="paper-sheet rounded-lg">
        <button
          type="button"
          aria-expanded={showMethodology}
          aria-controls="methodology-audit-panel"
          onClick={() => setShowMethodology((prev) => !prev)}
          className="flex min-h-[52px] w-full cursor-pointer items-center justify-between gap-3 px-5 py-3.5 text-left"
        >
          <div>
            <span className="text-sm font-semibold">
              Methodology &amp; Audit Details
            </span>
            <span
              className="mt-0.5 block text-xs"
              style={{ color: 'var(--ink-muted)' }}
            >
              Technical econometric metrics, task identifiers, statistical
              tests, and upstream data provenance (collapsed by default).
            </span>
          </div>
          <ChevronDown
            className={`h-4 w-4 shrink-0 transition-transform duration-150 ${showMethodology ? 'rotate-180' : ''}`}
            aria-hidden="true"
          />
        </button>

        {showMethodology ? (
          <div
            id="methodology-audit-panel"
            className="space-y-4 border-t px-5 py-4 text-xs leading-relaxed"
            style={{
              borderColor: 'var(--border)',
              color: 'var(--ink-muted)',
            }}
          >
            <div>
              <p className="font-semibold" style={{ color: 'var(--ink)' }}>
                Walk-Forward Protocol &amp; Adjudication Summary
              </p>
              <p className="mt-1">
                Expanding embargoed walk-forward evaluation through{' '}
                <span className="font-mono-num">{proof.eval_cutoff}</span> using
                Pinball Loss for quantile bands and Brier Skill Score + AUROC
                for tail event probabilities. Mechanical scoreboard before
                statistical significance adjudication:{' '}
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
                . Because zero candidates reached Newey-West Diebold-Mariano
                p &lt; 0.05 (|t| &gt;= 1.96), one fragile 60-day FX target was
                downgraded to monitor status and two macro overlays remain
                strictly experimental.
              </p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] border-collapse text-left font-mono-num text-[11px]">
                <thead>
                  <tr
                    className="border-b"
                    style={{ borderColor: 'var(--border)' }}
                  >
                    <th className="py-2 pr-3">Task Key</th>
                    <th className="py-2 pr-3">Baseline</th>
                    <th className="py-2 pr-3">Candidate</th>
                    <th className="py-2 pr-3">Cand vs BL</th>
                    <th className="py-2 pr-3">DM_NW t</th>
                    <th className="py-2 pr-3">AUROC / Cov Err</th>
                  </tr>
                </thead>
                <tbody>
                  {proof.models.map((m) => (
                    <tr
                      key={m.task_key}
                      className="border-b last:border-b-0"
                      style={{ borderColor: 'var(--border)' }}
                    >
                      <td className="py-2 pr-3">{m.task_key}</td>
                      <td className="py-2 pr-3">
                        {technicalBaselineName(m.best_baseline)}
                      </td>
                      <td className="py-2 pr-3">
                        {technicalCandidateName(m.best_candidate)}
                      </td>
                      <td className="py-2 pr-3">
                        {formatSignedPct(m.cand_skill_vs_bl_pct, 2)}
                      </td>
                      <td className="py-2 pr-3">
                        {m.dm_nw_t !== null ? `+${m.dm_nw_t.toFixed(2)}` : '-'}
                      </td>
                      <td className="py-2 pr-3">
                        {m.bl_auroc !== undefined
                          ? `AUROC ${m.bl_auroc.toFixed(3)} / ${m.cand_auroc?.toFixed(3) ?? '-'}`
                          : `Cov err ${m.bl_coverage_error_pp?.toFixed(2) ?? '-'} pp`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div>
              <p className="font-semibold" style={{ color: 'var(--ink)' }}>
                Data Sources &amp; Upstream Caveats
              </p>
              <ul className="mt-1 list-disc space-y-1 pl-4">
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
                  US close feeds (VIX, US 10Y, EIDO) are joined strictly prior
                  to Jakarta trading dates to prevent cross-timezone lookahead.
                </li>
                <li>
                  Upstream Indonesia monthly CPI ({freshness.sources.id_cpi_m.series}
                  ) was discontinued by FRED after{' '}
                  {freshness.sources.id_cpi_m.latest_date} and is kept
                  unfabricated; primary 20-day volatility monitors do not depend
                  on CPI.
                </li>
              </ul>
            </div>
          </div>
        ) : null}
      </section>
    </div>
  );
}

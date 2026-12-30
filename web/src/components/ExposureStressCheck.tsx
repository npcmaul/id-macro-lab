import { RotateCcw } from 'lucide-react';
import {
  calculateFxImpact,
  calculateIhsgImpact,
  DEFAULT_PREFERENCES,
} from '../lib/exposure';
import { formatRp, formatRpCompact, formatUsd } from '../lib/format';
import type { AssetRiskSummary } from '../types/snapshot';

interface ExposureStressCheckProps {
  usdInvoiceAmount: number;
  ihsgPortfolioRp: number;
  showExperimental: boolean;
  fx: AssetRiskSummary;
  ihsg: AssetRiskSummary;
  onChangeUsdInvoice: (next: number, label: string) => void;
  onChangeIhsgPortfolio: (next: number, label: string) => void;
  onResetDefaults: () => void;
}

const USD_PRESETS = [50_000, 100_000, 500_000];
const IHSG_PRESETS = [100_000_000, 500_000_000, 2_000_000_000];

export function ExposureStressCheck({
  usdInvoiceAmount,
  ihsgPortfolioRp,
  showExperimental,
  fx,
  ihsg,
  onChangeUsdInvoice,
  onChangeIhsgPortfolio,
  onResetDefaults,
}: ExposureStressCheckProps) {
  const fxImpact = calculateFxImpact(usdInvoiceAmount, fx);
  const ihsgImpact = calculateIhsgImpact(ihsgPortfolioRp, ihsg);

  const isDefault =
    usdInvoiceAmount === DEFAULT_PREFERENCES.usdInvoiceAmount &&
    ihsgPortfolioRp === DEFAULT_PREFERENCES.ihsgPortfolioRp;

  return (
    <section
      aria-labelledby="stress-check-heading"
      className="paper-sheet rounded-lg p-5 sm:p-6"
    >
      <div
        className="flex flex-col gap-3 border-b pb-4 sm:flex-row sm:items-end sm:justify-between"
        style={{ borderColor: 'var(--border)' }}
      >
        <div>
          <p
            className="text-xs font-semibold tracking-[0.1em] uppercase"
            style={{ color: 'var(--accent)' }}
          >
            Personal Exposure Stress-Check
          </p>
          <h2
            id="stress-check-heading"
            className="font-display mt-0.5 text-xl font-medium"
          >
            What does a 20-day rough patch cost your cash flow or portfolio?
          </h2>
        </div>

        <button
          type="button"
          onClick={onResetDefaults}
          disabled={isDefault}
          className="inline-flex min-h-[44px] cursor-pointer items-center gap-1.5 self-start rounded-md px-3.5 py-2 text-xs font-semibold transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-45 sm:self-auto"
          style={{
            backgroundColor: 'var(--surface-muted)',
            color: 'var(--ink)',
            border: '1px solid var(--border)',
          }}
        >
          <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
          Reset defaults
        </button>
      </div>

      <div className="mt-5 grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* USD Invoice Exposure */}
        <div className="space-y-4">
          <div>
            <label
              htmlFor="usd-invoice-input"
              className="block text-sm font-semibold"
            >
              USD invoice or foreign payable (USD)
            </label>
            <p className="mt-0.5 text-xs" style={{ color: 'var(--ink-muted)' }}>
              Saved automatically in your browser. Pre-filled at $100,000.
            </p>
            <div className="mt-2 flex items-center gap-2">
              <div className="relative flex-1">
                <span
                  className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 font-mono-num text-sm"
                  style={{ color: 'var(--ink-muted)' }}
                >
                  $
                </span>
                <input
                  id="usd-invoice-input"
                  type="number"
                  min={0}
                  step={10_000}
                  inputMode="numeric"
                  value={usdInvoiceAmount}
                  onChange={(e) => {
                    const parsed = Number(e.target.value);
                    const next =
                      Number.isFinite(parsed) && parsed >= 0 ? parsed : 0;
                    onChangeUsdInvoice(
                      next,
                      `Updated USD invoice to ${formatUsd(next)}`,
                    );
                  }}
                  className="min-h-[44px] w-full rounded-md border py-2 pr-3 pl-7 font-mono-num text-sm font-medium"
                  style={{
                    backgroundColor: 'var(--surface)',
                    borderColor: 'var(--border)',
                    color: 'var(--ink)',
                  }}
                />
              </div>
            </div>

            <div className="mt-2 flex flex-wrap gap-1.5">
              {USD_PRESETS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() =>
                    onChangeUsdInvoice(
                      preset,
                      `Set USD invoice preset to ${formatUsd(preset)}`,
                    )
                  }
                  className="min-h-[36px] cursor-pointer rounded px-2.5 py-1 font-mono-num text-xs font-medium transition-colors duration-150"
                  style={{
                    backgroundColor:
                      usdInvoiceAmount === preset
                        ? 'var(--ink)'
                        : 'var(--surface-muted)',
                    color:
                      usdInvoiceAmount === preset
                        ? 'var(--surface)'
                        : 'var(--ink)',
                    border: '1px solid var(--border)',
                  }}
                >
                  {formatUsd(preset)}
                </button>
              ))}
            </div>
          </div>

          <div className="paper-inset space-y-2.5 rounded-md p-4">
            <div className="flex items-baseline justify-between gap-2 text-xs">
              <span style={{ color: 'var(--ink-muted)' }}>
                Today&apos;s Rupiah cost at spot
              </span>
              <span className="font-mono-num font-semibold">
                {formatRp(fxImpact.currentCostRp, 0)}
              </span>
            </div>
            <div
              className="flex items-baseline justify-between gap-2 border-t pt-2.5 text-sm"
              style={{ borderColor: 'var(--border)' }}
            >
              <span style={{ color: 'var(--ink-muted)' }}>
                1-in-10 extra Rupiah cost (20d)
              </span>
              <span
                className="font-mono-num font-semibold"
                style={{ color: 'var(--warn-ink)' }}
              >
                +{formatRp(fxImpact.worst1in10ExtraRp, 0)}
              </span>
            </div>
            <div className="flex items-baseline justify-between gap-2 text-sm">
              <span style={{ color: 'var(--ink-muted)' }}>
                1-in-20 extra Rupiah cost (20d)
              </span>
              <span
                className="font-mono-num font-semibold"
                style={{ color: 'var(--danger)' }}
              >
                +{formatRp(fxImpact.worst1in20ExtraRp, 0)}
              </span>
            </div>
            {showExperimental ? (
              <div
                className="flex items-baseline justify-between gap-2 border-t pt-2 text-xs"
                style={{
                  borderColor: 'var(--border)',
                  color: 'var(--warn-ink)',
                }}
              >
                <span>Experimental macro overlay extra cost (not p &lt; 0.05)</span>
                <span className="font-mono-num font-semibold">
                  +{formatRp(fxImpact.expMacroExtraRp, 0)}
                </span>
              </div>
            ) : null}
          </div>
        </div>

        {/* IHSG Portfolio Exposure */}
        <div className="space-y-4">
          <div>
            <label
              htmlFor="ihsg-portfolio-input"
              className="block text-sm font-semibold"
            >
              IHSG equity portfolio value (Rp)
            </label>
            <p className="mt-0.5 text-xs" style={{ color: 'var(--ink-muted)' }}>
              Estimated 20-day Rupiah drawdown if your holdings track IHSG.
            </p>
            <div className="mt-2 flex items-center gap-2">
              <div className="relative flex-1">
                <span
                  className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 font-mono-num text-sm"
                  style={{ color: 'var(--ink-muted)' }}
                >
                  Rp
                </span>
                <input
                  id="ihsg-portfolio-input"
                  type="number"
                  min={0}
                  step={50_000_000}
                  inputMode="numeric"
                  value={ihsgPortfolioRp}
                  onChange={(e) => {
                    const parsed = Number(e.target.value);
                    const next =
                      Number.isFinite(parsed) && parsed >= 0 ? parsed : 0;
                    onChangeIhsgPortfolio(
                      next,
                      `Updated IHSG portfolio to ${formatRpCompact(next)}`,
                    );
                  }}
                  className="min-h-[44px] w-full rounded-md border py-2 pr-3 pl-9 font-mono-num text-sm font-medium"
                  style={{
                    backgroundColor: 'var(--surface)',
                    borderColor: 'var(--border)',
                    color: 'var(--ink)',
                  }}
                />
              </div>
            </div>

            <div className="mt-2 flex flex-wrap gap-1.5">
              {IHSG_PRESETS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() =>
                    onChangeIhsgPortfolio(
                      preset,
                      `Set IHSG portfolio preset to ${formatRpCompact(preset)}`,
                    )
                  }
                  className="min-h-[36px] cursor-pointer rounded px-2.5 py-1 font-mono-num text-xs font-medium transition-colors duration-150"
                  style={{
                    backgroundColor:
                      ihsgPortfolioRp === preset
                        ? 'var(--ink)'
                        : 'var(--surface-muted)',
                    color:
                      ihsgPortfolioRp === preset
                        ? 'var(--surface)'
                        : 'var(--ink)',
                    border: '1px solid var(--border)',
                  }}
                >
                  {formatRpCompact(preset)}
                </button>
              ))}
            </div>
          </div>

          <div className="paper-inset space-y-2.5 rounded-md p-4">
            <div className="flex items-baseline justify-between gap-2 text-xs">
              <span style={{ color: 'var(--ink-muted)' }}>
                Current portfolio value
              </span>
              <span className="font-mono-num font-semibold">
                {formatRp(ihsgImpact.currentValueRp, 0)}
              </span>
            </div>
            <div
              className="flex items-baseline justify-between gap-2 border-t pt-2.5 text-sm"
              style={{ borderColor: 'var(--border)' }}
            >
              <span style={{ color: 'var(--ink-muted)' }}>
                1-in-10 20-day drawdown
              </span>
              <span
                className="font-mono-num font-semibold"
                style={{ color: 'var(--warn-ink)' }}
              >
                -{formatRp(ihsgImpact.worst1in10LossRp, 0)}
              </span>
            </div>
            <div className="flex items-baseline justify-between gap-2 text-sm">
              <span style={{ color: 'var(--ink-muted)' }}>
                1-in-20 20-day drawdown
              </span>
              <span
                className="font-mono-num font-semibold"
                style={{ color: 'var(--danger)' }}
              >
                -{formatRp(ihsgImpact.worst1in20LossRp, 0)}
              </span>
            </div>
            {showExperimental ? (
              <div
                className="flex items-baseline justify-between gap-2 border-t pt-2 text-xs"
                style={{
                  borderColor: 'var(--border)',
                  color: 'var(--warn-ink)',
                }}
              >
                <span>
                  Experimental 60-day macro floor loss (not p &lt; 0.05)
                </span>
                <span className="font-mono-num font-semibold">
                  -{formatRp(ihsgImpact.expMacro60dLossRp, 0)}
                </span>
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </section>
  );
}

import { RotateCcw } from 'lucide-react';
import { useState } from 'react';
import {
  calculateFxImpact,
  calculateIhsgImpact,
  DEFAULT_PREFERENCES,
  MAX_IHSG_PORTFOLIO_RP,
  MAX_USD_INVOICE,
} from '../lib/exposure';
import {
  formatLevel,
  formatRp,
  formatRpCompact,
  formatSignedPct,
  formatSignedPp,
  formatUsd,
  pctFromSpot,
  signClass,
} from '../lib/format';
import type {
  AssetRiskSummary,
  CrisisAnalogs,
  FxMacroOverlay,
  IhsgMacroOverlay,
} from '../types/snapshot';

type ScenarioId = 'median' | '1in10' | '1in20' | 'covid2020' | 'gfc2008';

interface ExposureStressCheckProps {
  usdInvoiceAmount: number;
  ihsgPortfolioRp: number;
  showExperimental: boolean;
  fx: AssetRiskSummary;
  ihsg: AssetRiskSummary;
  analogs?: CrisisAnalogs;
  fxOverlay?: FxMacroOverlay;
  ihsgOverlay?: IhsgMacroOverlay;
  onChangeUsdInvoice: (next: number, label: string) => void;
  onChangeIhsgPortfolio: (next: number, label: string) => void;
  onResetDefaults: () => void;
}

const USD_PRESETS = [50_000, 100_000, 500_000];
const IHSG_PRESETS = [100_000_000, 500_000_000, 2_000_000_000];

const SCENARIOS: Array<{ id: ScenarioId; label: string }> = [
  { id: 'median', label: 'Median' },
  { id: '1in10', label: '1-in-10' },
  { id: '1in20', label: '1-in-20' },
  { id: 'covid2020', label: '2020 COVID' },
  { id: 'gfc2008', label: '2008 GFC' },
];

export function ExposureStressCheck({
  usdInvoiceAmount,
  ihsgPortfolioRp,
  showExperimental,
  fx,
  ihsg,
  analogs,
  fxOverlay,
  ihsgOverlay,
  onChangeUsdInvoice,
  onChangeIhsgPortfolio,
  onResetDefaults,
}: ExposureStressCheckProps) {
  const [scenario, setScenario] = useState<ScenarioId>('1in20');

  const fxImpact = calculateFxImpact(usdInvoiceAmount, fx);
  const ihsgImpact = calculateIhsgImpact(ihsgPortfolioRp, ihsg);

  const isDefault =
    usdInvoiceAmount === DEFAULT_PREFERENCES.usdInvoiceAmount &&
    ihsgPortfolioRp === DEFAULT_PREFERENCES.ihsgPortfolioRp;

  const fxFan20 = fx.forward_fan[fx.forward_fan.length - 1];
  const ihsgFan20 = ihsg.forward_fan[ihsg.forward_fan.length - 1];

  const resolveFxScenario = () => {
    const safeUsd =
      Number.isFinite(usdInvoiceAmount) && usdInvoiceAmount > 0
        ? usdInvoiceAmount
        : 0;
    if (scenario === 'median') {
      const targetLevel = fxFan20 ? fxFan20.p50 : fx.spot;
      const pct = pctFromSpot(targetLevel, fx.spot);
      const totalRp = safeUsd * targetLevel;
      return {
        label: '20-day median close',
        pct,
        targetLevel,
        deltaRp: totalRp - fxImpact.currentCostRp,
        totalRp,
      };
    }
    if (scenario === '1in10') {
      const pct = pctFromSpot(fx.band_1in10_20d_level, fx.spot);
      return {
        label: '1-in-10 20-day weaker Rupiah',
        pct,
        targetLevel: fx.band_1in10_20d_level,
        deltaRp: fxImpact.worst1in10ExtraRp,
        totalRp: fxImpact.worst1in10TotalRp,
      };
    }
    if (scenario === 'covid2020' || scenario === 'gfc2008') {
      const ep =
        scenario === 'covid2020'
          ? analogs?.usd_idr.covid_2020
          : analogs?.usd_idr.gfc_2008;
      const pct = ep ? ep.pct_move : scenario === 'covid2020' ? 22.67 : 38.63;
      const targetLevel = fx.spot * (1 + pct / 100);
      const totalRp = safeUsd * targetLevel;
      return {
        label:
          scenario === 'covid2020'
            ? '2020 COVID shock replay'
            : '2008 GFC shock replay',
        pct,
        targetLevel,
        deltaRp: totalRp - fxImpact.currentCostRp,
        totalRp,
      };
    }
    const pct = pctFromSpot(fx.band_1in20_20d_level, fx.spot);
    return {
      label: '1-in-20 20-day weaker Rupiah',
      pct,
      targetLevel: fx.band_1in20_20d_level,
      deltaRp: fxImpact.worst1in20ExtraRp,
      totalRp: fxImpact.worst1in20TotalRp,
    };
  };

  const resolveIhsgScenario = () => {
    const safeRp =
      Number.isFinite(ihsgPortfolioRp) && ihsgPortfolioRp > 0
        ? ihsgPortfolioRp
        : 0;
    if (scenario === 'median') {
      const targetLevel = ihsgFan20 ? ihsgFan20.p50 : ihsg.spot;
      const pct = pctFromSpot(targetLevel, ihsg.spot);
      const deltaRp = safeRp * (pct / 100);
      return {
        label: '20-day median close',
        pct,
        targetLevel,
        deltaRp,
        totalRp: Math.max(0, safeRp + deltaRp),
      };
    }
    if (scenario === '1in10') {
      return {
        label: '1-in-10 intra-20d drawdown',
        pct: ihsg.band_1in10_20d_pct,
        targetLevel: ihsg.band_1in10_20d_level,
        deltaRp: -ihsgImpact.worst1in10LossRp,
        totalRp: ihsgImpact.worst1in10RemainingRp,
      };
    }
    if (scenario === 'covid2020' || scenario === 'gfc2008') {
      const ep =
        scenario === 'covid2020'
          ? analogs?.ihsg.covid_2020
          : analogs?.ihsg.gfc_2008;
      const pct = ep ? ep.pct_move : scenario === 'covid2020' ? -37.75 : -60.73;
      const targetLevel = ihsg.spot * (1 + pct / 100);
      const deltaRp = safeRp * (pct / 100);
      return {
        label:
          scenario === 'covid2020'
            ? '2020 COVID shock replay'
            : '2008 GFC shock replay',
        pct,
        targetLevel,
        deltaRp,
        totalRp: Math.max(0, safeRp + deltaRp),
      };
    }
    return {
      label: '1-in-20 intra-20d drawdown',
      pct: ihsg.band_1in20_20d_pct,
      targetLevel: ihsg.band_1in20_20d_level,
      deltaRp: -ihsgImpact.worst1in20LossRp,
      totalRp: ihsgImpact.worst1in20RemainingRp,
    };
  };

  const activeFx = resolveFxScenario();
  const activeIhsg = resolveIhsgScenario();
  const fxDeltaRounded = Math.round(activeFx.deltaRp);
  const ihsgDeltaRounded = Math.round(activeIhsg.deltaRp);

  return (
    <section aria-labelledby="stress-check-heading" className="rp-band">
      <div className="rp-band-head">
        <div>
          <p
            className="text-[11px] font-semibold tracking-[0.06em] uppercase"
            style={{ color: 'var(--muted)' }}
          >
            Scenario Stress Simulator
          </p>
          <h2 id="stress-check-heading" className="rp-band-title mt-0.5">
            What does a rough patch cost your cash flow or portfolio?
          </h2>
        </div>

        <button
          type="button"
          onClick={onResetDefaults}
          disabled={isDefault}
          className="inline-flex min-h-[40px] cursor-pointer items-center gap-1.5 border px-3 text-[12px] font-semibold transition-opacity disabled:cursor-not-allowed disabled:opacity-40"
          style={{
            borderColor: 'var(--line)',
            borderRadius: '4px',
            color: 'var(--ink)',
            backgroundColor: 'transparent',
          }}
        >
          <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
          Reset defaults
        </button>
      </div>

      {/* Clickable scenario selector strip */}
      <div
        role="group"
        aria-label="Select stress scenario"
        className="mb-6 flex flex-wrap gap-2"
      >
        {SCENARIOS.map((item) => (
          <button
            key={item.id}
            type="button"
            aria-pressed={scenario === item.id}
            onClick={() => setScenario(item.id)}
            className="rp-scen-btn"
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="rp-sim-grid">
        {/* Left: USD Invoice Exposure */}
        <div className="space-y-4">
          <div>
            <label
              htmlFor="usd-invoice-input"
              className="block text-[13px] font-semibold"
              style={{ color: 'var(--ink)' }}
            >
              USD invoice or foreign payable (USD)
            </label>
            <div className="mt-1.5 flex items-baseline gap-2">
              <span
                className="font-mono-num text-[18px]"
                style={{ color: 'var(--muted)' }}
              >
                $
              </span>
              <input
                id="usd-invoice-input"
                type="number"
                min={0}
                max={MAX_USD_INVOICE}
                step={10_000}
                inputMode="numeric"
                value={usdInvoiceAmount}
                onChange={(e) => {
                  const parsed = Number(e.target.value);
                  const next =
                    Number.isFinite(parsed) && parsed >= 0
                      ? Math.min(parsed, MAX_USD_INVOICE)
                      : 0;
                  onChangeUsdInvoice(
                    next,
                    `Updated USD invoice to ${formatUsd(next)}`,
                  );
                }}
                className="rp-underline-input"
              />
            </div>

            <div className="mt-3 flex flex-wrap gap-2">
              {USD_PRESETS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  aria-pressed={usdInvoiceAmount === preset}
                  onClick={() =>
                    onChangeUsdInvoice(
                      preset,
                      `Set USD invoice preset to ${formatUsd(preset)}`,
                    )
                  }
                  className="rp-preset-btn font-mono-num"
                >
                  {formatUsd(preset)}
                </button>
              ))}
            </div>
          </div>

          <div
            className="border-l-2 pl-4"
            style={{ borderColor: 'var(--line)' }}
          >
            <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
              {activeFx.label} ({formatLevel('usd_idr', activeFx.targetLevel)},{' '}
              <span className={signClass(activeFx.pct)}>
                {formatSignedPct(activeFx.pct, 1)}
              </span>
              )
            </span>
            <p
              className="font-mono-num mt-1 text-[24px] leading-tight font-bold tracking-[-0.025em]"
              style={{
                color:
                  fxDeltaRounded > 0
                    ? 'var(--down)'
                    : fxDeltaRounded < 0
                      ? 'var(--up)'
                      : 'var(--muted)',
              }}
            >
              {fxDeltaRounded > 0
                ? `${formatRp(fxDeltaRounded, 0)} higher bill`
                : fxDeltaRounded < 0
                  ? `${formatRp(Math.abs(fxDeltaRounded), 0)} lower bill`
                  : 'No change vs spot'}
            </p>
            <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
              {fxDeltaRounded > 0
                ? 'extra Rupiah bill vs spot (+ = weaker Rp)'
                : fxDeltaRounded < 0
                  ? 'lower Rupiah bill vs spot (- = stronger Rp)'
                  : 'unchanged Rupiah bill vs spot'}
            </span>

            <div
              className="mt-3 space-y-1.5 border-t pt-2.5 text-[12px]"
              style={{ borderColor: 'var(--line-soft)' }}
            >
              <div className="flex justify-between gap-2">
                <span style={{ color: 'var(--muted)' }}>Spot bill today</span>
                <span className="font-mono-num font-medium" style={{ color: 'var(--ink)' }}>
                  {formatRp(fxImpact.currentCostRp, 0)}
                </span>
              </div>
              <div className="flex justify-between gap-2">
                <span style={{ color: 'var(--muted)' }}>Scenario total bill</span>
                <span className="font-mono-num font-semibold" style={{ color: 'var(--ink)' }}>
                  {formatRp(activeFx.totalRp, 0)}
                </span>
              </div>
              <div className="flex justify-between gap-2">
                <span style={{ color: 'var(--muted)' }}>1-in-10 / 1-in-20 extra (20d)</span>
                <span className="font-mono-num" style={{ color: 'var(--ink-2)' }}>
                  +{formatRpCompact(fxImpact.worst1in10ExtraRp)} / +
                  {formatRpCompact(fxImpact.worst1in20ExtraRp)}
                </span>
              </div>
              {showExperimental ? (
                <div
                  className="flex justify-between gap-2 border-t pt-1.5"
                  style={{
                    borderColor: 'var(--line-soft)',
                    color: 'var(--warn)',
                  }}
                >
                  <span>
                    Macro test extra (not p &lt; 0.05
                    {fxOverlay
                      ? `, ${formatSignedPp(fxOverlay.diff_vs_baseline_pp, 2)} vs vol`
                      : ''}
                    )
                  </span>
                  <span className="font-mono-num font-semibold">
                    +{formatRp(fxImpact.expMacroExtraRp, 0)}
                  </span>
                </div>
              ) : null}
            </div>
          </div>
        </div>

        {/* Right: IHSG Portfolio Exposure */}
        <div className="space-y-4">
          <div>
            <label
              htmlFor="ihsg-portfolio-input"
              className="block text-[13px] font-semibold"
              style={{ color: 'var(--ink)' }}
            >
              IHSG equity portfolio value (Rp)
            </label>
            <div className="mt-1.5 flex items-baseline gap-2">
              <span
                className="font-mono-num text-[18px]"
                style={{ color: 'var(--muted)' }}
              >
                Rp
              </span>
              <input
                id="ihsg-portfolio-input"
                type="number"
                min={0}
                max={MAX_IHSG_PORTFOLIO_RP}
                step={50_000_000}
                inputMode="numeric"
                value={ihsgPortfolioRp}
                onChange={(e) => {
                  const parsed = Number(e.target.value);
                  const next =
                    Number.isFinite(parsed) && parsed >= 0
                      ? Math.min(parsed, MAX_IHSG_PORTFOLIO_RP)
                      : 0;
                  onChangeIhsgPortfolio(
                    next,
                    `Updated IHSG portfolio to ${formatRpCompact(next)}`,
                  );
                }}
                className="rp-underline-input"
              />
            </div>

            <div className="mt-3 flex flex-wrap gap-2">
              {IHSG_PRESETS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  aria-pressed={ihsgPortfolioRp === preset}
                  onClick={() =>
                    onChangeIhsgPortfolio(
                      preset,
                      `Set IHSG portfolio preset to ${formatRpCompact(preset)}`,
                    )
                  }
                  className="rp-preset-btn font-mono-num"
                >
                  {formatRpCompact(preset)}
                </button>
              ))}
            </div>
          </div>

          <div
            className="border-l-2 pl-4"
            style={{ borderColor: 'var(--line)' }}
          >
            <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
              {activeIhsg.label} ({formatLevel('ihsg', activeIhsg.targetLevel, true)}{' '}
              pts,{' '}
              <span className={signClass(activeIhsg.pct)}>
                {formatSignedPct(activeIhsg.pct, 1)}
              </span>
              )
            </span>
            <p
              className={`font-mono-num mt-1 text-[24px] leading-tight font-bold tracking-[-0.025em] ${signClass(ihsgDeltaRounded)}`}
              style={ihsgDeltaRounded === 0 ? { color: 'var(--muted)' } : undefined}
            >
              {formatRp(ihsgDeltaRounded, { signed: true })}
            </p>
            <span className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
              {activeIhsg.deltaRp < 0
                ? 'estimated portfolio drawdown'
                : 'estimated portfolio change'}
            </span>

            <div
              className="mt-3 space-y-1.5 border-t pt-2.5 text-[12px]"
              style={{ borderColor: 'var(--line-soft)' }}
            >
              <div className="flex justify-between gap-2">
                <span style={{ color: 'var(--muted)' }}>Current value</span>
                <span className="font-mono-num font-medium" style={{ color: 'var(--ink)' }}>
                  {formatRp(ihsgImpact.currentValueRp, 0)}
                </span>
              </div>
              <div className="flex justify-between gap-2">
                <span style={{ color: 'var(--muted)' }}>Scenario value</span>
                <span className="font-mono-num font-semibold" style={{ color: 'var(--ink)' }}>
                  {formatRp(activeIhsg.totalRp, 0)}
                </span>
              </div>
              <div className="flex justify-between gap-2">
                <span style={{ color: 'var(--muted)' }}>1-in-10 / 1-in-20 dip (20d)</span>
                <span className="font-mono-num" style={{ color: 'var(--ink-2)' }}>
                  -{formatRpCompact(ihsgImpact.worst1in10LossRp)} / -
                  {formatRpCompact(ihsgImpact.worst1in20LossRp)}
                </span>
              </div>
              {showExperimental ? (
                <div
                  className="flex justify-between gap-2 border-t pt-1.5"
                  style={{
                    borderColor: 'var(--line-soft)',
                    color: 'var(--warn)',
                  }}
                >
                  <span>
                    Macro 60d floor loss (not p &lt; 0.05
                    {ihsgOverlay
                      ? `, ${formatSignedPct(ihsgOverlay.worst_case_pct, 1)}`
                      : ''}
                    )
                  </span>
                  <span className="font-mono-num font-semibold">
                    -{formatRp(ihsgImpact.expMacro60dLossRp, 0)}
                  </span>
                </div>
              ) : null}
            </div>
          </div>
        </div>
      </div>

      <p className="mt-4 text-[11.5px]" style={{ color: 'var(--muted)' }}>
        Inputs persist locally in your browser. Every edit supports 1-click Undo.
      </p>
    </section>
  );
}

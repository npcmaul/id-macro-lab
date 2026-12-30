import {
  formatShortDate,
  formatSignedNumber,
  formatSignedPct,
  formatSignedPp,
  signClass,
} from '../lib/format';
import type { CrossMarketStats, MacroVitals } from '../types/snapshot';

interface MacroVitalsBandProps {
  vitals: MacroVitals;
  crossMarket: CrossMarketStats;
  ihsgDate?: string;
}

function clampPct(value: number): number {
  if (!Number.isFinite(value)) return 0;
  return Math.max(0, Math.min(100, value));
}

function vixRegimeColor(regime: string): { text: string; bg: string } {
  const lower = regime.toLowerCase();
  if (lower.includes('stress') || lower.includes('high') || lower.includes('panic')) {
    return { text: 'var(--down)', bg: 'var(--down-bg)' };
  }
  if (lower.includes('elevated') || lower.includes('watch') || lower.includes('caution')) {
    return { text: 'var(--warn)', bg: 'var(--warn-bg)' };
  }
  return { text: 'var(--up)', bg: 'var(--up-bg)' };
}

function eidoSignalStyle(signal: string): { text: string; bg: string } {
  const lower = signal.toLowerCase();
  if (lower.includes('bear') || lower.includes('down') || lower.includes('lag')) {
    return { text: 'var(--down)', bg: 'var(--down-bg)' };
  }
  if (lower.includes('bull') || lower.includes('up') || lower.includes('lead')) {
    return { text: 'var(--up)', bg: 'var(--up-bg)' };
  }
  return { text: 'var(--ink-2)', bg: 'var(--bg-subtle)' };
}

function corrPosPct(corr: number): number {
  if (!Number.isFinite(corr)) return 50;
  const clamped = Math.max(-1, Math.min(1, corr));
  return ((clamped + 1) / 2) * 100;
}

export function MacroVitalsBand({
  vitals,
  crossMarket,
  ihsgDate,
}: MacroVitalsBandProps) {
  const eido = vitals.eido_vs_ihsg;
  const vix = vitals.vix;
  const spread = vitals.id_us_spread_10y;
  const reserves = vitals.bi_reserves;

  const vixStyle = vixRegimeColor(vix.regime);
  const eidoBadge = eidoSignalStyle(eido.signal);
  const max5dMag = Math.max(
    1,
    Math.abs(eido.eido_ret_5d_pct),
    Math.abs(eido.ihsg_ret_5d_pct),
  );
  const maxResMag = Math.max(1, Math.abs(reserves.mom_pct), Math.abs(reserves.yoy_pct));

  const corrItems = [
    { label: '60d', value: crossMarket.corr_ihsg_fx_60d, opacity: 1 },
    { label: '1Y (252d)', value: crossMarket.corr_ihsg_fx_252d, opacity: 0.78 },
    { label: '2005-2026', value: crossMarket.corr_ihsg_fx_all, opacity: 0.56 },
  ];

  return (
    <section aria-labelledby="macro-vitals-heading" className="rp-band">
      <div className="rp-band-head">
        <div>
          <p
            className="text-[11px] font-semibold tracking-[0.06em] uppercase"
            style={{ color: 'var(--muted)' }}
          >
            Macro Vital Signs
          </p>
          <h2 id="macro-vitals-heading" className="rp-band-title mt-0.5">
            What global and local forces sit behind today&apos;s risk band?
          </h2>
        </div>
        <p className="rp-band-sub">
          Four live interpreted signals plus the same-date equity-Rupiah link.
        </p>
      </div>

      {/* 4-column hairline vital grid - zero boxed cards */}
      <div className="rp-vitals-grid">
        {/* 1. EIDO vs IHSG */}
        <article className="rp-vital-cell">
          <div className="flex items-start justify-between gap-2">
            <div>
              <h3
                className="text-[12.5px] font-semibold"
                style={{ color: 'var(--ink)' }}
              >
                Offshore ETF vs IHSG (5d)
              </h3>
              <p className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
                Is New York pricing Indonesia differently?
              </p>
            </div>
            <span
              className="rounded-full px-2 py-0.5 text-[11px] font-semibold whitespace-nowrap"
              style={{ color: eidoBadge.text, backgroundColor: eidoBadge.bg }}
            >
              {eido.signal}
            </span>
          </div>

          <div className="mt-3 flex items-baseline gap-2.5">
            <span
              className="font-mono-num text-[24px] leading-none font-bold tracking-[-0.025em]"
              style={{ color: 'var(--ink)' }}
            >
              ${eido.eido_close.toFixed(2)}
            </span>
            <span
              className={`font-mono-num text-[12px] font-semibold ${signClass(eido.lead_diff_pp)}`}
            >
              {formatSignedPp(eido.lead_diff_pp, 2)} gap
            </span>
          </div>

          {/* Dual 5-day zero-centered comparison bars */}
          <div className="mt-3 space-y-2 text-[11.5px]">
            {[
              { label: 'EIDO 5d', val: eido.eido_ret_5d_pct },
              { label: 'IHSG 5d', val: eido.ihsg_ret_5d_pct },
            ].map((row) => {
              const halfW = (Math.abs(row.val) / max5dMag) * 48;
              const isPos = row.val >= 0;
              return (
                <div key={row.label} className="space-y-0.5">
                  <div className="flex justify-between">
                    <span style={{ color: 'var(--muted)' }}>{row.label}</span>
                    <span
                      className={`font-mono-num font-semibold ${signClass(row.val)}`}
                    >
                      {formatSignedPct(row.val, 2)}
                    </span>
                  </div>
                  <div className="rp-zero-track" aria-hidden="true">
                    <span className="rp-zero-mid" />
                    <span
                      className="rp-zero-fill"
                      style={{
                        left: isPos ? '50%' : `${50 - halfW}%`,
                        width: `${Math.max(1.5, halfW)}%`,
                        backgroundColor: isPos ? 'var(--up)' : 'var(--down)',
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          <p className="mt-2.5 text-[11px]" style={{ color: 'var(--muted)' }}>
            EIDO US close {formatShortDate(eido.latest_date)} (America/New_York)
            vs IHSG{ihsgDate ? ` ${formatShortDate(ihsgDate)}` : ''} (Asia/Jakarta),
            5d comparison.
          </p>
          <p
            className="mt-1.5 text-[12.5px] leading-snug"
            style={{ color: 'var(--ink-2)' }}
          >
            {eido.interpretation}
          </p>
        </article>

        {/* 2. VIX Global Fear */}
        <article className="rp-vital-cell">
          <div className="flex items-start justify-between gap-2">
            <div>
              <h3
                className="text-[12.5px] font-semibold"
                style={{ color: 'var(--ink)' }}
              >
                Global Volatility (VIX)
              </h3>
              <p className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
                How calm are global equity markets?
              </p>
            </div>
            <span
              className="rounded-full px-2 py-0.5 text-[11px] font-semibold whitespace-nowrap"
              style={{ color: vixStyle.text, backgroundColor: vixStyle.bg }}
            >
              {vix.regime}
            </span>
          </div>

          <div className="mt-3 flex items-baseline gap-2.5">
            <span
              className="font-mono-num text-[24px] leading-none font-bold tracking-[-0.025em]"
              style={{ color: 'var(--ink)' }}
            >
              {vix.level.toFixed(2)}
            </span>
            <span
              className="font-mono-num text-[12px] font-medium"
              style={{ color: 'var(--muted)' }}
            >
              20d {formatSignedPct(vix.chg_20d, 1)}
            </span>
          </div>

          <div className="mt-3 space-y-1">
            <div className="flex justify-between text-[11.5px]">
              <span style={{ color: 'var(--muted)' }}>1Y percentile</span>
              <span
                className="font-mono-num font-semibold"
                style={{ color: 'var(--ink)' }}
              >
                {vix.pct_252d.toFixed(1)}th pct
              </span>
            </div>
            <div className="rp-pct-track" aria-hidden="true">
              <span
                className="rp-pct-fill"
                style={{
                  width: `${clampPct(vix.pct_252d)}%`,
                  backgroundColor: vixStyle.text,
                }}
              />
              <span
                className="rp-pct-marker"
                style={{ left: `${clampPct(vix.pct_252d)}%` }}
              />
            </div>
            <div
              className="flex justify-between font-mono-num text-[10.5px]"
              style={{ color: 'var(--muted)' }}
            >
              <span>0% calm</span>
              <span>50%</span>
              <span>100% stress</span>
            </div>
          </div>

          <p className="mt-2.5 text-[11px]" style={{ color: 'var(--muted)' }}>
            Latest US close {formatShortDate(vix.latest_date)}.
          </p>
          <p
            className="mt-1.5 text-[12.5px] leading-snug"
            style={{ color: 'var(--ink-2)' }}
          >
            {vix.interpretation}
          </p>
        </article>

        {/* 3. ID-US 10Y Carry Spread */}
        <article className="rp-vital-cell">
          <div>
            <h3
              className="text-[12.5px] font-semibold"
              style={{ color: 'var(--ink)' }}
            >
              ID-US 10Y Yield Cushion
            </h3>
            <p className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
              How much extra yield supports the Rupiah?
            </p>
          </div>

          <div className="mt-3 flex items-baseline gap-2.5">
            <span
              className="font-mono-num text-[24px] leading-none font-bold tracking-[-0.025em]"
              style={{ color: 'var(--ink)' }}
            >
              {spread.spread_pp.toFixed(2)} pp
            </span>
            <span
              className="font-mono-num text-[11.5px]"
              style={{ color: 'var(--muted)' }}
            >
              ID {spread.id10y_pct.toFixed(2)}% / US {spread.us10y_pct.toFixed(2)}%
            </span>
          </div>

          <div className="mt-3 space-y-1">
            <div className="flex justify-between text-[11.5px]">
              <span style={{ color: 'var(--muted)' }}>
                5Y percentile (month-end US 10Y)
              </span>
              <span
                className="font-mono-num font-semibold"
                style={{ color: 'var(--ink)' }}
              >
                {spread.spread_pct_60m.toFixed(1)}th pct
              </span>
            </div>
            <div className="rp-pct-track" aria-hidden="true">
              <span
                className="rp-pct-fill"
                style={{
                  width: `${clampPct(spread.spread_pct_60m)}%`,
                  backgroundColor:
                    spread.spread_pct_60m < 25 ? 'var(--warn)' : 'var(--up)',
                }}
              />
              <span
                className="rp-pct-marker"
                style={{ left: `${clampPct(spread.spread_pct_60m)}%` }}
              />
            </div>
            <div
              className="flex justify-between font-mono-num text-[10.5px]"
              style={{ color: 'var(--muted)' }}
            >
              <span>Thin</span>
              <span>US 20d {formatSignedNumber(spread.us10y_chg_20d_bps, 0)} bps</span>
              <span>Wide</span>
            </div>
          </div>

          <p className="mt-2.5 text-[11px]" style={{ color: 'var(--muted)' }}>
            ID 10Y monthly avg {formatShortDate(spread.id10y_date)} vs US 10Y
            daily {formatShortDate(spread.us10y_date)}.
          </p>
          <p
            className="mt-1.5 text-[12.5px] leading-snug"
            style={{ color: 'var(--ink-2)' }}
          >
            {spread.interpretation}
          </p>
        </article>

        {/* 4. BI FX Reserves (Ex-Gold) */}
        <article className="rp-vital-cell">
          <div>
            <h3
              className="text-[12.5px] font-semibold"
              style={{ color: 'var(--ink)' }}
            >
              BI FX Reserves (Ex-Gold)
            </h3>
            <p className="text-[11.5px]" style={{ color: 'var(--muted)' }}>
              How thick is the dollar defense buffer?
            </p>
          </div>

          <div className="mt-3 flex items-baseline gap-2.5">
            <span
              className="font-mono-num text-[24px] leading-none font-bold tracking-[-0.025em]"
              style={{ color: 'var(--ink)' }}
            >
              ${reserves.usd_bn.toFixed(2)} bn
            </span>
          </div>

          <div className="mt-3 space-y-2 text-[11.5px]">
            {[
              { label: 'MoM pace', val: reserves.mom_pct },
              { label: 'YoY pace', val: reserves.yoy_pct },
            ].map((row) => {
              const halfW = (Math.abs(row.val) / maxResMag) * 48;
              const isPos = row.val >= 0;
              return (
                <div key={row.label} className="space-y-0.5">
                  <div className="flex justify-between">
                    <span style={{ color: 'var(--muted)' }}>{row.label}</span>
                    <span
                      className={`font-mono-num font-semibold ${signClass(row.val)}`}
                    >
                      {formatSignedPct(row.val, 2)}
                    </span>
                  </div>
                  <div className="rp-zero-track" aria-hidden="true">
                    <span className="rp-zero-mid" />
                    <span
                      className="rp-zero-fill"
                      style={{
                        left: isPos ? '50%' : `${50 - halfW}%`,
                        width: `${Math.max(1.5, halfW)}%`,
                        backgroundColor: isPos ? 'var(--up)' : 'var(--down)',
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          <p className="mt-2.5 text-[11px]" style={{ color: 'var(--muted)' }}>
            Ex-gold reserves ({formatShortDate(reserves.latest_month)}, simple
            MoM / YoY).
          </p>
          <p
            className="mt-1.5 text-[12.5px] leading-snug"
            style={{ color: 'var(--ink-2)' }}
          >
            {reserves.interpretation}
          </p>
        </article>
      </div>

      {/* Cross-market correlation strip */}
      <div
        className="mt-5 grid grid-cols-1 gap-5 border-t pt-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)] lg:items-center"
        style={{ borderColor: 'var(--line-soft)' }}
      >
        <div>
          <h3
            className="text-[13.5px] font-semibold"
            style={{ color: 'var(--ink)' }}
          >
            Do IHSG drops and Rupiah weakness strike together?
          </h3>
          <p
            className="mt-1 text-[12.5px] leading-snug"
            style={{ color: 'var(--ink-2)' }}
          >
            {crossMarket.interpretation}
          </p>
          <p className="mt-1 text-[11.5px]" style={{ color: 'var(--muted)' }}>
            Descriptive same-date link (ECB fixing ~19:15-20:15 WIB vs IDX 16:00
            WIB close), not a predictive lead.{' '}
            <span className="font-mono-num">
              n={crossMarket.n_overlap_days.toLocaleString('en-US')}
            </span>{' '}
            overlapping days.
          </p>
        </div>

        <div>
          <div className="mb-2 flex flex-wrap gap-x-6 gap-y-1.5 text-[12.5px]">
            {corrItems.map((item) => (
              <div key={item.label} className="flex items-baseline gap-2">
                <span style={{ color: 'var(--muted)' }}>{item.label}</span>
                <span
                  className={`font-mono-num font-bold ${signClass(item.value)}`}
                >
                  {formatSignedNumber(item.value, 2)}
                </span>
              </div>
            ))}
          </div>

          <div
            className="rp-zero-track rp-corr-track"
            role="img"
            aria-label={`IHSG and USD/IDR correlation: 60d ${crossMarket.corr_ihsg_fx_60d.toFixed(2)}, 1Y ${crossMarket.corr_ihsg_fx_252d.toFixed(2)}, all-time ${crossMarket.corr_ihsg_fx_all.toFixed(2)}`}
          >
            <span className="rp-zero-mid" />
            {corrItems.map((item) => {
              const pos = corrPosPct(item.value);
              const isPos = item.value >= 0;
              return (
                <span
                  key={item.label}
                  className="rp-corr-dot"
                  style={{
                    left: `${pos}%`,
                    backgroundColor: isPos ? 'var(--up)' : 'var(--down)',
                    opacity: item.opacity,
                  }}
                />
              );
            })}
          </div>
          <div
            className="mt-1 flex justify-between font-mono-num text-[10.5px]"
            style={{ color: 'var(--muted)' }}
          >
            <span>-1.0 opposite move</span>
            <span>0.0 independent</span>
            <span>+1.0 same direction</span>
          </div>
        </div>
      </div>
    </section>
  );
}

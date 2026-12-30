import type {
  AssetKey,
  KilledClaim,
  ProofModelRecord,
  RiskTier,
} from '../types/snapshot';

const idrIntegerFmt = new Intl.NumberFormat('en-US', {
  maximumFractionDigits: 0,
});

const idrOneDecFmt = new Intl.NumberFormat('en-US', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

const idrTwoDecFmt = new Intl.NumberFormat('en-US', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const indexOneDecFmt = new Intl.NumberFormat('en-US', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

const indexTwoDecFmt = new Intl.NumberFormat('en-US', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const usdIntegerFmt = new Intl.NumberFormat('en-US', {
  maximumFractionDigits: 0,
});

const SHORT_MONTHS = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
];

/**
 * Simple arithmetic percentage change vs spot: ((level / spot) - 1) * 100.
 * Never substitute raw log-return percentages from p*_pct fields on UI labels.
 */
export function pctFromSpot(level: number, spot: number): number {
  if (!Number.isFinite(level) || !Number.isFinite(spot) || spot === 0) {
    return 0;
  }
  return (level / spot - 1) * 100;
}

export function signClass(value: number): 'delta-up' | 'delta-down' | '' {
  if (!Number.isFinite(value)) return '';
  if (value > 0.0001) return 'delta-up';
  if (value < -0.0001) return 'delta-down';
  return '';
}

export interface FormatRpOptions {
  decimals?: 0 | 1 | 2;
  signed?: boolean;
}

export function formatRp(
  value: number,
  decimalsOrOptions: 0 | 1 | 2 | FormatRpOptions = 0,
): string {
  const decimals: 0 | 1 | 2 =
    typeof decimalsOrOptions === 'number'
      ? decimalsOrOptions
      : (decimalsOrOptions.decimals ?? 0);
  const signed =
    typeof decimalsOrOptions === 'object' && decimalsOrOptions.signed === true;

  if (!Number.isFinite(value)) return 'Rp 0';
  const scale = Math.pow(10, decimals);
  const roundedScaled = Math.round(Math.abs(value) * scale);
  if (roundedScaled === 0) {
    return decimals === 2 ? 'Rp 0.00' : decimals === 1 ? 'Rp 0.0' : 'Rp 0';
  }
  const roundedAbs = roundedScaled / scale;
  const formatted =
    decimals === 2
      ? idrTwoDecFmt.format(roundedAbs)
      : decimals === 1
        ? idrOneDecFmt.format(roundedAbs)
        : idrIntegerFmt.format(roundedAbs);
  const prefix = value < 0 ? '-' : signed ? '+' : '';
  return `${prefix}Rp ${formatted}`;
}

export function formatRpCompact(value: number): string {
  const sign = value < 0 ? '-' : '';
  const abs = Math.abs(value);
  if (abs >= 1_000_000_000_000) {
    return `${sign}Rp ${(abs / 1_000_000_000_000).toFixed(2)}T`;
  }
  if (abs >= 1_000_000_000) {
    return `${sign}Rp ${(abs / 1_000_000_000).toFixed(2)}B`;
  }
  if (abs >= 1_000_000) {
    return `${sign}Rp ${(abs / 1_000_000).toFixed(1)}M`;
  }
  return formatRp(value, 0);
}

export function formatUsd(value: number): string {
  return `$${usdIntegerFmt.format(Math.round(value))}`;
}

export function formatIndex(value: number, decimals: 1 | 2 = 2): string {
  return decimals === 2
    ? indexTwoDecFmt.format(value)
    : indexOneDecFmt.format(value);
}

export function formatLevel(
  asset: AssetKey,
  value: number,
  noPrefix = false,
): string {
  if (!Number.isFinite(value)) return '-';
  const rounded = idrIntegerFmt.format(Math.round(value));
  return asset === 'usd_idr' && !noPrefix ? `Rp ${rounded}` : rounded;
}

export function formatLevelPrecise(
  asset: AssetKey,
  value: number,
  noPrefix = false,
): string {
  if (!Number.isFinite(value)) return '-';
  const formatted = indexOneDecFmt.format(value);
  return asset === 'usd_idr' && !noPrefix ? `Rp ${formatted}` : formatted;
}

export function formatSpot(asset: AssetKey, value: number): string {
  if (!Number.isFinite(value)) return '-';
  return asset === 'usd_idr'
    ? `Rp ${idrOneDecFmt.format(value)}`
    : indexTwoDecFmt.format(value);
}

export function formatSignedPct(value: number, decimals = 1): string {
  if (!Number.isFinite(value)) return '-';
  const halfStep = Math.pow(10, -decimals) / 2;
  if (Math.abs(value) < halfStep) {
    return `0.${'0'.repeat(Math.max(0, decimals))}%`;
  }
  return `${value > 0 ? '+' : '-'}${Math.abs(value).toFixed(decimals)}%`;
}

export function formatSignedNumber(value: number, decimals = 2): string {
  if (!Number.isFinite(value)) return '-';
  const halfStep = Math.pow(10, -decimals) / 2;
  if (Math.abs(value) < halfStep) {
    return (0).toFixed(decimals);
  }
  return `${value > 0 ? '+' : '-'}${Math.abs(value).toFixed(decimals)}`;
}

export function formatSignedPp(value: number, decimals = 2): string {
  if (!Number.isFinite(value)) return '-';
  return `${formatSignedNumber(value, decimals)} pp`;
}

export function formatPct(value: number, decimals = 1): string {
  return `${value.toFixed(decimals)}%`;
}

export function formatShortDate(isoDate: string): string {
  const parts = isoDate.split('-');
  const year = Number(parts[0]);
  const month = Number(parts[1]);
  const day = parts[2] ? Number(parts[2]) : 1;
  if (!Number.isFinite(year) || !Number.isFinite(month)) {
    return isoDate;
  }
  const monthLabel = SHORT_MONTHS[month - 1] ?? parts[1];
  if (parts.length === 2) {
    return `${monthLabel} ${year}`;
  }
  return `${day} ${monthLabel} ${year}`;
}

export function formatDayMonth(isoDate: string): string {
  const parts = isoDate.split('-');
  if (parts.length !== 3) return isoDate;
  const monthIdx = Number(parts[1]) - 1;
  const day = Number(parts[2]);
  return `${day} ${SHORT_MONTHS[monthIdx] ?? parts[1]}`;
}

export function formatMonthYear(isoDate: string): string {
  const parts = isoDate.split('-');
  if (parts.length < 2) return isoDate;
  const monthIdx = Number(parts[1]) - 1;
  const yr = (parts[0] ?? '').slice(2);
  return `${SHORT_MONTHS[monthIdx] ?? parts[1]} '${yr}`;
}

export function tierStyle(tier: RiskTier): {
  bg: string;
  text: string;
  border: string;
  dot: string;
} {
  if (tier === 'High') {
    return {
      bg: 'var(--down-bg)',
      text: 'var(--down)',
      border: 'var(--down)',
      dot: 'var(--down)',
    };
  }
  if (tier === 'Watch') {
    return {
      bg: 'var(--warn-bg)',
      text: 'var(--warn)',
      border: 'var(--warn)',
      dot: 'var(--warn)',
    };
  }
  return {
    bg: 'var(--up-bg)',
    text: 'var(--up)',
    border: 'var(--up)',
    dot: 'var(--up)',
  };
}

export function plainKilledReason(claim: KilledClaim): string {
  switch (claim.task_key) {
    case 'fx_q95_60d':
      return 'Neither volatility nor macro models beat a simple historical average over 60 trading days.';
    case 'ihsg_q05_60d':
      return 'Macro models trailed a simple historical average by -7.85% on 60-day severe pullbacks.';
    case 'fx_prob_60d_gt5':
      return 'Ranking accuracy was worse than a coin flip; macro models trailed the volatility baseline by -9.37%.';
    case 'ihsg_prob_60d_lt_m10':
      return 'Volatility signals missed the minimum accuracy bar and macro models performed worse than chance.';
    case 'emp_prob_next_gt_q85':
      return 'Next-month crisis alerts matched a coin flip; Bank Indonesia currency pressure is shown as history only.';
    default:
      return claim.reason.replace(/\bAUROC\b/g, 'ranking accuracy');
  }
}

export function plainModelStatusLabel(model: ProofModelRecord): string {
  if (model.s13_status === 'PROVISIONAL_PASS') {
    return 'Experimental macro overlay';
  }
  if (model.events !== undefined) {
    return '20-day volatility risk indicator';
  }
  return 'Primary volatility band';
}

export function plainBaselineName(code: string): string {
  switch (code) {
    case 'b1':
      return 'Flat historical average';
    case 'b2':
      return 'Rolling volatility model';
    case 'b3':
      return 'Multi-horizon volatility model';
    default:
      return 'Volatility baseline';
  }
}

export function technicalBaselineName(code: string): string {
  switch (code) {
    case 'b1':
      return 'B1 (Expanding constant quantile / base rate)';
    case 'b2':
      return 'B2 (FHS-EWMA volatility)';
    case 'b3':
      return 'B3 (HAR-RV volatility)';
    default:
      return code;
  }
}

export function technicalCandidateName(code: string): string {
  switch (code) {
    case 'm1':
      return 'M1 (Regularized Dual LP Quantile / Logistic Regression)';
    case 'm2':
      return 'M2 (HistGradientBoosting)';
    default:
      return code;
  }
}

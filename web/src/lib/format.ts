import type { KilledClaim, ProofModelRecord, RiskTier } from '../types/snapshot';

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

export function formatRp(value: number, decimals: 0 | 1 | 2 = 0): string {
  const abs = Math.abs(value);
  const formatted =
    decimals === 2
      ? idrTwoDecFmt.format(abs)
      : decimals === 1
        ? idrOneDecFmt.format(abs)
        : idrIntegerFmt.format(Math.round(abs));
  return `${value < 0 ? '-' : ''}Rp ${formatted}`;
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
  return decimals === 2 ? indexTwoDecFmt.format(value) : indexOneDecFmt.format(value);
}

export function formatSignedPct(value: number, decimals = 2): string {
  const sign = value > 0 ? '+' : '';
  return `${sign}${value.toFixed(decimals)}%`;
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
  const months = [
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
  const monthLabel = months[month - 1] ?? parts[1];
  if (parts.length === 2) {
    return `${monthLabel} ${year}`;
  }
  return `${day} ${monthLabel} ${year}`;
}

export function tierStyle(tier: RiskTier): {
  bg: string;
  text: string;
  border: string;
  dot: string;
} {
  if (tier === 'High') {
    return {
      bg: 'var(--danger-soft)',
      text: 'var(--danger)',
      border: 'oklch(0.53 0.18 28 / 0.30)',
      dot: 'var(--danger)',
    };
  }
  if (tier === 'Watch') {
    return {
      bg: 'var(--warn-soft)',
      text: 'var(--warn-ink)',
      border: 'oklch(0.66 0.14 75 / 0.40)',
      dot: 'var(--warn)',
    };
  }
  return {
    bg: 'var(--ok-soft)',
    text: 'var(--ok)',
    border: 'oklch(0.52 0.12 155 / 0.30)',
    dot: 'var(--ok)',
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

import type {
  AssetRiskSummary,
  EmpSeriesPoint,
  ParsedSeriesPoint,
} from '../types/snapshot';

export type AssetKey = 'usd_idr' | 'ihsg';
export type ChartRange = '1Y' | '3Y' | '5Y' | 'All';
export type EmpRange = '5Y' | '10Y' | 'All';

export interface UserPreferences {
  usdInvoiceAmount: number;
  ihsgPortfolioRp: number;
  selectedAsset: AssetKey;
  chartRange: ChartRange;
  showExperimentalOverlay: boolean;
}

export const MAX_USD_INVOICE = 1_000_000_000;
export const MAX_IHSG_PORTFOLIO_RP = 100_000_000_000_000;

export const DEFAULT_PREFERENCES: UserPreferences = {
  usdInvoiceAmount: 100_000,
  ihsgPortfolioRp: 500_000_000,
  selectedAsset: 'ihsg',
  chartRange: '3Y',
  showExperimentalOverlay: false,
};

export const PREFS_STORAGE_KEY = 'risk_pulse_prefs_v1';

export function loadPreferences(): UserPreferences {
  try {
    const raw = window.localStorage.getItem(PREFS_STORAGE_KEY);
    if (!raw) {
      return DEFAULT_PREFERENCES;
    }
    const parsed: unknown = JSON.parse(raw);
    if (typeof parsed !== 'object' || parsed === null) {
      return DEFAULT_PREFERENCES;
    }
    const rec = parsed as Record<string, unknown>;
    const usd =
      typeof rec.usdInvoiceAmount === 'number' &&
      Number.isFinite(rec.usdInvoiceAmount) &&
      rec.usdInvoiceAmount >= 0
        ? Math.min(rec.usdInvoiceAmount, MAX_USD_INVOICE)
        : DEFAULT_PREFERENCES.usdInvoiceAmount;
    const ihsg =
      typeof rec.ihsgPortfolioRp === 'number' &&
      Number.isFinite(rec.ihsgPortfolioRp) &&
      rec.ihsgPortfolioRp >= 0
        ? Math.min(rec.ihsgPortfolioRp, MAX_IHSG_PORTFOLIO_RP)
        : DEFAULT_PREFERENCES.ihsgPortfolioRp;
    const selectedAsset: AssetKey =
      rec.selectedAsset === 'ihsg' ? 'ihsg' : 'usd_idr';
    const chartRange: ChartRange =
      rec.chartRange === '1Y' ||
      rec.chartRange === '3Y' ||
      rec.chartRange === '5Y' ||
      rec.chartRange === 'All'
        ? rec.chartRange
        : DEFAULT_PREFERENCES.chartRange;
    const showExperimentalOverlay = rec.showExperimentalOverlay === true;

    return {
      usdInvoiceAmount: usd,
      ihsgPortfolioRp: ihsg,
      selectedAsset,
      chartRange,
      showExperimentalOverlay,
    };
  } catch {
    return DEFAULT_PREFERENCES;
  }
}

export function savePreferences(prefs: UserPreferences): void {
  try {
    window.localStorage.setItem(PREFS_STORAGE_KEY, JSON.stringify(prefs));
  } catch {
    // Ignore storage quota or private browsing errors gracefully.
  }
}

export interface FxExposureImpact {
  currentCostRp: number;
  worst1in10ExtraRp: number;
  worst1in20ExtraRp: number;
  worst1in10TotalRp: number;
  worst1in20TotalRp: number;
  expMacroExtraRp: number;
}

export interface IhsgExposureImpact {
  currentValueRp: number;
  worst1in10LossRp: number;
  worst1in20LossRp: number;
  worst1in10RemainingRp: number;
  worst1in20RemainingRp: number;
  expMacro60dLossRp: number;
}

export function calculateFxImpact(
  usdAmount: number,
  fx: AssetRiskSummary,
): FxExposureImpact {
  const safeUsd = Number.isFinite(usdAmount) && usdAmount > 0 ? usdAmount : 0;
  const currentCostRp = safeUsd * fx.spot;
  const worst1in10TotalRp = safeUsd * fx.band_1in10_20d_level;
  const worst1in20TotalRp = safeUsd * fx.band_1in20_20d_level;
  const worst1in10ExtraRp = Math.max(0, worst1in10TotalRp - currentCostRp);
  const worst1in20ExtraRp = Math.max(0, worst1in20TotalRp - currentCostRp);
  const expMacroExtraRp = Math.max(0, safeUsd * (fx.exp_macro_level - fx.spot));

  return {
    currentCostRp,
    worst1in10ExtraRp,
    worst1in20ExtraRp,
    worst1in10TotalRp,
    worst1in20TotalRp,
    expMacroExtraRp,
  };
}

export function calculateIhsgImpact(
  portfolioRp: number,
  ihsg: AssetRiskSummary,
): IhsgExposureImpact {
  const safeRp = Number.isFinite(portfolioRp) && portfolioRp > 0 ? portfolioRp : 0;
  const pct1in10 = Math.abs(Math.min(0, ihsg.band_1in10_20d_pct)) / 100;
  const pct1in20 = Math.abs(Math.min(0, ihsg.band_1in20_20d_pct)) / 100;
  const pctExp60d = Math.abs(Math.min(0, ihsg.exp_macro_pct)) / 100;

  const worst1in10LossRp = safeRp * pct1in10;
  const worst1in20LossRp = safeRp * pct1in20;
  const expMacro60dLossRp = safeRp * pctExp60d;

  return {
    currentValueRp: safeRp,
    worst1in10LossRp,
    worst1in20LossRp,
    worst1in10RemainingRp: Math.max(0, safeRp - worst1in10LossRp),
    worst1in20RemainingRp: Math.max(0, safeRp - worst1in20LossRp),
    expMacro60dLossRp,
  };
}

function subtractYearsIso(isoDate: string, years: number): string {
  const [yStr, mStr = '01', dStr = '01'] = isoDate.split('-');
  const y = Number(yStr) - years;
  return `${String(y).padStart(4, '0')}-${mStr}-${dStr}`;
}

export function filterSeriesByRange(
  points: ParsedSeriesPoint[],
  range: ChartRange,
): ParsedSeriesPoint[] {
  if (points.length === 0 || range === 'All') {
    return points;
  }
  const latest = points[points.length - 1];
  if (!latest) {
    return points;
  }
  const years = range === '1Y' ? 1 : range === '3Y' ? 3 : 5;
  const cutoff = subtractYearsIso(latest.date, years);
  return points.filter((pt) => pt.date >= cutoff);
}

export function filterEmpByRange(
  points: EmpSeriesPoint[],
  range: EmpRange,
): EmpSeriesPoint[] {
  if (points.length === 0 || range === 'All') {
    return points;
  }
  const latest = points[points.length - 1];
  if (!latest) {
    return points;
  }
  const years = range === '5Y' ? 5 : 10;
  const [yStr, mStr = '01'] = latest.month.split('-');
  const cutoff = `${String(Number(yStr) - years).padStart(4, '0')}-${mStr}`;
  return points.filter((pt) => pt.month >= cutoff);
}

export function buildSegmentedPath(
  points: Array<{ x: number; y: number | null }>,
): string {
  const segments: string[] = [];
  let inSegment = false;

  for (const pt of points) {
    if (pt.y === null || !Number.isFinite(pt.y) || !Number.isFinite(pt.x)) {
      inSegment = false;
      continue;
    }
    const cmd = inSegment ? 'L' : 'M';
    segments.push(`${cmd}${pt.x.toFixed(1)},${pt.y.toFixed(1)}`);
    inSegment = true;
  }

  return segments.join(' ');
}

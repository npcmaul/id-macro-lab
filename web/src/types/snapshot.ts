export type RiskTier = 'Calm' | 'Watch' | 'High';

export interface SourceFreshness {
  source: string;
  series: string;
  latest_date: string;
  rows: number;
  status: string;
  exchange_timezone?: string;
}

export interface DataFreshness {
  as_of_date: string;
  sources: {
    usdidr_d: SourceFreshness;
    ihsg_d: SourceFreshness;
    eido_d: SourceFreshness;
    us10y_d: SourceFreshness;
    vix_d: SourceFreshness;
    id10y_m: SourceFreshness;
    id_reserves_m: SourceFreshness;
    id_cpi_m: SourceFreshness;
  };
}

export type SeriesRow = [
  date: string,
  level: number,
  band1in10: number,
  band1in20: number,
  band1in20Pct: number,
  probTailPct: number,
  expMacroBand: number | null,
];

export interface ParsedSeriesPoint {
  date: string;
  level: number;
  band1in10: number;
  band1in20: number;
  band1in20Pct: number;
  probTailPct: number;
  expMacroBand: number | null;
}

export interface AssetSeriesPayload {
  columns: string[];
  rows: SeriesRow[];
}

export interface AssetRiskSummary {
  as_of_date: string;
  spot: number;
  ret_5d_pct: number;
  ret_20d_pct: number;
  ret_60d_pct: number;
  dd_60d_pct: number;
  dd_252d_pct: number;
  vol_20d_pct: number;
  ewma_daily_vol_pct: number;
  ewma_ann_vol_pct: number;
  band_1in10_20d_pct: number;
  band_1in10_20d_level: number;
  band_1in20_20d_pct: number;
  band_1in20_20d_level: number;
  band_1in10_har_pct: number;
  band_1in10_har_level: number;
  prob_tail_20d_pct: number;
  base_rate_20d_pct: number;
  risk_tier: RiskTier;
  exp_macro_pct: number;
  exp_macro_level: number;
  n_post_oos_days: number;
  series: AssetSeriesPayload;
}

export interface FxMacroOverlay {
  task_key: string;
  label: string;
  is_experimental: boolean;
  dm_p_lt_005: boolean;
  dm_nw_t: number;
  horizon_days: number;
  worst_case_pct: number;
  worst_case_level_rp: number;
  baseline_ewma_pct: number;
  diff_vs_baseline_pp: number;
  oos_skill_vs_bl_pct: number;
  oos_tail_rate_pct: number;
  disclosure: string;
}

export interface IhsgMacroOverlay {
  task_key: string;
  label: string;
  is_experimental: boolean;
  dm_p_lt_005: boolean;
  dm_nw_t: number;
  horizon_days: number;
  worst_case_pct: number;
  worst_case_level_pts: number;
  oos_skill_vs_bl_pct: number;
  oos_tail_rate_pct: number;
  disclosure: string;
}

export interface EmpSeriesPoint {
  month: string;
  emp_z: number;
  regime: RiskTier;
  usdidr_mom_pct: number;
  reserves_mom_pct: number;
}

export interface EmpContext {
  is_forecast: false;
  disclosure: string;
  latest_month: string;
  latest_emp_z: number;
  latest_regime: RiskTier;
  latest_usdidr_mom_pct: number;
  latest_reserves_mom_pct: number;
  series: EmpSeriesPoint[];
}

export interface ProofModelRecord {
  task_key: string;
  plain_name: string;
  s13_status: 'PROVISIONAL_PASS' | 'DEMOTE_TO_MONITOR';
  best_baseline: string;
  best_candidate: string;
  n_oos: number;
  oos_span: [string, string];
  bl_skill_vs_b1_pct: number;
  cand_skill_vs_bl_pct: number;
  cand_skill_vs_b1_pct?: number;
  nominal_tail_rate_pct?: number;
  bl_observed_tail_pct?: number;
  bl_coverage_error_pp?: number;
  cand_observed_tail_pct?: number;
  events?: number;
  base_rate_pct?: number;
  bl_auroc?: number;
  cand_auroc?: number;
  dm_nw_t: number | null;
  dm_p_lt_005: boolean;
}

export interface ProofLedger {
  eval_cutoff: string;
  max_oos_date: string;
  headline: string;
  counts_primary_13: {
    PASS: number;
    DEMOTE_TO_MONITOR: number;
    KILL: number;
  };
  models: ProofModelRecord[];
}

export interface KilledClaim {
  task_key: string;
  plain_name: string;
  verdict: 'KILL';
  n_oos: number;
  cand_skill_vs_b1_pct?: number;
  cand_skill_vs_bl_pct?: number;
  bl_auroc?: number;
  cand_auroc?: number;
  reason: string;
}

export interface RiskSnapshot {
  schema_version: 1;
  product: string;
  as_of_date: string;
  data_freshness: DataFreshness;
  usd_idr: AssetRiskSummary;
  ihsg: AssetRiskSummary;
  experimental_overlays: {
    fx_20d_extreme_macro: FxMacroOverlay;
    ihsg_60d_drawdown_macro: IhsgMacroOverlay;
  };
  emp_context: EmpContext;
  proof_ledger: ProofLedger;
  killed_claims: KilledClaim[];
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

function validateSeriesRows(series: unknown, expectedSecondCol: 'spot' | 'close'): void {
  if (!isRecord(series)) {
    throw new Error('Missing asset series object');
  }
  const cols = series.columns;
  const rows = series.rows;
  if (!Array.isArray(cols) || cols[0] !== 'date' || cols[1] !== expectedSecondCol) {
    throw new Error(`Unexpected series columns (expected second column "${expectedSecondCol}")`);
  }
  if (!Array.isArray(rows) || rows.length === 0) {
    throw new Error('Asset series rows must be a non-empty array');
  }
  for (let i = 0; i < rows.length; i += 1) {
    const row = rows[i];
    if (
      !Array.isArray(row) ||
      row.length < 7 ||
      typeof row[0] !== 'string' ||
      !isFiniteNumber(row[1]) ||
      !isFiniteNumber(row[2]) ||
      !isFiniteNumber(row[3]) ||
      !isFiniteNumber(row[4]) ||
      !isFiniteNumber(row[5]) ||
      (row[6] !== null && !isFiniteNumber(row[6]))
    ) {
      throw new Error(`Malformed series row at index ${i}`);
    }
  }
}

export function parseRiskSnapshot(raw: unknown): RiskSnapshot {
  if (!isRecord(raw)) {
    throw new Error('Snapshot payload must be a JSON object');
  }
  if (raw.schema_version !== 1) {
    throw new Error(`Unsupported snapshot schema version: ${String(raw.schema_version)}`);
  }
  if (typeof raw.as_of_date !== 'string' || raw.as_of_date.length < 10) {
    throw new Error('Missing snapshot as_of_date');
  }
  if (!isRecord(raw.usd_idr) || !isRecord(raw.ihsg)) {
    throw new Error('Missing usd_idr or ihsg blocks');
  }
  if (!isFiniteNumber(raw.usd_idr.spot) || !isFiniteNumber(raw.ihsg.spot)) {
    throw new Error('Missing finite spot values for usd_idr or ihsg');
  }

  validateSeriesRows(raw.usd_idr.series, 'spot');
  validateSeriesRows(raw.ihsg.series, 'close');

  if (!isRecord(raw.emp_context) || raw.emp_context.is_forecast !== false) {
    throw new Error('BI EMP context must explicitly enforce is_forecast === false');
  }
  if (!Array.isArray(raw.emp_context.series) || raw.emp_context.series.length === 0) {
    throw new Error('BI EMP series must be non-empty');
  }
  if (!isRecord(raw.experimental_overlays)) {
    throw new Error('Missing experimental_overlays block');
  }
  const fxOverlay = raw.experimental_overlays.fx_20d_extreme_macro;
  const ihsgOverlay = raw.experimental_overlays.ihsg_60d_drawdown_macro;
  if (
    !isRecord(fxOverlay) ||
    !isFiniteNumber(fxOverlay.worst_case_level_rp) ||
    !isRecord(ihsgOverlay) ||
    !isFiniteNumber(ihsgOverlay.worst_case_level_pts)
  ) {
    throw new Error('Malformed experimental_overlays schema');
  }
  if (!isRecord(raw.proof_ledger) || !Array.isArray(raw.proof_ledger.models)) {
    throw new Error('Missing proof_ledger.models');
  }
  if (!Array.isArray(raw.killed_claims) || raw.killed_claims.length !== 5) {
    throw new Error('Expected exactly 5 permanently excluded killed claims');
  }

  return raw as unknown as RiskSnapshot;
}

export function extractSeriesPoints(series: AssetSeriesPayload): ParsedSeriesPoint[] {
  return series.rows.map((row) => ({
    date: row[0],
    level: row[1],
    band1in10: row[2],
    band1in20: row[3],
    band1in20Pct: row[4],
    probTailPct: row[5],
    expMacroBand: row[6],
  }));
}

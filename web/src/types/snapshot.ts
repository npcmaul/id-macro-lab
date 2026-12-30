export type RiskTier = 'Calm' | 'Watch' | 'High';

export type AssetKey = 'usd_idr' | 'ihsg';

export type AnalogKey = 'gfc_2008' | 'taper_2013' | 'covid_2020' | 'curr_2026';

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

export interface ForwardFanStep {
  step: number;
  date: string;
  p05: number;
  p10: number;
  p25: number;
  p50: number;
  p75: number;
  p90: number;
  p95: number;
  p05_pct: number;
  p10_pct: number;
  p50_pct: number;
  p90_pct: number;
  p95_pct: number;
}

export interface TerminalDistributionBin {
  low: number;
  high: number;
  mid: number;
  prob_pct: number;
}

export interface TerminalDistribution {
  horizon_days: number;
  n_historical_paths: number;
  bins: TerminalDistributionBin[];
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
  fan_basis: string;
  forward_fan: ForwardFanStep[];
  terminal_distribution: TerminalDistribution;
  series: AssetSeriesPayload;
}

export interface MacroVitals {
  bi_reserves: {
    latest_month: string;
    usd_bn: number;
    mom_pct: number;
    yoy_pct: number;
    interpretation: string;
  };
  eido_vs_ihsg: {
    latest_date: string;
    eido_close: number;
    eido_ret_5d_pct: number;
    eido_ret_20d_pct: number;
    ihsg_ret_5d_pct: number;
    lead_diff_pp: number;
    signal: string;
    interpretation: string;
  };
  id_us_spread_10y: {
    id10y_date: string;
    id10y_pct: number;
    us10y_date: string;
    us10y_pct: number;
    spread_pp: number;
    spread_pct_60m: number;
    us10y_chg_20d_bps: number;
    interpretation: string;
  };
  vix: {
    latest_date: string;
    level: number;
    chg_20d: number;
    pct_252d: number;
    regime: string;
    interpretation: string;
  };
}

export interface CrossMarketStats {
  basis: string;
  n_overlap_days: number;
  corr_ihsg_fx_60d: number;
  corr_ihsg_fx_252d: number;
  corr_ihsg_fx_all: number;
  interpretation: string;
}

export interface CrisisAnalogEpisode {
  label: string;
  anchor_date: string;
  anchor_level: number;
  extreme_date: string;
  extreme_level: number;
  pct_move: number;
  points: Array<[tradingDay: number, indexedLevel: number]>;
}

export type CrisisAnalogSet = Record<AnalogKey, CrisisAnalogEpisode>;

export interface CrisisAnalogs {
  ihsg: CrisisAnalogSet;
  usd_idr: CrisisAnalogSet;
}

/**
 * Column order from build_live_risk_snapshot.py:
 * [date, px, band_1in10, band_1in20, exp_macro_band, breach_1in20, breach_1in10]
 * NOTE: Indices 2,3 are (1-in-10, 1-in-20), whereas indices 5,6 are (1-in-20, 1-in-10).
 * Always parse via parseReplayRow / extractReplayPoints so breach flags cannot be swapped.
 */
export type Live2026ReplayRow = [
  date: string,
  price: number,
  band1in10: number,
  band1in20: number,
  expMacroBand: number | null,
  breach1in20: 0 | 1 | null,
  breach1in10: 0 | 1 | null,
];

export interface ParsedReplayPoint {
  date: string;
  price: number;
  band1in10: number;
  band1in20: number;
  expMacroBand: number | null;
  breach1in20: 0 | 1 | null;
  breach1in10: 0 | 1 | null;
}

export interface Live2026ReplayAsset {
  start_date: string;
  start_level: number;
  ytd_pct: number;
  n_eval: number;
  hit_1in10_pct: number;
  hit_1in20_pct: number;
  rows: Live2026ReplayRow[];
}

export interface Live2026Replay {
  ihsg: Live2026ReplayAsset;
  usd_idr: Live2026ReplayAsset;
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
  macro_vitals: MacroVitals;
  cross_market: CrossMarketStats;
  crisis_analogs: CrisisAnalogs;
  live_2026_replay: Live2026Replay;
  experimental_overlays: {
    fx_20d_extreme_macro: FxMacroOverlay;
    ihsg_60d_drawdown_macro: IhsgMacroOverlay;
  };
  emp_context: EmpContext;
  proof_ledger: ProofLedger;
  killed_claims: KilledClaim[];
}

const ANALOG_KEYS: readonly AnalogKey[] = [
  'gfc_2008',
  'taper_2013',
  'covid_2020',
  'curr_2026',
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

function isBreachFlag(value: unknown): value is 0 | 1 | null {
  return value === null || value === 0 || value === 1;
}

function validateSeriesRows(
  series: unknown,
  expectedSecondCol: 'spot' | 'close',
): void {
  if (!isRecord(series)) {
    throw new Error('Missing asset series object');
  }
  const cols = series.columns;
  const rows = series.rows;
  if (
    !Array.isArray(cols) ||
    cols[0] !== 'date' ||
    cols[1] !== expectedSecondCol
  ) {
    throw new Error(
      `Unexpected series columns (expected second column "${expectedSecondCol}")`,
    );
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

function validateFanAndDist(asset: Record<string, unknown>, name: string): void {
  if (typeof asset.fan_basis !== 'string' || asset.fan_basis.length === 0) {
    throw new Error(`Missing ${name}.fan_basis`);
  }
  const fan = asset.forward_fan;
  if (!Array.isArray(fan) || fan.length !== 21) {
    throw new Error(`Expected ${name}.forward_fan to have 21 steps (h=0..20)`);
  }
  for (let i = 0; i < fan.length; i += 1) {
    const step = fan[i];
    if (
      !isRecord(step) ||
      step.step !== i ||
      typeof step.date !== 'string' ||
      !isFiniteNumber(step.p05) ||
      !isFiniteNumber(step.p10) ||
      !isFiniteNumber(step.p25) ||
      !isFiniteNumber(step.p50) ||
      !isFiniteNumber(step.p75) ||
      !isFiniteNumber(step.p90) ||
      !isFiniteNumber(step.p95)
    ) {
      throw new Error(`Malformed ${name}.forward_fan step at index ${i}`);
    }
  }
  const dist = asset.terminal_distribution;
  if (!isRecord(dist) || !Array.isArray(dist.bins) || dist.bins.length !== 16) {
    throw new Error(`Expected ${name}.terminal_distribution with 16 bins`);
  }
  for (let i = 0; i < dist.bins.length; i += 1) {
    const bin = dist.bins[i];
    if (
      !isRecord(bin) ||
      !isFiniteNumber(bin.low) ||
      !isFiniteNumber(bin.high) ||
      !isFiniteNumber(bin.mid) ||
      !isFiniteNumber(bin.prob_pct)
    ) {
      throw new Error(
        `Malformed ${name}.terminal_distribution bin at index ${i}`,
      );
    }
  }
}

function validateMacroVitals(vitals: unknown): void {
  if (!isRecord(vitals)) {
    throw new Error('Missing macro_vitals block');
  }
  const eido = vitals.eido_vs_ihsg;
  const vix = vitals.vix;
  const spread = vitals.id_us_spread_10y;
  const reserves = vitals.bi_reserves;
  if (
    !isRecord(eido) ||
    !isFiniteNumber(eido.eido_close) ||
    !isRecord(vix) ||
    !isFiniteNumber(vix.level) ||
    !isRecord(spread) ||
    !isFiniteNumber(spread.spread_pp) ||
    !isRecord(reserves) ||
    !isFiniteNumber(reserves.usd_bn)
  ) {
    throw new Error('Malformed macro_vitals sub-blocks');
  }
}

function validateCrossMarket(cross: unknown): void {
  if (
    !isRecord(cross) ||
    !isFiniteNumber(cross.n_overlap_days) ||
    !isFiniteNumber(cross.corr_ihsg_fx_60d) ||
    !isFiniteNumber(cross.corr_ihsg_fx_252d) ||
    !isFiniteNumber(cross.corr_ihsg_fx_all)
  ) {
    throw new Error('Malformed cross_market block');
  }
}

function validateCrisisAnalogs(analogs: unknown): void {
  if (!isRecord(analogs)) {
    throw new Error('Missing crisis_analogs block');
  }
  for (const asset of ['ihsg', 'usd_idr'] as const) {
    const set = analogs[asset];
    if (!isRecord(set)) {
      throw new Error(`Missing crisis_analogs.${asset}`);
    }
    for (const ep of ANALOG_KEYS) {
      const item = set[ep];
      if (
        !isRecord(item) ||
        typeof item.label !== 'string' ||
        typeof item.anchor_date !== 'string' ||
        typeof item.extreme_date !== 'string' ||
        !isFiniteNumber(item.pct_move) ||
        !Array.isArray(item.points) ||
        item.points.length === 0
      ) {
        throw new Error(`Malformed crisis_analogs.${asset}.${ep}`);
      }
      for (let i = 0; i < item.points.length; i += 1) {
        const pt = item.points[i];
        if (
          !Array.isArray(pt) ||
          pt.length < 2 ||
          !isFiniteNumber(pt[0]) ||
          !isFiniteNumber(pt[1])
        ) {
          throw new Error(
            `Malformed crisis_analogs.${asset}.${ep} point at index ${i}`,
          );
        }
      }
    }
  }
}

function validateReplayAsset(asset: unknown, name: string): void {
  if (
    !isRecord(asset) ||
    typeof asset.start_date !== 'string' ||
    !isFiniteNumber(asset.ytd_pct) ||
    !isFiniteNumber(asset.n_eval) ||
    !isFiniteNumber(asset.hit_1in10_pct) ||
    !isFiniteNumber(asset.hit_1in20_pct) ||
    !Array.isArray(asset.rows) ||
    asset.rows.length === 0
  ) {
    throw new Error(`Malformed live_2026_replay.${name}`);
  }
  for (let i = 0; i < asset.rows.length; i += 1) {
    const row = asset.rows[i];
    if (
      !Array.isArray(row) ||
      row.length < 7 ||
      typeof row[0] !== 'string' ||
      !isFiniteNumber(row[1]) ||
      !isFiniteNumber(row[2]) ||
      !isFiniteNumber(row[3]) ||
      (row[4] !== null && !isFiniteNumber(row[4])) ||
      !isBreachFlag(row[5]) ||
      !isBreachFlag(row[6])
    ) {
      throw new Error(`Malformed live_2026_replay.${name} row at index ${i}`);
    }
  }
}

export function parseRiskSnapshot(raw: unknown): RiskSnapshot {
  if (!isRecord(raw)) {
    throw new Error('Snapshot payload must be a JSON object');
  }
  if (raw.schema_version !== 1) {
    throw new Error(
      `Unsupported snapshot schema version: ${String(raw.schema_version)}`,
    );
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
  validateFanAndDist(raw.usd_idr, 'usd_idr');
  validateFanAndDist(raw.ihsg, 'ihsg');
  validateMacroVitals(raw.macro_vitals);
  validateCrossMarket(raw.cross_market);
  validateCrisisAnalogs(raw.crisis_analogs);

  if (!isRecord(raw.live_2026_replay)) {
    throw new Error('Missing live_2026_replay block');
  }
  validateReplayAsset(raw.live_2026_replay.ihsg, 'ihsg');
  validateReplayAsset(raw.live_2026_replay.usd_idr, 'usd_idr');

  if (!isRecord(raw.emp_context) || raw.emp_context.is_forecast !== false) {
    throw new Error(
      'BI EMP context must explicitly enforce is_forecast === false',
    );
  }
  if (
    !Array.isArray(raw.emp_context.series) ||
    raw.emp_context.series.length === 0
  ) {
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

export function extractSeriesPoints(
  series: AssetSeriesPayload,
): ParsedSeriesPoint[] {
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

/**
 * Explicit column-order mapping for live_2026_replay[asset].rows:
 * [0]=date, [1]=px, [2]=band_1in10, [3]=band_1in20, [4]=exp_macro_band,
 * [5]=breach_1in20, [6]=breach_1in10.
 */
export function parseReplayRow(row: Live2026ReplayRow): ParsedReplayPoint {
  return {
    date: row[0],
    price: row[1],
    band1in10: row[2],
    band1in20: row[3],
    expMacroBand: row[4],
    breach1in20: row[5],
    breach1in10: row[6],
  };
}

export function extractReplayPoints(
  replay: Live2026ReplayAsset,
): ParsedReplayPoint[] {
  return replay.rows.map(parseReplayRow);
}

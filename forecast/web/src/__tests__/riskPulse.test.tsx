import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import { BiPressureView } from '../components/BiPressureView';
import { HeroFanChart } from '../components/HeroFanChart';
import { MacroVitalsBand } from '../components/MacroVitalsBand';
import { TrackRecordView } from '../components/TrackRecordView';
import bundledSnapshotRaw from '../data/bundled_snapshot.json';
import {
  buildSegmentedPath,
  calculateFxImpact,
  calculateIhsgImpact,
  MAX_IHSG_PORTFOLIO_RP,
  MAX_USD_INVOICE,
  PREFS_STORAGE_KEY,
} from '../lib/exposure';
import { formatLevel, formatRp, formatSignedNumber, formatSignedPp, pctFromSpot } from '../lib/format';
import {
  extractReplayPoints,
  extractSeriesPoints,
  parseReplayRow,
  parseRiskSnapshot,
  type Live2026ReplayRow,
} from '../types/snapshot';

const FORBIDDEN_MAIN_VIEW_PATTERNS = [
  /\bS1\.1\b/,
  /\bS1\.2\b/,
  /\bS1\.3\b/,
  /\bS2\.0[bc]?\b/,
  /\bS2\.1\b/,
  /\bS2\.2\b/,
  /\bS2\.3[ab]?\b/,
  /\bQ2B\b/,
  /\bP1\b/,
  /\bP2\b/,
  /\bP3\b/,
  /\bB1\b/,
  /\bB2\b/,
  /\bB3\b/,
  /\bM1\b/,
  /\bM2\b/,
  /\bfx_q95_20d\b/,
  /\bihsg_q10_60d\b/,
  /\bemp_prob_next_gt_q85\b/,
  /Pinball Loss/i,
  /Brier Skill Score/i,
  /Koenker Dual LP/i,
  /Newey-West/i,
  /\bDM_NW\b/,
  /\bAUROC\b/,
  /\bPROVISIONAL_PASS\b/,
  /\bDEMOTE_TO_MONITOR\b/,
  /\bFHS-EWMA\b/,
  /\bHAR-RV\b/,
];

function mockLiveFetchSuccess() {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => bundledSnapshotRaw,
    }),
  );
}

describe('Rupiah & IHSG Risk Pulse v2 - Schema, Fan, Replay, Analogs, Zero-Jargon & Edge States', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
    document.documentElement.dataset.theme = 'dark';
  });

  it('parses the full S2.0b/S2.0c snapshot schema and rejects malformed payloads', () => {
    const parsed = parseRiskSnapshot(bundledSnapshotRaw);
    expect(parsed.as_of_date).toBe('2026-12-30');
    expect(parsed.usd_idr.spot).toBe(18471.6);
    expect(parsed.ihsg.spot).toBe(5151.49);
    expect(parsed.ihsg.forward_fan).toHaveLength(21);
    expect(parsed.usd_idr.forward_fan).toHaveLength(21);
    expect(parsed.ihsg.terminal_distribution.bins).toHaveLength(16);
    expect(parsed.usd_idr.terminal_distribution.bins).toHaveLength(16);
    expect(parsed.ihsg.fan_basis).toBe('close_to_close_fhs_ewma');
    expect(parsed.macro_vitals.eido_vs_ihsg.eido_close).toBe(10.08);
    expect(parsed.macro_vitals.vix.level).toBe(15.43);
    expect(parsed.macro_vitals.id_us_spread_10y.spread_pp).toBe(2.24);
    expect(parsed.macro_vitals.bi_reserves.usd_bn).toBe(135.66);
    expect(parsed.cross_market.n_overlap_days).toBe(5296);
    expect(parsed.crisis_analogs.ihsg.gfc_2008.pct_move).toBe(-60.73);
    expect(parsed.crisis_analogs.usd_idr.curr_2026.pct_move).toBe(10.51);
    expect(parsed.live_2026_replay.ihsg.hit_1in20_pct).toBe(23.3);
    expect(parsed.live_2026_replay.usd_idr.hit_1in20_pct).toBe(4.3);
    expect(parsed.emp_context.is_forecast).toBe(false);
    expect(parsed.killed_claims).toHaveLength(5);

    // Reject wrong fan step count
    const badFan = structuredClone(bundledSnapshotRaw) as Record<string, unknown>;
    ((badFan.ihsg as Record<string, unknown>).forward_fan as unknown[]).pop();
    expect(() => parseRiskSnapshot(badFan)).toThrow(/21 steps/);

    // Reject wrong bin count
    const badBins = structuredClone(bundledSnapshotRaw) as Record<string, unknown>;
    (
      ((badBins.usd_idr as Record<string, unknown>).terminal_distribution as Record<string, unknown>)
        .bins as unknown[]
    ).pop();
    expect(() => parseRiskSnapshot(badBins)).toThrow(/16 bins/);

    // Reject if is_forecast is tampered to true
    const badEmp = structuredClone(bundledSnapshotRaw) as Record<string, unknown>;
    (badEmp.emp_context as Record<string, unknown>).is_forecast = true;
    expect(() => parseRiskSnapshot(badEmp)).toThrow(/is_forecast/);

    // Reject invalid replay breach flag
    const badReplay = structuredClone(bundledSnapshotRaw) as Record<string, unknown>;
    const rows = (
      (badReplay.live_2026_replay as Record<string, unknown>).ihsg as Record<string, unknown>
    ).rows as unknown[][];
    const firstRow = rows[0];
    if (!firstRow) throw new Error('Expected at least one replay row');
    firstRow[5] = 2;
    expect(() => parseRiskSnapshot(badReplay)).toThrow(/live_2026_replay\.ihsg/);
  });

  it('maps reversed live_2026_replay columns explicitly without swapping breach flags', () => {
    const sampleRow: Live2026ReplayRow = [
      '2026-04-15',
      17500.0,
      17750.0, // idx 2: band_1in10
      17900.0, // idx 3: band_1in20
      18100.0, // idx 4: exp_macro_band
      0, // idx 5: breach_1in20 (NOT breached)
      1, // idx 6: breach_1in10 (breached)
    ];
    const mapped = parseReplayRow(sampleRow);
    expect(mapped.band1in10).toBe(17750.0);
    expect(mapped.band1in20).toBe(17900.0);
    expect(mapped.breach1in20).toBe(0);
    expect(mapped.breach1in10).toBe(1);

    const parsed = parseRiskSnapshot(bundledSnapshotRaw);
    const fxReplay = extractReplayPoints(parsed.live_2026_replay.usd_idr);
    const evalRows = fxReplay.filter((r) => r.breach1in20 !== null);
    expect(evalRows).toHaveLength(234);
    const b20Count = evalRows.filter((r) => r.breach1in20 === 1).length;
    const b10Count = evalRows.filter((r) => r.breach1in10 === 1).length;
    expect((b20Count / evalRows.length) * 100).toBeCloseTo(4.3, 1);
    expect((b10Count / evalRows.length) * 100).toBeCloseTo(12.8, 1);
  });

  it('computes simple arithmetic % changes vs spot (distinct from log-return p*_pct)', () => {
    const parsed = parseRiskSnapshot(bundledSnapshotRaw);
    const ihsgF20 = parsed.ihsg.forward_fan[20];
    if (!ihsgF20) throw new Error('Expected step 20 in forward_fan');
    const p05Simple = pctFromSpot(ihsgF20.p05, parsed.ihsg.spot);
    expect(p05Simple).toBeCloseTo(((4575.8 / 5151.49) - 1) * 100, 4);
    // Differs from raw log-return p05_pct (-11.85)
    expect(Math.abs(p05Simple - ihsgF20.p05_pct)).toBeGreaterThan(0.5);
    expect(p05Simple).toBeCloseTo(-11.175, 2);
  });

  it('handles early 2005 nulls in IHSG experimental macro band without NaN paths', () => {
    const parsed = parseRiskSnapshot(bundledSnapshotRaw);
    const ihsgPoints = extractSeriesPoints(parsed.ihsg.series);
    const nullCount = ihsgPoints.filter((p) => p.expMacroBand === null).length;
    expect(nullCount).toBe(8);

    const path = buildSegmentedPath(
      ihsgPoints.map((pt, i) => ({
        x: i * 2,
        y: pt.expMacroBand === null ? null : pt.expMacroBand / 100,
      })),
    );
    expect(path.startsWith('M')).toBe(true);
    expect(path).not.toContain('NaN');
    expect(path).not.toContain('null');
  });

  it('computes accurate Rupiah and IHSG exposure stress impacts', () => {
    const parsed = parseRiskSnapshot(bundledSnapshotRaw);
    const fxImpact = calculateFxImpact(100_000, parsed.usd_idr);
    expect(Math.round(fxImpact.currentCostRp)).toBe(1_847_160_000);
    expect(Math.round(fxImpact.worst1in10ExtraRp)).toBe(23_360_000);
    expect(Math.round(fxImpact.worst1in20ExtraRp)).toBe(33_080_000);

    const ihsgImpact = calculateIhsgImpact(500_000_000, parsed.ihsg);
    expect(Math.round(ihsgImpact.worst1in10LossRp)).toBe(53_250_000);
    expect(Math.round(ihsgImpact.worst1in20LossRp)).toBe(71_800_000);
  });

  it('renders all 3 hero chart modes, theme toggle, IHSG dip distinction, and enforces zero-jargon law', async () => {
    mockLiveFetchSuccess();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('2026-12-30')).toBeInTheDocument();
    });

    // Zero false stale alert on discontinued id_cpi_m
    expect(screen.queryByText(/stale/i)).not.toBeInTheDocument();

    // Default IHSG fan clearly separates terminal close fan from worst 20d dip floor
    expect(screen.getByText(/Two different risk floors:/i)).toBeInTheDocument();
    expect(screen.getAllByText(/4,575\.8/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/4,411\.6/).length).toBeGreaterThanOrEqual(1);

    const getVisibleTextWithoutClosedDetails = () => {
      const clone = document.body.cloneNode(true) as HTMLElement;
      clone.querySelectorAll('details:not([open])').forEach((el) => el.remove());
      return clone.textContent ?? '';
    };

    const checkNoJargon = () => {
      const visibleText = getVisibleTextWithoutClosedDetails();
      for (const pattern of FORBIDDEN_MAIN_VIEW_PATTERNS) {
        expect(visibleText).not.toMatch(pattern);
      }
      expect(visibleText).not.toMatch(/id_cpi_m/i);
    };

    // All 4 inline open-canvas bands render simultaneously (no LOWER_TABS)
    expect(
      screen.queryByRole('navigation', { name: /Detailed risk sections/i }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: /What global and local forces sit behind today's risk band/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: /What does a rough patch cost your cash flow or portfolio/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: /Has Bank Indonesia faced unusual currency defense pressure lately/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: /Why should I trust these risk bands - and what failed/i }),
    ).toBeInTheDocument();

    checkNoJargon();

    // Toggle dark -> light and verify localStorage persistence
    fireEvent.click(screen.getByRole('button', { name: /^Light$/i }));
    expect(document.documentElement.dataset.theme).toBe('light');
    expect(window.localStorage.getItem('rp2-theme')).toBe('light');

    // Toggle Macro test (unproven) ON -> disclaimer renders
    fireEvent.click(screen.getByRole('switch', { name: /Macro test \(unproven\)/i }));
    expect(
      screen.getByText(/not statistically significant at p < 0\.05/i),
    ).toBeInTheDocument();
    checkNoJargon();

    // Jump into 2026 Live Breach Replay from Right Hairline Rail
    fireEvent.click(
      screen.getByRole('button', { name: /Inspect every 2026 breach/i }),
    );
    expect(screen.getAllByText(/35\.2%/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/23\.3%/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/worst 20-day dip/i).length).toBeGreaterThanOrEqual(1);
    checkNoJargon();

    // Switch to USD/IDR and check close-to-close hit rates
    fireEvent.click(screen.getByRole('button', { name: /USD\/IDR/i }));
    expect(screen.getAllByText(/12\.8%/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/4\.3%/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/close-to-close/i).length).toBeGreaterThanOrEqual(1);
    checkNoJargon();

    // Switch to Crisis Analog Replay and verify hindsight anchor disclosure
    fireEvent.click(
      screen.getByRole('button', { name: /Crisis Analog Replay/i }),
    );
    expect(screen.getByText(/Hindsight anchor note:/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /2008 GFC \+/i }));
    checkNoJargon();

    // Native <details> Methodology & Audit Details accordion is CLOSED by default
    const summaryEl = screen.getByText(/Methodology & Audit Details/i);
    const detailsEl = summaryEl.closest('details');
    if (!detailsEl) throw new Error('Expected <details> wrapper on Methodology & Audit Details');
    expect(detailsEl).not.toHaveAttribute('open');
    fireEvent.click(summaryEl);
    expect(detailsEl).toHaveAttribute('open');
    expect(detailsEl.textContent).toMatch(/FHS-EWMA/);
    expect(detailsEl.textContent).toMatch(/HAR-RV/);
    expect(detailsEl.textContent).toMatch(/Pinball Loss/);
    expect(detailsEl.textContent).toMatch(/Newey-West/);
    expect(detailsEl.textContent).toMatch(/AUROC/);
    expect(detailsEl.textContent).toMatch(/fx_q90_60d/);
  });

  it('persists exposure edits to localStorage and restores state via Undo', async () => {
    mockLiveFetchSuccess();
    render(<App />);

    await waitFor(() => {
      expect(
        screen.getByLabelText(/USD invoice or foreign payable/i),
      ).toBeInTheDocument();
    });

    const usdInput = screen.getByLabelText(
      /USD invoice or foreign payable/i,
    ) as HTMLInputElement;
    expect(usdInput.value).toBe('100000');

    fireEvent.click(screen.getByRole('button', { name: '$500,000' }));
    expect(usdInput.value).toBe('500000');
    expect(
      JSON.parse(window.localStorage.getItem(PREFS_STORAGE_KEY) ?? '{}')
        .usdInvoiceAmount,
    ).toBe(500000);

    fireEvent.click(screen.getByRole('button', { name: /Reset defaults/i }));
    expect(usdInput.value).toBe('100000');

    fireEvent.click(screen.getByRole('button', { name: /^Undo$/i }));
    expect(usdInput.value).toBe('500000');
  });

  it('recovers gracefully with lazy bundled snapshot on fetch failure and clears error on Retry', async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new Error('Simulated offline network failure'))
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => bundledSnapshotRaw,
      });
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);

    await waitFor(() => {
      expect(
        screen.getByText(/Live refresh failed - showing cached snapshot/i),
      ).toBeInTheDocument();
    });

    expect(screen.getByText('Rp 18,471.6')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Retry live load/i }));

    await waitFor(() => {
      expect(
        screen.queryByText(/Live refresh failed - showing cached snapshot/i),
      ).not.toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it('labels open-ended histogram edge bins with <= firstBin.high and >= lastBin.low in axis and tooltip', () => {
    const parsed = parseRiskSnapshot(bundledSnapshotRaw);
    const asset = parsed.ihsg;
    const bins = asset.terminal_distribution.bins;
    const firstBin = bins[0];
    const lastBin = bins[bins.length - 1];
    if (!firstBin || !lastBin) {
      throw new Error('Expected 16 terminal distribution bins');
    }

    const expectedLowLabel = `<= ${formatLevel('ihsg', firstBin.high, true)}`;
    const expectedHighLabel = `>= ${formatLevel('ihsg', lastBin.low, true)}`;
    const wrongLowLabel = `<= ${formatLevel('ihsg', firstBin.low, true)}`;
    const wrongHighLabel = `>= ${formatLevel('ihsg', lastBin.high, true)}`;

    render(
      <HeroFanChart
        assetKey="ihsg"
        asset={asset}
        range="6M"
        showStructural={true}
        showMacro={false}
        width={860}
        height={410}
      />,
    );

    expect(screen.getByText(expectedLowLabel)).toBeInTheDocument();
    expect(screen.getByText(expectedHighLabel)).toBeInTheDocument();
    expect(screen.queryByText(wrongLowLabel)).not.toBeInTheDocument();
    expect(screen.queryByText(wrongHighLabel)).not.toBeInTheDocument();

    const svg = screen.getByRole('img', {
      name: /IHSG 6M history and 20-day forward close probability fan/i,
    });
    vi.spyOn(svg, 'getBoundingClientRect').mockReturnValue({
      x: 0,
      y: 0,
      left: 0,
      top: 0,
      right: 860,
      bottom: 410,
      width: 860,
      height: 410,
      toJSON: () => ({}),
    });

    // Hover bin 0 (bottom of histogram column: distX0 = 682, padT + plotH = 380)
    fireEvent(
      svg,
      new MouseEvent('pointermove', { bubbles: true, clientX: 692, clientY: 378 }),
    );
    expect(
      screen.getByText(`${expectedLowLabel} (open tail)`),
    ).toBeInTheDocument();

    // Hover bin 15 (top of histogram column: distX0 = 682, padT = 28)
    fireEvent(
      svg,
      new MouseEvent('pointermove', { bubbles: true, clientX: 692, clientY: 30 }),
    );
    expect(
      screen.getByText(`${expectedHighLabel} (open tail)`),
    ).toBeInTheDocument();
  });

  it('renders MacroVitalsBand disclosures, interpretations, cross-market caveat, and zero id_cpi_m', () => {
    const parsed = parseRiskSnapshot(bundledSnapshotRaw);
    const { container } = render(
      <MacroVitalsBand
        vitals={parsed.macro_vitals}
        crossMarket={parsed.cross_market}
        ihsgDate="2026-12-30"
      />,
    );
    const text = container.textContent ?? '';
    expect(text).toContain('America/New_York');
    expect(text).toContain('Asia/Jakarta');
    expect(text).toContain('29 Dec 2026');
    expect(text).toContain('IHSG 30 Dec 2026 (Asia/Jakarta)');
    expect(text).toContain('1 Nov 2026');
    expect(text).toContain('28 Dec 2026');
    expect(text).toContain('month-end US 10Y');
    expect(text).toMatch(/Ex-gold reserves/i);
    expect(text).toContain('ECB fixing ~19:15-20:15 WIB vs IDX 16:00 WIB close');
    expect(text).toContain(parsed.macro_vitals.eido_vs_ihsg.interpretation);
    expect(text).toContain(parsed.macro_vitals.vix.interpretation);
    expect(text).toContain(parsed.macro_vitals.id_us_spread_10y.interpretation);
    expect(text).toContain(parsed.macro_vitals.bi_reserves.interpretation);
    expect(text).toContain(parsed.cross_market.interpretation);
    expect(text).not.toMatch(/id_cpi_m/i);
  });

  it('supports BiPressureView keyboard ArrowLeft/ArrowRight inspection and historical-only disclosure', () => {
    const parsed = parseRiskSnapshot(bundledSnapshotRaw);
    const empKilled = parsed.killed_claims.find(
      (c) => c.task_key === 'emp_prob_next_gt_q85',
    );
    render(<BiPressureView emp={parsed.emp_context} empKilled={empKilled} />);

    expect(screen.getByText(/Historical Context Only/i)).toBeInTheDocument();
    expect(screen.getByText(/0\.458 ranking accuracy/i)).toBeInTheDocument();
    expect(screen.getByText('+1.0 defense line')).toBeInTheDocument();

    const region = screen.getByRole('region', {
      name: /Bank Indonesia monthly currency defense pressure history/i,
    });
    expect(screen.getAllByText('Oct 2026').length).toBeGreaterThanOrEqual(2);
    fireEvent.keyDown(region, { key: 'ArrowLeft' });
    expect(screen.getByText('Sep 2026')).toBeInTheDocument();
    fireEvent.keyDown(region, { key: 'ArrowRight' });
    expect(screen.getAllByText('Oct 2026').length).toBeGreaterThanOrEqual(2);
  });

  it('renders TrackRecordView calibration dot plot, 5 killed claims, collapsed jargon details, and safe negative signs', () => {
    const parsed = parseRiskSnapshot(bundledSnapshotRaw);
    const negProof = structuredClone(parsed.proof_ledger);
    const firstModel = negProof.models[0];
    if (!firstModel) throw new Error('Expected proof model');
    firstModel.dm_nw_t = -1.42;
    const negOverlay = {
      ...parsed.experimental_overlays.fx_20d_extreme_macro,
      diff_vs_baseline_pp: -0.75,
    };

    expect(formatSignedNumber(-1.42, 2)).toBe('-1.42');
    expect(formatSignedPp(-0.75, 2)).toBe('-0.75 pp');

    const { container } = render(
      <TrackRecordView
        proof={negProof}
        killedClaims={parsed.killed_claims}
        freshness={parsed.data_freshness}
        replay={parsed.live_2026_replay}
        fxOverlay={negOverlay}
      />,
    );

    expect(
      screen.getByRole('img', { name: /Calibration dot plot/i }),
    ).toBeInTheDocument();
    expect(screen.getByText(/5% target \(1-in-20\)/i)).toBeInTheDocument();
    expect(screen.getByText(/10% target \(1-in-10\)/i)).toBeInTheDocument();
    expect(screen.getByText(/worst intra-20-day drawdown floor/i)).toBeInTheDocument();
    expect(screen.getByText(/5 Permanently Killed/i)).toBeInTheDocument();
    expect(screen.getByText(/5 20d monitors \+ 1 60d reference; 4 plotted bands \+7\.3% to \+12\.2%/i)).toBeInTheDocument();
    expect(screen.getByText(/These 5 forecast targets failed/i)).toBeInTheDocument();
    expect(screen.getAllByText('-4.03%').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('-7.85%').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('-9.37%').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('-8.84%').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('-3.95%').length).toBeGreaterThanOrEqual(1);
    expect(
      container.querySelectorAll('div.md\\:hidden article').length,
    ).toBe(parsed.proof_ledger.models.length + parsed.killed_claims.length);

    const details = container.querySelector('details');
    if (!details) throw new Error('Expected <details> accordion');
    expect(details).not.toHaveAttribute('open');
    expect(details.textContent).toContain('-1.42');
    expect(details.textContent).toContain('-0.75 pp');
    expect(details.textContent).not.toContain('+-');
    expect(details.textContent).toContain('fx_q90_60d');
    expect(details.textContent).toContain('FHS-EWMA');
    expect(details.textContent).toContain('HAR-RV');
    expect(details.textContent).toContain('Pinball Loss');
    expect(details.textContent).toContain('Newey-West');
    expect(details.textContent).toContain('AUROC');
  });

  it('clamps live ExposureStressCheck inputs to loadPreferences upper caps and switches scenarios', async () => {
    mockLiveFetchSuccess();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByLabelText(/USD invoice or foreign payable/i)).toBeInTheDocument();
    });

    const usdInput = screen.getByLabelText(
      /USD invoice or foreign payable/i,
    ) as HTMLInputElement;
    const ihsgInput = screen.getByLabelText(
      /IHSG equity portfolio value/i,
    ) as HTMLInputElement;

    fireEvent.change(usdInput, { target: { value: String(MAX_USD_INVOICE * 5) } });
    expect(Number(usdInput.value)).toBe(MAX_USD_INVOICE);

    fireEvent.change(ihsgInput, {
      target: { value: String(MAX_IHSG_PORTFOLIO_RP * 3) },
    });
    expect(Number(ihsgInput.value)).toBe(MAX_IHSG_PORTFOLIO_RP);

    fireEvent.click(screen.getByRole('button', { name: '2008 GFC' }));
    expect(screen.getAllByText(/2008 GFC shock replay/i).length).toBeGreaterThanOrEqual(2);
    fireEvent.click(screen.getByRole('button', { name: 'Median' }));
    expect(screen.getAllByText(/20-day median close/i).length).toBeGreaterThanOrEqual(2);
    fireEvent.click(screen.getByRole('button', { name: /Reset defaults/i }));
    fireEvent.click(screen.getByRole('button', { name: '1-in-20' }));
    expect(screen.getByText('Rp 33,080,000 higher bill')).toBeInTheDocument();
    expect(screen.queryByText('+Rp 33,080,000')).not.toBeInTheDocument();
  });

  it('guards formatRp against negative/positive zero after rounding', () => {
    expect(formatRp(-0.2)).toBe('Rp 0');
    expect(formatRp(0, { signed: true })).toBe('Rp 0');
    expect(formatRp(-0.2, { signed: true })).toBe('Rp 0');
    expect(formatRp(1250, { signed: true })).toBe('+Rp 1,250');
    expect(formatRp(-1250, { signed: true })).toBe('-Rp 1,250');
  });
});

import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import bundledSnapshotRaw from '../data/bundled_snapshot.json';
import {
  buildSegmentedPath,
  calculateFxImpact,
  calculateIhsgImpact,
  PREFS_STORAGE_KEY,
} from '../lib/exposure';
import { extractSeriesPoints, parseRiskSnapshot } from '../types/snapshot';

const FORBIDDEN_MAIN_VIEW_PATTERNS = [
  /\bS1\.1\b/,
  /\bS1\.2\b/,
  /\bS1\.3\b/,
  /\bS2\.0\b/,
  /\bS2\.1\b/,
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

describe('Rupiah & IHSG Risk Pulse - Schema, Calculator, Zero-Jargon & Edge States', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it('parses the synced live snapshot schema and rejects malformed payloads', () => {
    const parsed = parseRiskSnapshot(bundledSnapshotRaw);
    expect(parsed.as_of_date).toBe('2026-12-30');
    expect(parsed.usd_idr.spot).toBe(18471.6);
    expect(parsed.ihsg.spot).toBe(5151.49);
    expect(parsed.usd_idr.series.columns[1]).toBe('spot');
    expect(parsed.ihsg.series.columns[1]).toBe('close');
    expect(parsed.experimental_overlays.fx_20d_extreme_macro.worst_case_level_rp).toBe(19298.8);
    expect(parsed.experimental_overlays.ihsg_60d_drawdown_macro.worst_case_level_pts).toBe(3735.5);
    expect(parsed.emp_context.is_forecast).toBe(false);
    expect(parsed.killed_claims).toHaveLength(5);

    // Reject if is_forecast is tampered to true
    const badEmp = structuredClone(bundledSnapshotRaw) as Record<string, unknown>;
    (badEmp.emp_context as Record<string, unknown>).is_forecast = true;
    expect(() => parseRiskSnapshot(badEmp)).toThrow(/is_forecast/);

    // Reject if ihsg.series second column is wrong
    const badIhsgCols = structuredClone(bundledSnapshotRaw) as Record<string, unknown>;
    ((badIhsgCols.ihsg as Record<string, unknown>).series as Record<string, unknown>).columns = [
      'date',
      'spot',
    ];
    expect(() => parseRiskSnapshot(badIhsgCols)).toThrow(/close/);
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

  it('enforces zero-jargon law and permanent exclusion of killed targets across all 3 main views', async () => {
    mockLiveFetchSuccess();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/As of 2026-12-30/)).toBeInTheDocument();
    });

    // Caveat #1 & #5 checks on Risk Pulse
    expect(
      screen.getByText(/20-day sharp-drop risk vs 2000-2026 history/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/20-day pullback risk vs 2000-2026 history/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/1Y drawdown -43\.6%/i)).toBeInTheDocument();
    expect(screen.queryByText(/stale/i)).not.toBeInTheDocument();

    // Verify zero killed claims on Risk Pulse
    expect(screen.queryByText(/60-day crash probability/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Next-month Bank Indonesia currency defense alert/i)).not.toBeInTheDocument();

    const checkNoJargon = () => {
      const bodyText = document.body.textContent ?? '';
      for (const pattern of FORBIDDEN_MAIN_VIEW_PATTERNS) {
        expect(bodyText).not.toMatch(pattern);
      }
    };

    // View 1: Risk Pulse
    checkNoJargon();

    // Toggle experimental overlay ON and switch to IHSG (Caveat #2)
    fireEvent.click(screen.getByRole('button', { name: /^IHSG$/ }));
    fireEvent.click(
      screen.getByRole('switch', { name: /Show experimental macro overlay/i }),
    );
    expect(
      screen.getByText(
        /Experimental macro model - modest backtest edge, not statistically significant at p < 0\.05/i,
      ),
    ).toBeInTheDocument();
    expect(
      screen.getAllByText(/Experimental 60-day macro floor \(1-in-10\)/i).length,
    ).toBeGreaterThanOrEqual(1);
    checkNoJargon();

    // View 2: BI Currency Pressure (Historical Context Only)
    fireEvent.click(screen.getByRole('button', { name: /BI Currency Pressure/i }));
    expect(
      screen.getByText(
        /Historical Context Only - monthly reserve and currency pressure tracks past defense episodes and does not predict next-month crises\./i,
      ),
    ).toBeInTheDocument();
    checkNoJargon();

    // View 3: 20-Year Track Record (Methodology collapsed by default)
    fireEvent.click(screen.getByRole('button', { name: /20-Year Track Record/i }));
    expect(
      screen.getByText(/Macro models significant at p < 0\.05/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/What Failed Our Backtest \(5 Permanently Excluded\)/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Next-month Bank Indonesia currency defense alert/i),
    ).toBeInTheDocument();
    checkNoJargon();

    // Technical audit details appear ONLY after expanding the Methodology accordion
    const accordionBtn = screen.getByRole('button', {
      name: /Methodology & Audit Details/i,
    });
    expect(accordionBtn).toHaveAttribute('aria-expanded', 'false');
    fireEvent.click(accordionBtn);
    expect(accordionBtn).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText(/Pinball Loss/i)).toBeInTheDocument();
    expect(screen.getByText(/fx_q95_20d/)).toBeInTheDocument();
  });

  it('persists exposure edits to localStorage and restores state via Undo', async () => {
    mockLiveFetchSuccess();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByLabelText(/USD invoice or foreign payable/i)).toBeInTheDocument();
    });

    const usdInput = screen.getByLabelText(
      /USD invoice or foreign payable/i,
    ) as HTMLInputElement;
    expect(usdInput.value).toBe('100000');

    // Click $500,000 preset
    fireEvent.click(screen.getByRole('button', { name: '$500,000' }));
    expect(usdInput.value).toBe('500000');
    expect(JSON.parse(window.localStorage.getItem(PREFS_STORAGE_KEY) ?? '{}').usdInvoiceAmount).toBe(500000);

    // Click Reset defaults
    fireEvent.click(screen.getByRole('button', { name: /Reset defaults/i }));
    expect(usdInput.value).toBe('100000');

    // Click Undo -> restores $500,000
    fireEvent.click(screen.getByRole('button', { name: /^Undo$/i }));
    expect(usdInput.value).toBe('500000');
  });

  it('recovers gracefully with bundled snapshot on fetch failure and clears error on Retry', async () => {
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

    // Bundled data still renders real risk numbers with zero dead-end
    expect(screen.getByText('Rp 18,471.60')).toBeInTheDocument();

    // Retry live load succeeds
    fireEvent.click(screen.getByRole('button', { name: /Retry live load/i }));

    await waitFor(() => {
      expect(screen.getByText(/Verified snapshot loaded/i)).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});

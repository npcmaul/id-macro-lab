import { AlertTriangle, CheckCircle2, RefreshCw, WifiOff } from 'lucide-react';
import type { SnapshotSource } from '../hooks/useRiskSnapshot';
import type { DataFreshness } from '../types/snapshot';

export type ActiveTab = 'pulse' | 'bi-pressure' | 'track-record';

interface HeaderNavProps {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  asOfDate: string | null;
  freshness: DataFreshness | null;
  source: SnapshotSource;
  isRefreshing: boolean;
  isOffline: boolean;
  errorMessage: string | null;
  onRetry: () => void;
}

const TABS: Array<{ id: ActiveTab; label: string; shortLabel: string }> = [
  { id: 'pulse', label: 'Risk Pulse', shortLabel: 'Risk Pulse' },
  {
    id: 'bi-pressure',
    label: 'BI Currency Pressure',
    shortLabel: 'BI Pressure',
  },
  {
    id: 'track-record',
    label: '20-Year Track Record',
    shortLabel: 'Track Record',
  },
];

export function HeaderNav({
  activeTab,
  onSelectTab,
  asOfDate,
  freshness,
  source,
  isRefreshing,
  isOffline,
  errorMessage,
  onRetry,
}: HeaderNavProps) {
  const ecbDate = freshness?.sources.usdidr_d.latest_date;
  const idxDate = freshness?.sources.ihsg_d.latest_date;
  const fredDailyDate = freshness?.sources.vix_d.latest_date;

  return (
    <header
      className="border-b"
      style={{
        backgroundColor: 'var(--surface)',
        borderColor: 'var(--border)',
      }}
    >
      <div className="mx-auto max-w-[1180px] px-4 sm:px-6">
        <div className="flex flex-col gap-4 py-5 md:flex-row md:items-end md:justify-between">
          <div>
            <p
              className="text-xs font-semibold tracking-[0.12em] uppercase"
              style={{ color: 'var(--accent)' }}
            >
              Indonesia Market Risk Instrument
            </p>
            <h1 className="font-display mt-1 text-2xl font-medium tracking-tight sm:text-3xl">
              Rupiah &amp; IHSG Risk Pulse
            </h1>
            <p
              className="mt-1 text-sm"
              style={{ color: 'var(--ink-muted)' }}
            >
              20-Day Indonesia Market Downside Monitor
            </p>
          </div>

          <nav
            aria-label="Primary sections"
            className="flex flex-wrap gap-1.5"
          >
            {TABS.map((tab) => {
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  aria-current={isActive ? 'page' : undefined}
                  onClick={() => onSelectTab(tab.id)}
                  className="min-h-[44px] cursor-pointer rounded-md px-3.5 py-2 text-sm font-medium transition-colors duration-150 active:scale-[0.98]"
                  style={{
                    backgroundColor: isActive
                      ? 'var(--ink)'
                      : 'transparent',
                    color: isActive ? 'var(--surface)' : 'var(--ink)',
                    border: isActive
                      ? '1px solid var(--ink)'
                      : '1px solid var(--border)',
                  }}
                >
                  <span className="sm:hidden">{tab.shortLabel}</span>
                  <span className="hidden sm:inline">{tab.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        <div
          aria-live="polite"
          className="flex flex-wrap items-center justify-between gap-2 border-t py-2.5 text-xs"
          style={{ borderColor: 'var(--border)' }}
        >
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
            <span className="font-mono-num font-medium">
              {asOfDate ? `As of ${asOfDate}` : 'Loading latest snapshot...'}
            </span>

            {freshness ? (
              <div className="flex flex-wrap items-center gap-1.5">
                <span
                  className="rounded px-2 py-0.5 font-mono-num text-[11px]"
                  style={{
                    backgroundColor: 'var(--surface-muted)',
                    color: 'var(--ink-muted)',
                    border: '1px solid var(--border)',
                  }}
                >
                  ECB {ecbDate}
                </span>
                <span
                  className="rounded px-2 py-0.5 font-mono-num text-[11px]"
                  style={{
                    backgroundColor: 'var(--surface-muted)',
                    color: 'var(--ink-muted)',
                    border: '1px solid var(--border)',
                  }}
                >
                  IDX {idxDate}
                </span>
                <span
                  className="rounded px-2 py-0.5 font-mono-num text-[11px]"
                  style={{
                    backgroundColor: 'var(--surface-muted)',
                    color: 'var(--ink-muted)',
                    border: '1px solid var(--border)',
                  }}
                >
                  FRED {fredDailyDate}
                </span>
              </div>
            ) : null}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {isOffline ? (
              <span
                className="inline-flex items-center gap-1.5 rounded px-2 py-0.5 font-medium"
                style={{
                  backgroundColor: 'var(--warn-soft)',
                  color: 'var(--warn-ink)',
                  border: '1px solid oklch(0.66 0.14 75 / 0.40)',
                }}
              >
                <WifiOff className="h-3.5 w-3.5" aria-hidden="true" />
                Offline - using bundled snapshot
              </span>
            ) : source === 'bundled-fallback' ? (
              <span
                className="inline-flex items-center gap-1.5 rounded px-2 py-0.5 font-medium"
                style={{
                  backgroundColor: 'var(--warn-soft)',
                  color: 'var(--warn-ink)',
                  border: '1px solid oklch(0.66 0.14 75 / 0.40)',
                }}
              >
                <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
                Live refresh failed - showing cached snapshot
              </span>
            ) : source === 'live' ? (
              <span
                className="inline-flex items-center gap-1.5 font-medium"
                style={{ color: 'var(--ok)' }}
              >
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                Verified snapshot loaded
              </span>
            ) : null}

            <button
              type="button"
              onClick={onRetry}
              disabled={isRefreshing}
              className="inline-flex min-h-[32px] cursor-pointer items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-60"
              style={{
                backgroundColor: 'var(--surface-muted)',
                color: 'var(--ink)',
                border: '1px solid var(--border)',
              }}
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${isRefreshing ? 'animate-spin' : ''}`}
                aria-hidden="true"
              />
              {source === 'bundled-fallback' ? 'Retry' : 'Refresh'}
            </button>
          </div>
        </div>

        {source === 'bundled-fallback' && errorMessage ? (
          <div
            role="status"
            aria-live="polite"
            className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-md px-3.5 py-2.5 text-xs"
            style={{
              backgroundColor: 'var(--warn-soft)',
              color: 'var(--warn-ink)',
              border: '1px solid oklch(0.66 0.14 75 / 0.45)',
            }}
          >
            <span>
              Could not fetch the latest live file ({errorMessage}). Displaying
              the bundled verified snapshot as of {asOfDate} so you can keep
              working uninterrupted.
            </span>
            <button
              type="button"
              onClick={onRetry}
              className="min-h-[36px] cursor-pointer rounded px-3 py-1 font-semibold"
              style={{
                backgroundColor: 'var(--ink)',
                color: 'var(--surface)',
              }}
            >
              Retry live load
            </button>
          </div>
        ) : null}
      </div>
    </header>
  );
}

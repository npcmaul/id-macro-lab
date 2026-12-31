import { Moon, RefreshCw, Sun, WifiOff } from 'lucide-react';
import type { SnapshotSource } from '../hooks/useRiskSnapshot';
import { formatDayMonth } from '../lib/format';
import type { DataFreshness } from '../types/snapshot';
import { BrandMark } from './BrandMark';

export type ThemeMode = 'dark' | 'light';

interface TopBarProps {
  theme: ThemeMode;
  onSetTheme: (theme: ThemeMode) => void;
  asOfDate: string | null;
  freshness: DataFreshness | null;
  source: SnapshotSource;
  isRefreshing: boolean;
  isOffline: boolean;
  errorMessage: string | null;
  onRetry: () => void;
}

export function TopBar({
  theme,
  onSetTheme,
  asOfDate,
  freshness,
  source,
  isRefreshing,
  isOffline,
  errorMessage,
  onRetry,
}: TopBarProps) {
  const showFallbackBanner = source === 'bundled-fallback' || isOffline;

  return (
    <header className="rp-topbar">
      <div className="rp-topbar-inner">
        <div className="flex min-w-0 items-center gap-2.5">
          <BrandMark />
          <span
            className="text-[15px] font-bold tracking-[-0.02em] whitespace-nowrap"
            style={{ color: 'var(--ink)' }}
          >
            Rupiah &amp; IHSG Risk Pulse
          </span>
          <span
            className="hidden h-3.5 w-px sm:inline-block"
            style={{ backgroundColor: 'var(--line)' }}
            aria-hidden="true"
          />
          <span
            className="hidden truncate text-[12.5px] md:inline"
            style={{ color: 'var(--muted)' }}
          >
            Indonesia 20-Day Risk Monitor
          </span>
        </div>

        <div className="flex items-center gap-2 sm:gap-3">
          {asOfDate ? (
            <span
              className="hidden items-center gap-1.5 text-[12px] whitespace-nowrap sm:inline-flex"
              style={{ color: 'var(--muted)' }}
            >
              <span
                className="h-1.5 w-1.5 rounded-full"
                style={{
                  backgroundColor:
                    source === 'bundled-fallback' || isOffline
                      ? 'var(--warn)'
                      : 'var(--up)',
                }}
                aria-hidden="true"
              />
              <span>
                Snapshot{' '}
                <strong
                  className="font-mono-num font-medium"
                  style={{ color: 'var(--ink)' }}
                >
                  {asOfDate}
                </strong>
                {freshness
                  ? ` (IHSG ${formatDayMonth(freshness.sources.ihsg_d.latest_date)}, FX ${formatDayMonth(freshness.sources.usdidr_d.latest_date)})`
                  : ''}
              </span>
            </span>
          ) : null}

          <button
            type="button"
            onClick={onRetry}
            disabled={isRefreshing}
            aria-label={isRefreshing ? 'Refreshing live snapshot' : 'Refresh live snapshot'}
            title={isRefreshing ? 'Refreshing...' : 'Refresh live snapshot'}
            className="inline-flex min-h-[40px] min-w-[40px] cursor-pointer items-center justify-center gap-1.5 border px-2.5 text-[12px] font-medium transition-colors duration-150 disabled:cursor-wait disabled:opacity-60"
            style={{
              borderColor: 'var(--line)',
              color: 'var(--ink-2)',
              borderRadius: '4px',
            }}
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${isRefreshing ? 'animate-spin' : ''}`}
              aria-hidden="true"
            />
            <span className="hidden sm:inline">Refresh</span>
          </button>

          <div
            role="group"
            aria-label="Color theme"
            className="inline-flex border p-0.5"
            style={{
              borderColor: 'var(--line)',
              borderRadius: '4px',
            }}
          >
            <button
              type="button"
              aria-pressed={theme === 'dark'}
              onClick={() => onSetTheme('dark')}
              className="inline-flex min-h-[40px] min-w-[40px] cursor-pointer items-center justify-center gap-1 px-2 text-[12px] font-medium sm:px-2.5"
              style={{
                borderRadius: '3px',
                backgroundColor:
                  theme === 'dark' ? 'var(--ink)' : 'transparent',
                color: theme === 'dark' ? 'var(--bg)' : 'var(--muted)',
              }}
            >
              <Moon className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Dark</span>
            </button>
            <button
              type="button"
              aria-pressed={theme === 'light'}
              onClick={() => onSetTheme('light')}
              className="inline-flex min-h-[40px] min-w-[40px] cursor-pointer items-center justify-center gap-1 px-2 text-[12px] font-medium sm:px-2.5"
              style={{
                borderRadius: '3px',
                backgroundColor:
                  theme === 'light' ? 'var(--ink)' : 'transparent',
                color: theme === 'light' ? 'var(--bg)' : 'var(--muted)',
              }}
            >
              <Sun className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Light</span>
            </button>
          </div>
        </div>
      </div>

      {showFallbackBanner ? (
        <div
          role="status"
          aria-live="polite"
          className="border-t"
          style={{
            borderColor: 'var(--line)',
            backgroundColor: 'var(--warn-bg)',
            color: 'var(--warn)',
          }}
        >
          <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2 px-4 py-2 text-[12px] sm:px-7">
            <span className="inline-flex items-center gap-2 font-medium">
              <WifiOff className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              {source === 'bundled-fallback'
                ? 'Live refresh failed - showing cached snapshot'
                : 'Offline - showing cached market readings'}
              {errorMessage ? (
                <span className="hidden opacity-80 md:inline">
                  ({errorMessage})
                </span>
              ) : null}
            </span>
            <button
              type="button"
              onClick={onRetry}
              className="min-h-[40px] cursor-pointer border px-3 text-[12px] font-semibold"
              style={{
                borderColor: 'var(--warn)',
                color: 'var(--warn)',
                borderRadius: '4px',
              }}
            >
              Retry live load
            </button>
          </div>
        </div>
      ) : null}
    </header>
  );
}

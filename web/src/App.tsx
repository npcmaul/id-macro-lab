import { domAnimation, LazyMotion, m, MotionConfig } from 'motion/react';
import { useCallback, useEffect, useState } from 'react';
import { BiPressureView } from './components/BiPressureView';
import { ExposureStressCheck } from './components/ExposureStressCheck';
import { HeroStage, type ChartMode } from './components/HeroStage';
import { LoadingSkeleton } from './components/LoadingSkeleton';
import { MarketSwitcher } from './components/MarketSwitcher';
import { TopBar, type ThemeMode } from './components/TopBar';
import { TrackRecordView } from './components/TrackRecordView';
import { UndoToast, type UndoEntry } from './components/UndoToast';
import { useRiskSnapshot } from './hooks/useRiskSnapshot';
import type { FanRange } from './lib/chartMath';
import {
  DEFAULT_PREFERENCES,
  loadPreferences,
  savePreferences,
  type AssetKey,
  type UserPreferences,
} from './lib/exposure';

type LowerSection = 'stress' | 'bi-pressure' | 'track-record';

const THEME_STORAGE_KEY = 'rp2-theme';

function loadInitialTheme(): ThemeMode {
  try {
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
    if (saved === 'light' || saved === 'dark') {
      return saved;
    }
  } catch {
    // Ignore storage access errors in restricted contexts.
  }
  return 'dark';
}

interface PrefsWithUndo {
  prefs: UserPreferences;
  undo: {
    entry: UndoEntry;
    previous: UserPreferences;
  } | null;
  nextUndoId: number;
}

const LOWER_TABS: Array<{ id: LowerSection; label: string }> = [
  { id: 'stress', label: 'Stress Simulator' },
  { id: 'bi-pressure', label: 'BI Currency Pressure' },
  { id: 'track-record', label: '20-Year Track Record' },
];

export function App() {
  const {
    snapshot,
    source,
    isRefreshing,
    isOffline,
    errorMessage,
    retry,
  } = useRiskSnapshot();

  const [theme, setTheme] = useState<ThemeMode>(loadInitialTheme);
  const [chartMode, setChartMode] = useState<ChartMode>('fan');
  const [fanRange, setFanRange] = useState<FanRange>('6M');
  const [showStructural, setShowStructural] = useState<boolean>(true);
  const [lowerSection, setLowerSection] = useState<LowerSection>('stress');
  const [state, setState] = useState<PrefsWithUndo>(() => {
    const loaded = loadPreferences();
    return {
      prefs: loaded,
      undo: null,
      nextUndoId: 1,
    };
  });

  const { prefs, undo } = state;

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // Ignore storage access errors in restricted contexts.
    }
  }, [theme]);

  useEffect(() => {
    savePreferences(prefs);
  }, [prefs]);

  const commitPrefsChange = useCallback(
    (
      updater: (prev: UserPreferences) => UserPreferences,
      messageFor: (prev: UserPreferences, next: UserPreferences) => string,
    ) => {
      setState((curr) => {
        const next = updater(curr.prefs);
        return {
          prefs: next,
          undo: {
            entry: {
              id: curr.nextUndoId,
              message: messageFor(curr.prefs, next),
            },
            previous: curr.prefs,
          },
          nextUndoId: curr.nextUndoId + 1,
        };
      });
    },
    [],
  );

  const handleUndo = useCallback(() => {
    setState((curr) => {
      if (!curr.undo) return curr;
      return {
        prefs: curr.undo.previous,
        undo: null,
        nextUndoId: curr.nextUndoId,
      };
    });
  }, []);

  const handleDismissUndo = useCallback(() => {
    setState((curr) => ({ ...curr, undo: null }));
  }, []);

  const handleSelectAsset = useCallback((asset: AssetKey) => {
    setState((curr) => ({
      ...curr,
      prefs: { ...curr.prefs, selectedAsset: asset },
    }));
  }, []);

  const handleToggleExperimental = useCallback(() => {
    commitPrefsChange(
      (prev) => ({
        ...prev,
        showExperimentalOverlay: !prev.showExperimentalOverlay,
      }),
      (_prev, next) =>
        next.showExperimentalOverlay
          ? 'Enabled macro test overlay (not p < 0.05 significant)'
          : 'Hid macro test overlay',
    );
  }, [commitPrefsChange]);

  const activeAssetKey: AssetKey = prefs.selectedAsset;

  return (
    <MotionConfig reducedMotion="user">
      <LazyMotion features={domAnimation}>
        <div
          className="min-h-screen"
          style={{ backgroundColor: 'var(--bg)', color: 'var(--ink-2)' }}
        >
          <TopBar
            theme={theme}
            onSetTheme={setTheme}
            asOfDate={snapshot?.as_of_date ?? null}
            freshness={snapshot?.data_freshness ?? null}
            source={source}
            isRefreshing={isRefreshing}
            isOffline={isOffline}
            errorMessage={errorMessage}
            onRetry={retry}
          />

          <main className="rp-canvas">
            {!snapshot ? (
              <div className="pt-6">
                <LoadingSkeleton />
              </div>
            ) : (
              <m.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.16, ease: [0.22, 1, 0.36, 1] }}
              >
                <MarketSwitcher
                  selectedAsset={activeAssetKey}
                  onSelectAsset={handleSelectAsset}
                  ihsg={snapshot.ihsg}
                  fx={snapshot.usd_idr}
                  replay={snapshot.live_2026_replay}
                />

                <HeroStage
                  assetKey={activeAssetKey}
                  asset={snapshot[activeAssetKey]}
                  replay={snapshot.live_2026_replay[activeAssetKey]}
                  analogs={snapshot.crisis_analogs[activeAssetKey]}
                  mode={chartMode}
                  onSelectMode={setChartMode}
                  range={fanRange}
                  onSelectRange={setFanRange}
                  showStructural={showStructural}
                  onToggleStructural={() => setShowStructural((v) => !v)}
                  showMacro={prefs.showExperimentalOverlay}
                  onToggleMacro={handleToggleExperimental}
                />

                {/* Temporary hairline navigation for lower bands until S2.3b renders all 4 bands inline */}
                <section className="pt-6">
                  <nav
                    aria-label="Detailed risk sections"
                    className="mb-5 flex flex-wrap gap-x-6 gap-y-1 border-b"
                    style={{ borderColor: 'var(--line)' }}
                  >
                    {LOWER_TABS.map((tab) => (
                      <button
                        key={tab.id}
                        type="button"
                        className="rp-mode-btn"
                        aria-pressed={lowerSection === tab.id}
                        onClick={() => setLowerSection(tab.id)}
                      >
                        {tab.label}
                      </button>
                    ))}
                  </nav>

                  {lowerSection === 'stress' ? (
                    <ExposureStressCheck
                      usdInvoiceAmount={prefs.usdInvoiceAmount}
                      ihsgPortfolioRp={prefs.ihsgPortfolioRp}
                      showExperimental={prefs.showExperimentalOverlay}
                      fx={snapshot.usd_idr}
                      ihsg={snapshot.ihsg}
                      onChangeUsdInvoice={(next, label) =>
                        commitPrefsChange(
                          (prev) => ({ ...prev, usdInvoiceAmount: next }),
                          () => label,
                        )
                      }
                      onChangeIhsgPortfolio={(next, label) =>
                        commitPrefsChange(
                          (prev) => ({ ...prev, ihsgPortfolioRp: next }),
                          () => label,
                        )
                      }
                      onResetDefaults={() =>
                        commitPrefsChange(
                          (prev) => ({
                            ...prev,
                            usdInvoiceAmount:
                              DEFAULT_PREFERENCES.usdInvoiceAmount,
                            ihsgPortfolioRp:
                              DEFAULT_PREFERENCES.ihsgPortfolioRp,
                          }),
                          () =>
                            'Reset exposure amounts to defaults ($100,000 / Rp 500M)',
                        )
                      }
                    />
                  ) : lowerSection === 'bi-pressure' ? (
                    <BiPressureView emp={snapshot.emp_context} />
                  ) : (
                    <TrackRecordView
                      proof={snapshot.proof_ledger}
                      killedClaims={snapshot.killed_claims}
                      freshness={snapshot.data_freshness}
                    />
                  )}
                </section>
              </m.div>
            )}
          </main>

          <footer
            className="border-t py-6 text-[12px]"
            style={{
              borderColor: 'var(--line)',
              color: 'var(--muted)',
            }}
          >
            <div className="mx-auto flex max-w-[1440px] flex-col gap-2 px-4 sm:flex-row sm:items-center sm:justify-between sm:px-7">
              <p>
                Information only. Not investment or hedging advice.
              </p>
              <p className="font-mono-num">
                Free verified feeds: ECB daily FX, IDX via Yahoo, FRED.
                {snapshot ? ` Snapshot ${snapshot.as_of_date}.` : ''}
              </p>
            </div>
          </footer>

          <UndoToast
            entry={undo?.entry ?? null}
            onUndo={handleUndo}
            onDismiss={handleDismissUndo}
          />
        </div>
      </LazyMotion>
    </MotionConfig>
  );
}

export default App;

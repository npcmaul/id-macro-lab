import { domAnimation, LazyMotion, m, MotionConfig } from 'motion/react';
import { useCallback, useEffect, useState } from 'react';
import { BiPressureView } from './components/BiPressureView';
import { DownsideBandChart } from './components/DownsideBandChart';
import { ExposureStressCheck } from './components/ExposureStressCheck';
import { HeaderNav, type ActiveTab } from './components/HeaderNav';
import { HeroRiskCards } from './components/HeroRiskCards';
import { LoadingSkeleton } from './components/LoadingSkeleton';
import { TrackRecordView } from './components/TrackRecordView';
import { UndoToast, type UndoEntry } from './components/UndoToast';
import { useRiskSnapshot } from './hooks/useRiskSnapshot';
import {
  DEFAULT_PREFERENCES,
  loadPreferences,
  savePreferences,
  type AssetKey,
  type ChartRange,
  type UserPreferences,
} from './lib/exposure';

interface PrefsWithUndo {
  prefs: UserPreferences;
  undo: {
    entry: UndoEntry;
    previous: UserPreferences;
  } | null;
  nextUndoId: number;
}

export function App() {
  const {
    snapshot,
    source,
    isRefreshing,
    isOffline,
    errorMessage,
    retry,
  } = useRiskSnapshot();

  const [activeTab, setActiveTab] = useState<ActiveTab>('pulse');
  const [state, setState] = useState<PrefsWithUndo>(() => ({
    prefs: loadPreferences(),
    undo: null,
    nextUndoId: 1,
  }));

  const { prefs, undo } = state;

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

  const handleSelectRange = useCallback((range: ChartRange) => {
    setState((curr) => ({
      ...curr,
      prefs: { ...curr.prefs, chartRange: range },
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
          ? 'Enabled experimental macro overlay (not p < 0.05 significant)'
          : 'Hid experimental macro overlay',
    );
  }, [commitPrefsChange]);

  const handleInspectAsset = useCallback((asset: AssetKey) => {
    setState((curr) => ({
      ...curr,
      prefs: { ...curr.prefs, selectedAsset: asset },
    }));
    const chartEl = document.getElementById('downside-band-chart');
    if (chartEl && typeof chartEl.scrollIntoView === 'function') {
      chartEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <LazyMotion features={domAnimation}>
        <div
          className="min-h-screen"
          style={{ backgroundColor: 'var(--bg)', color: 'var(--ink)' }}
        >
          <HeaderNav
            activeTab={activeTab}
            onSelectTab={setActiveTab}
            asOfDate={snapshot?.as_of_date ?? null}
            freshness={snapshot?.data_freshness ?? null}
            source={source}
            isRefreshing={isRefreshing}
            isOffline={isOffline}
            errorMessage={errorMessage}
            onRetry={retry}
          />

          <main className="mx-auto max-w-[1180px] px-4 py-6 sm:px-6 sm:py-8">
            {!snapshot ? (
              <LoadingSkeleton />
            ) : (
              <m.div
                key={activeTab}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.18, ease: [0.22, 1, 0.36, 1] }}
              >
                {activeTab === 'pulse' ? (
                  <div className="space-y-6">
                    <HeroRiskCards
                      fx={snapshot.usd_idr}
                      ihsg={snapshot.ihsg}
                      onInspectAsset={handleInspectAsset}
                    />

                    <DownsideBandChart
                      selectedAsset={prefs.selectedAsset}
                      onSelectAsset={handleSelectAsset}
                      range={prefs.chartRange}
                      onSelectRange={handleSelectRange}
                      showExperimental={prefs.showExperimentalOverlay}
                      onToggleExperimental={handleToggleExperimental}
                      fx={snapshot.usd_idr}
                      ihsg={snapshot.ihsg}
                      fxOverlay={
                        snapshot.experimental_overlays.fx_20d_extreme_macro
                      }
                      ihsgOverlay={
                        snapshot.experimental_overlays.ihsg_60d_drawdown_macro
                      }
                    />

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
                  </div>
                ) : activeTab === 'bi-pressure' ? (
                  <BiPressureView emp={snapshot.emp_context} />
                ) : (
                  <TrackRecordView
                    proof={snapshot.proof_ledger}
                    killedClaims={snapshot.killed_claims}
                    freshness={snapshot.data_freshness}
                  />
                )}
              </m.div>
            )}
          </main>

          <footer
            className="mt-8 border-t py-6 text-xs"
            style={{
              borderColor: 'var(--border)',
              color: 'var(--ink-muted)',
            }}
          >
            <div className="mx-auto flex max-w-[1180px] flex-col gap-2 px-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
              <p>
                Rupiah &amp; IHSG Risk Pulse - informational market risk
                monitor only, not investment or hedging advice.
              </p>
              <p className="font-mono-num">
                Data: ECB, IDX/Yahoo, FRED
                {snapshot ? ` - Snapshot ${snapshot.as_of_date}` : ''}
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

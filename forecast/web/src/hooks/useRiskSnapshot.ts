import { useCallback, useEffect, useState } from 'react';
import { parseRiskSnapshot, type RiskSnapshot } from '../types/snapshot';

export type SnapshotSource = 'loading' | 'live' | 'bundled-fallback';

export interface SnapshotState {
  snapshot: RiskSnapshot | null;
  source: SnapshotSource;
  isRefreshing: boolean;
  isOffline: boolean;
  errorMessage: string | null;
  retry: () => void;
}

const SNAPSHOT_URL = '/data/risk_snapshot.json';

async function loadBundledSnapshotLazy(): Promise<RiskSnapshot> {
  const mod = await import('../data/bundled_snapshot.json');
  return parseRiskSnapshot(mod.default);
}

export function useRiskSnapshot(): SnapshotState {
  const [snapshot, setSnapshot] = useState<RiskSnapshot | null>(null);
  const [source, setSource] = useState<SnapshotSource>('loading');
  const [isRefreshing, setIsRefreshing] = useState<boolean>(true);
  const [isOffline, setIsOffline] = useState<boolean>(() =>
    typeof navigator !== 'undefined' ? !navigator.onLine : false,
  );
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [attempt, setAttempt] = useState<number>(0);

  useEffect(() => {
    const handleOnline = () => setIsOffline(false);
    const handleOffline = () => setIsOffline(true);
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    let cancelled = false;

    async function load() {
      setIsRefreshing(true);
      try {
        const res = await fetch(SNAPSHOT_URL, {
          cache: 'no-store',
          signal: controller.signal,
        });
        if (!res.ok) {
          throw new Error(
            `HTTP ${res.status} while loading market risk snapshot`,
          );
        }
        const json: unknown = await res.json();
        const parsed = parseRiskSnapshot(json);
        if (!cancelled) {
          setSnapshot(parsed);
          setSource('live');
          setErrorMessage(null);
          setIsRefreshing(false);
        }
      } catch (err) {
        if (
          cancelled ||
          (err instanceof DOMException && err.name === 'AbortError')
        ) {
          return;
        }
        const detail =
          err instanceof Error
            ? err.message
            : 'Network request failed while fetching latest snapshot';
        try {
          const fallback = await loadBundledSnapshotLazy();
          if (!cancelled) {
            setSnapshot(fallback);
            setSource('bundled-fallback');
            setErrorMessage(detail);
            setIsRefreshing(false);
          }
        } catch (fallbackErr) {
          if (!cancelled) {
            setErrorMessage(
              fallbackErr instanceof Error ? fallbackErr.message : detail,
            );
            setIsRefreshing(false);
          }
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [attempt]);

  const retry = useCallback(() => {
    setAttempt((n) => n + 1);
  }, []);

  return {
    snapshot,
    source,
    isRefreshing,
    isOffline,
    errorMessage,
    retry,
  };
}

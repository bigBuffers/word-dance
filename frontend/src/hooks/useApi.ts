// useApi — page-data hook (FRONTEND.md §3): `{data, error, loading, reload, setData}`.
// Re-runs the fetcher when `deps` change, aborts the previous in-flight request, ignores stale
// results and never surfaces AbortErrors. Optimistic updates patch `setData` and roll back on error.
import { useCallback, useEffect, useRef, useState, type DependencyList, type Dispatch, type SetStateAction } from 'react';
import { ApiError, isAbortError } from '@/api/client';
import { discardTabData, fetchTabData, FRESH_MS, readTabData, tabAccountId, tabSession, watchTabReads } from './tabCache';
import { zh } from '@/i18n/zh';

export interface UseApiOptions {
  /** When false the fetcher does not run and `loading` is false (e.g. waiting for a param). Default true. */
  enabled?: boolean;
  /** Keep the previous `data` visible while reloading (default: keep; errors are cleared on each run). */
  keepPreviousData?: boolean;
  /** Opt in to a short-lived, session-scoped snapshot with background revalidation. */
  cacheKey?: string;
}

export interface UseApiResult<T> {
  data: T | null;
  error: ApiError | null;
  loading: boolean;
  /** Re-runs the fetcher; resolves once that run has settled. */
  reload: () => Promise<void>;
  setData: Dispatch<SetStateAction<T | null>>;
}

export function useApi<T>(fetcher: (signal: AbortSignal) => Promise<T>, deps: DependencyList, options: UseApiOptions = {}): UseApiResult<T> {
  const { enabled = true, keepPreviousData = true } = options;
  const key = enabled ? options.cacheKey : undefined;
  const [activeKey, setActiveKey] = useState(key);
  const [data, updateData] = useState<T | null>(() => key ? readTabData<T>(key) ?? null : null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState<boolean>(enabled);
  const [tick, setTick] = useState(0);
  const activeRead = useRef<AbortController | null>(null);

  // Change results in the same render as the filters, so rows from another
  // query cannot be shown (or acted on) while the new effect is starting.
  if (activeKey !== key) {
    setActiveKey(key);
    updateData(key ? readTabData<T>(key) ?? null : null);
    setError(null);
    setLoading(enabled);
  }

  const setData = useCallback<Dispatch<SetStateAction<T | null>>>((patch) => {
    // An optimistic edit supersedes the background read of the unedited rows.
    if (activeRead.current) {
      activeRead.current.abort();
      setLoading(false);
    }
    updateData(patch);
  }, []);

  // Latest fetcher without re-running the effect when the closure identity changes.
  const fetcherRef = useRef(fetcher);
  useEffect(() => {
    fetcherRef.current = fetcher;
  });

  const waitersRef = useRef<Array<() => void>>([]);
  const previousKey = useRef<string | undefined>(undefined);
  useEffect(() => {
    if (key) return watchTabReads(key, () => setTick((t) => t + 1));
  }, [key]);

  useEffect(() => {
    if (!enabled) {
      previousKey.current = undefined;
      setLoading(false);
      return;
    }
    // Back navigation and revisiting a filter can reuse a recent answer.
    // Explicit reloads, focus checks and write notifications still revalidate.
    const recent = key && previousKey.current !== key ? readTabData<T>(key, FRESH_MS) : undefined;
    previousKey.current = key;
    if (recent !== undefined) {
      updateData(recent);
      setLoading(false);
      return;
    }
    const controller = new AbortController();
    const viewer = tabAccountId();
    const session = tabSession();
    setLoading(true);
    setError(null);
    if (!keepPreviousData && !key) updateData(null);
    if (key) activeRead.current = controller;
    const request = key ? fetchTabData(key, fetcherRef.current, controller.signal) : fetcherRef.current(controller.signal);
    request.then(
      (result) => {
        if (controller.signal.aborted) return;
        updateData(result);
        setLoading(false);
      },
      (e: unknown) => {
        if (controller.signal.aborted) return;
        if (isAbortError(e)) {
          // Midnight can cancel a shared read while the view remains mounted.
          if (viewer !== null && viewer === tabAccountId() && session !== tabSession()) {
            updateData(null);
            setTick((t) => t + 1);
          } else setLoading(false);
          return;
        }
        if (key && e instanceof ApiError && [401, 403, 404, 410].includes(e.status)) {
          discardTabData(key);
          updateData(null);
        }
        setError(e instanceof ApiError ? e : new ApiError('internal_error', 0, zh.errors.server));
        setLoading(false);
      },
    );
    return () => {
      activeRead.current = null;
      controller.abort();
    };
    // deps are the caller's explicit dependency list (same contract as useEffect)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick, enabled, keepPreviousData, key]);

  // Resolve pending `reload()` promises once a run has settled.
  useEffect(() => {
    if (loading) return;
    const waiters = waitersRef.current;
    waitersRef.current = [];
    for (const resolve of waiters) resolve();
  }, [loading]);

  const reload = useCallback(
    () =>
      new Promise<void>((resolve) => {
        waitersRef.current.push(resolve);
        setTick((t) => t + 1);
      }),
    [],
  );

  return { data, error, loading: loading && !(key && data !== null), reload, setData };
}

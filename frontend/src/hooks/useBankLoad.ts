// useBankLoad — the learner's load, live: how many bank words wait to be learned and how many are due by the end of
// today (FRONTEND §3). One small read, `GET /api/bank?state=active&page_size=1` (API.md 33): its `counts` are computed per
// request, and `total` tells an empty bank from one with words.
import { useEffect, useMemo, useState } from 'react';
import { getBank } from '@/api/endpoints';
import type { BankResponse } from '@/api/types';
import { useApi } from './useApi';

/** How long a page waits for the first answer at most: the API client has no timeout, and a read that never answers must not hold the page back for ever. */
export const LOAD_SETTLE_MS = 3000;

export interface BankLoad {
  /** `BankCounts.new`: words not studied yet. */
  pending: number;
  /** `BankCounts.due_today`: learning words due before the end of the local day. */
  due: number;
  /** Active words in the bank (waiting + learning). */
  total: number;
}

export interface UseBankLoadResult {
  /** Null until the first answer and after a first failure; a later reload keeps the previous value while it runs and when it fails. */
  load: BankLoad | null;
  /**
   * The first request has answered or failed, or LOAD_SETTLE_MS have passed without either while the hook was enabled — a page
   * that paints only then does not grow a line afterwards, except after that limit: a late answer still fills `load`.
   */
  settled: boolean;
  reload: () => Promise<void>;
}

export function useBankLoad(options: { enabled?: boolean; cacheKey?: string } = {}): UseBankLoadResult {
  const { enabled = true } = options;
  const { data, error, reload } = useApi<Pick<BankResponse, 'counts' | 'total'>>(
    (signal) => getBank({ state: 'active', page_size: 1 }, signal), [], { ...options, enabled },
  );
  // sticky: a reload after a failed first request clears the error while it runs
  const [settled, setSettled] = useState(false);
  if (!settled && (data !== null || error !== null)) setSettled(true);
  // the limit of the wait: runs only while the hook is enabled and unsettled; cleared on settling, on disabling and on unmount
  useEffect(() => {
    if (!enabled || settled) return;
    const timer = setTimeout(() => setSettled(true), LOAD_SETTLE_MS);
    return () => clearTimeout(timer);
  }, [enabled, settled]);
  const load = useMemo(() => (data ? { pending: data.counts.new, due: data.counts.due_today, total: data.total } : null), [data]);
  return { load, settled, reload };
}

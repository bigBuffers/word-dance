import { getToday } from '@/api/endpoints';
import type { TodayBatchSummary, TodayResponse } from '@/api/types';
import { discardTabData, fetchTabData, readTabData, tabSession, writeTabData } from '@/hooks/tabCache';
import { readPref } from '@/hooks/useLocalPref';

export const PENDING_GRADES_KEY = 'wd.pendingGrades';
const STUDY = 'study:today';

export function hasPendingGrades(): boolean {
  const stored = readPref<{ events?: unknown[] } | null>(PENDING_GRADES_KEY, null);
  return !!stored?.events?.length;
}

export function rememberBatch(data: TodayResponse, owner: number): void {
  if (data.batch?.gradable && !hasPendingGrades()) writeTabData(STUDY, data, owner);
}

function matches(data: TodayResponse, expected: TodayBatchSummary): boolean {
  const batch = data.batch;
  return !!batch && batch.gradable && batch.id === expected.id && batch.local_date === expected.local_date
    && batch.counts.total === expected.counts.total && batch.counts.done === expected.counts.done
    && batch.counts.pending_content === expected.counts.pending_content;
}

export async function prepareBatch(expected: TodayBatchSummary, signal: AbortSignal) {
  if (hasPendingGrades() || !expected.gradable) return;
  const snapshot = readTabData<TodayResponse>(STUDY, 15_000);
  if (snapshot && matches(snapshot, expected)) return snapshot.batch;
  discardTabData(STUDY);
  // The normal CTA can mount one effect later. Keep an in-flight GET available to it.
  const owner = tabSession();
  const data = await fetchTabData(STUDY, (s) => getToday(s), signal);
  if (signal.aborted || owner !== tabSession()) return;
  if (!matches(data, expected)) {
    discardTabData(STUDY);
    return;
  }
  return data.batch;
}

/** Consume once. Reload, recovery after a conflict and replay of a different
 * batch must never replace live grades with a prefetched snapshot. */
export async function enterToday(signal: AbortSignal, recovering: boolean): Promise<TodayResponse> {
  if (recovering) {
    discardTabData(STUDY);
    return getToday(signal);
  }
  const data = readTabData<TodayResponse>(STUDY, 15_000) ?? await fetchTabData(STUDY, (s) => getToday(s), signal);
  if (!signal.aborted) discardTabData(STUDY);
  return data;
}

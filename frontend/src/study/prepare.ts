import { getToday } from '@/api/endpoints';
import { STUDY_KEY } from '@/api/cacheChanges';
import { summarizeToday, TODAY_SUMMARY_KEY } from '@/api/batchSummary';
import type { TodayBatchSummary, TodayResponse, TodaySummaryResponse } from '@/api/types';
import { discardTabData, fetchTabData, FRESH_MS, readTabData, tabAccountId, tabSession, writeTabData } from '@/hooks/tabCache';
import { readPref } from '@/hooks/useLocalPref';
import { waitForDeviceStudy } from './deviceStudy';

export const PENDING_GRADES_KEY = 'wd.pendingGrades';

export function pendingGradesKey(): string {
  const id = tabAccountId();
  return id === null ? PENDING_GRADES_KEY : PENDING_GRADES_KEY + ':' + id;
}

export function hasPendingGrades(): boolean {
  const stored = readPref<{ events?: unknown[] } | null>(pendingGradesKey(), null);
  return !!stored?.events?.length;
}

export function rememberBatch(data: TodayResponse, owner: number): void {
  if (!data.batch?.gradable || hasPendingGrades()) return;
  writeTabData(STUDY_KEY, data, owner);
  writeTabData(TODAY_SUMMARY_KEY, summarizeToday(data), owner);
}

function matches(data: TodayResponse, expected: TodayBatchSummary): boolean {
  const batch = data.batch;
  return !!batch && batch.gradable && expected.gradable && batch.id === expected.id && batch.local_date === expected.local_date
    && batch.counts.total === expected.counts.total && batch.counts.done === expected.counts.done
    && batch.counts.pending_content === expected.counts.pending_content
    && batch.completed_at === expected.completed_at && batch.status === expected.status;
}

/** The latest summary may have arrived while the route was loading. Never
 * resume a different batch, a known conflict or an already completed run. */
export function resumable(expected?: TodayBatchSummary): TodayResponse | undefined {
  const data = readTabData<TodayResponse>(STUDY_KEY);
  const batch = data?.batch;
  const summary = expected ?? readTabData<TodaySummaryResponse>(TODAY_SUMMARY_KEY)?.batch;
  if (!data || !batch?.gradable || batch.counts.done >= batch.counts.total || summary === null ||
      (summary && !matches(data, summary))) return undefined;
  return data;
}

export async function prepareBatch(expected: TodayBatchSummary, signal: AbortSignal) {
  const owner = tabSession();
  await waitForDeviceStudy(signal);
  if (signal.aborted || owner !== tabSession() || hasPendingGrades() || !expected.gradable) return;
  const snapshot = resumable(expected);
  if (snapshot) return snapshot.batch;
  discardTabData(STUDY_KEY);
  const data = await fetchTabData(STUDY_KEY, (s) => getToday(s), signal);
  if (signal.aborted || owner !== tabSession()) return;
  if (!matches(data, expected)) {
    if (readTabData(STUDY_KEY) === data) discardTabData(STUDY_KEY);
    return;
  }
  return data.batch;
}

export function forgetBatch(): void {
  discardTabData(STUDY_KEY);
  discardTabData(TODAY_SUMMARY_KEY);
}

/** The caller cancels this check on interaction, so a late read cannot
 * replace a new grade, dismiss a revealed card or rewind the queue. */
export async function refreshBatch(signal: AbortSignal): Promise<TodayResponse> {
  const owner = tabSession();
  const data = await fetchTabData(STUDY_KEY, (s) => getToday(s), signal);
  if (!signal.aborted && owner === tabSession() && !hasPendingGrades()) {
    writeTabData(TODAY_SUMMARY_KEY, summarizeToday(data), owner);
  }
  return data;
}

export async function enterToday(signal: AbortSignal, recovering: boolean): Promise<TodayResponse> {
  const owner = tabSession();
  await waitForDeviceStudy(signal);
  if (signal.aborted || owner !== tabSession()) throw new DOMException('Session changed', 'AbortError');
  if (recovering || hasPendingGrades()) {
    forgetBatch();
    return getToday(signal);
  }
  return resumable() ?? refreshBatch(signal);
}

export function needsRecheck(data: TodayResponse): boolean {
  return readTabData(STUDY_KEY) === data && readTabData(STUDY_KEY, FRESH_MS) === undefined;
}

export function progressChanged(a: TodayResponse, b: TodayResponse): boolean {
  const next = b.batch;
  const previous = a.batch;
  if (!previous || !next) return previous !== next;
  if (previous.id !== next.id || previous.local_date !== next.local_date || previous.gradable !== next.gradable ||
      previous.items.length !== next.items.length || previous.counts.pending_content !== next.counts.pending_content) return true;
  const index = new Map(next.items.map((item) => [item.item_id, item]));
  return previous.items.some((it) => {
    const item = index.get(it.item_id);
    return !item || it.result !== item.result || it.skip_count !== item.skip_count ||
      it.requeue_at !== item.requeue_at || it.word.id !== item.word.id || it.content_state !== item.content_state;
  });
}

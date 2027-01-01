import { getToday } from './endpoints';
import type { TodaySummaryResponse } from './types';
import { summarizeToday } from './batchSummary';
export { summarizeToday, TODAY_SUMMARY_KEY } from './batchSummary';

export async function loadTodaySummary(signal: AbortSignal): Promise<TodaySummaryResponse> {
  return summarizeToday(await getToday(signal, 'summary'));
}

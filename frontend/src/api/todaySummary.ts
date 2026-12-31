import { getToday } from './endpoints';
import type { TodayResponse, TodaySummaryResponse } from './types';
import { openDueInList } from '@/utils/load';

export const TODAY_SUMMARY_KEY = 'today:summary';

/** Build and more return full batches. Keep only the same fields as the read-only summary. */
export function summarizeToday(data: TodayResponse | TodaySummaryResponse): TodaySummaryResponse {
  if (!data.batch || !('items' in data.batch)) return { ...data, batch: data.batch };
  const { items, assigned_item_ids, ...batch } = data.batch;
  const ids = new Set(assigned_item_ids);
  const assigned = items.filter((it) => ids.has(it.item_id));
  return {
    ...data,
    batch: {
      ...batch,
      open_due: openDueInList(items),
      listed_new: items.filter((it) => it.kind !== 'screen' && it.mine?.state === 'new').length,
      listenable: items.some((it) => it.kind !== 'screen' && (it.mine?.state === 'new' || it.mine?.state === 'learning')),
      assigned_words: assigned.map((it) => it.word.display),
      assigned_done: assigned.filter((it) => it.result !== null).length,
    },
  };
}

export async function loadTodaySummary(signal: AbortSignal): Promise<TodaySummaryResponse> {
  return summarizeToday(await getToday(signal, 'summary'));
}

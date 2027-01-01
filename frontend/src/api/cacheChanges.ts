// Apply only server-confirmed changes. Full reads remain authoritative when
// the response can't describe a reordering, membership change or conflict.
import { readTabData, type CacheChange, type CacheUpdate } from '@/hooks/tabCache';
import { summarizeToday, TODAY_SUMMARY_KEY } from './batchSummary';
import type { MarkResponse } from './endpoints';
import type {
  BankResponse, BankStudyGrade, GradeResponse, ListenPlaylist, Page, TodayResponse, TodaySummaryResponse,
  UserWord, WordBrief, WordDetail,
} from './types';

export const STUDY_KEY = 'study:today';

function afterGrade(current: TodayResponse | undefined, grade: GradeResponse): TodayResponse | undefined {
  const batch = current?.batch;
  if (!current || !batch?.gradable || grade.duplicate || !grade.item || !grade.today) return;
  const previous = batch.items.find((item) => item.item_id === grade.item.item_id);
  if (!previous || previous.result !== null || (grade.mine && grade.mine.word_id !== previous.word.id)) return;
  const items = batch.items.map((it) => it === previous ? {
    ...it, ...grade.item, mine: grade.mine, word: { ...it.word, my_state: grade.mine?.state ?? null },
  } : it);
  if (grade.study_item) items.push(grade.study_item);
  // Concurrent grades can finish out of order. Never guess at missing progress.
  if (items.length !== grade.today.total || items.filter((it) => it.result !== null).length !== grade.today.done) return;
  return { ...current, batch: { ...batch, items, counts: grade.today } };
}

function updateLists(key: string, value: unknown, id: number, mine: UserWord | null): CacheChange {
  if (key.startsWith('word:')) {
    const word = (value as WordDetail | undefined)?.word;
    // A detail also includes review history, which the grade response omits.
    return word && word.id !== id ? 'keep' : 'discard';
  }
  if (key.startsWith('vocab:') || key.startsWith('letters:')) {
    // A status-filtered page can gain or lose a row anywhere in the result.
    if (key.includes('"status":')) return 'discard';
    if (key.startsWith('letters:')) return 'keep';
    const page = value as Page<WordBrief> | undefined;
    if (!page) return 'discard';
    if (!page.items.some((it) => it.id === id)) return 'keep';
    return { value: { ...page, items: page.items.map((it) => it.id === id ? { ...it, my_state: mine?.state ?? null } : it) } };
  }
  if (key.startsWith('bank:cards:')) return key.split(':').pop()?.split(',').includes(String(id)) ? 'discard' : 'keep';
  if (key.startsWith('bank:{')) {
    const page = value as BankResponse | undefined;
    if (!page) return 'discard';
    const items = page.items.flatMap((it) => {
      if (it.id !== id) return [it];
      if (!mine || (key.includes('"state":"attention"') ? !mine.needs_attention : mine.state !== it.mine.state)) return [];
      return [{ ...it, mine, my_state: mine.state }];
    });
    // Keep the page visible; due counts, ordering and page boundaries come from the server.
    return { value: { ...page, items }, recheck: true };
  }
  if (key.startsWith('companion:') || key === 'today:load') return 'recheck';
  if (key.startsWith('listen:library:')) return 'keep';
  return 'discard';
}

/** Undefined uses the conservative full invalidation for unknown mutations. */
export function cacheChanges(path: string, response: unknown, body: unknown): CacheUpdate | undefined {
  if (/^\/api\/today\/items\/\d+\/grade$/.test(path)) {
    const grade = response as GradeResponse;
    const current = readTabData<TodayResponse>(STUDY_KEY);
    const next = afterGrade(current, grade);
    const previous = current?.batch?.items.find((it) => it.item_id === grade.item?.item_id);
    const id = grade.mine?.word_id ?? previous?.word.id;
    if (!id || grade.duplicate) return;
    const summary = next && summarizeToday(next);
    return (key, value) => {
      if (key === STUDY_KEY) return next ? { value: next } : 'discard';
      if (key === TODAY_SUMMARY_KEY) {
        const prior = value as TodaySummaryResponse | undefined;
        return summary && summary.batch?.id === prior?.batch?.id ? { value: summary, recheck: true } : 'discard';
      }
      if (next && previous && !grade.study_item) {
        // The listening list keeps completed words in position. A move
        // out of the bank or a new assignment needs an authoritative list.
        const state = grade.mine?.state;
        if (key === 'listen:today' && (state === 'new' || state === 'learning')) {
          const list = value as ListenPlaylist | undefined;
          if (list?.batch_id === next.batch?.id && list && !list.locked &&
              list.items.some((it) => it.item_id === previous.item_id)) {
            const items = list.items.map((it) => it.item_id === previous.item_id ? { ...it, done: grade.item.result !== null } : it);
            return { value: { ...list, items } };
          }
        }
        if (key.startsWith('listen:bank:') && state && previous.mine &&
            (state === previous.mine.state || (key !== 'listen:bank:' + state && key !== 'listen:bank:' + previous.mine.state))) return 'keep';
      }
      return updateLists(key, value, id, grade.mine);
    };
  }
  if (/^\/api\/bank\/study\/\d+\/grade$/.test(path) || /^\/api\/words\/\d+\/mark$/.test(path) || path === '/api/screen/verdict') {
    const result = response as BankStudyGrade | MarkResponse;
    if (!result.word_id || ('duplicate' in result && result.duplicate)) return;
    return (key, value) => updateLists(key, value, result.word_id, result.mine);
  }
  if (/^\/api\/bank\/\d+$/.test(path)) {
    const mine = response as UserWord;
    if (mine.word_id) return (key, value) => updateLists(key, value, mine.word_id, mine);
  }
  if (path === '/api/settings' && body && Object.keys(body).every((key) =>
    ['auto_pronounce', 'accent', 'show_images', 'image_word', 'zh_examples', 'dance_mode'].includes(key))) return () => 'keep';
  if (/^\/api\/words\/\d+\/report$/.test(path) || path === '/api/listen/export') return () => 'keep';
  if (path === '/api/today/complete') return (key) =>
    key.startsWith('today:') || key === STUDY_KEY || key.startsWith('companion:') ? 'discard' : 'keep';
  // A bulk change may affect every learner state, but never the read-only audio catalogue.
  if (/^\/api\/(bank|suggestions|today)\//.test(path) || path === '/api/words/batch-mark') {
    return (key) => key.startsWith('listen:library:') ? 'keep' : 'discard';
  }
}

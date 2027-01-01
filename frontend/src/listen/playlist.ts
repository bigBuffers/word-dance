import { getBankPlaylist, getListenPlaylist } from '@/api/endpoints';
import type { BankPlaylist, BankStudyState, ListenItem, ListenPlaylist } from '@/api/types';
import { audioWindow, canWarmServerAudio, warmServerAudio } from '@/audio/serverAudio';
import { tabSession } from '@/hooks/tabCache';
import { readPref } from '@/hooks/useLocalPref';
import type { Accent } from '@/hooks/useSpeech';
import { audioJob, type MediaJob } from '@/media/preload';
import { clipWindow } from '@/media/network';
import { DEFAULT_OPTIONS, sanitizeOptions, segmentsFor, type ListenOptions, type ListenState } from './player';
import { listenSnapshot } from './snapshot';

export const LISTEN_PREF_KEY = 'wd.listen';
const TODAY = 'listen:today';

// Gated sources need a fresh permission check. Also avoid trapping a
// listener in yesterday's preview or an empty set while a new one is ready.
function playable(list: ListenPlaylist | BankPlaylist): boolean {
  return !list.locked && list.items.length > 0;
}

export function getNowPlayingToday(signal: AbortSignal, checkMembership = false): Promise<ListenPlaylist> {
  return checkMembership ? getListenPlaylist(signal) : listenSnapshot(TODAY, getListenPlaylist, signal, playable);
}

export function getNowPlayingBank(state: BankStudyState, signal: AbortSignal, checkMembership = false): Promise<BankPlaylist> {
  if (checkMembership) return getBankPlaylist(state, signal);
  return listenSnapshot(`listen:bank:${state}`, (s) => getBankPlaylist(state, s), signal, playable);
}

/** Called as an idle job on Today. The first playable segment may be a gloss
 * in follow mode, or the next readable headword in dictation mode. */
export async function warmTodayPlaylist(signal: AbortSignal, accent: Accent = 'en-US'): Promise<void> {
  const owner = tabSession();
  const { items } = await getNowPlayingToday(signal);
  if (signal.aborted || owner !== tabSession()) return;
  const options = sanitizeOptions(readPref(LISTEN_PREF_KEY, DEFAULT_OPTIONS));
  for (const item of items) {
    const first = segmentsFor(item, options)[0];
    if (first && first.kind !== 'gap') {
      await warmServerAudio(first.text, first.lang === 'zh' ? 'zh-CN' : accent, signal);
      return;
    }
  }
}

/** Skip the clip already playing, repeated dictation rounds and silent gaps.
 * A null segment during playback is the pause *after* the current word.
 * A browser blocked on autoplay resumes at the start of that word. */
export function upcomingAudio(
  items: readonly ListenItem[],
  state: ListenState,
  options: ListenOptions,
  accent: Accent,
  nextGroup: readonly ListenItem[] = [],
): MediaJob[] {
  const limit = audioWindow(clipWindow());
  if (!limit || !canWarmServerAudio(accent)) return [];
  const jobs: MediaJob[] = [];
  const seen = new Set<string>();
  const end = items.length + (options.mode === 'follow' ? nextGroup.length : 0);
  for (let index = state.index; index < end; ++index) {
    const item = index < items.length ? items[index] : nextGroup[index - items.length];
    if (!item) break;
    let ahead = index !== state.index || state.status === 'blocked';
    for (const part of segmentsFor(item, options)) {
      if (part.kind !== 'gap') {
        const lang = part.lang === 'zh' ? 'zh-CN' : accent;
        const job = audioJob(part.text, lang);
        if (ahead && canWarmServerAudio(lang) && !seen.has(job.key)) {
          jobs.push(job);
          if (jobs.length === limit) return jobs;
        }
        seen.add(job.key);
      }
      if (part.kind === state.segment && part.round === state.round) ahead = true;
    }
  }
  return jobs;
}

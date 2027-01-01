import { getListenPlaylist } from '@/api/endpoints';
import type { ListenItem, ListenPlaylist } from '@/api/types';
import { warmServerAudio } from '@/audio/serverAudio';
import { fetchTabData, readTabData, tabSession } from '@/hooks/tabCache';
import { readPref } from '@/hooks/useLocalPref';
import type { Accent } from '@/hooks/useSpeech';
import { audioJob, type MediaJob } from '@/media/preload';
import { DEFAULT_OPTIONS, sanitizeOptions, segmentsFor, type ListenOptions, type ListenState } from './player';

export const LISTEN_PREF_KEY = 'wd.listen';
const TODAY = 'listen:today';

/** One short-lived, account/day-scoped read. Revalidating under a running player
 * would restart it. Successful writes already invalidate the tab cache. */
export async function getNowPlayingToday(signal: AbortSignal, checkMembership = false): Promise<ListenPlaylist> {
  const cached = !checkMembership && readTabData<ListenPlaylist>(TODAY, 15_000);
  return cached || fetchTabData(TODAY, getListenPlaylist, signal);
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
  const jobs: MediaJob[] = [];
  const seen = new Set<string>();
  const end = items.length + (options.mode === 'follow' ? nextGroup.length : 0);
  for (let index = state.index; index < end; ++index) {
    const item = index < items.length ? items[index] : nextGroup[index - items.length];
    if (!item) break;
    let ahead = index !== state.index || state.status === 'blocked';
    for (const part of segmentsFor(item, options)) {
      if (part.kind !== 'gap') {
        const job = audioJob(part.text, part.lang === 'zh' ? 'zh-CN' : accent);
        if (ahead && !seen.has(job.key)) {
          jobs.push(job);
          if (jobs.length === 3) return jobs;
        }
        seen.add(job.key);
      }
      if (part.kind === state.segment && part.round === state.round) ahead = true;
    }
  }
  return jobs;
}

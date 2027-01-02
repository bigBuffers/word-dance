import type { Settings, TodayBatchSummary } from '@/api/types';
import { tabSession } from '@/hooks/tabCache';
import { mediaBudget } from '@/media/network';
import { scheduleMedia } from '@/media/preload';
import { hasPendingGrades, prepareBatch, refreshBatch } from './prepare';
import { localStudyEnabled } from './localDeck';

/** Only after the summary has rendered. No building batches, advancing a
 * bookmark, or running the player's effects from this page. */
export function warmToday(batch: TodayBatchSummary, settings: Settings, membership = false): () => void {
  const owner = tabSession();
  const cancel: Array<() => void> = [];
  let live = true;
  const valid = () => live && owner === tabSession() && !hasPendingGrades();
  // An explicit offline-copy request also applies when media preloading
  // is disabled. The shared GET coalesces with the regular warmer.
  if (localStudyEnabled() && valid() && batch.gradable && batch.counts.done < batch.counts.total && batch.counts.total <= 100) {
    const controller = new AbortController();
    cancel.push(() => controller.abort());
    void refreshBatch(controller.signal).catch(() => {});
  }
  const study = setTimeout(() => {
    if (!valid() || !mediaBudget() || batch.counts.done >= batch.counts.total || batch.counts.total > 100) return;
    cancel.push(scheduleMedia([{
      key: 'study:' + batch.id,
      async run(signal) {
        const [data, media] = await Promise.all([prepareBatch(batch, signal), import('./media')]);
        if (valid() && data && !signal.aborted) cancel.push(media.prepareFirstCards(data, settings));
      },
    }]));
  }, 40);
  const listen = setTimeout(() => {
    if (membership || !valid() || !batch.listenable || mediaBudget() < 2 || batch.counts.total > 100) return;
    cancel.push(scheduleMedia([{
      key: 'playlist:' + batch.id,
      async run(signal) {
        const { warmTodayPlaylist, getNowPlayingToday } = await import('@/listen/playlist');
        if (!valid() || signal.aborted) return;
        if (settings.auto_pronounce) await warmTodayPlaylist(signal, settings.accent);
        else await getNowPlayingToday(signal);
      },
    }]));
  }, 850);
  return () => {
    live = false;
    clearTimeout(study);
    clearTimeout(listen);
    // Bridge the handoff from Today to the selected lazy route. In-flight
    // reads can be adopted by the new page; no other batch gets started.
    const release = () => cancel.forEach((stop) => stop());
    if (location.pathname === '/study' || location.pathname === '/listen') setTimeout(release, 150);
    else release();
  };
}

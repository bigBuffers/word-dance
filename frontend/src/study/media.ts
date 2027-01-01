import type { BankStudyCard, Batch, Settings, StudyItem } from '@/api/types';
import { audioWindow, canWarmServerAudio } from '@/audio/serverAudio';
import { speechRoute } from '@/hooks/useSpeech';
import { pictureJob } from '@/media/pictures';
import { cardWindow } from '@/media/network';
import { audioJob, scheduleMedia, type MediaJob } from '@/media/preload';
import { initialQueue, queueReducer, type QueueState } from './queue';

export function nextCards(queue: QueueState, items: Record<number, StudyItem>): StudyItem[] {
  const cards: StudyItem[] = [];
  const limit = cardWindow();
  for (let i = queue.cursor; i < queue.order.length && cards.length < limit; ++i) {
    const id = queue.order[i];
    if (id === undefined || id in queue.graded || queue.requeue.some((r) => r.itemId === id)) continue;
    const card = items[id];
    if (card) cards.push(card);
  }
  return cards;
}

export function prepareFirstCards(batch: Batch, settings: Settings) {
  const queue = queueReducer(initialQueue(), { type: 'load', batchId: batch.id, items: batch.items, now: new Date().toISOString() });
  const cards = nextCards(queue, Object.fromEntries(batch.items.map((it) => [it.item_id, it])));
  return warmCards(cards, settings, true);
}

/** The current clip has already started only in auto-pronounce mode. A tap
 * on the speaker should also find the current headword ready in manual mode. */
export function warmCards(cards: (StudyItem | BankStudyCard | undefined)[], settings: Settings | null, beforeEntry = false) {
  const jobs: MediaJob[] = [];
  const accent = settings?.accent ?? 'en-US';
  const limit = cardWindow();
  const voice = settings && canWarmServerAudio(accent) && speechRoute(accent) === 'server';
  const audioLimit = voice ? audioWindow(settings.auto_pronounce ? limit : Math.min(limit, 3)) : 0;
  cards.slice(0, limit).forEach((card, i) => {
    if (!card) return;
    if (i < audioLimit && (i || beforeEntry || !settings?.auto_pronounce)) jobs.push(audioJob(card.word.display, accent));
    if ((settings?.show_images ?? true) && !('kind' in card && card.kind === 'screen') && card.image?.url) {
      jobs.push(pictureJob(card.image, settings?.image_word ?? true, !!card.word.dance));
    }
  });
  return scheduleMedia(jobs);
}

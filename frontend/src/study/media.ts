import type { BankStudyCard, Batch, Settings, StudyItem } from '@/api/types';
import { serverAudioEnabled } from '@/audio/serverAudio';
import { speechRoute } from '@/hooks/useSpeech';
import { pictureJob } from '@/media/pictures';
import { audioJob, scheduleMedia, type MediaJob } from '@/media/preload';
import { initialQueue, queueReducer, type QueueState } from './queue';

export function nextCards(queue: QueueState, items: Record<number, StudyItem>): StudyItem[] {
  const cards: StudyItem[] = [];
  for (let i = queue.cursor; i < queue.order.length && cards.length < 3; ++i) {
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

/** While a card is on screen its pronunciation has already started. Prepare
 * the hidden illustration and the next two cards without touching the player. */
export function warmCards(cards: (StudyItem | BankStudyCard | undefined)[], settings: Settings | null, beforeEntry = false) {
  const jobs: MediaJob[] = [];
  const accent = settings?.accent ?? 'en-US';
  const voice = settings?.auto_pronounce && serverAudioEnabled() && speechRoute(accent) === 'server';
  cards.forEach((card, i) => {
    if (!card) return;
    if (voice && (i || beforeEntry)) jobs.push(audioJob(card.word.display, accent));
    if ((settings?.show_images ?? true) && !('kind' in card && card.kind === 'screen') && card.image?.url) {
      jobs.push(pictureJob(card.image, settings?.image_word ?? true, !!card.word.dance));
    }
  });
  return scheduleMedia(jobs);
}

// load — the arithmetic behind the load lines (FRONTEND §5.3, §5.4, §5.1.7): how long the due pile takes, which of
// today's items are already part of it, and what one more group of new words costs in reviews. Pure, no copy: the
// pages put the numbers into `zh.load.*`. The counts themselves come from `hooks/useBankLoad`.
import type { StudyItem } from '@/api/types';

/** One pace for every screen, so one due count gives one number of minutes wherever it is shown. */
export const REVIEW_SECONDS_PER_CARD = 5;

/** Whole minutes for `cards` reviews, never less than one. */
export function estimateMinutes(cards: number): number {
  return Math.max(1, Math.round((cards * REVIEW_SECONDS_PER_CARD) / 60));
}

/**
 * Today's open items whose word is due by the rule of the free-review deck (API.md 130): an ungraded review, or a card
 * of any study kind that sits in its 10-minute step. An ungraded extra of a learning word outside the step is not counted,
 * also when its word happens to be due (an assigned word that entered the list as an extra).
 */
export function openDueInList(items: readonly StudyItem[]): number {
  return items.filter((it) => it.result === null && it.kind !== 'screen' && it.mine?.state === 'learning' && (it.kind === 'review' || it.mine.srs.step === 1)).length;
}

/** Words one "more new words" request appends: the server default of `POST /api/today/more` (API.md 46), which the request relies on. */
export const MORE_GROUP = 10;

/**
 * Reviews one new word needs in the 30 days after the day it is first studied, every review graded on its due day:
 * all `good` (days 1, 4, 12) and all `hard` (days 1, 3, 6, 10, 15, 21, 28). load.test.ts replays utils/srsPreview to pin both.
 */
export const REVIEWS_30D = { good: 3, hard: 7 } as const;

/**
 * Size of the group "more new words" would append now: the waiting words (`BankCounts.new`) without those that already
 * have a study row in today's list — they keep the state `new` until their first grade —, at most MORE_GROUP. 0 = nothing to add.
 */
export function moreGroup(pending: number, items: readonly StudyItem[] | number): number {
  const listed = typeof items === 'number' ? items : items.filter((it) => it.kind !== 'screen' && it.mine?.state === 'new').length;
  return Math.min(MORE_GROUP, Math.max(0, pending - listed));
}

/** Days until `pending` waiting words have all entered the daily list at `perDay` new words a day; 0 when nothing waits or nothing is taken. */
export function daysToClear(pending: number, perDay: number): number {
  return pending > 0 && perDay > 0 ? Math.ceil(pending / perDay) : 0;
}

/** The due pile is more than one day's list can hold (`Settings.max_reviews`). */
export function pileLarge(due: number, maxReviews: number): boolean {
  return due > maxReviews;
}

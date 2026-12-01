// utils/load: the minutes of the due pile, which items of today's list are already part of it, the size of one more
// group, the days the waiting words need — and REVIEWS_30D, pinned by replaying utils/srsPreview (the client mirror of
// srs.py, fuzz off) for one new word over the 30 days after the day it is first studied.
import { describe, expect, it } from 'vitest';
import type { ItemKind, StudyItem, UserState } from '@/api/types';
import { MORE_GROUP, REVIEWS_30D, REVIEW_SECONDS_PER_CARD, daysToClear, estimateMinutes, moreGroup, openDueInList, pileLarge } from './load';
import { freshSnapshot, localDateOf, previewGrade, type PreviewGrade, type SrsSnapshot } from './srsPreview';

/** The fields the functions read: kind, final grade, and the word's state / step in the bank now (null = not in it). */
function item(kind: ItemKind, state: UserState | null, over: { result?: string | null; step?: 0 | 1 } = {}): StudyItem {
  return { kind, result: over.result ?? null, mine: state === null ? null : { state, srs: { step: over.step ?? 0 } } } as unknown as StudyItem;
}

describe('estimateMinutes', () => {
  it('is cards × 5 s in whole minutes, at least one', () => {
    expect(REVIEW_SECONDS_PER_CARD).toBe(5);
    expect(estimateMinutes(902)).toBe(75);
    expect(estimateMinutes(842)).toBe(70);
    expect(estimateMinutes(3000)).toBe(250);
    expect(estimateMinutes(18)).toBe(2);
    expect(estimateMinutes(6)).toBe(1);
    expect(estimateMinutes(1)).toBe(1);
  });
});

describe('openDueInList', () => {
  it('counts an ungraded review and any study card sitting in its step', () => {
    expect(openDueInList([item('review', 'learning'), item('new', 'learning', { step: 1 }), item('extra', 'learning', { step: 1 }), item('review', 'learning', { step: 1 })])).toBe(4);
  });

  it('leaves out graded items, screen items, waiting words, an extra outside the step and words that left the bank', () => {
    const list = [
      item('review', 'learning', { result: 'good' }),
      item('screen', 'learning', { step: 1 }),
      item('new', 'new'),
      item('extra', 'learning'), // assigned practice of a word that is not due
      item('review', 'mastered'),
      item('review', null),
    ];
    expect(openDueInList(list)).toBe(0);
    expect(openDueInList([])).toBe(0);
  });
});

describe('moreGroup', () => {
  it('is the waiting words without those already in today\'s list, at most one group', () => {
    expect(MORE_GROUP).toBe(10);
    expect(moreGroup(25, [])).toBe(10);
    expect(moreGroup(4, [])).toBe(4);
    expect(moreGroup(12, [item('new', 'new'), item('extra', 'new'), item('new', 'new', { result: 'skip' })])).toBe(9);
    expect(moreGroup(3, [item('new', 'new'), item('new', 'new'), item('extra', 'new')])).toBe(0);
    expect(moreGroup(0, [])).toBe(0);
    expect(moreGroup(1, [item('new', 'new'), item('new', 'new')])).toBe(0); // never negative
  });

  it('still offers a word whose only row today is a screen item, and does not subtract words that are being learned', () => {
    expect(moreGroup(2, [item('screen', 'new', { result: 'unfamiliar' }), item('new', 'learning', { step: 1 }), item('review', 'learning')])).toBe(2);
  });
});

describe('daysToClear / pileLarge', () => {
  it('rounds the days up and never divides by a quota of zero', () => {
    expect(daysToClear(11, 10)).toBe(2);
    expect(daysToClear(10, 10)).toBe(1);
    expect(daysToClear(400, 10)).toBe(40);
    expect(daysToClear(0, 10)).toBe(0);
    expect(daysToClear(5, 0)).toBe(0);
  });

  it('a pile is large only beyond one day\'s list', () => {
    expect(pileLarge(61, 60)).toBe(true);
    expect(pileLarge(60, 60)).toBe(false);
    expect(pileLarge(1, 0)).toBe(true); // reviews switched off: the list takes none
    expect(pileLarge(0, 0)).toBe(false);
  });
});

describe('REVIEWS_30D', () => {
  const at = (day: number) => new Date(2026, 0, 1 + day, 12); // local noon, so the study day is unambiguous in the browser zone

  /** The days (1–30) on which a word first studied on day 0 is reviewed when every review gets `grade` on its due day. */
  function reviewDays(grade: PreviewGrade): { days: number[]; nextDue: string | null } {
    const step = (s: SrsSnapshot, g: PreviewGrade, day: number) => previewGrade(s, g, { now: at(day), fuzz: false });
    let s = step(freshSnapshot(), 'good', 0); // first exposure → the 10-minute step
    expect(s.step).toBe(1);
    s = step(s, 'good', 0); // leaves the step the same day: due tomorrow
    expect(s.due_local_date).toBe(localDateOf(at(1)));
    const days: number[] = [];
    for (let day = 1; day <= 30; day += 1) {
      if (s.due_local_date !== localDateOf(at(day))) continue;
      s = step(s, grade, day);
      days.push(day);
    }
    return { days, nextDue: s.due_local_date };
  }

  it('all reviews graded good: three reviews in the month', () => {
    const { days, nextDue } = reviewDays('good');
    expect(days).toEqual([1, 4, 12]);
    expect(nextDue).toBe(localDateOf(at(32)));
    expect(REVIEWS_30D.good).toBe(days.length);
  });

  it('all reviews graded hard: seven reviews in the month', () => {
    const { days, nextDue } = reviewDays('hard');
    expect(days).toEqual([1, 3, 6, 10, 15, 21, 28]);
    expect(nextDue).toBe(localDateOf(at(36)));
    expect(REVIEWS_30D.hard).toBe(days.length);
  });
});

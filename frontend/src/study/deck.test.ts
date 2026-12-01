// FRONTEND §5.10 / §7 — the pure session logic of 自由复习: the scope of a session (uncut: everything pending), its size
// and the ids held back for their step (a cut session, counted for itself), the provisional park between a tap and the
// server's answer, a parked card returning when its time has come (never under the card on screen), waiting and what
// 现在就复习 may release, skip, drop, cancel / restore to the front, a withdrawn 已掌握 kept off screen until its restore,
// the held grade of a 已认识 card, retries, the progress numbers, the answers the summary counts, when the summary may
// show, and the paging of endpoint 131.
import { describe, expect, it } from 'vitest';
import { backoffMs } from './queue';
import {
  DEFAULT_SESSION_SIZE,
  PREFETCH_AHEAD,
  PREFETCH_PAGE,
  SESSION_SIZES,
  deckReducer,
  isDone,
  isSettling,
  isSummary,
  isWaiting,
  maybeRecorded,
  sanitizeSize,
  selectAnswered,
  selectDone,
  selectDueEvents,
  selectEvent,
  selectFinished,
  selectHeld,
  selectPaceMs,
  selectPosition,
  selectTally,
  selectToFetch,
  selectTotal,
  selectWaiting,
  sessionLimit,
  sessionScope,
  startSession,
  type DeckAction,
  type DeckEvent,
  type DeckGrade,
  type DeckSession,
} from './deck';

const T0 = '2026-11-27T12:00:00.000Z';
const at = (offsetMs: number) => new Date(Date.parse(T0) + offsetMs).toISOString();
const MIN = 60_000;

const range = (from: number, to: number) => Array.from({ length: to - from + 1 }, (_, i) => from + i);
const deck = (ids: number[], pending = ids.length, total = ids.length) => ({ ids, pending, total });
const start = (ids: number[], pending = ids.length, total = ids.length) => startSession(deck(ids, pending, total), T0);
const ev = (id: string, wordId: number, grade: DeckGrade = 'good', over: Partial<DeckEvent> = {}): DeckEvent => ({
  client_event_id: id,
  word_id: wordId,
  grade,
  elapsed_ms: 1200,
  created_at: T0,
  attempts: 0,
  next_attempt_at: T0,
  held: false,
  resent: false,
  ...over,
});
const run = (s: DeckSession, ...actions: DeckAction[]) => actions.reduce(deckReducer, s);
/** In how many places an id is — on screen, in the order, parked, finished: one at any time (none once dropped). */
const places = (s: DeckSession, id: number) =>
  (s.current === id ? 1 : 0) + s.queue.filter((x) => x === id).length + s.parked.filter((p) => p.id === id).length + s.finished.filter((x) => x === id).length;
/** Grades the card on screen and has the server answer at once. */
const grade = (s: DeckSession, id: string, requeueAt: string | null = null, now = T0) => {
  if (s.current === null) throw new Error('no card on screen');
  return run(s, { type: 'submit', event: ev(id, s.current), now }, { type: 'confirm', clientEventId: id, requeueAt, now });
};
/** The same with a grade and a time on the card of one's choice. */
const answer = (s: DeckSession, id: string, g: DeckGrade, elapsedMs: number | null, requeueAt: string | null = null) => {
  if (s.current === null) throw new Error('no card on screen');
  return run(s, { type: 'submit', event: ev(id, s.current, g, { elapsed_ms: elapsedMs }), now: T0 }, { type: 'confirm', clientEventId: id, requeueAt, now: T0 });
};

describe('sessionScope / startSession', () => {
  it('walks the words not graded today and counts the ones graded today as the base', () => {
    expect(sessionScope({ ids: [5, 6, 7, 8, 9], pending: 3, total: 5 })).toEqual({ order: [5, 6, 7], base: 2, cut: false });
    const s = start([5, 6, 7, 8, 9], 3);
    expect(s).toMatchObject({ current: 5, queue: [6, 7], base: 2, total: 5, cut: false, dropped: 0, revealed: false });
    expect([selectPosition(s), selectTotal(s), selectDone(s), selectFinished(s)]).toEqual([3, 5, 2, 0]);
  });

  it('nothing pending → another round over the whole deck, counted from 1', () => {
    expect(sessionScope({ ids: [5, 6, 7], pending: 0, total: 3 })).toEqual({ order: [5, 6, 7], base: 0, cut: false });
    const s = start([5, 6, 7], 0);
    expect(s).toMatchObject({ current: 5, queue: [6, 7], base: 0 });
    expect([selectPosition(s), selectTotal(s)]).toEqual([1, 3]);
  });

  it('an empty deck is done at once; a repeated id is walked once', () => {
    const empty = start([]);
    expect(empty.current).toBeNull();
    expect(isDone(empty)).toBe(true);
    expect([selectPosition(empty), selectTotal(empty)]).toEqual([0, 0]);
    expect(start([1, 2, 1])).toMatchObject({ current: 1, queue: [2] });
  });
});

describe('the size of a session', () => {
  it('sanitizeSize takes the stored form and the string of the size control; anything else is 50', () => {
    expect([SESSION_SIZES, DEFAULT_SESSION_SIZE]).toEqual([[50, 100, 'all'], 50]);
    expect([50, 100, 'all'].map(sanitizeSize)).toEqual([50, 100, 'all']);
    expect(SESSION_SIZES.map((size) => sanitizeSize(String(size)))).toEqual([50, 100, 'all']); // the control's values come back as sizes
    expect([0, 75, '', 'ALL', '100 ', null, undefined, {}, [100], true].map(sanitizeSize)).toEqual(Array(10).fill(50));
  });

  it('sessionLimit: the number itself; all = the due words while there are any — without the ones held back —, else everything', () => {
    const d = { ids: range(1, 10), due: 3 };
    expect([sessionLimit(d, 50), sessionLimit(d, 100), sessionLimit(d, 'all')]).toEqual([50, 100, 3]);
    expect(sessionLimit({ ...d, due: 0 }, 'all')).toBeNull(); // nothing due, and every known deck
    expect(sessionLimit(d, 'all', new Set([2, 9]))).toBe(2); // 9 is not among the due words
    expect(sessionLimit(d, 'all', new Set([1, 2, 3]))).toBe(0);
    expect(sessionLimit(d, 50, new Set([1, 2, 3]))).toBe(50);
  });

  it('sessionScope with a limit below the scope is the first ids, counted from 1; at or above it nothing changes', () => {
    const d = { ids: range(1, 10), pending: 6, total: 10 };
    expect(sessionScope(d, 4)).toEqual({ order: [1, 2, 3, 4], base: 0, cut: true });
    expect(sessionScope(d, 6)).toEqual({ order: range(1, 6), base: 4, cut: false });
    expect(sessionScope(d, 50)).toEqual(sessionScope(d));
    expect(sessionScope(d, null)).toEqual(sessionScope(d));
    // everything reviewed today: the limit cuts the second round over the whole deck
    expect(sessionScope({ ...d, pending: 0 }, 4)).toEqual({ order: [1, 2, 3, 4], base: 0, cut: true });
    expect(sessionScope({ ...d, pending: 0 }, 10)).toEqual({ order: range(1, 10), base: 0, cut: false });
  });

  it('sessionScope leaves the held ids out before it cuts; a scope that lost one is cut, one that lost none is not', () => {
    const d = { ids: range(1, 10), pending: 6, total: 10 };
    expect(sessionScope(d, 3, new Set([1, 3]))).toEqual({ order: [2, 4, 5], base: 0, cut: true }); // three real cards, not one
    expect(sessionScope(d, null, new Set([1, 3]))).toEqual({ order: [2, 4, 5, 6], base: 0, cut: true });
    expect(sessionScope(d, 50, new Set([1, 3]))).toEqual({ order: [2, 4, 5, 6], base: 0, cut: true });
    expect(sessionScope(d, 50, new Set(range(1, 6)))).toEqual({ order: [], base: 0, cut: true });
    expect(sessionScope(d, null, new Set([8, 99]))).toEqual(sessionScope(d)); // held ids outside the scope change nothing
    expect(sessionScope(d, null, new Set())).toEqual(sessionScope(d));
  });

  it('a cut session counts the answered cards from 1 and ends at N — also when cards went into the step', () => {
    let s = startSession(deck(range(1, 10)), T0, 3);
    expect(s).toMatchObject({ current: 1, queue: [2, 3], base: 0, total: 3, cut: true });
    expect([selectPosition(s), selectTotal(s), selectDone(s)]).toEqual([1, 3, 0]);
    s = grade(s, 'a', at(10 * MIN)); // answered into the step: not finished, but the head moves
    expect([selectPosition(s), selectDone(s), selectFinished(s), selectAnswered(s)]).toEqual([2, 1, 0, 1]);
    s = grade(s, 'b');
    s = grade(s, 'c', at(10 * MIN));
    expect([s.current, s.queue, selectPosition(s), selectTotal(s), selectDone(s), selectAnswered(s)]).toEqual([null, [], 3, 3, 3, 3]);
    expect([isSummary(s), isWaiting(s), isDone(s)]).toEqual([true, true, false]); // the step does not hold the summary back
    const back = deckReducer(s, { type: 'tick', now: at(10 * MIN) });
    expect([back.current, isSummary(back)]).toEqual([1, false]); // … and the card still returns by itself
    expect([selectPosition(grade(back, 'd', null, at(10 * MIN))), selectAnswered(grade(back, 'd', null, at(10 * MIN)))]).toEqual([3, 3]); // a second grade counts nothing
  });

  it('a cut session: a dropped id is not replaced (N − 1); held ids cut it as a limit does; an uncut one keeps the deck numbers', () => {
    let s = startSession(deck(range(1, 10)), T0, 3);
    s = deckReducer(s, { type: 'drop', wordId: 2, now: T0 });
    expect([s.queue, selectTotal(s)]).toEqual([[3], 2]);
    s = grade(grade(s, 'a'), 'b');
    expect([s.current, isSummary(s), selectPosition(s)]).toEqual([null, true, 2]); // no fourth card
    const held = startSession(deck(range(1, 10), 6), T0, 50, new Set([1]));
    expect(held).toMatchObject({ current: 2, queue: [3, 4, 5, 6], base: 0, total: 5, cut: true });
    const whole = grade(startSession(deck(range(1, 10), 6), T0, 50), 'a', at(10 * MIN));
    expect(whole).toMatchObject({ base: 4, total: 10, cut: false });
    expect([selectPosition(whole), selectDone(whole), selectAnswered(whole)]).toEqual([5, 4, 1]); // the step card is not counted by the head
  });
});

describe('submit and the server answer', () => {
  it('the tapped card leaves at once and is provisionally parked: neither shown nor finished until the answer', () => {
    const s = run(start([1, 2, 3]), { type: 'reveal' }, { type: 'submit', event: ev('a', 1), now: T0 });
    expect(s).toMatchObject({ current: 2, queue: [3], parked: [{ id: 1, at: null }], finished: [], revealed: false });
    expect(selectEvent(s, 1)?.client_event_id).toBe('a');
    expect([selectPosition(s), selectFinished(s)]).toEqual([1, 0]); // not counted before the server says so
    const done = deckReducer(s, { type: 'confirm', clientEventId: 'a', requeueAt: null, now: T0 });
    expect(done).toMatchObject({ current: 2, queue: [3], parked: [], events: [], finished: [1] });
    expect([selectPosition(done), selectFinished(done), selectDone(done)]).toEqual([2, 1, 1]);
  });

  it('the last card: no end screen before its grade is confirmed', () => {
    const s = run(start([1]), { type: 'submit', event: ev('a', 1), now: T0 });
    expect(s.current).toBeNull();
    expect([isDone(s), isWaiting(s), isSettling(s)]).toEqual([false, false, true]);
    const failed = deckReducer(s, { type: 'fail', clientEventId: 'a', now: T0 });
    expect([isDone(failed), isSettling(failed)]).toEqual([false, true]); // still unconfirmed after a failed attempt
    const done = deckReducer(failed, { type: 'confirm', clientEventId: 'a', requeueAt: null, now: at(2000) });
    expect([isDone(done), isSettling(done), selectFinished(done)]).toEqual([true, false, 1]);
  });

  it('an answer with requeue_at parks the card until then; it is not finished', () => {
    const s = grade(start([1, 2, 3]), 'a', at(10 * MIN));
    expect(s).toMatchObject({ current: 2, queue: [3], parked: [{ id: 1, at: at(10 * MIN) }], events: [], finished: [] });
    expect(selectPosition(s)).toBe(1);
  });

  it('a parked card whose time has come never replaces the card on screen — it is the next card, before the order', () => {
    const parked = grade(start([1, 2, 3]), 'a', at(10 * MIN));
    expect(deckReducer(parked, { type: 'tick', now: at(9 * MIN) })).toBe(parked); // not due: nothing changes
    expect(deckReducer(parked, { type: 'tick', now: at(11 * MIN) })).toBe(parked); // due, but card 2 is on screen
    const next = deckReducer(parked, { type: 'submit', event: ev('b', 2), now: at(11 * MIN) });
    expect(next).toMatchObject({ current: 1, queue: [3] }); // the returned card, not card 3
    expect(next.parked).toEqual([{ id: 2, at: null }]);
  });

  it('a card parked for later stays behind the order until its time', () => {
    const parked = grade(start([1, 2, 3]), 'a', at(10 * MIN));
    const next = deckReducer(parked, { type: 'submit', event: ev('b', 2), now: at(MIN) });
    expect(next).toMatchObject({ current: 3, queue: [] });
  });

  it('of two parked cards whose time has come the earlier one returns first', () => {
    let s = grade(start([1, 2, 3]), 'a', at(10 * MIN), T0);
    s = grade(s, 'b', at(8 * MIN), at(MIN)); // card 2 is due before card 1
    expect(s.current).toBe(3);
    s = grade(s, 'c', null, at(12 * MIN));
    expect(s.current).toBe(2);
    s = grade(s, 'd', null, at(12 * MIN));
    expect(s.current).toBe(1);
    s = grade(s, 'e', null, at(12 * MIN));
    expect(isDone(s)).toBe(true);
    expect(s.finished).toEqual([3, 2, 1]);
  });

  it('an answer whose requeue_at has already passed brings the card back as soon as nothing else is on screen', () => {
    const s = run(start([1]), { type: 'submit', event: ev('a', 1), now: T0 }, { type: 'confirm', clientEventId: 'a', requeueAt: at(-1000), now: T0 });
    expect(s).toMatchObject({ current: 1, parked: [], finished: [] });
  });

  it('a retry answered late, with a requeue_at that has passed while another card is on screen: not finished, the very next card, once', () => {
    // the server had recorded the grade (step, due in 10 minutes) and its answer was lost; the retry gets through after the step
    // ran out, and endpoint 132 still names the step's time
    let s = run(start([1, 2, 3]), { type: 'submit', event: ev('a', 1, 'again'), now: T0 }, { type: 'fail', clientEventId: 'a', now: T0 });
    s = deckReducer(s, { type: 'confirm', clientEventId: 'a', requeueAt: at(10 * MIN), now: at(11 * MIN) });
    expect(s).toMatchObject({ current: 2, queue: [3], parked: [{ id: 1, at: at(10 * MIN) }], events: [], finished: [] });
    expect([selectPosition(s), selectFinished(s)]).toEqual([1, 0]);
    s = grade(s, 'b', null, at(11 * MIN));
    expect(s).toMatchObject({ current: 1, queue: [3], parked: [], finished: [2] }); // before card 3, and nowhere else
    s = grade(s, 'c', null, at(12 * MIN));
    expect(s).toMatchObject({ current: 3, queue: [], parked: [], finished: [2, 1] });
  });

  it('ignores a grade for a card that is not on screen, a repeated event id and an unknown confirmation', () => {
    const s = start([1, 2, 3]);
    expect(deckReducer(s, { type: 'submit', event: ev('a', 2), now: T0 })).toBe(s);
    const one = deckReducer(s, { type: 'submit', event: ev('a', 1), now: T0 });
    expect(deckReducer(one, { type: 'submit', event: ev('a', 2), now: T0 })).toBe(one); // the same event id again
    expect(deckReducer(one, { type: 'submit', event: ev('b', 1), now: T0 })).toBe(one); // a second tap on the card that left
    expect(deckReducer(one, { type: 'confirm', clientEventId: 'zzz', requeueAt: null, now: T0 })).toBe(one);
    expect(deckReducer(one, { type: 'fail', clientEventId: 'zzz', now: T0 })).toBe(one);
  });

  it('reveal turns the card on screen and is reset by the next card; nothing to reveal without a card', () => {
    const s = deckReducer(start([1, 2]), { type: 'reveal' });
    expect(s.revealed).toBe(true);
    expect(deckReducer(s, { type: 'reveal' })).toBe(s);
    expect(deckReducer(s, { type: 'submit', event: ev('a', 1), now: T0 }).revealed).toBe(false);
    const idle = start([]);
    expect(deckReducer(idle, { type: 'reveal' })).toBe(idle);
  });
});

describe('waiting and reviewNow', () => {
  it('the order used up with cards parked → waiting, soonest first; a tick at their time shows the earliest', () => {
    let s = grade(start([1, 2]), 'a', at(10 * MIN), T0);
    s = grade(s, 'b', at(7 * MIN), at(MIN));
    expect(s.current).toBeNull();
    expect([isWaiting(s), isSettling(s), isDone(s)]).toEqual([true, false, false]);
    expect(selectWaiting(s)).toEqual([{ id: 2, at: at(7 * MIN) }, { id: 1, at: at(10 * MIN) }]);
    expect(deckReducer(s, { type: 'tick', now: at(6 * MIN) })).toBe(s);
    const shown = deckReducer(s, { type: 'tick', now: at(7 * MIN) });
    expect(shown).toMatchObject({ current: 2, parked: [{ id: 1, at: at(10 * MIN) }] });
    expect(isWaiting(shown)).toBe(false);
  });

  it('reviewNow releases every timed card in time order and none whose grade is unconfirmed', () => {
    let s = grade(start([1, 2, 3]), 'a', at(10 * MIN), T0);
    s = grade(s, 'b', at(7 * MIN), at(MIN));
    s = deckReducer(s, { type: 'submit', event: ev('c', 3), now: at(2 * MIN) }); // unconfirmed
    expect([isWaiting(s), selectWaiting(s).map((p) => p.id)]).toEqual([true, [2, 1]]);
    const released = deckReducer(s, { type: 'reviewNow' });
    expect(released).toMatchObject({ current: 2, queue: [1], parked: [{ id: 3, at: null }], revealed: false });
    // the released cards are graded; the unconfirmed one still holds the end screen back
    const rest = grade(grade(released, 'd', null, at(3 * MIN)), 'e', null, at(3 * MIN));
    expect([rest.current, isWaiting(rest), isSettling(rest), isDone(rest)]).toEqual([null, false, true, false]);
    expect(deckReducer(rest, { type: 'reviewNow' })).toBe(rest); // nothing timed: the unconfirmed card stays where it is
    const end = deckReducer(rest, { type: 'confirm', clientEventId: 'c', requeueAt: null, now: at(4 * MIN) });
    expect(isDone(end)).toBe(true);
    expect(end.finished).toEqual([2, 1, 3]);
  });

  it('reviewNow with a card on screen keeps it and queues the released cards right behind it', () => {
    const s = grade(start([1, 2, 3]), 'a', at(10 * MIN));
    expect(deckReducer(s, { type: 'reviewNow' })).toMatchObject({ current: 2, queue: [1, 3], parked: [] });
  });
});

describe('skip', () => {
  it('sends the card to the end of the order and resets the face', () => {
    const s = run(start([1, 2, 3]), { type: 'reveal' }, { type: 'skip', now: T0 });
    expect(s).toMatchObject({ current: 2, queue: [3, 1], revealed: false, events: [], parked: [], finished: [] });
    expect(selectPosition(s)).toBe(1); // nothing recorded
  });

  it('the only card left comes straight back; with nothing on screen it does nothing', () => {
    const one = run(start([1]), { type: 'reveal' }, { type: 'skip', now: T0 });
    expect(one).toMatchObject({ current: 1, queue: [], revealed: false });
    const idle = start([]);
    expect(deckReducer(idle, { type: 'skip', now: T0 })).toBe(idle);
  });

  it('a parked card whose time has come is shown before the rest of the order', () => {
    const s = grade(start([1, 2, 3]), 'a', at(10 * MIN));
    expect(deckReducer(s, { type: 'skip', now: at(11 * MIN) })).toMatchObject({ current: 1, queue: [3, 2], parked: [] });
  });
});

describe('drop', () => {
  it('takes the card on screen out: the next one shows and N shrinks', () => {
    const s = run(start([1, 2, 3]), { type: 'reveal' }, { type: 'drop', wordId: 1, now: T0 });
    expect(s).toMatchObject({ current: 2, queue: [3], dropped: 1, revealed: false });
    expect([selectPosition(s), selectTotal(s)]).toEqual([1, 2]);
  });

  it('takes an id out of the order without touching the card on screen', () => {
    const s = run(start([1, 2, 3]), { type: 'reveal' }, { type: 'drop', wordId: 3, now: T0 });
    expect(s).toMatchObject({ current: 1, queue: [2], dropped: 1, revealed: true });
  });

  it('a refused grade (409) drops the provisionally parked card together with its event', () => {
    const s = run(start([1, 2]), { type: 'submit', event: ev('a', 1), now: T0 }, { type: 'drop', wordId: 1, now: T0 });
    expect(s).toMatchObject({ current: 2, parked: [], events: [], dropped: 1, finished: [] });
    const end = grade(s, 'b');
    expect(isDone(end)).toBe(true);
    expect([selectPosition(end), selectTotal(end), selectFinished(end)]).toEqual([1, 1, 1]);
  });

  it('dropping the last card ends the session; an id the session does not hold (finished, unknown) is left alone', () => {
    const last = deckReducer(start([1]), { type: 'drop', wordId: 1, now: T0 });
    expect([isDone(last), selectTotal(last)]).toEqual([true, 0]);
    const s = grade(start([1, 2]), 'a');
    expect(deckReducer(s, { type: 'drop', wordId: 1, now: T0 })).toBe(s); // finished
    expect(deckReducer(s, { type: 'drop', wordId: 99, now: T0 })).toBe(s);
  });
});

describe('cancel and restore: back to the front', () => {
  it('cancel forgets an unconfirmed grade and puts its card in front; the card that was showing is next', () => {
    const s = run(start([1, 2, 3]), { type: 'submit', event: ev('a', 1, 'again', { held: true }), now: T0 }, { type: 'reveal' });
    expect(s).toMatchObject({ current: 2, revealed: true });
    const back = deckReducer(s, { type: 'cancel', clientEventId: 'a' });
    expect(back).toMatchObject({ current: 1, queue: [2, 3], parked: [], events: [], finished: [], revealed: false });
    expect(deckReducer(back, { type: 'cancel', clientEventId: 'a' })).toBe(back); // already gone
  });

  it('cancel with nothing on screen shows the card again', () => {
    const s = run(start([1]), { type: 'submit', event: ev('a', 1, 'master'), now: T0 }, { type: 'fail', clientEventId: 'a', now: T0 });
    const back = deckReducer(s, { type: 'cancel', clientEventId: 'a' });
    expect(back).toMatchObject({ current: 1, queue: [], parked: [], events: [] });
    expect(selectDueEvents(back, at(60_000))).toEqual([]); // nothing left to retry
  });

  it('restore takes a finished card back: out of the count, in front', () => {
    const s = grade(start([1, 2, 3]), 'a');
    expect([s.current, selectPosition(s)]).toEqual([2, 2]);
    const back = deckReducer(deckReducer(s, { type: 'reveal' }), { type: 'restore', wordId: 1 });
    expect(back).toMatchObject({ current: 1, queue: [2, 3], finished: [], revealed: false });
    expect(selectPosition(back)).toBe(1);
  });

  it('restore after the end reopens the session; an id that is not finished is left alone', () => {
    const end = grade(start([1]), 'a');
    expect(isDone(end)).toBe(true);
    const back = deckReducer(end, { type: 'restore', wordId: 1 });
    expect([back.current, isDone(back)]).toEqual([1, false]);
    const s = start([1, 2]);
    expect(deckReducer(s, { type: 'restore', wordId: 2 })).toBe(s);
    expect(deckReducer(s, { type: 'restore', wordId: 99 })).toBe(s);
  });

  it('withdraw forgets the event — it is never due again — and keeps its card off screen: not shown, not finished, not released, and no end', () => {
    const s = run(start([1, 2]), { type: 'submit', event: ev('a', 1, 'master'), now: T0 }, { type: 'fail', clientEventId: 'a', now: T0 });
    const out = deckReducer(s, { type: 'withdraw', clientEventId: 'a' });
    expect(out).toMatchObject({ current: 2, queue: [], parked: [{ id: 1, at: null }], events: [], finished: [] });
    expect(selectEvent(out, 1)).toBeNull();
    expect(selectDueEvents(out, at(10 * MIN))).toEqual([]); // nothing left to retry
    expect(deckReducer(out, { type: 'tick', now: at(10 * MIN) })).toBe(out); // no clock brings it back
    expect(deckReducer(out, { type: 'reviewNow' })).toBe(out);
    expect(deckReducer(out, { type: 'confirm', clientEventId: 'a', requeueAt: null, now: T0 })).toBe(out); // no answer can finish it any more
    expect(deckReducer(out, { type: 'withdraw', clientEventId: 'a' })).toBe(out); // already gone
    expect(deckReducer(out, { type: 'withdraw', clientEventId: 'zzz' })).toBe(out);
    // the session goes on without it; with nothing else to show it neither waits nor ends
    const rest = grade(out, 'b');
    expect([rest.current, isWaiting(rest), isSettling(rest), isDone(rest)]).toEqual([null, false, true, false]);
    expect([selectPosition(rest), selectFinished(rest)]).toEqual([2, 1]);
    expect(deckReducer(rest, { type: 'tick', now: at(10 * MIN) })).toBe(rest);
  });

  it('restore puts a withdrawn card in front, once: the card that was showing is next, and the id is in one place all along', () => {
    const steps: DeckAction[] = [
      { type: 'submit', event: ev('a', 1, 'master'), now: T0 },
      { type: 'fail', clientEventId: 'a', now: T0 },
      { type: 'withdraw', clientEventId: 'a' },
      { type: 'reveal' },
      { type: 'restore', wordId: 1 },
      { type: 'restore', wordId: 1 }, // on screen already: nothing to do
      { type: 'submit', event: ev('b', 1), now: T0 },
      { type: 'confirm', clientEventId: 'b', requeueAt: null, now: T0 },
      { type: 'restore', wordId: 1 }, // finished now: the restore of a confirmed 已掌握, as before
    ];
    let s = start([1, 2, 3]);
    const seen: (number | null)[] = [];
    for (const action of steps) {
      const next = deckReducer(s, action);
      if (action === steps[5]) expect(next).toBe(s);
      s = next;
      seen.push(s.current);
      expect([places(s, 1), places(s, 2), places(s, 3)]).toEqual([1, 1, 1]);
    }
    expect(seen).toEqual([2, 2, 2, 2, 1, 1, 2, 2, 1]);
    const back = run(start([1, 2, 3]), steps[0]!, steps[1]!, steps[2]!, steps[3]!, steps[4]!);
    expect(back).toMatchObject({ current: 1, queue: [2, 3], parked: [], events: [], finished: [], revealed: false });
    // the last card of the session: withdrawn it holds the end back, restored it is on screen again
    const last = run(start([1]), steps[0]!, steps[1]!, steps[2]!);
    expect([last.current, isSettling(last), isDone(last)]).toEqual([null, true, false]);
    expect(deckReducer(last, { type: 'restore', wordId: 1 })).toMatchObject({ current: 1, queue: [], parked: [] });
  });

  it('restore leaves a card alone whose grade is still on its way, and one parked for its 10-minute step', () => {
    const unconfirmed = run(start([1, 2]), { type: 'submit', event: ev('a', 1), now: T0 });
    expect(deckReducer(unconfirmed, { type: 'restore', wordId: 1 })).toBe(unconfirmed); // a second grade could overtake the first
    const failed = deckReducer(unconfirmed, { type: 'fail', clientEventId: 'a', now: T0 });
    expect(deckReducer(failed, { type: 'restore', wordId: 1 })).toBe(failed);
    const timed = grade(start([1, 2]), 'a', at(10 * MIN));
    expect(deckReducer(timed, { type: 'restore', wordId: 1 })).toBe(timed);
  });
});

describe('unconfirmed events: hold, retry, resend', () => {
  it('a held grade is never due; release makes it an ordinary event', () => {
    const s = run(start([1, 2]), { type: 'submit', event: ev('a', 1, 'hard', { held: true }), now: T0 });
    expect(selectHeld(s).map((e) => e.client_event_id)).toEqual(['a']);
    const failedWhileHeld = deckReducer(s, { type: 'fail', clientEventId: 'a', now: T0 });
    expect(selectDueEvents(failedWhileHeld, at(10 * MIN))).toEqual([]);
    const released = deckReducer(s, { type: 'release', clientEventId: 'a' });
    expect(selectHeld(released)).toEqual([]);
    expect(released.parked).toEqual([{ id: 1, at: null }]); // still unconfirmed
    expect(deckReducer(released, { type: 'release', clientEventId: 'a' })).toBe(released);
    expect(deckReducer(released, { type: 'release', clientEventId: 'zzz' })).toBe(released);
  });

  it('a failed attempt is retried with the backoff of the daily study; a first attempt is the page\'s own', () => {
    let s = run(start([1, 2]), { type: 'submit', event: ev('a', 1), now: T0 });
    expect(selectDueEvents(s, at(MIN))).toEqual([]); // attempts 0: in flight
    s = deckReducer(s, { type: 'fail', clientEventId: 'a', now: T0 });
    expect(s.events[0]).toMatchObject({ attempts: 1, next_attempt_at: at(backoffMs(1)) });
    expect(selectDueEvents(s, at(backoffMs(1) - 1))).toEqual([]);
    expect(selectDueEvents(s, at(backoffMs(1))).map((e) => e.client_event_id)).toEqual(['a']);
    s = deckReducer(s, { type: 'fail', clientEventId: 'a', now: at(1000) });
    expect(s.events[0]).toMatchObject({ attempts: 2, next_attempt_at: at(1000 + backoffMs(2)) });
    expect(s).toMatchObject({ current: 2, parked: [{ id: 1, at: null }] }); // the card stays provisionally parked meanwhile
  });

  it('resend replaces the event by a fresh one; the card stays parked and is finished under the new id', () => {
    const s = run(start([1, 2]), { type: 'submit', event: ev('a', 1, 'hard'), now: T0 });
    const again = deckReducer(s, { type: 'resend', clientEventId: 'a', event: ev('a2', 1, 'hard') });
    expect(again.events).toEqual([ev('a2', 1, 'hard', { resent: true })]);
    expect(again.parked).toEqual([{ id: 1, at: null }]);
    expect(deckReducer(again, { type: 'confirm', clientEventId: 'a', requeueAt: null, now: T0 })).toBe(again); // the old id is gone
    expect(deckReducer(again, { type: 'confirm', clientEventId: 'a2', requeueAt: null, now: T0 })).toMatchObject({ events: [], parked: [], finished: [1] });
    expect(deckReducer(s, { type: 'resend', clientEventId: 'zzz', event: ev('a2', 1) })).toBe(s);
  });

  it('an event may be on the server only once an attempt has failed; one that was never sent, or is held, cannot be', () => {
    let s = run(start([1, 2]), { type: 'submit', event: ev('a', 1, 'master'), now: T0 });
    expect(maybeRecorded(selectEvent(s, 1)!)).toBe(false); // never sent: its undo is a local cancel and nothing else
    s = deckReducer(s, { type: 'fail', clientEventId: 'a', now: T0 });
    expect(maybeRecorded(selectEvent(s, 1)!)).toBe(true); // the answer may be all that was lost
    const held = run(start([1, 2]), { type: 'submit', event: ev('b', 1, 'hard', { held: true }), now: T0 });
    expect(maybeRecorded(selectEvent(held, 1)!)).toBe(false);
    expect(maybeRecorded(selectEvent(deckReducer(held, { type: 'release', clientEventId: 'b' }), 1)!)).toBe(false);
  });
});

describe('progress numbers', () => {
  it('count finished cards on top of the base, through requeues and drops, and never pass N', () => {
    // 10 words, 4 graded today before the session: the session walks 6
    let s = start(range(1, 10), 6);
    expect([selectPosition(s), selectTotal(s), selectDone(s)]).toEqual([5, 10, 4]);
    s = grade(s, 'a'); // 1 finished
    s = grade(s, 'b', at(10 * MIN)); // 2 parked for the step
    expect([selectPosition(s), selectFinished(s)]).toEqual([6, 1]);
    s = deckReducer(s, { type: 'drop', wordId: 3, now: T0 }); // 3 refused / left out
    expect([selectPosition(s), selectTotal(s)]).toEqual([6, 9]);
    s = deckReducer(s, { type: 'skip', now: T0 }); // 4 to the end: nothing counted
    expect([s.current, selectPosition(s)]).toEqual([5, 6]);
    s = grade(grade(grade(s, 'c'), 'd'), 'e'); // 5, 6, 4
    expect([s.current, isWaiting(s), selectPosition(s), selectFinished(s)]).toEqual([null, true, 9, 4]);
    s = deckReducer(s, { type: 'reviewNow' });
    s = grade(s, 'f'); // 2 finished on its second grade
    expect([isDone(s), selectPosition(s), selectTotal(s), selectDone(s), selectFinished(s)]).toEqual([true, 9, 9, 9, 5]);
  });

  it('a card graded twice in the session is finished once', () => {
    let s = grade(start([1, 2]), 'a', at(10 * MIN));
    s = grade(s, 'b');
    s = deckReducer(s, { type: 'tick', now: at(10 * MIN) });
    s = grade(s, 'c', null, at(10 * MIN));
    expect([s.finished, selectFinished(s), selectPosition(s), isDone(s)]).toEqual([[2, 1], 2, 2, true]);
  });
});

describe('answers: what the summary counts', () => {
  it('logs the first answered grade of a card with its time, once: a second grade after the step changes nothing', () => {
    let s = answer(start([1, 2, 3]), 'a', 'hard', 4000, at(10 * MIN));
    expect(s.answers).toEqual([{ id: 1, grade: 'hard', elapsed_ms: 4000 }]);
    s = answer(s, 'b', 'good', 2000);
    s = answer(s, 'c', 'again', null, at(10 * MIN));
    s = deckReducer(s, { type: 'reviewNow' });
    s = answer(s, 'd', 'good', 900); // card 1 again
    expect(s.answers).toEqual([
      { id: 1, grade: 'hard', elapsed_ms: 4000 },
      { id: 2, grade: 'good', elapsed_ms: 2000 },
      { id: 3, grade: 'again', elapsed_ms: null },
    ]);
    expect([selectAnswered(s), selectFinished(s)]).toEqual([3, 2]);
    expect(selectTally(s)).toEqual({ again: 1, hard: 1, good: 1, master: 0 });
  });

  it('a grade that was never answered logs nothing: held, in flight, failed, cancelled, withdrawn, dropped; a resent one logs once', () => {
    const tapped = run(start([1, 2]), { type: 'submit', event: ev('a', 1, 'hard', { held: true }), now: T0 });
    expect(tapped.answers).toEqual([]);
    expect(run(tapped, { type: 'release', clientEventId: 'a' }, { type: 'fail', clientEventId: 'a', now: T0 }).answers).toEqual([]);
    expect(deckReducer(tapped, { type: 'cancel', clientEventId: 'a' }).answers).toEqual([]);
    expect(deckReducer(tapped, { type: 'withdraw', clientEventId: 'a' }).answers).toEqual([]);
    expect(deckReducer(tapped, { type: 'drop', wordId: 1, now: T0 }).answers).toEqual([]);
    expect(deckReducer(tapped, { type: 'confirm', clientEventId: 'zzz', requeueAt: null, now: T0 }).answers).toEqual([]);
    const resent = run(tapped, { type: 'resend', clientEventId: 'a', event: ev('a2', 1, 'hard') }, { type: 'confirm', clientEventId: 'a2', requeueAt: null, now: T0 });
    expect(resent.answers).toEqual([{ id: 1, grade: 'hard', elapsed_ms: 1200 }]);
    expect(deckReducer(resent, { type: 'confirm', clientEventId: 'a2', requeueAt: null, now: T0 })).toBe(resent); // a repeated confirmation
  });

  it('restore takes the answer back only when it is the mastered mark itself; an earlier first grade of the card stays', () => {
    const mastered = answer(start([1, 2]), 'a', 'master', 1500);
    expect(selectTally(mastered).master).toBe(1);
    const back = deckReducer(mastered, { type: 'restore', wordId: 1 });
    expect([back.current, back.answers]).toEqual([1, []]);
    expect(answer(back, 'b', 'good', 700).answers).toEqual([{ id: 1, grade: 'good', elapsed_ms: 700 }]); // the next grade is the first

    // hard, back after its step, mastered, undone: the hard grade is what the server holds and what the summary keeps
    let s = answer(start([1, 2]), 'a', 'hard', 4000, at(10 * MIN));
    s = answer(s, 'b', 'good', 2000);
    s = deckReducer(s, { type: 'tick', now: at(10 * MIN) });
    s = answer(s, 'c', 'master', 800);
    expect([s.finished, isDone(s)]).toEqual([[2, 1], true]);
    s = deckReducer(s, { type: 'restore', wordId: 1 });
    expect([s.current, s.finished]).toEqual([1, [2]]);
    expect(s.answers).toEqual([{ id: 1, grade: 'hard', elapsed_ms: 4000 }, { id: 2, grade: 'good', elapsed_ms: 2000 }]);
    expect(answer(s, 'd', 'good', 300).answers).toHaveLength(2);
  });

  it('selectPaceMs is the median of the answered times: odd and even counts, nulls left out, none → null', () => {
    const paced = (...times: (number | null)[]) => times.reduce((s, t, i) => answer(s, `e${i}`, 'good', t), start(range(1, 9)));
    expect(selectPaceMs(start([1]))).toBeNull();
    expect(selectPaceMs(paced(null, null))).toBeNull();
    expect(selectPaceMs(paced(4400))).toBe(4400);
    expect(selectPaceMs(paced(9000, 1000, 5000))).toBe(5000);
    expect(selectPaceMs(paced(600_000, 1000, 5000, 3000))).toBe(4000); // one card left open for minutes does not move it
    expect(selectPaceMs(paced(2000, null, 4000))).toBe(3000);
  });
});

describe('isSummary: every grade answered', () => {
  it('is the end of a session — and not while a card is on screen or one is left in the order', () => {
    const s = start([1, 2]);
    expect(isSummary(s)).toBe(false);
    expect(isSummary(grade(s, 'a'))).toBe(false);
    const end = grade(grade(s, 'a'), 'b');
    expect([isSummary(end), isDone(end)]).toEqual([true, true]);
    expect([isSummary(start([])), isDone(start([]))]).toEqual([true, true]);
  });

  it('cards in their 10-minute step do not hold it back; a held grade does, although the session is waiting', () => {
    let s = grade(start([1, 2]), 'a', at(10 * MIN)); // card 1 in its step
    s = deckReducer(s, { type: 'submit', event: ev('b', 2, 'hard', { held: true }), now: T0 }); // the last card: held behind its undo
    expect([s.current, isWaiting(s), isSummary(s)]).toEqual([null, true, false]);
    s = deckReducer(s, { type: 'release', clientEventId: 'b' });
    expect(isSummary(s)).toBe(false); // in flight
    s = deckReducer(s, { type: 'confirm', clientEventId: 'b', requeueAt: at(10 * MIN), now: T0 });
    expect([isWaiting(s), isSummary(s), selectAnswered(s)]).toEqual([true, true, 2]);
    expect(isSummary(deckReducer(s, { type: 'reviewNow' }))).toBe(false);
  });

  it('a grade waiting for its retry holds it back, with or without a card in the step; so does a withdrawn card', () => {
    let s = grade(start([1, 2]), 'a', at(10 * MIN));
    s = run(s, { type: 'submit', event: ev('b', 2), now: T0 }, { type: 'fail', clientEventId: 'b', now: T0 });
    expect([isWaiting(s), isSettling(s), isSummary(s)]).toEqual([true, false, false]);
    expect(isSummary(deckReducer(s, { type: 'confirm', clientEventId: 'b', requeueAt: null, now: at(2000) }))).toBe(true);
    const failed = run(start([1]), { type: 'submit', event: ev('a', 1, 'master'), now: T0 }, { type: 'fail', clientEventId: 'a', now: T0 });
    expect(isSummary(failed)).toBe(false);
    const withdrawn = deckReducer(failed, { type: 'withdraw', clientEventId: 'a' });
    expect([withdrawn.events, isSummary(withdrawn)]).toEqual([[], false]); // no event left, but its card is not accounted for
    expect(isSummary(deckReducer(withdrawn, { type: 'restore', wordId: 1 }))).toBe(false); // on screen again
  });
});

describe('selectToFetch (endpoint 131 by pages of 20)', () => {
  const loaded = (ids: number[]) => (id: number) => ids.includes(id);

  it('asks for the first 20 ids of a fresh session, then nothing while enough cards lie ahead', () => {
    const s = start(range(1, 50));
    expect([PREFETCH_AHEAD, PREFETCH_PAGE]).toEqual([10, 20]);
    expect(selectToFetch(s, loaded([]))).toEqual(range(1, 20));
    expect(selectToFetch(s, loaded(range(1, 20)))).toEqual([]);
  });

  it('asks for the next 20 once fewer than 10 loaded cards lie ahead of the one on screen', () => {
    let s = start(range(1, 50));
    const has = loaded(range(1, 20));
    for (let i = 1; i <= 9; i++) s = grade(s, `e${i}`);
    expect(s.current).toBe(10); // 11–20 ahead: ten loaded
    expect(selectToFetch(s, has)).toEqual([]);
    s = grade(s, 'e10');
    expect(s.current).toBe(11); // nine ahead
    expect(selectToFetch(s, has)).toEqual(range(21, 40));
  });

  it('asks at once when the card on screen itself is missing, and only for what is left near the end', () => {
    const s = start(range(1, 25));
    expect(selectToFetch(s, loaded(range(2, 25)))).toEqual([1]);
    expect(selectToFetch(s, loaded(range(1, 20)))).toEqual([]);
    let near = s;
    for (let i = 1; i <= 12; i++) near = grade(near, `e${i}`);
    expect(selectToFetch(near, loaded(range(1, 20)))).toEqual(range(21, 25));
    expect(selectToFetch(near, loaded(range(1, 25)))).toEqual([]);
  });

  it('a skipped card at the end of the order is loaded already and is not asked for again', () => {
    let s = start(range(1, 30));
    s = deckReducer(s, { type: 'skip', now: T0 }); // 1 → end
    expect(s.queue[s.queue.length - 1]).toBe(1);
    for (let i = 1; i <= 10; i++) s = grade(s, `e${i}`);
    expect(selectToFetch(s, loaded(range(1, 20)))).toEqual(range(21, 30));
  });

  it('has nothing to ask for while waiting or done', () => {
    const waiting = grade(start([1]), 'a', at(10 * MIN));
    expect(selectToFetch(waiting, loaded([1]))).toEqual([]);
    expect(selectToFetch(start([]), loaded([]))).toEqual([]);
  });
});

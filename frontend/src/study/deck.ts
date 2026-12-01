// study/deck.ts — pure session logic of 自由复习 (`/bank/study`, FRONTEND §5.10, API.md 130–132, DESIGN §6.7).
//
// The daily study's `queueReducer` is not reused: it re-queues a card of the 10-minute step behind the whole order, which
// in a deck of a thousand cards means never. Here a parked card is kept apart from the order and comes back when its time
// has come. Only `newClientEventId` / `backoffMs` are shared with study/queue.ts.
//
// Model
// * `current` is the card on screen (or null: waiting, settling, or done) and `queue` the ids still to be shown, in order.
//   The current card only leaves through an action (`submit`, `skip`, `drop`, or another card put in front of it) — a parked
//   card whose time comes never replaces it, it is the NEXT card.
// * `submit` takes the card off the screen at once and parks it *provisionally* (`at: null`): it is neither shown nor
//   finished until the server answers. `confirm` is that answer: `requeueAt === null` → finished; set → parked until then
//   (the 10-minute step). A provisional card is never released by `reviewNow` — its grade may still be on its way, and a
//   second grade could overtake it.
// * `events` are the grades the server has not answered yet: in flight, waiting for a retry (`fail`), or `held` back behind
//   the undo toast of a 已认识 card graded 不熟悉 / 模糊 (irreversible on the server, so it is sent 5 s late — `release`).
//   `cancel` forgets an event and puts its card back in front at once: a grade that was never recorded. One that may have
//   been (`maybeRecorded`: an attempt failed, perhaps only its answer was lost) is taken back with `withdraw` instead: the
//   event is forgotten — never retried — but its card stays provisionally parked, off screen, while the page asks the server
//   to take the grade back; only `restore` puts it in front. A card that could be graded during that round trip would race it.
// * Next card (`advance`): the earliest parked card whose time has come, else the head of `queue`; neither → `current` stays
//   null and the page shows a busy placeholder (unconfirmed grades, a withdrawn card) or the summary (`isSummary`: every
//   grade answered — cards parked for their 10-minute step do not hold it back, the summary names them).
// * Progress: `N = total − dropped`, `i = min(N, base + finished + 1)`; `base` = the words of the deck done for today before
//   this session (graded today and out of the 10-minute step), `finished` = the cards the server answered with
//   `requeue_at === null`. A *cut* session — one that walks fewer ids than its deck has in scope, because of the size chosen
//   on the start screen or of ids held back for their step — counts for itself: `N` = its own ids, `i = min(N, answers + 1)`.
// * `answers` is the first grade the server answered for each card of the session, with its `elapsed_ms`: what the summary
//   counts (a card answered into the step is answered, not finished).
// No clock is stored: every action that may pick the next card carries `now`, so the reducer stays pure.
import type { BankStudyDeck, Grade } from '@/api/types';
import { backoffMs } from './queue';

/** What endpoint 132 takes (`skip` is the client's alone). */
export type DeckGrade = Exclude<Grade, 'skip'>;

/** Fewer loaded cards than this ahead of the current one → the next page of cards is fetched. */
export const PREFETCH_AHEAD = 10;
/** Ids per call of endpoint 131 (the server takes at most 30). */
export const PREFETCH_PAGE = 20;

export interface DeckEvent {
  client_event_id: string;
  word_id: number;
  grade: DeckGrade;
  elapsed_ms: number | null;
  created_at: string;
  /** Failed delivery attempts so far. */
  attempts: number;
  /** Earliest instant for the next delivery attempt. */
  next_attempt_at: string;
  /** Held back behind the undo toast (a 已认识 card graded 不熟悉 / 模糊): never sent before `release`. */
  held: boolean;
  /** The one resend after `item_already_graded` (another tab graded today's item); a second such answer is an error. */
  resent: boolean;
}

export interface ParkedCard {
  id: number;
  /** UTC ISO instant the card may be shown again; null while its grade is unconfirmed or withdrawn (provisional). */
  at: string | null;
}

/** The first grade the server answered for a card in this session. */
export interface DeckAnswer {
  id: number;
  grade: DeckGrade;
  elapsed_ms: number | null;
}

export interface DeckSession {
  current: number | null;
  queue: number[];
  parked: ParkedCard[];
  events: DeckEvent[];
  /** Cards the server answered with `requeue_at === null` (or whose state left the deck), in that order. */
  finished: number[];
  /** One entry per answered card, in the order of the answers; a later grade of the same card changes nothing. */
  answers: DeckAnswer[];
  /** Ids taken out of the session: left out by endpoint 131, or refused with 409 `invalid_transition`. */
  dropped: number;
  /** Words of the deck done for today (graded, and out of the 10-minute step) before this session started; 0 for a second round. */
  base: number;
  /** `BankStudyDeck.total` when the session started; in a cut session the number of ids it walks. */
  total: number;
  /** The session walks fewer ids than its deck has in scope: the head counts answered cards, from 1. */
  cut: boolean;
  revealed: boolean;
}

export type DeckAction =
  | { type: 'reveal' }
  | { type: 'submit'; event: DeckEvent; now: string }
  | { type: 'release'; clientEventId: string }
  | { type: 'confirm'; clientEventId: string; requeueAt: string | null; now: string }
  | { type: 'fail'; clientEventId: string; now: string }
  | { type: 'resend'; clientEventId: string; event: DeckEvent }
  | { type: 'cancel'; clientEventId: string }
  | { type: 'withdraw'; clientEventId: string }
  | { type: 'skip'; now: string }
  | { type: 'drop'; wordId: number; now: string }
  | { type: 'restore'; wordId: number }
  | { type: 'tick'; now: string }
  | { type: 'reviewNow' };

const ms = (iso: string): number => {
  const t = Date.parse(iso);
  return Number.isNaN(t) ? 0 : t;
};

/** How many cards one session takes: the choice of the start screen, kept in `localStorage['wd.bankStudySize']` in this form. */
export type SessionSize = 50 | 100 | 'all';
export const SESSION_SIZES: readonly SessionSize[] = [50, 100, 'all'];
export const DEFAULT_SESSION_SIZE: SessionSize = 50;

/** The stored value, or the string value of the size control (`String(size)`), as a size; anything else is the default. */
export function sanitizeSize(raw: unknown): SessionSize {
  const text = typeof raw === 'number' || typeof raw === 'string' ? String(raw) : '';
  return SESSION_SIZES.find((size) => String(size) === text) ?? DEFAULT_SESSION_SIZE;
}

/**
 * The size as a number of ids, null = everything in scope. `all` stops at the due words while there are any — without
 * the ones in `hold`, which the session leaves out anyway — and takes everything once nothing is due (a known deck never
 * has a due word).
 */
export function sessionLimit(deck: Pick<BankStudyDeck, 'ids' | 'due'>, size: SessionSize, hold?: ReadonlySet<number>): number | null {
  if (size !== 'all') return size;
  if (deck.due <= 0) return null;
  return hold ? deck.ids.slice(0, deck.due).filter((id) => !hold.has(id)).length : deck.due;
}

/**
 * The ids one session walks (FRONTEND §5.10): the pending words while there are any — the ones not graded today and, in
 * front of them, the ones a grade left in the 10-minute step (`base` = the rest: done for today) —, else — everything was
 * reviewed today — the whole deck again from the top (`base` 0). `hold` (the ids whose step time is still ahead, for a
 * group that follows another) is left out first, then `limit` cuts what remains; a scope that lost an id either way is
 * `cut` and counts from 1 (`base` 0).
 */
export function sessionScope(
  deck: Pick<BankStudyDeck, 'ids' | 'pending' | 'total'>,
  limit: number | null = null,
  hold?: ReadonlySet<number>,
): { order: number[]; base: number; cut: boolean } {
  const scope = deck.pending > 0 ? deck.ids.slice(0, deck.pending) : deck.ids.slice();
  const free = hold ? scope.filter((id) => !hold.has(id)) : scope;
  const order = limit !== null && limit < free.length ? free.slice(0, limit) : free;
  if (order.length < scope.length) return { order, base: 0, cut: true };
  return { order, base: deck.pending > 0 ? Math.max(0, deck.total - deck.pending) : 0, cut: false };
}

export function startSession(deck: Pick<BankStudyDeck, 'ids' | 'pending' | 'total'>, now: string, limit: number | null = null, hold?: ReadonlySet<number>): DeckSession {
  const { order, base, cut } = sessionScope(deck, limit, hold);
  const queue = Array.from(new Set(order));
  return advance({ current: null, queue, parked: [], events: [], finished: [], answers: [], dropped: 0, base, total: cut ? queue.length : deck.total, cut, revealed: false }, now);
}

/** Fills an empty `current`: the earliest parked card whose time has come, else the next id of the order. */
function advance(s: DeckSession, now: string): DeckSession {
  if (s.current !== null) return s;
  const nowMs = ms(now);
  let due: ParkedCard | null = null;
  for (const p of s.parked) {
    if (p.at === null || ms(p.at) > nowMs) continue;
    if (due === null || due.at === null || ms(p.at) < ms(due.at)) due = p;
  }
  if (due !== null) {
    const id = due.id;
    return { ...s, current: id, parked: s.parked.filter((p) => p.id !== id), revealed: false };
  }
  const head = s.queue[0];
  if (head === undefined) return s;
  return { ...s, current: head, queue: s.queue.slice(1), revealed: false };
}

/** Puts `id` on screen now; the card it replaces becomes the next one of the order. */
function toFront(s: DeckSession, id: number): DeckSession {
  const queue = s.queue.filter((x) => x !== id);
  if (s.current !== null && s.current !== id) queue.unshift(s.current);
  return { ...s, current: id, queue, parked: s.parked.filter((p) => p.id !== id), revealed: false };
}

export function deckReducer(state: DeckSession, action: DeckAction): DeckSession {
  switch (action.type) {
    case 'reveal':
      return state.revealed || state.current === null ? state : { ...state, revealed: true };

    case 'submit': {
      const { event } = action;
      // only the card on screen can be graded: a second tap on a card that already left is dropped here
      if (state.current !== event.word_id || state.events.some((e) => e.client_event_id === event.client_event_id)) return state;
      const parked = [...state.parked, { id: event.word_id, at: null }];
      return advance({ ...state, current: null, parked, events: [...state.events, event], revealed: false }, action.now);
    }

    case 'release': {
      if (!state.events.some((e) => e.client_event_id === action.clientEventId && e.held)) return state;
      return { ...state, events: state.events.map((e) => (e.client_event_id === action.clientEventId ? { ...e, held: false } : e)) };
    }

    case 'confirm': {
      const event = state.events.find((e) => e.client_event_id === action.clientEventId);
      if (!event) return state;
      const id = event.word_id;
      const events = state.events.filter((e) => e !== event);
      const parked = state.parked.filter((p) => p.id !== id);
      // the first answer of a card is the one the summary counts, whether it finished the card or sent it to the step
      const answers = state.answers.some((a) => a.id === id) ? state.answers : [...state.answers, { id, grade: event.grade, elapsed_ms: event.elapsed_ms }];
      if (action.requeueAt === null) {
        const finished = state.finished.includes(id) ? state.finished : [...state.finished, id];
        return advance({ ...state, events, parked, finished, answers }, action.now);
      }
      return advance({ ...state, events, parked: [...parked, { id, at: action.requeueAt }], answers }, action.now);
    }

    case 'fail': {
      if (!state.events.some((e) => e.client_event_id === action.clientEventId)) return state;
      const events = state.events.map((e) => {
        if (e.client_event_id !== action.clientEventId) return e;
        const attempts = e.attempts + 1;
        return { ...e, attempts, next_attempt_at: new Date(ms(action.now) + backoffMs(attempts)).toISOString() };
      });
      return { ...state, events };
    }

    case 'resend': {
      if (!state.events.some((e) => e.client_event_id === action.clientEventId)) return state;
      // the card stays provisionally parked: the same grade goes out again under a new event id
      return { ...state, events: state.events.map((e) => (e.client_event_id === action.clientEventId ? { ...action.event, resent: true } : e)) };
    }

    case 'cancel': {
      const event = state.events.find((e) => e.client_event_id === action.clientEventId);
      if (!event) return state;
      return toFront({ ...state, events: state.events.filter((e) => e !== event) }, event.word_id);
    }

    case 'withdraw': {
      // the event is forgotten — it is never sent again — and its card stays where `submit` put it: provisionally parked,
      // neither shown nor finished, until `restore`
      const event = state.events.find((e) => e.client_event_id === action.clientEventId);
      if (!event) return state;
      return { ...state, events: state.events.filter((e) => e !== event) };
    }

    case 'skip': {
      if (state.current === null) return state;
      return advance({ ...state, current: null, queue: [...state.queue, state.current], revealed: false }, action.now);
    }

    case 'drop': {
      const id = action.wordId;
      const shown = state.current === id;
      if (!shown && !state.queue.includes(id) && !state.parked.some((p) => p.id === id)) return state;
      const next: DeckSession = {
        ...state,
        current: shown ? null : state.current,
        queue: state.queue.filter((x) => x !== id),
        parked: state.parked.filter((p) => p.id !== id),
        events: state.events.filter((e) => e.word_id !== id),
        dropped: state.dropped + 1,
        revealed: shown ? false : state.revealed,
      };
      return advance(next, action.now);
    }

    case 'restore': {
      // after the server took a 已掌握 back: out of `finished`, on screen again — and out of `answers` when that mark was the
      // card's first answer (an earlier grade of the card, given before its step, stays the one that counts)
      const id = action.wordId;
      if (state.finished.includes(id)) {
        const answers = state.answers.filter((a) => a.id !== id || a.grade !== 'master');
        return toFront({ ...state, finished: state.finished.filter((x) => x !== id), answers }, id);
      }
      // … or was asked to, for a withdrawn one: out of its park. A card whose grade is still on its way stays parked (a second
      // grade could overtake the first), and so does one parked for its 10-minute step
      const withdrawn = state.parked.some((p) => p.id === id && p.at === null) && !state.events.some((e) => e.word_id === id);
      return withdrawn ? toFront(state, id) : state;
    }

    case 'tick':
      // a parked card whose time has come is shown only when nothing else is on screen; otherwise it is the next card
      return advance(state, action.now);

    case 'reviewNow': {
      const timed = selectWaiting(state);
      if (timed.length === 0) return state;
      const next = { ...state, queue: [...timed.map((p) => p.id), ...state.queue], parked: state.parked.filter((p) => p.at === null) };
      const head = next.queue[0];
      if (next.current !== null || head === undefined) return next;
      return { ...next, current: head, queue: next.queue.slice(1), revealed: false };
    }

    default:
      return state;
  }
}

// ---- selectors --------------------------------------------------------------------------------------

/** N of 「第 i/N」: the deck's size — in a cut session its own — minus every id dropped from the session. */
export function selectTotal(s: DeckSession): number {
  return Math.max(0, s.total - s.dropped);
}

/** Cards finished in this session. */
export function selectFinished(s: DeckSession): number {
  return s.finished.length;
}

/** Cards the server answered in this session, each once (the n of the summary). */
export function selectAnswered(s: DeckSession): number {
  return s.answers.length;
}

/** The answered cards by their first grade. */
export function selectTally(s: DeckSession): Record<DeckGrade, number> {
  const tally: Record<DeckGrade, number> = { again: 0, hard: 0, good: 0, master: 0 };
  for (const a of s.answers) tally[a.grade] += 1;
  return tally;
}

/** Median time of the answered cards, card on screen to grade tap; null when no answer carries one. */
export function selectPaceMs(s: DeckSession): number | null {
  const times = s.answers.flatMap((a) => (a.elapsed_ms === null ? [] : [a.elapsed_ms])).sort((a, b) => a - b);
  if (times.length === 0) return null;
  const mid = Math.floor(times.length / 2);
  const upper = times[mid] ?? 0;
  return times.length % 2 === 1 ? upper : ((times[mid - 1] ?? upper) + upper) / 2;
}

/** Words of the deck reviewed today, this session's included (the meter's value); in a cut session the cards answered. */
export function selectDone(s: DeckSession): number {
  return Math.min(selectTotal(s), s.cut ? s.answers.length : s.base + s.finished.length);
}

/** i of 「第 i/N」. */
export function selectPosition(s: DeckSession): number {
  return Math.min(selectTotal(s), (s.cut ? s.answers.length : s.base + s.finished.length) + 1);
}

/** Parked cards with a known return time, soonest first (provisional parks have none). */
export function selectWaiting(s: DeckSession): ParkedCard[] {
  return s.parked.filter((p) => p.at !== null).sort((a, b) => ms(a.at ?? '') - ms(b.at ?? ''));
}

/** Nothing to show, but cards are parked until their time. */
export function isWaiting(s: DeckSession): boolean {
  return s.current === null && s.parked.some((p) => p.at !== null);
}

/**
 * Nothing to show and nothing timed, but a grade is still unconfirmed — or withdrawn, its restore not answered yet: not
 * the end yet.
 */
export function isSettling(s: DeckSession): boolean {
  return s.current === null && !isWaiting(s) && (s.events.length > 0 || s.parked.length > 0);
}

/** No card left, nothing parked (a withdrawn card included), no unconfirmed grade. */
export function isDone(s: DeckSession): boolean {
  return s.current === null && s.queue.length === 0 && s.parked.length === 0 && s.events.length === 0;
}

/**
 * The summary: nothing on screen, the order used up, and every grade answered — none held, in flight, waiting for a retry
 * or withdrawn. Cards parked for their 10-minute step do not hold it back. Whatever replaces the session (the next
 * group, another round) is offered only here, so it can never drop a grade.
 */
export function isSummary(s: DeckSession): boolean {
  return s.current === null && s.queue.length === 0 && s.events.length === 0 && s.parked.every((p) => p.at !== null);
}

/** The unconfirmed grade of a card, if any. */
export function selectEvent(s: DeckSession, wordId: number): DeckEvent | null {
  return s.events.find((e) => e.word_id === wordId) ?? null;
}

/**
 * True once a delivery attempt of the event has failed: the request may have reached the server although its answer never
 * came back. An event without a failed attempt was never sent — asked while no attempt is under way.
 */
export function maybeRecorded(e: DeckEvent): boolean {
  return e.attempts > 0;
}

/** Grades held back behind their undo toast. */
export function selectHeld(s: DeckSession): DeckEvent[] {
  return s.events.filter((e) => e.held);
}

/** Events due for another delivery attempt at `nowIso` (a first attempt is sent by the page itself; held events never). */
export function selectDueEvents(s: DeckSession, nowIso: string): DeckEvent[] {
  const nowMs = ms(nowIso);
  return s.events.filter((e) => !e.held && e.attempts > 0 && ms(e.next_attempt_at) <= nowMs);
}

/**
 * The ids to ask endpoint 131 for now: the next `page` ids without a card, once fewer than `ahead` loaded cards lie
 * ahead of the current one (also when the current id itself has no card yet); empty when enough is loaded.
 */
export function selectToFetch(s: DeckSession, has: (id: number) => boolean, ahead: number = PREFETCH_AHEAD, page: number = PREFETCH_PAGE): number[] {
  const upcoming = s.current !== null ? [s.current, ...s.queue] : s.queue;
  const gap = upcoming.findIndex((id) => !has(id));
  if (gap === -1) return [];
  const loadedAhead = s.current !== null ? Math.max(0, gap - 1) : gap;
  if (loadedAhead >= ahead) return [];
  const ids: number[] = [];
  for (let i = gap; i < upcoming.length && ids.length < page; i++) {
    const id = upcoming[i];
    if (id !== undefined && !has(id)) ids.push(id);
  }
  return ids;
}

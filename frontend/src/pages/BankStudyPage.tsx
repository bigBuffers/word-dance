// BankStudyPage — the free review of the bank (`/bank/study?state=learning|known`, FRONTEND §5.10, API.md 130–132, DESIGN §6.7):
// every word of the learner's learning or known set as the study card of the daily study, one after another, with no daily cap,
// and every grade is recorded. The route is bare (no shell), so every screen renders the head with its exit link.
//
// The page is a shell around the pure session of study/deck.ts: it loads both decks (endpoint 130), walks the chosen one — as
// many cards as the size chosen on the start screen says —, fetches the cards by pages of 20 ahead of the current card (131;
// never evicted during the session) and posts the grades (132). A session ends on the summary (`isSummary`: every grade
// answered), which asks endpoint 130 again for what is left — once more on every return to the tab — and starts the next
// group from that answer.
// A graded card leaves the screen at once and stays provisionally parked until the server answers; an answer with `requeue_at`
// parks it for the 10-minute step, any other finishes it. Unacknowledged grades retry with the daily study's backoff, in memory
// only — on exit they are dropped (the word is simply first again next time). Two things differ from the daily study:
//  * the previews under the grade buttons come from the server (`card.preview`), which applies the review-ahead rule;
//  * a card of the known set graded unfamiliar / hard enters study, which the server cannot undo — so that grade is held back
//    5 s behind an undo toast (key U) and goes out when the 5 s pass, when another such grade starts, or when the page unmounts.
// The mastered undo is the server `restore` (context `bank`) followed by a fresh card from endpoint 131 — or, for a grade that
// was never sent, a local cancel. After a failed attempt (its answer may be all that was lost) the event is withdrawn and the
// restore is asked all the same, best effort; the card stays off screen until that has an outcome, so no grade of it can race
// the restore. The page holds no TodayResponse, so after a grade that went to the daily list (`via: 'today'`, also when the
// answer comes after the page is gone) and after a restore it tells the shell to check the today dot again (`invalidateTodayBadge`).
import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router';
import { errorMessage, isAbortError, isApiError } from '@/api/client';
import { getBankStudyCards, getBankStudyDeck, getWordContent, gradeBankStudy, markWord, requestWordContent } from '@/api/endpoints';
import type { BankStudyGradeBody, ContentResponse } from '@/api/endpoints';
import type { BankStudyCard, BankStudyCards, BankStudyDeck, BankStudyGrade, BankStudyState, Grade, ScreenVerdict, StudyItem } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { invalidateTodayBadge } from '@/components/layout/AppLayout';
import { StudyCard } from '@/components/study/StudyCard';
import { FinishMascot, StudyMeter, useStudyCheers } from '@/components/study/StudyMeter';
import { useCardTiming } from '@/components/study/useCardTiming';
import { Button } from '@/components/ui/Button';
import { ConfirmDialog } from '@/components/ui/ConfirmDialog';
import { EmptyState } from '@/components/ui/EmptyState';
import { Segmented } from '@/components/ui/Segmented';
import { Skeleton } from '@/components/ui/Skeleton';
import { Tabs } from '@/components/ui/Tabs';
import { fetchTabData, FRESH_MS, ownsTab, readTabData, tabAccountId, tabSession } from '@/hooks/tabCache';
import { useApi } from '@/hooks/useApi';
import { useKeyboard } from '@/hooks/useKeyboard';
import { readPref, useLocalPref } from '@/hooks/useLocalPref';
import { usePageTitle } from '@/hooks/usePageTitle';
import { speak } from '@/hooks/useSpeech';
import { useTapLock } from '@/hooks/useTapLock';
import { UNDO_LIST_MS, UNDO_MASTER_MS, useToast } from '@/hooks/useToast';
import { zh } from '@/i18n/zh';
import { cardWindow, mediaBudget } from '@/media/network';
import { scheduleMedia } from '@/media/preload';
import { beginVisible, FIRST_CARD } from '@/perf/local';
import { routePaths } from '@/routes';
import {
  DEFAULT_SESSION_SIZE,
  PREFETCH_PAGE,
  SESSION_SIZES,
  deckReducer,
  isSummary,
  maybeRecorded,
  sanitizeSize,
  selectAnswered,
  selectDone,
  selectDueEvents,
  selectEvent,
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
} from '@/study/deck';
import { warmCards } from '@/study/media';
import { backoffMs, newClientEventId } from '@/study/queue';
import { estimateMinutes } from '@/utils/load';
import './StudyPage.css';
import './BankStudyPage.css';

const DECK_STATES: readonly BankStudyState[] = ['learning', 'known'];
/** The same per-viewer toggle as the daily study (FRONTEND §3). */
const ZH_TOGGLE_KEY = 'wd.zhToggle';
/** How many cards one session takes (FRONTEND §3): 50, 100 or 'all', one value per device for both decks. */
const SIZE_KEY = 'wd.bankStudySize';
const CONTENT_POLL_MS = 5_000;
const CONTENT_POLL_MAX = 24;
/** "zh.study.pendingSync(n)" appears when more than one event waits for longer than this. */
const SYNC_BANNER_AFTER_MS = 10_000;
const HELD_TOAST_ID = 'bank-study-held';
const MASTER_TOAST_ID = 'bank-study-master';

type Decks = Record<BankStudyState, BankStudyDeck>;

const DECKS_KEY = 'bank:decks';

async function loadDecks(signal: AbortSignal): Promise<Decks> {
  const [learning, known] = await Promise.all([getBankStudyDeck('learning', signal), getBankStudyDeck('known', signal)]);
  return { learning, known };
}

function pageKey(state: BankStudyState, ids: readonly number[]) {
  return `bank:cards:${state}:${ids.join(',')}`;
}

/** A returned page may have lost words on another device. Only complete,
 * current pages in deck order may shortcut a new review. */
function recentPage(state: BankStudyState, ids: readonly number[]) {
  const page = readTabData<BankStudyCards>(pageKey(state, ids), FRESH_MS);
  if (page && page.items.length === ids.length && page.items.every((card, i) =>
    card.word.id === ids[i] && card.mine.state === state && card.content_state !== 'queued'
    && (!card.requeue_at || Date.parse(card.requeue_at) > Date.now())
  )) return page;
}

function readPage(state: BankStudyState, ids: readonly number[], signal: AbortSignal): Promise<BankStudyCards> {
  const cached = recentPage(state, ids);
  return cached ? Promise.resolve(cached) : fetchTabData(pageKey(state, ids), (s) => getBankStudyCards(ids, s), signal);
}

function firstPage(deck: BankStudyDeck, size: ReturnType<typeof sanitizeSize>) {
  return sessionScope(deck, sessionLimit(deck, size)).order.slice(0, PREFETCH_PAGE);
}

/** Only on a link press or focus in the signed-in shell. The route adopts
 * both requests through the same account-scoped keys, even mid-flight. */
export async function warmBankStart(state: BankStudyState) {
  if (tabAccountId() === null || document.hidden || mediaBudget() < 2) return;
  const owner = tabSession();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 8_000);
  try {
    const decks = readTabData<Decks>(DECKS_KEY, FRESH_MS) ?? await fetchTabData(DECKS_KEY, loadDecks, controller.signal);
    if (owner !== tabSession() || document.hidden || mediaBudget() < 2 || !decks[state].total) return;
    const ids = firstPage(decks[state], sanitizeSize(readPref(SIZE_KEY, DEFAULT_SESSION_SIZE)));
    if (ids.length) await readPage(state, ids, controller.signal);
  } finally {
    clearTimeout(timeout);
  }
}

function gradeBody(ev: DeckEvent): BankStudyGradeBody {
  const body: BankStudyGradeBody = { client_event_id: ev.client_event_id, grade: ev.grade };
  if (ev.elapsed_ms !== null) body.elapsed_ms = ev.elapsed_ms;
  return body;
}

/** Transient failure → keep the event and retry later; anything else is final. */
function isTransient(e: unknown): boolean {
  if (!isApiError(e)) return true;
  return e.status === 0 || e.status === 429 || e.status >= 500;
}

/** API.md 24: `queued` with neither eta nor deferral means the AI is switched off → treat as deferred. */
function deferredFrom(res: ContentResponse, nowIso: string): string | null {
  if (res.deferred_until) return res.deferred_until;
  if (res.state === 'queued' && res.eta_s === null) return nowIso;
  return null;
}

/** The summary's seconds per card: one decimal below 10 s, whole seconds from there. */
function paceSeconds(ms: number): string {
  const tenths = Math.round(ms / 100);
  return tenths < 100 ? (tenths / 10).toFixed(1) : String(Math.round(ms / 1000));
}

/** What the summary says is left, from the deck as it is after the session. */
function remainingLine(deck: BankStudyDeck): string {
  if (deck.pending === 0) return zh.bank.study.allReviewed;
  if (deck.state === 'known') return zh.bank.study.pendingLeft(deck.pending);
  // the minutes of the today page's due line: one due count gives one number on every screen
  return deck.due > 0 ? zh.bank.study.dueLeft(deck.due, estimateMinutes(deck.due)) : zh.bank.study.dueDone;
}

/** The card as the `StudyItem` StudyCard takes: the item-level fields are synthetic (the page's head is the only counter). */
function toItem(card: BankStudyCard): StudyItem {
  return { ...card, item_id: card.word.id, kind: 'review', position: 0, result: null, skip_count: 0 };
}

export default function BankStudyPage() {
  usePageTitle(zh.bank.study.title);
  const { settings, user } = useAuth();
  const toast = useToast();
  const { streak, milestone, count: streakCount, dismiss } = useStudyCheers();
  const location = useLocation();
  const [params, setParams] = useSearchParams();
  const state: BankStudyState = params.get('state') === 'known' ? 'known' : 'learning';
  // entered from the today page (router state) → the exit leads back there, else to the bank
  const fromToday = (location.state as { from?: unknown } | null)?.from === 'today';
  const exitTo = fromToday ? routePaths.today : routePaths.bank;
  const exitLabel = fromToday ? zh.common.backToToday : zh.bank.study.backToBank;

  // both decks at once: the id lists are small, and the start screen shows each one's size
  const decks = useApi(loadDecks, [], { cacheKey: DECKS_KEY, keepPreviousData: false });
  const { reload: reloadDecks, setData: setDecks } = decks;
  const [starting, setStarting] = useState(false);
  const startCheck = useRef<AbortController | null>(null);
  useEffect(() => () => startCheck.current?.abort(), [state]);

  // ---- the session: the pure reducer of study/deck.ts behind a ref that is current the moment an action ran, so handlers
  //      and settled requests always decide on the latest state (null = the start screen) ----
  const [session, setSession] = useState<DeckSession | null>(null);
  const sessionRef = useRef<DeckSession | null>(null);
  const dispatch = useCallback((action: DeckAction) => {
    const prev = sessionRef.current;
    if (prev === null) return;
    const next = deckReducer(prev, action);
    if (next === prev) return;
    sessionRef.current = next;
    setSession(next);
  }, []);
  const [cards, setCards] = useState<Record<number, BankStudyCard>>({});
  const [sizePref, setSizePref] = useLocalPref<unknown>(SIZE_KEY, DEFAULT_SESSION_SIZE);
  const size = sanitizeSize(sizePref);
  const sizeLabel = useId();
  /** The deck as it is after the session, for the summary: null while it is asked for (and whenever no summary shows). */
  const [after, setAfter] = useState<BankStudyDeck | 'failed' | null>(null);
  /** Counts the returns to the tab while the summary shows: each one asks for `after` again. */
  const [afterTick, setAfterTick] = useState(0);
  const [zhForced, setZhForced] = useLocalPref<boolean>(ZH_TOGGLE_KEY, false);
  const [hint, setHint] = useState(false);
  const [confirmMaster, setConfirmMaster] = useState<BankStudyCard | null>(null);
  const [requestingContent, setRequestingContent] = useState(false);
  const [now, setNow] = useState(() => Date.now());
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [fetchTick, setFetchTick] = useState(0);
  /** False once the page is gone: settled requests and timers must not toast or act any more. */
  const alive = useRef(true);
  /** In-flight delivery per `client_event_id` (first attempt or a retry). */
  const deliveries = useRef(new Map<string, Promise<void>>());
  const shownAt = useRef(Date.now());
  const lastUndo = useRef<(() => void) | null>(null);
  const holdTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  /** The mastered undo toasts of this session (they go with it — `dismissUndoToasts`). */
  const masterToasts = useRef(new Set<string>());
  /** Word id → the end of its 10-minute step, as the last answer of the word gave it: the next group leaves these out until then. */
  const stepUntil = useRef(new Map<number, string>());
  const fetchSeq = useRef(0);
  const fetching = useRef(false);
  const fetchAttempts = useRef(0);
  const fetchTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const fetchAbort = useRef<AbortController | null>(null);
  const tapLock = useTapLock();

  const currentId = session?.current ?? null;
  const current = currentId !== null ? (cards[currentId] ?? null) : null;
  const timeAdvance = useCardTiming(currentId, current !== null);
  const revealed = session?.revealed ?? false;
  const running = session !== null;
  const summary = session !== null && isSummary(session);

  const patchCard = useCallback((wordId: number, patch: Partial<BankStudyCard>) => {
    setCards((prev) => {
      const card = prev[wordId];
      return card ? { ...prev, [wordId]: { ...card, ...patch } } : prev;
    });
  }, []);

  const stopFetching = useCallback(() => {
    fetchSeq.current += 1;
    fetching.current = false;
    fetchAttempts.current = 0;
    fetchAbort.current?.abort();
    fetchAbort.current = null;
    if (fetchTimer.current !== null) clearTimeout(fetchTimer.current);
    fetchTimer.current = null;
  }, []);

  const toastRef = useRef(toast);
  toastRef.current = toast;
  /** The undo toasts belong to the session they were raised in: gone with it, so no button outlives what it could undo. */
  const dismissUndoToasts = useCallback(() => {
    lastUndo.current = null;
    toastRef.current.dismiss(HELD_TOAST_ID);
    for (const id of masterToasts.current) toastRef.current.dismiss(id);
    masterToasts.current.clear();
  }, []);

  // ---- leaving: timers cleared, retries dropped silently; only a grade held back behind its undo toast still goes out ----
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      if (holdTimer.current !== null) clearTimeout(holdTimer.current);
      holdTimer.current = null;
      stopFetching();
      dismissUndoToasts();
      const s = sessionRef.current;
      if (s) for (const ev of selectHeld(s)) void gradeBankStudy(ev.word_id, gradeBody(ev)).catch(() => undefined);
    };
  }, [stopFetching, dismissUndoToasts]);

  // ---- clock: 1-s tick brings a parked card back when its time has come, and drives the countdown and the retry loop ----
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => {
      const d = new Date();
      dispatch({ type: 'tick', now: d.toISOString() });
      const s = sessionRef.current;
      // … and keeps the summary's next group current: a held-back card joins it when its step is over
      if (s && (s.parked.length > 0 || s.events.length > 0 || isSummary(s))) setNow(d.getTime());
    }, 1000);
    return () => clearInterval(timer);
  }, [running, dispatch]);

  // ---- per-card bookkeeping: elapsed timer, hint reset, auto-pronounce (keyed like the daily study's) ----
  const currentDisplay = current?.word.display ?? null;
  const shownId = current?.word.id ?? null;
  const autoPronounce = settings?.auto_pronounce ?? false;
  const accent = settings?.accent ?? 'en-US';
  const danceMode = settings?.dance_mode ?? 'full';
  const [danceToken, setDanceToken] = useState(0);
  const danceAutoplay = danceMode !== 'off' && current !== null;
  useEffect(() => {
    shownAt.current = Date.now();
    setHint(false);
    if (shownId !== null && currentDisplay && autoPronounce) speak(currentDisplay, accent);
  }, [shownId, currentDisplay, autoPronounce, accent]);

  // The selected deck is available before the learner presses Start. Join
  // its first page if the tap comes while the request is still in flight.
  const selected = decks.data?.[state];
  useEffect(() => {
    if (running || decks.error || !selected?.total || !user || !ownsTab(user.id) || mediaBudget() < 2) return;
    const owner = tabSession();
    if (readTabData<Decks>(DECKS_KEY, FRESH_MS)?.[state] !== selected) return;
    const ids = firstPage(selected, size);
    if (!ids.length) return;
    let stopMedia: (() => void) | undefined;
    let live = true;
    const stopPage = scheduleMedia([{
      key: pageKey(state, ids),
      async run(signal) {
        if (owner !== tabSession() || mediaBudget() < 2 || readTabData<Decks>(DECKS_KEY, FRESH_MS)?.[state] !== selected) return;
        const page = await readPage(state, ids, signal);
        if (!live || signal.aborted || owner !== tabSession()) return;
        stopMedia = warmCards(page.items, settings, true);
      },
    }]);
    return () => {
      live = false;
      stopPage();
      stopMedia?.();
    };
  }, [selected, state, size, decks.error, running, user, settings]);

  useEffect(() => {
    const count = cardWindow();
    if (count && current && session) return warmCards([current, ...session.queue.slice(0, count - 1).map((id) => cards[id])], settings);
  }, [cards, current, session, settings]);

  // ---- cards (endpoint 131): the next 20 ids without a card whenever fewer than 10 loaded cards lie ahead; one request at
  //      a time; a failure retries with the grade backoff and shows the strip with its retry button ----
  useEffect(() => {
    if (!session || fetching.current || fetchTimer.current !== null) return;
    const ids = selectToFetch(session, (id) => id in cards);
    if (ids.length === 0) return;
    const owner = tabSession();
    const seq = (fetchSeq.current += 1);
    const controller = new AbortController();
    fetching.current = true;
    fetchAbort.current = controller;
    readPage(state, ids, controller.signal).then(
      (res) => {
        if (seq !== fetchSeq.current) return;
        fetching.current = false;
        fetchAttempts.current = 0;
        setFetchError(null);
        const got = new Set(res.items.map((card) => card.word.id));
        setCards((prev) => {
          const next = { ...prev };
          for (const card of res.items) next[card.word.id] = card;
          return next;
        });
        // an id the server leaves out is no longer in the deck (merged, mastered or removed elsewhere): out of the session
        const nowIso = new Date().toISOString();
        for (const id of ids) if (!got.has(id)) dispatch({ type: 'drop', wordId: id, now: nowIso });
        setFetchTick((t) => t + 1);
      },
      (e: unknown) => {
        if (seq !== fetchSeq.current) return;
        fetching.current = false;
        if (isAbortError(e)) {
          // A day change can abort the shared read while this page is still mounted.
          if (owner !== tabSession() && user && ownsTab(user.id)) setFetchTick((t) => t + 1);
          return;
        }
        fetchAttempts.current += 1;
        setFetchError(errorMessage(e));
        fetchTimer.current = setTimeout(() => {
          fetchTimer.current = null;
          setFetchTick((t) => t + 1);
        }, backoffMs(fetchAttempts.current));
      },
    );
  }, [session, cards, fetchTick, dispatch, state, user]);

  const retryFetch = useCallback(() => {
    if (fetchTimer.current !== null) clearTimeout(fetchTimer.current);
    fetchTimer.current = null;
    setFetchTick((t) => t + 1);
  }, []);

  // ---- content polling for the visible card (5 s, max 24, only while not deferred) — as on the daily study ----
  const pollKey = current ? `${current.word.id}:${current.content_state}:${current.content_deferred_until ?? ''}` : '';
  useEffect(() => {
    if (!current || current.content_state !== 'queued' || current.content_deferred_until !== null) return;
    const wordId = current.word.id;
    let count = 0;
    let cancelled = false;
    const timer = setInterval(async () => {
      if (cancelled || document.visibilityState === 'hidden') return;
      if (++count > CONTENT_POLL_MAX) {
        clearInterval(timer);
        return;
      }
      try {
        const res = await getWordContent(wordId);
        if (cancelled) return;
        const deferred = deferredFrom(res, new Date().toISOString());
        if (res.state === 'ready' && res.content) patchCard(wordId, { content: res.content, content_state: 'ready', content_deferred_until: null });
        else if (deferred) patchCard(wordId, { content_deferred_until: deferred, content_state: res.state });
        else if (res.state !== 'queued') patchCard(wordId, { content_state: res.state });
      } catch {
        /* keep polling; the card is usable with dictionary data */
      }
    }, CONTENT_POLL_MS);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pollKey, patchCard]);

  // ---- delivery of grade events ------------------------------------------------------------------
  const applyResponse = useCallback(
    (ev: DeckEvent, res: BankStudyGrade) => {
      // a word whose state left the deck (mastered) is finished whatever else the answer says
      const requeueAt = res.state === 'learning' || res.state === 'known' ? res.requeue_at : null;
      patchCard(ev.word_id, { mine: res.mine, preview: res.preview, requeue_at: res.requeue_at });
      if (requeueAt !== null) stepUntil.current.set(ev.word_id, requeueAt);
      else stepUntil.current.delete(ev.word_id);
      dispatch({ type: 'confirm', clientEventId: ev.client_event_id, requeueAt, now: new Date().toISOString() });
      if (res.duplicate && ev.attempts === 0) streak.cancel(ev.client_event_id);
      else streak.confirm(ev.client_event_id);
      if (!res.duplicate && requeueAt !== null) toast.toast(zh.study.requeue, { id: 'requeue' });
    },
    [dispatch, patchCard, streak, toast],
  );

  const deliver = useCallback(
    (first: DeckEvent): Promise<void> => {
      const send = (ev: DeckEvent): Promise<void> => {
        const id = ev.client_event_id;
        const inFlight = deliveries.current.get(id);
        if (inFlight) return inFlight;
        const attempt = (async (): Promise<void> => {
          try {
            const res = await gradeBankStudy(ev.word_id, gradeBody(ev));
            // the grade went to an item of the daily list: the shell's dot may be stale — also when the page is gone by now
            // (the last word of today's list graded on the way out), and whether or not the answer is a duplicate
            if (res.via === 'today') invalidateTodayBadge();
            if (alive.current) applyResponse(ev, res);
          } catch (e) {
            if (!alive.current) return;
            const nowIso = new Date().toISOString();
            if (isApiError(e) && e.code === 'invalid_transition') {
              // the word is no longer in the deck (mastered, removed or merged elsewhere): the card goes, N shrinks
              streak.cancel(id);
              dispatch({ type: 'drop', wordId: ev.word_id, now: nowIso });
            } else if (isApiError(e) && e.code === 'item_already_graded' && !ev.resent) {
              // another tab just graded today's item of this word: the same grade once more, as a grade outside the batch
              const again: DeckEvent = { ...ev, client_event_id: newClientEventId(), attempts: 0, next_attempt_at: nowIso, resent: true };
              streak.resend(id, again.client_event_id);
              dispatch({ type: 'resend', clientEventId: id, event: again });
              void send(again);
            } else if (isTransient(e)) {
              dispatch({ type: 'fail', clientEventId: id, now: nowIso });
            } else {
              streak.cancel(id);
              dispatch({ type: 'cancel', clientEventId: id });
              toast.error(errorMessage(e));
            }
          } finally {
            deliveries.current.delete(id);
          }
        })();
        deliveries.current.set(id, attempt);
        return attempt;
      };
      return send(first);
    },
    [applyResponse, dispatch, streak, toast],
  );

  // retry loop: backoff 1 s, 3 s, 10 s…
  useEffect(() => {
    if (!session) return;
    for (const ev of selectDueEvents(session, new Date(now).toISOString())) void deliver(ev);
  }, [now, session, deliver]);

  /** Sends the grade held back behind its undo toast: the 5 s passed, or another such grade starts. */
  const flushHeld = useCallback(() => {
    if (holdTimer.current !== null) clearTimeout(holdTimer.current);
    holdTimer.current = null;
    lastUndo.current = null;
    toast.dismiss(HELD_TOAST_ID);
    const s = sessionRef.current;
    if (!s || !alive.current) return;
    for (const ev of selectHeld(s)) {
      dispatch({ type: 'release', clientEventId: ev.client_event_id });
      void deliver({ ...ev, held: false });
    }
  }, [deliver, dispatch, toast]);

  /** False when the card is not the one on screen any more (a double tap, a key pressed twice): nothing was submitted. */
  const submit = useCallback(
    (card: BankStudyCard, grade: DeckGrade): boolean => {
      const s = sessionRef.current;
      if (!s || s.current !== card.word.id) return false;
      timeAdvance(card.word.id);
      dismiss();
      const nowIso = new Date().toISOString();
      // a card of the known set graded unfamiliar / hard enters study and the server cannot take that back: held 5 s
      const held = card.mine.state === 'known' && (grade === 'again' || grade === 'hard');
      const ev: DeckEvent = {
        client_event_id: newClientEventId(),
        word_id: card.word.id,
        grade,
        elapsed_ms: Math.max(0, Math.min(Date.now() - shownAt.current, 600_000)),
        created_at: nowIso,
        attempts: 0,
        next_attempt_at: nowIso,
        held,
        resent: false,
      };
      if (held) flushHeld();
      if (card.requeue_at === null) streak.submit(ev.client_event_id, ev.word_id, grade);
      dispatch({ type: 'submit', event: ev, now: nowIso });
      tapLock.arm();
      if (!held) {
        void deliver(ev);
        return true;
      }
      const undo = () => {
        const waiting = sessionRef.current?.events.some((e) => e.client_event_id === ev.client_event_id && e.held);
        if (!alive.current || !waiting) return; // already on its way
        if (holdTimer.current !== null) clearTimeout(holdTimer.current);
        holdTimer.current = null;
        lastUndo.current = null;
        toast.dismiss(HELD_TOAST_ID);
        streak.cancel(ev.client_event_id);
        dispatch({ type: 'cancel', clientEventId: ev.client_event_id });
        toast.success(zh.common.undone);
      };
      lastUndo.current = undo;
      holdTimer.current = setTimeout(flushHeld, UNDO_LIST_MS);
      // the timer above runs from now, and the viewport shows three toasts and queues the rest: this one goes in front of them
      // all — whoever raised them (the card's speak button, say) —, or the grade could go out, for good, with no undo ever on screen
      toast.toast(zh.bank.study.toLearning, { id: HELD_TOAST_ID, durationMs: UNDO_LIST_MS, front: true, action: { label: zh.common.undo, onClick: undo } });
      return true;
    },
    [deliver, dismiss, dispatch, flushHeld, streak, tapLock, timeAdvance, toast],
  );

  // ---- user actions ----------------------------------------------------------------------------------
  const undoMaster = useCallback(
    async (card: BankStudyCard) => {
      const id = card.word.id;
      // a grade of this card the server has not answered yet: wait for the attempt under way, then decide on what it left
      for (;;) {
        const ev = sessionRef.current ? selectEvent(sessionRef.current, id) : null;
        const inFlight = ev ? deliveries.current.get(ev.client_event_id) : undefined;
        if (!inFlight) break;
        await inFlight;
      }
      const s = sessionRef.current;
      if (!s || !alive.current) return;
      const unacked = selectEvent(s, id);
      if (unacked && !maybeRecorded(unacked)) {
        // never sent: nothing can be on the server — forget the event and put the card back in front
        streak.cancel(unacked.client_event_id);
        dispatch({ type: 'cancel', clientEventId: unacked.client_event_id });
        toast.success(zh.study.restored);
        return;
      }
      if (unacked) {
        // an attempt was sent and failed — perhaps only its answer was lost and the server holds the mark: the event is
        // forgotten (never retried) and the server is asked to take the mark back, best effort (below). Until that has an
        // outcome the card stays off screen: a grade of it would race the restore — taken, and the card then pulled back to
        // the front by the restore's answer, or refused with 409 (the word still mastered) and the card dropped
        streak.cancel(unacked.client_event_id);
        dispatch({ type: 'withdraw', clientEventId: unacked.client_event_id });
      } else if (!s.finished.includes(id)) return; // the grade was refused: the card is back in front or out of the deck already
      try {
        await markWord(id, { action: 'restore', context: 'bank' });
      } catch (e) {
        if (!unacked) {
          toast.error(errorMessage(e));
          return;
        }
        // a withdrawn mark: the card goes back in front as it was. 409 undo_expired / invalid_transition → the server never
        // had the mark, the word is in the bank as it was; any other failure → what the server holds is not known, so no more
        // than the undo is claimed
        if (alive.current) dispatch({ type: 'restore', wordId: id });
        if (isApiError(e) && (e.code === 'undo_expired' || e.code === 'invalid_transition')) toast.success(zh.study.restored);
        else toast.success(zh.common.undone);
        return;
      }
      streak.undoMaster(id);
      invalidateTodayBadge(); // a mark that had gone to an item of the daily list re-opened it
      // the restored row needs its own `mine` and previews: a fresh card; not returned → the card stays out of this session
      // (a withdrawn one goes back in front as it was before the mark, which is what the restore gives back)
      let fresh: BankStudyCard | null = null;
      try {
        if (alive.current) fresh = (await getBankStudyCards([id])).items.find((c) => c.word.id === id) ?? null;
      } catch {
        /* the word is back on the server and comes first next time */
      }
      if (alive.current) {
        const restored = fresh;
        if (restored) setCards((prev) => ({ ...prev, [id]: restored }));
        if (restored || unacked) dispatch({ type: 'restore', wordId: id });
      }
      toast.success(zh.study.restored);
    },
    [dispatch, streak, toast],
  );

  const onGrade = useCallback(
    (card: BankStudyCard, grade: Grade | ScreenVerdict) => {
      if (grade === 'again' || grade === 'hard' || grade === 'good') submit(card, grade);
    },
    [submit],
  );

  const master = useCallback(
    (card: BankStudyCard) => {
      if (!submit(card, 'master')) return;
      const id = `${MASTER_TOAST_ID}-${card.word.id}`;
      masterToasts.current.add(id);
      toast.toast(zh.study.mastered, { id, durationMs: UNDO_MASTER_MS, action: { label: zh.common.undo, onClick: () => undoMaster(card) } });
    },
    [submit, toast, undoMaster],
  );

  const onMaster = useCallback(
    (card: BankStudyCard) => {
      if (card.mine.state === 'known') return; // a card of the known set has no mastered: no button, key 4 does nothing
      if (card.mine.srs.mastery_suggested) master(card);
      else setConfirmMaster(card);
    },
    [master],
  );

  const onSkip = useCallback(
    (card: BankStudyCard) => {
      if (sessionRef.current?.current !== card.word.id) return;
      dispatch({ type: 'skip', now: new Date().toISOString() });
      tapLock.arm();
    },
    [dispatch, tapLock],
  );

  // Button taps on the card: a double tap lands on the card that advanced under the finger, so taps right after a grade
  // are dropped. The keyboard map below calls onGrade / onSkip / onMaster directly and is never locked.
  const tapGrade = (card: BankStudyCard, grade: Grade | ScreenVerdict) => {
    if (tapLock.locked()) return;
    onGrade(card, grade);
  };
  const tapMaster = (card: BankStudyCard) => {
    if (tapLock.locked()) return;
    onMaster(card);
  };
  const tapSkip = (card: BankStudyCard) => {
    if (tapLock.locked()) return;
    onSkip(card);
  };

  const requestContent = useCallback(
    async (card: BankStudyCard) => {
      const wordId = card.word.id;
      setRequestingContent(true);
      try {
        const res = await requestWordContent(wordId);
        patchCard(wordId, { content_state: res.state === 'ready' ? 'ready' : 'queued', content_deferred_until: null });
        toast.toast(zh.word.examplesQueued);
      } catch (e) {
        if (isApiError(e) && e.code === 'budget_exhausted') {
          const resumesAt = typeof e.details?.['resumes_at'] === 'string' ? (e.details['resumes_at'] as string) : new Date().toISOString();
          patchCard(wordId, { content_deferred_until: resumesAt });
        }
        if (isApiError(e) && e.code === 'rate_limited' && (e.detailNumber('retry_after_s') ?? 0) > 600) toast.error(zh.word.examplesQuotaToday); // the per-user daily quota (resets at UTC midnight), not a burst limit
        else toast.error(errorMessage(e));
      } finally {
        setRequestingContent(false);
      }
    },
    [patchCard, toast],
  );

  /** `hold`: ids left out of the session (the group after a summary skips the cards whose step is not over). */
  const begin = useCallback(
    (deck: BankStudyDeck, limit: number | null, hold?: ReadonlySet<number>) => {
      stopFetching();
      streak.reset();
      const started = startSession(deck, new Date().toISOString(), limit, hold);
      const page = recentPage(deck.state, selectToFetch(started, () => false));
      sessionRef.current = started;
      setSession(started);
      setCards(page ? Object.fromEntries(page.items.map((card) => [card.word.id, card])) : {});
      setFetchError(null);
      setNow(Date.now());
    },
    [stopFetching, streak],
  );

  // The last count can paint immediately. A stale order (e.g. after another
  // device graded a word) must wait for the shared deck refresh before Start.
  const beginSelected = async (deck: BankStudyDeck) => {
    if (startCheck.current) return;
    beginVisible(FIRST_CARD);
    const cached = readTabData<Decks>(DECKS_KEY, FRESH_MS);
    if (cached && user && ownsTab(user.id)) {
      if (cached[state] !== deck) setDecks(cached);
      deck = cached[state];
    } else if (user && ownsTab(user.id)) {
      const controller = new AbortController();
      startCheck.current = controller;
      setStarting(true);
      try {
        const fresh = await fetchTabData(DECKS_KEY, loadDecks, controller.signal);
        if (controller.signal.aborted) return;
        setDecks(fresh);
        deck = fresh[state];
      } catch (e) {
        if (!isAbortError(e)) toast.error(errorMessage(e));
        return;
      } finally {
        startCheck.current = null;
        setStarting(false);
      }
    }
    if (deck.total) begin(deck, sessionLimit(deck, size));
  };

  /** The next group, straight from the summary: the deck it asked for, without the start screen. */
  const beginNext = useCallback(
    (deck: BankStudyDeck, hold: ReadonlySet<number>) => {
      dismissUndoToasts();
      beginVisible(FIRST_CARD);
      begin(deck, sessionLimit(deck, size, hold), hold);
    },
    [begin, dismissUndoToasts, size],
  );

  /** Another round: both decks are fetched again (what was graded is at the back now) and the start screen shows them. */
  const restart = useCallback(() => {
    stopFetching();
    dismissUndoToasts();
    sessionRef.current = null;
    setSession(null);
    setCards({});
    setFetchError(null);
    setDecks(null);
    void reloadDecks();
  }, [stopFetching, dismissUndoToasts, setDecks, reloadDecks]);

  // ---- the summary's deck (endpoint 130 again): asked for each time the summary comes on screen and forgotten when it
  //      goes — a card released by "review now", or back by itself, changes what is left —, and forgotten and asked for
  //      once more on every return to the tab while the summary stays up (`afterTick`) ----
  useEffect(() => {
    setAfter(null);
    if (!summary) return;
    setNow(Date.now());
    const controller = new AbortController();
    getBankStudyDeck(state, controller.signal).then(
      (deck) => {
        if (!controller.signal.aborted) setAfter(deck);
      },
      () => {
        if (!controller.signal.aborted) setAfter('failed');
      },
    );
    return () => controller.abort();
  }, [summary, state, afterTick]);

  // live on return, as on the today page: a summary left open (over night, say) must not show an old count, nor start a
  // group from an old order — the listener is there only while the summary shows
  useEffect(() => {
    if (!summary) return;
    const onVisibility = () => {
      if (document.visibilityState !== 'visible') return;
      setAfterTick((t) => t + 1);
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => document.removeEventListener('visibilitychange', onVisibility);
  }, [summary]);

  const onState = (next: BankStudyState) => {
    const query = new URLSearchParams(params);
    query.set('state', next);
    setParams(query, { replace: true, state: location.state });
  };

  // ---- keyboard (Space / 1 / 2 / 3 / 4 / S / P / Z / H; U = undo the held grade) — only while a card is on screen ----
  useKeyboard(
    {
      Space: () => {
        if (current && !revealed) dispatch({ type: 'reveal' });
      },
      '1': () => current && revealed && onGrade(current, 'again'),
      '2': () => current && revealed && onGrade(current, 'hard'),
      '3': () => current && revealed && onGrade(current, 'good'),
      '4': () => current && revealed && onMaster(current),
      s: () => current && onSkip(current),
      p: () => {
        if (!current) return;
        speak(current.word.display, accent);
        if (danceMode !== 'off') setDanceToken((t) => t + 1);
      },
      z: () => setZhForced((v) => !v),
      h: () => setHint((v) => !v),
      u: () => lastUndo.current?.(),
    },
    { enabled: current !== null },
  );

  // ---- render ----------------------------------------------------------------------------------------
  const exit = (
    <Link to={exitTo} className="study-page__exit">
      {exitLabel}
    </Link>
  );

  if (!decks.data) {
    // the route is bare (no nav): the head's exit is the way out while the decks load or the retry keeps failing
    return (
      <section className="page study-page bank-study" aria-busy={decks.error ? undefined : 'true'}>
        <header className="study-page__head">{exit}</header>
        {decks.error ? (
          <EmptyState title={errorMessage(decks.error)} action={{ label: zh.common.retry, onClick: () => void reloadDecks() }} />
        ) : (
          <>
            <Skeleton height={28} width="40%" />
            <Skeleton height={160} className="study-page__skeleton" />
            <Skeleton lines={4} />
          </>
        )}
      </section>
    );
  }

  if (!session) {
    const all = decks.data;
    const deck = all[state];
    return (
      <section className="page study-page bank-study">
        <header className="study-page__head">{exit}</header>
        <h1 className="page__title bank-study__title">{zh.bank.study.title}</h1>
        <Tabs fill aria-label={zh.bank.study.title} items={DECK_STATES.map((key) => ({ key, label: zh.bank.tabs[key], badge: all[key].total }))} value={state} onChange={onState} />
        {deck.total === 0 ? (
          <EmptyState title={zh.bank.study.empty[state]} action={{ label: exitLabel, to: exitTo }} />
        ) : (
          <div className="bank-study__start card">
            <p className="bank-study__summary">{zh.bank.study.summary(deck.total, state === 'learning' ? deck.due : 0, deck.total - deck.pending)}</p>
            <p className="bank-study__hint muted">{zh.bank.study.hint[state]}</p>
            {deck.pending === 0 && <p className="bank-study__hint">{zh.bank.study.allReviewed}</p>}
            <div className="bank-study__size">
              <span id={sizeLabel} className="bank-study__size-label">
                {zh.bank.study.size}
              </span>
              <Segmented
                block
                options={SESSION_SIZES.map((option) => ({
                  value: String(option),
                  label: option !== 'all' ? zh.bank.study.sizes.count(option) : deck.due > 0 ? zh.bank.study.sizes.due : zh.bank.study.sizes.all,
                }))}
                value={String(size)}
                onChange={(value) => setSizePref(sanitizeSize(value))}
                aria-labelledby={sizeLabel}
              />
            </div>
            <Button variant="primary" size="lg" block loading={starting}
              onPointerDown={() => void warmBankStart(state).catch(() => {})}
              onClick={() => void beginSelected(deck)}>
              {deck.pending > 0 ? zh.bank.study.start : zh.bank.study.again}
            </Button>
            {/* the spot check of this set; it hands the state this page was entered with back on its way out, so the exit above stays what it is */}
            <Link className="btn btn--secondary btn--md btn--block" to={routePaths.bankQuiz(state)} state={{ from: 'study', back: location.state }}>
              <span className="btn__label">{zh.bank.quiz.entry}</span>
            </Link>
          </div>
        )}
      </section>
    );
  }

  const total = selectTotal(session);
  const done = selectDone(session);
  const waitingEntries = selectWaiting(session);
  const nextAt = waitingEntries[0]?.at ? Date.parse(waitingEntries[0].at) : null;
  const waitMinutes = nextAt !== null ? Math.max(1, Math.ceil((nextAt - now) / 60_000)) : 1;
  // grades on their way (a held one is not late, it is waiting for its undo toast)
  const unsent = session.events.filter((e) => !e.held);
  const oldestUnsent = unsent.reduce<number | null>((acc, e) => {
    const t = Date.parse(e.created_at);
    return Number.isNaN(t) ? acc : acc === null ? t : Math.min(acc, t);
  }, null);
  // the banner of the daily study — and, with nothing left to show but a grade that failed, the reason the summary is not there yet
  const stalled = currentId === null && !summary && unsent.some((e) => e.attempts > 0);
  const showSyncBanner = stalled || (unsent.length > 1 && oldestUnsent !== null && now - oldestUnsent > SYNC_BANNER_AFTER_MS);

  // ---- the summary: what was answered, and the group its primary button starts ----
  const tally = selectTally(session);
  const grades = [
    { label: zh.study.again, value: tally.again },
    { label: zh.study.hard, value: tally.hard },
    { label: zh.study.good, value: tally.good },
    { label: zh.study.master, value: tally.master },
  ].filter((c) => c.value > 0);
  const paceMs = selectPaceMs(session);
  const left = after !== null && after !== 'failed' ? after : null;
  // the cards whose 10-minute step is not over stay out of the next group: they lead the first one begun after their time
  const hold = new Set<number>();
  for (const [id, until] of stepUntil.current) if (Date.parse(until) > now) hold.add(id);
  // the next group is more of the same kind — due words of the learning deck, words not walked today of the known one —;
  // without any (or without an answer) the button is another round, through the start screen
  const more = left !== null && (left.state === 'known' ? left.pending > 0 : left.due > 0);
  const nextSize = left !== null && more ? sessionScope(left, sessionLimit(left, size, hold), hold).order.length : 0;

  return (
    <section className="page study-page bank-study">
      <header className="study-page__head">
        {exit}
        {!summary && (
          <>
            <StudyMeter done={done} total={total} label={zh.bank.study.title} milestone={milestone} />
            <span className="study-page__progress muted">{zh.study.position(selectPosition(session), total)}</span>
          </>
        )}
      </header>

      {showSyncBanner && (
        <p className="study-page__sync" role="status">
          {zh.study.pendingSync(unsent.length)}
        </p>
      )}
      {fetchError && !summary && (
        <div className="bank-study__error" role="alert">
          <span>{fetchError}</span>
          <Button size="sm" onClick={retryFetch}>
            {zh.common.retry}
          </Button>
        </div>
      )}

      {summary ? (
        <div className="study-page__waiting">
          <div className="bank-study__end-stats">
            {waitingEntries.length === 0 && selectAnswered(session) > 0 && <FinishMascot count={streakCount} />}
            <p className="bank-study__end-title" role="status">
              {zh.bank.study.finished(selectAnswered(session))}
            </p>
            {grades.length > 0 && (
              <p className="summary__grades muted">
                {grades.map((c, i) => (
                  <span key={c.label}>
                    {i > 0 && <span className="summary__sep"> · </span>}
                    {c.label} {c.value}
                  </span>
                ))}
              </p>
            )}
            {paceMs !== null && <p className="bank-study__end-line muted">{zh.bank.study.pace(paceSeconds(paceMs))}</p>}
            {left && <p className="bank-study__end-line">{remainingLine(left)}</p>}
          </div>
          {waitingEntries.length > 0 && (
            <div className="bank-study__end-step">
              <p className="study-page__waiting-text">{zh.study.waiting(waitingEntries.length, waitMinutes)}</p>
              <Button onClick={() => dispatch({ type: 'reviewNow' })}>{zh.study.reviewNow}</Button>
            </div>
          )}
          <div className="bank-study__end-actions">
            {left && nextSize > 0 ? (
              <Button variant="primary" size="lg" onClick={() => beginNext(left, hold)}>
                {zh.bank.study.next(nextSize)}
              </Button>
            ) : (
              // while the deck is asked for the button waits (disabled): its action must not change under the thumb
              <Button variant="primary" size="lg" loading={after === null} onClick={restart}>
                {zh.bank.study.again}
              </Button>
            )}
            <Link className="btn btn--secondary btn--lg" to={exitTo}>
              <span className="btn__label">{exitLabel}</span>
            </Link>
          </div>
        </div>
      ) : current ? (
        <StudyCard
          key={current.word.id}
          item={toItem(current)}
          streakCount={streakCount}
          cheer={milestone}
          revealed={revealed}
          onReveal={() => dispatch({ type: 'reveal' })}
          onGrade={(g) => tapGrade(current, g)}
          onMaster={() => tapMaster(current)}
          onSkip={() => tapSkip(current)}
          zhMode={settings?.zh_examples ?? 'tap'}
          showImage={settings?.show_images ?? true}
          imageWord={settings?.image_word ?? true}
          preview={current.preview}
          hint={hint}
          onHint={() => setHint(true)}
          zhForced={zhForced}
          canMaster={current.mine.state !== 'known'}
          showSrs={current.mine.state !== 'known'}
          accent={settings?.accent}
          onlyStages={settings?.stages}
          danceMode={danceMode}
          danceToken={danceToken}
          danceAutoplay={danceAutoplay}
          onRequestContent={() => void requestContent(current)}
          requestingContent={requestingContent}
        />
      ) : currentId !== null ? (
        // the card on turn has not arrived yet: nothing to grade, the keyboard is off
        <div className="bank-study__loading" aria-busy="true">
          <Skeleton height={28} width="40%" />
          <Skeleton height={160} className="study-page__skeleton" />
          <Skeleton lines={4} />
        </div>
      ) : (
        // nothing left to show, but a grade is still held, unanswered or withdrawn: not the summary yet
        <div className="study-page__waiting" role="status" aria-busy="true">
          <Skeleton lines={3} />
        </div>
      )}

      <ConfirmDialog
        open={confirmMaster !== null}
        message={zh.study.masterConfirm}
        confirmLabel={zh.study.master}
        onConfirm={() => {
          const card = confirmMaster;
          setConfirmMaster(null);
          if (card) master(card);
        }}
        onCancel={() => setConfirmMaster(null)}
      />
    </section>
  );
}

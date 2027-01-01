// BankStudyPage render tests (FRONTEND §5.10, API.md 130–132) — the free review of the bank:
//  * both decks are loaded; the start screen shows each one's size, the chosen one's counts, and another round when nothing is pending;
//  * the size of a session (50 / 100 / all that is due) is chosen on the start screen and kept on the device; a cut group
//    counts its answered cards, fetches nothing beyond its last id and ends on the summary;
//  * the summary — title, grades line, seconds per card, what is left (endpoint 130 asked again, each time it shows and on
//    every return to the tab while it stays up), the step line with "review now", the next group — shows only once every
//    grade is answered: not while one is held or unsent;
//  * the next group leaves out the cards whose 10-minute step is not over, and takes the undo toasts of the last one with it;
//  * the route is bare, so every screen (loading, error, start, empty, card, card skeleton, settling, summary) carries the exit;
//  * cards are fetched by pages of 20 ahead of the current one; an id the server leaves out is dropped from the session;
//  * a grade posts `{client_event_id, grade, elapsed_ms}` for the word, the next card shows at once, and nothing counts as
//    finished — nor does the summary appear — before the server answered; a card answered with `requeue_at` is parked and returns;
//  * a card of the known set: no mastered button, key 4 inert, no SRS line; unfamiliar / hard are held 5 s behind an undo toast;
//  * mastered + undo, for a confirmed grade (server restore + a fresh card) and for an unacknowledged one after a failed attempt
//    (the answer may be all that was lost: the event is withdrawn — never re-sent — and the card stays off screen until the
//    best-effort restore has an outcome, so no grade of it can race the restore; then it is in front, once);
//  * transient failures retry; `invalid_transition` drops the card; `item_already_graded` resends once; other errors return the card;
//  * a retry answered late (a duplicate whose `requeue_at` has passed) brings the card back as the next card;
//  * the undo toast of a held grade is on screen at once, in front of whatever the viewport shows — toasts the page did not
//    raise included —, and nothing is cut short for it: not an error text, not an older mastered undo toast;
//  * a grade that went to the daily list — also one answered after the page is gone —, and a restore, make the shell re-check the today dot;
//  * a failed card fetch shows the strip with retry and retries by itself.
import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/api/client';
import type { BankStudyCard, BankStudyDeck, BankStudyGrade, BankStudyState, Grade, ImageMeta, UserWord } from '@/api/types';
import { ToastProvider } from '@/components/ui/Toast';
import { TAP_LOCK_MS } from '@/hooks/useTapLock';
import { useToast, type ToastApi } from '@/hooks/useToast';
import { studyCheers } from '@/i18n/studyCheers';
import { zh } from '@/i18n/zh';

vi.mock('@/api/endpoints', () => ({
  getBankStudyDeck: vi.fn(),
  getBankStudyCards: vi.fn(),
  gradeBankStudy: vi.fn(),
  markWord: vi.fn(),
  getWordContent: vi.fn(),
  requestWordContent: vi.fn(),
}));
const h = vi.hoisted(() => ({ settings: { timezone: 'UTC', auto_pronounce: false, accent: 'en-US', zh_examples: 'tap', dance_mode: 'off', image_word: true, show_images: false, stages: ['xs', 'cet6'] } }));
vi.mock('@/auth/AuthContext', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/auth/AuthContext')>();
  const fake = { user: { id: 1, onboarding_state: 'done' }, settings: h.settings };
  return { ...actual, useAuth: () => fake, useOptionalAuth: () => fake };
});

vi.mock('@/components/layout/AppLayout', () => ({ invalidateTodayBadge: vi.fn() }));

import { getBankStudyCards, getBankStudyDeck, getWordContent, gradeBankStudy, markWord, requestWordContent } from '@/api/endpoints';
import type { MarkResponse } from '@/api/endpoints';
import { invalidateTodayBadge } from '@/components/layout/AppLayout';
import BankStudyPage from './BankStudyPage';

const T0 = '2026-11-27T12:00:00.000Z';
const at = (offsetMs: number) => new Date(Date.parse(T0) + offsetMs).toISOString();
const MIN = 60_000;
const image: ImageMeta = { id: null, url: '/media/card/1.svg', kind: 'card', provider: 'card_svg', mime: 'image/svg+xml', width: 800, height: 500, alt_zh: null, attribution: null, dancing: false, word_layer: false, hook_zh: null, note_zh: null };
// what the server sends under the grade buttons (ASCII stand-ins: the page shows them as they come)
const PREVIEW: Record<Grade, string> = { again: 'P-AGAIN', hard: 'P-HARD', good: 'P-GOOD', master: 'P-MASTER', skip: 'P-SKIP' };
const KNOWN_PREVIEW: Record<Grade, string> = { again: 'TO-LEARNING', hard: 'TO-LEARNING', good: 'STAYS-KNOWN', master: 'STAYS-KNOWN', skip: 'P-SKIP' };

function mine(id: number, over: Partial<UserWord> = {}): UserWord {
  return {
    id: 100 + id,
    word_id: id,
    state: 'learning',
    origin: 'browse',
    priority: 50,
    note: null,
    input_text: null,
    needs_attention: false,
    attention_msg: null,
    suggested_word: null,
    srs: { ease: 2.5, interval_days: 3, step: 0, repetitions: 2, lapses: 0, consecutive_good: 2, due_at: T0, last_graded_at: null, mastery_suggested: false },
    times_pushed: 1,
    times_added: 1,
    added_at: T0,
    first_added_at: T0,
    mastered_at: null,
    ...over,
  };
}
const knownMine = (id: number): UserWord => mine(id, { state: 'known', srs: { ease: 2.5, interval_days: 0, step: 0, repetitions: 0, lapses: 0, consecutive_good: 0, due_at: null, last_graded_at: null, mastery_suggested: false } });

function card(id: number, over: Partial<BankStudyCard> = {}): BankStudyCard {
  return {
    word: {
      id,
      lemma: `w${id}`,
      display: `w${id}`,
      kind: 'word',
      phonetic: null,
      translation_short: 'x',
      stages: ['cet4'],
      stage_min: 4,
      cet6_star: false,
      frq: null,
      collins: null,
      oxford: null,
      difficulty: null,
      is_public: true,
      is_valid_english: true,
      my_state: 'learning',
      content_state: 'none',
      image_state: 'none',
      definition: null,
      translation: null,
      pos: null,
      forms: [],
      confusables: [], dance: null,
    },
    mine: mine(id),
    content: null,
    content_state: 'none',
    content_deferred_until: null,
    image,
    requeue_at: null,
    preview: PREVIEW,
    ...over,
  };
}
const knownCard = (id: number): BankStudyCard => card(id, { mine: knownMine(id), preview: KNOWN_PREVIEW });

const deckOf = (state: BankStudyState, ids: number[], pending = ids.length, due = 0, total = ids.length): BankStudyDeck => ({ state, total, pending, due, ids });

const answer = (id: number, over: Partial<BankStudyGrade> = {}): BankStudyGrade => ({
  word_id: id,
  state: 'learning',
  mine: mine(id),
  requeue_at: null,
  next_due_zh: 'NEXT',
  mastery_suggested: false,
  preview: PREVIEW,
  via: 'bank',
  duplicate: false,
  ...over,
});
/** The answer of a grade that leaves the word in its 10-minute step. */
const stepped = (id: number, requeueAt: string) => answer(id, { requeue_at: requeueAt, mine: mine(id, { srs: { ...mine(id).srs, step: 1, interval_days: 0, due_at: requeueAt } }) });

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

const advance = (ms: number) =>
  act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
const flush = () =>
  act(async () => {
    await Promise.resolve();
  });
/** First button whose accessible name starts with `name` (the skip button exists twice: header and grade bar). */
const button = (name: string) => {
  const found = screen.getAllByRole('button', { name: new RegExp(`^${name}`) });
  if (!found[0]) throw new Error(`no button ${name}`);
  return found[0];
};
const queryButton = (name: string) => screen.queryAllByRole('button', { name: new RegExp(`^${name}`) })[0] ?? null;
const shown = (id: number) => screen.queryByRole('group', { name: `w${id}` });
const waitForCard = (id: number) => vi.waitFor(() => screen.getByRole('group', { name: `w${id}` }));
const key = (k: string) => fireEvent.keyDown(window, { key: k });
/** Reveal + grade by keys (never tap-locked). */
const gradeByKey = (k: '1' | '2' | '3') => {
  key(' ');
  key(k);
};
const exits = (name: string = zh.bank.study.backToBank) => screen.queryAllByRole('link', { name });
const range = (from: number, to: number) => Array.from({ length: to - from + 1 }, (_, i) => from + i);
/** The options of the size control on the start screen. */
const sizes = () => within(screen.getByRole('radiogroup', { name: zh.bank.study.size })).getAllByRole('radio');
/** The grades line of the summary, as one string. */
const gradesLine = () => document.querySelector('.summary__grades')?.textContent ?? null;
/** The ids endpoint 131 was asked for, in order. */
const fetchedIds = () => vi.mocked(getBankStudyCards).mock.calls.flatMap((c) => [...c[0]]);
const gradeCalls = () => vi.mocked(gradeBankStudy).mock.calls.map(([id, body]) => [id, body.grade]);
/** The messages of the toasts on screen (the viewport shows three and queues the rest). */
const toasts = () => Array.from(document.querySelectorAll('.toast__msg')).map((m) => m.textContent);
/** The tab goes to the background (`hidden`) or comes back to the front (`visible`). */
const setVisibility = (state: DocumentVisibilityState) => {
  Object.defineProperty(document, 'visibilityState', { value: state, configurable: true });
  act(() => {
    document.dispatchEvent(new Event('visibilitychange'));
  });
};

/** Serves the two decks and the cards of `library` (an id without a card is left out, as the server does). */
function serve(decks: { learning?: BankStudyDeck; known?: BankStudyDeck }, library: BankStudyCard[]) {
  const byId = new Map(library.map((c) => [c.word.id, c]));
  vi.mocked(getBankStudyDeck).mockImplementation(async (state: BankStudyState) => decks[state] ?? deckOf(state, []));
  vi.mocked(getBankStudyCards).mockImplementation(async (ids: readonly number[]) => ({ items: ids.flatMap((id) => byId.get(id) ?? []) }));
}

function Probe() {
  const location = useLocation();
  return <output data-testid="location">{`${location.pathname}${location.search}|${JSON.stringify(location.state)}`}</output>;
}

/** The toast API as any other component under the provider holds it — the card's speak button raises its failures this way. */
const outside: { current: ToastApi | null } = { current: null };
function Outsider() {
  outside.current = useToast();
  return null;
}

function renderPage(entry: string | { pathname: string; search?: string; state?: unknown } = '/bank/study') {
  return render(
    <MemoryRouter initialEntries={[entry]}>
      <ToastProvider>
        <Outsider />
        <Routes>
          <Route
            path="/bank/study"
            element={
              <>
                <BankStudyPage />
                <Probe />
              </>
            }
          />
        </Routes>
      </ToastProvider>
    </MemoryRouter>,
  );
}

/** Renders the page and starts the session of the deck the URL names. */
async function startSession(entry?: Parameters<typeof renderPage>[0]) {
  const view = renderPage(entry);
  await vi.waitFor(() => button(zh.bank.study.start));
  fireEvent.click(button(zh.bank.study.start));
  return view;
}

describe('BankStudyPage', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] });
    vi.setSystemTime(new Date(T0));
    window.localStorage.clear();
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number) => answer(id));
    vi.mocked(markWord).mockReset(); // an implementation set by one test must not answer the restore of another
  });
  afterEach(() => {
    vi.useRealTimers();
    window.localStorage.clear();
    Reflect.deleteProperty(document, 'visibilityState'); // what `setVisibility` put on the document: back to its own answer
  });

  // ---- start screen ---------------------------------------------------------------------------------
  it('loads both decks and shows the start screen: sizes on the tabs, the counts of the chosen deck, its hint and the exit to the bank', async () => {
    serve({ learning: deckOf('learning', [1, 2, 3, 4, 5], 4, 2), known: deckOf('known', [6, 7, 8]) }, []);
    renderPage('/bank/study?state=bogus'); // a missing or unknown state means the learning deck
    await vi.waitFor(() => screen.getByRole('heading', { level: 1, name: zh.bank.study.title }));
    expect(vi.mocked(getBankStudyDeck).mock.calls.map((c) => c[0]).sort()).toEqual(['known', 'learning']);
    expect(document.title).toContain(zh.bank.study.title);

    const tabs = screen.getAllByRole('tab');
    expect(tabs.map((t) => t.textContent)).toEqual([`${zh.bank.tabs.learning}5`, `${zh.bank.tabs.known}3`]);
    expect(tabs.map((t) => t.getAttribute('aria-selected'))).toEqual(['true', 'false']);
    expect(screen.getByText(zh.bank.study.summary(5, 2, 1))).toBeTruthy(); // 5 words, 2 due, 1 reviewed today
    expect(screen.getByText(zh.bank.study.hint.learning)).toBeTruthy();
    expect(screen.queryByText(zh.bank.study.allReviewed)).toBeNull();
    expect(button(zh.bank.study.start)).toBeTruthy();
    // the size of a session: three options, 50 unless the device remembers another; the third names the due words while there are any
    expect(sizes().map((r) => r.textContent)).toEqual([zh.bank.study.sizes.count(50), zh.bank.study.sizes.count(100), zh.bank.study.sizes.due]);
    expect(sizes().map((r) => r.getAttribute('aria-checked'))).toEqual(['true', 'false', 'false']);
    expect(screen.getByText(zh.bank.study.size)).toBeTruthy(); // the label is on screen, not only the group's name
    expect(exits().map((a) => a.getAttribute('href'))).toEqual(['/bank']);
    expect(getBankStudyCards).not.toHaveBeenCalled(); // nothing is fetched before the learner starts

    // the other deck: no "due" part, its own hint, and the choice is written to the URL (replace)
    fireEvent.click(tabs[1]!);
    expect(screen.getByText(zh.bank.study.summary(3, 0, 0))).toBeTruthy();
    expect(zh.bank.study.summary(3, 0, 0)).not.toBe(zh.bank.study.summary(3, 1, 0));
    expect(screen.getByText(zh.bank.study.hint.known)).toBeTruthy();
    expect(sizes().map((r) => r.textContent)).toEqual([zh.bank.study.sizes.count(50), zh.bank.study.sizes.count(100), zh.bank.study.sizes.all]); // a known word is never due
    expect(screen.getAllByRole('tab')).toHaveLength(2); // the size control is radios, not more tabs
    expect(screen.getByTestId('location').textContent).toBe('/bank/study?state=known|null');
    expect(getBankStudyDeck).toHaveBeenCalledTimes(2); // switching asks for nothing
  });

  it('nothing pending → the all-reviewed line and another round over the whole deck, counted from 1; an empty deck keeps the tabs', async () => {
    serve({ learning: deckOf('learning', [1, 2], 0), known: deckOf('known', []) }, [card(1), card(2)]);
    renderPage();
    await vi.waitFor(() => screen.getByText(zh.bank.study.allReviewed));
    expect(screen.getByText(zh.bank.study.summary(2, 0, 2))).toBeTruthy();
    expect(queryButton(zh.bank.study.start)).toBeNull();
    expect(sizes()[2]?.textContent).toBe(zh.bank.study.sizes.all); // nothing due on the learning deck either

    fireEvent.click(screen.getAllByRole('tab')[1]!);
    expect(screen.getByText(zh.bank.study.empty.known)).toBeTruthy();
    expect(screen.getAllByRole('tab')).toHaveLength(2); // the way back to the other deck
    expect(queryButton(zh.bank.study.again)).toBeNull();
    expect(exits().map((a) => a.getAttribute('href'))).toEqual(['/bank', '/bank']); // the head's exit and the empty state's one action
    fireEvent.click(screen.getAllByRole('tab')[0]!);

    fireEvent.click(button(zh.bank.study.again));
    await waitForCard(1);
    expect(getBankStudyCards).toHaveBeenCalledWith([1, 2], expect.anything());
    expect(screen.getByText(zh.study.position(1, 2))).toBeTruthy();
  });

  it('entered from the today page (router state) the exit leads back there, also after switching the deck', async () => {
    serve({ learning: deckOf('learning', [1]), known: deckOf('known', [2]) }, []);
    renderPage({ pathname: '/bank/study', search: '?state=learning', state: { from: 'today' } });
    await vi.waitFor(() => button(zh.bank.study.start));
    expect(exits(zh.common.backToToday).map((a) => a.getAttribute('href'))).toEqual(['/today']);
    expect(exits()).toHaveLength(0);
    fireEvent.click(screen.getAllByRole('tab')[1]!);
    expect(screen.getByTestId('location').textContent).toBe('/bank/study?state=known|{"from":"today"}');
    expect(exits(zh.common.backToToday)).toHaveLength(1);
  });

  // ---- the exit on every screen ----------------------------------------------------------------------
  it('carries the exit on every screen: loading, start, card skeleton, card, settling, and the summary with a card in its step and without', async () => {
    const decks = { learning: deferred<BankStudyDeck>(), known: deferred<BankStudyDeck>() };
    const cards = deferred<{ items: BankStudyCard[] }>();
    vi.mocked(getBankStudyDeck).mockImplementation((state: BankStudyState) => decks[state].promise);
    vi.mocked(getBankStudyCards).mockImplementation(() => cards.promise);
    const { container } = renderPage();
    expect(container.querySelector('section[aria-busy="true"]')).not.toBeNull(); // loading
    expect(exits()).toHaveLength(1);

    await act(async () => {
      decks.learning.resolve(deckOf('learning', [1]));
      decks.known.resolve(deckOf('known', []));
    });
    await vi.waitFor(() => button(zh.bank.study.start)); // start
    expect(exits()).toHaveLength(1);

    fireEvent.click(button(zh.bank.study.start));
    expect(container.querySelector('.bank-study__loading')).not.toBeNull(); // the card on turn has not arrived
    expect(exits()).toHaveLength(1);
    key(' ');
    key('3'); // keys do nothing without a card
    expect(gradeBankStudy).not.toHaveBeenCalled();

    await act(async () => cards.resolve({ items: [card(1)] }));
    await waitForCard(1); // card
    expect(exits()).toHaveLength(1);

    vi.mocked(gradeBankStudy).mockResolvedValueOnce(stepped(1, at(10 * MIN)));
    gradeByKey('1');
    await vi.waitFor(() => screen.getByText(zh.study.waiting(1, 10))); // the summary, with the card waiting for its step
    expect(exits().map((a) => a.getAttribute('href'))).toEqual(['/bank', '/bank']); // the head's exit and the summary's link back

    const last = deferred<BankStudyGrade>();
    vi.mocked(gradeBankStudy).mockImplementationOnce(() => last.promise);
    fireEvent.click(button(zh.study.reviewNow));
    await waitForCard(1);
    gradeByKey('3');
    expect(shown(1)).toBeNull(); // settling: the grade is on its way
    expect(container.querySelector('.study-page__waiting[aria-busy="true"]')).not.toBeNull();
    expect(screen.queryByText(zh.bank.study.finished(1))).toBeNull();
    expect(exits()).toHaveLength(1);

    await act(async () => last.resolve(answer(1)));
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(1))); // the summary again, nothing waiting
    expect(queryButton(zh.study.reviewNow)).toBeNull();
    expect(exits().map((a) => a.getAttribute('href'))).toEqual(['/bank', '/bank']);
  });

  it('a failed load of the decks shows the error with retry — and the exit', async () => {
    vi.mocked(getBankStudyDeck).mockRejectedValue(new ApiError('network', 0, ''));
    renderPage();
    await vi.waitFor(() => screen.getByText(zh.errors.network));
    expect(exits()).toHaveLength(1);
    serve({ learning: deckOf('learning', [1]) }, []);
    fireEvent.click(button(zh.common.retry));
    await vi.waitFor(() => button(zh.bank.study.start));
    expect(screen.queryByText(zh.errors.network)).toBeNull();
  });

  // ---- cards -----------------------------------------------------------------------------------------
  it('fetches the cards by pages of 20 ahead of the current one and drops an id the server leaves out', async () => {
    const ids = Array.from({ length: 45 }, (_, i) => i + 1);
    serve({ learning: deckOf('learning', ids) }, ids.filter((id) => id !== 5).map((id) => card(id))); // 5 was mastered elsewhere meanwhile
    await startSession();
    await waitForCard(1);
    expect(vi.mocked(getBankStudyCards).mock.calls.map((c) => c[0])).toEqual([ids.slice(0, 20)]);
    expect(screen.getByText(zh.study.position(1, 44))).toBeTruthy(); // N − 1 for the id left out

    for (let i = 0; i < 8; i++) {
      gradeByKey('3');
      await flush();
    }
    await waitForCard(10); // 1 2 3 4 6 7 8 9 graded: ten loaded cards (11–20) still lie ahead
    expect(getBankStudyCards).toHaveBeenCalledTimes(1);
    gradeByKey('3');
    await waitForCard(11); // nine ahead → the next page
    await vi.waitFor(() => expect(getBankStudyCards).toHaveBeenCalledTimes(2));
    expect(vi.mocked(getBankStudyCards).mock.calls[1]?.[0]).toEqual(ids.slice(20, 40));
    expect(gradeCalls().map((c) => c[0])).toEqual([1, 2, 3, 4, 6, 7, 8, 9, 10]); // 5 was never shown
    await vi.waitFor(() => screen.getByText(zh.study.position(10, 44)));
  });

  it('a failed card fetch shows the strip with retry (no card, keys off) and the retry button fetches again', async () => {
    serve({ learning: deckOf('learning', [1, 2]) }, [card(1), card(2)]);
    vi.mocked(getBankStudyCards).mockRejectedValueOnce(new ApiError('network', 0, ''));
    const { container } = await startSession();
    const strip = await vi.waitFor(() => screen.getByRole('alert'));
    expect(strip.textContent).toContain(zh.errors.network);
    expect(container.querySelector('.bank-study__loading')).not.toBeNull();
    expect(exits()).toHaveLength(1);
    key(' ');
    key('3');
    expect(gradeBankStudy).not.toHaveBeenCalled();

    fireEvent.click(within(strip).getByRole('button', { name: zh.common.retry }));
    await waitForCard(1);
    expect(getBankStudyCards).toHaveBeenCalledTimes(2);
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('a failed card fetch retries by itself with the backoff', async () => {
    serve({ learning: deckOf('learning', [1]) }, [card(1)]);
    vi.mocked(getBankStudyCards).mockRejectedValueOnce(new ApiError('internal_error', 503, '')).mockRejectedValueOnce(new ApiError('network', 0, ''));
    await startSession();
    await vi.waitFor(() => screen.getByRole('alert'));
    expect(getBankStudyCards).toHaveBeenCalledTimes(1);
    await advance(1_100); // first backoff step: 1 s
    expect(getBankStudyCards).toHaveBeenCalledTimes(2);
    expect(screen.getByRole('alert')).toBeTruthy(); // failed again: the next step is 3 s
    await advance(1_500);
    expect(getBankStudyCards).toHaveBeenCalledTimes(2);
    await advance(2_000);
    await waitForCard(1);
    expect(getBankStudyCards).toHaveBeenCalledTimes(3);
    expect(screen.queryByRole('alert')).toBeNull();
  });

  // ---- grading ---------------------------------------------------------------------------------------
  it('waits for confirmed grades to cheer in the meter, then celebrates the finished deck', async () => {
    const ids = [1, 2, 3, 4];
    serve({ learning: deckOf('learning', ids) }, ids.map((id) => card(id)));
    const first = deferred<BankStudyGrade>();
    vi.mocked(gradeBankStudy).mockImplementationOnce(() => first.promise);
    const view = await startSession();
    for (const id of [1, 2, 3]) {
      await waitForCard(id);
      gradeByKey('3');
    }
    await waitForCard(4);
    expect(screen.queryByText(studyCheers.streak(3))).toBeNull();
    await act(async () => first.resolve(answer(1)));
    expect(screen.getByText(studyCheers.streak(3))).toBeTruthy();
    expect(view.container.querySelector('.study-meter .mascot--wave')).not.toBeNull();
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('3');
    await advance(2_200);
    expect(screen.queryByText(studyCheers.streak(3))).toBeNull();
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(4)));
    expect(view.container.querySelector('.bank-study__end-stats .mascot--cheer')).not.toBeNull();
    expect(screen.getByText(studyCheers.complete)).toBeTruthy();
  });

  it('a grade posts the event for the word, the next card shows at once, and the head counts the card once the server answered', async () => {
    serve({ learning: deckOf('learning', [1, 2, 3, 4, 5], 3) }, [card(1), card(2), card(3)]); // 2 of the 5 were graded today already
    const first = deferred<BankStudyGrade>();
    vi.mocked(gradeBankStudy).mockImplementationOnce(() => first.promise);
    await startSession();
    await waitForCard(1);
    expect(screen.getByText(zh.study.position(3, 5)).closest('.study-page__head')).not.toBeNull();
    expect(document.querySelector('.study-card__pos')).toBeNull(); // the head is the only counter: the card shows none
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('2');

    fireEvent.click(button(zh.study.reveal));
    expect(button(zh.study.good).textContent).toContain('P-GOOD'); // the server's preview, as it came
    expect(screen.getByText(zh.study.srsLine(2, 3), { exact: false })).toBeTruthy();
    await advance(1_500);
    fireEvent.click(button(zh.study.good));
    expect(shown(2)).not.toBeNull(); // advanced before the answer
    expect(gradeBankStudy).toHaveBeenCalledTimes(1);
    const [wordId, body] = vi.mocked(gradeBankStudy).mock.calls[0]!;
    expect(wordId).toBe(1);
    expect(body).toEqual({ client_event_id: expect.stringMatching(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/), grade: 'good', elapsed_ms: expect.any(Number) });
    expect(body.elapsed_ms).toBeGreaterThanOrEqual(1_500);
    expect(screen.getByText(zh.study.position(3, 5))).toBeTruthy(); // not counted yet

    await act(async () => first.resolve(answer(1)));
    await vi.waitFor(() => screen.getByText(zh.study.position(4, 5)));
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('3');
    expect(screen.queryByText(zh.study.requeue)).toBeNull(); // a finished card says nothing
  });

  it('a double tap grades one card; the keys are never locked', async () => {
    serve({ learning: deckOf('learning', [1, 2, 3]) }, [card(1), card(2), card(3)]);
    await startSession();
    await waitForCard(1);
    fireEvent.click(button(zh.study.skip)); // the header's skip is on every front
    expect(shown(2)).not.toBeNull();
    fireEvent.click(button(zh.study.skip)); // card 2's button, under the finger
    expect(shown(2)).not.toBeNull();
    await advance(TAP_LOCK_MS + 50);
    fireEvent.click(button(zh.study.skip));
    expect(shown(3)).not.toBeNull();
    key('s');
    expect(shown(1)).not.toBeNull(); // the skipped cards come round again, in order
    expect(gradeBankStudy).not.toHaveBeenCalled(); // skip is the client's alone
    expect(screen.getByText(zh.study.position(1, 3))).toBeTruthy();
  });

  it('a card answered with requeue_at is parked (toast), the summary names it when the order is used up, and the card returns when its time has come', async () => {
    serve({ learning: deckOf('learning', [1, 2]) }, [card(1), card(2)]);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) => (body.grade === 'again' ? stepped(id, at(10 * MIN)) : answer(id)));
    await startSession();
    await waitForCard(1);
    gradeByKey('1');
    await vi.waitFor(() => screen.getByText(zh.study.requeue));
    expect(shown(2)).not.toBeNull();
    expect(screen.getByText(zh.study.position(1, 2))).toBeTruthy(); // parked, not finished
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.study.waiting(1, 10)));
    expect(screen.getByText(zh.bank.study.finished(2))).toBeTruthy(); // both cards were answered: the step does not hold the summary back
    expect(gradesLine()).toBe(`${zh.study.again} 1 · ${zh.study.good} 1`);
    expect(screen.queryByText(zh.study.position(2, 2))).toBeNull(); // the head's counter goes with the cards
    expect(screen.queryByRole('progressbar')).toBeNull();
    key('z'); // no card on screen: the keyboard is off, the per-viewer toggle stays as it is
    expect(window.localStorage.getItem('wd.zhToggle')).toBeNull();

    await advance(4 * MIN);
    expect(screen.getByText(zh.study.waiting(1, 6))).toBeTruthy(); // the countdown runs
    await advance(6 * MIN + 2_000);
    await waitForCard(1); // back by itself
    expect(screen.queryByText(zh.bank.study.finished(2))).toBeNull();
    expect(screen.getByText(zh.study.position(2, 2))).toBeTruthy(); // card 2 is finished, card 1 is not
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(2)));
    expect(screen.queryByText(zh.study.waiting(1, 10))).toBeNull();
    expect(gradesLine()).toBe(`${zh.study.again} 1 · ${zh.study.good} 1`); // each card once, by its first grade
    expect(gradeCalls()).toEqual([[1, 'again'], [2, 'good'], [1, 'good']]);
    const ids = vi.mocked(gradeBankStudy).mock.calls.map(([, body]) => body.client_event_id);
    expect(new Set(ids).size).toBe(3); // every grade is its own event
  });

  it('a parked card whose time has come is the next card, not a replacement of the one on screen', async () => {
    serve({ learning: deckOf('learning', [1, 2, 3]) }, [card(1), card(2), card(3)]);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) => (body.grade === 'again' ? stepped(id, at(10 * MIN)) : answer(id)));
    await startSession();
    await waitForCard(1);
    gradeByKey('1');
    await waitForCard(2);
    key(' ');
    await advance(11 * MIN); // card 1 is due, card 2 is still being looked at (revealed)
    expect(shown(2)).not.toBeNull();
    expect(queryButton(zh.study.good)).not.toBeNull();
    key('3');
    await waitForCard(1); // before card 3
    gradeByKey('3');
    await waitForCard(3);
  });

  it('a retry answered late — a duplicate whose requeue_at has already passed — brings the card back as the next card: not finished, shown once', async () => {
    serve({ learning: deckOf('learning', [1, 2, 3]) }, [card(1), card(2), card(3)]);
    const late = deferred<BankStudyGrade>();
    vi.mocked(gradeBankStudy)
      .mockRejectedValueOnce(new ApiError('network', 0, '')) // recorded by the server (step, due in 10 minutes), the answer lost
      .mockImplementationOnce(() => late.promise); // the retry hangs: the device slept, the network was gone
    await startSession();
    await waitForCard(1);
    gradeByKey('1');
    await waitForCard(2);
    await advance(11 * MIN);
    expect(gradeBankStudy).toHaveBeenCalledTimes(2);
    // endpoint 132 answers the retry from the row: still in its step, so the step's time — past by now — is the requeue_at
    await act(async () => late.resolve({ ...stepped(1, at(10 * MIN)), duplicate: true }));
    expect(shown(2)).not.toBeNull(); // never under the card on screen
    expect(screen.getByText(zh.study.position(1, 3))).toBeTruthy(); // parked, not finished
    expect(screen.queryByText(zh.study.requeue)).toBeNull(); // nothing to wait for
    gradeByKey('3');
    await waitForCard(1); // the very next card, before card 3
    await vi.waitFor(() => screen.getByText(zh.study.position(2, 3)));
    gradeByKey('3');
    await waitForCard(3);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(3)));
    expect(gradeCalls()).toEqual([[1, 'again'], [1, 'again'], [2, 'good'], [1, 'good'], [3, 'good']]);
  });

  it('a grade that went to the daily list (via today) makes the shell check the today dot again; a grade outside the batch does not', async () => {
    serve({ learning: deckOf('learning', [1, 2, 3]) }, [card(1), card(2), card(3)]);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number) => answer(id, { via: id === 2 ? 'today' : 'bank' }));
    await startSession();
    await waitForCard(1);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.study.position(2, 3)));
    expect(invalidateTodayBadge).not.toHaveBeenCalled();
    gradeByKey('3'); // card 2 was an open item of today's list: the list moved
    await vi.waitFor(() => screen.getByText(zh.study.position(3, 3)));
    expect(invalidateTodayBadge).toHaveBeenCalledTimes(1);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(3)));
    expect(invalidateTodayBadge).toHaveBeenCalledTimes(1);
  });

  it('a grade answered after the page is gone — via today — still makes the shell check the today dot again, once; an answer outside the batch does not', async () => {
    serve({ learning: deckOf('learning', [1, 2]) }, [card(1), card(2)]);
    const first = deferred<BankStudyGrade>();
    const second = deferred<BankStudyGrade>();
    vi.mocked(gradeBankStudy)
      .mockImplementationOnce(() => first.promise)
      .mockImplementationOnce(() => second.promise);
    const view = await startSession();
    await waitForCard(1);
    gradeByKey('3'); // the last open word of today's list …
    await waitForCard(2);
    gradeByKey('3');
    view.unmount(); // … and the learner leaves at once: the shell is on screen, with the dot as it was
    expect(invalidateTodayBadge).not.toHaveBeenCalled();
    await act(async () => first.resolve(answer(1, { via: 'today' })));
    expect(invalidateTodayBadge).toHaveBeenCalledTimes(1);
    await act(async () => second.resolve(answer(2)));
    expect(invalidateTodayBadge).toHaveBeenCalledTimes(1);
  });

  it('the summary waits for the server: a grade that failed keeps the sync note up and is retried; then the summary, and another round reloads the decks', async () => {
    serve({ learning: deckOf('learning', [1]) }, [card(1)]);
    vi.mocked(gradeBankStudy).mockRejectedValueOnce(new ApiError('network', 0, ''));
    await startSession();
    await waitForCard(1);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.study.pendingSync(1)));
    expect(screen.queryByText(zh.bank.study.finished(1))).toBeNull();
    expect(screen.queryByText(zh.bank.study.finished(0))).toBeNull();
    expect(shown(1)).toBeNull(); // provisionally parked: neither shown nor finished
    expect(queryButton(zh.study.reviewNow)).toBeNull(); // an unconfirmed card cannot be released

    await advance(2_000); // first backoff step is 1 s
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(1)));
    expect(gradeBankStudy).toHaveBeenCalledTimes(2);
    const [a, b] = vi.mocked(gradeBankStudy).mock.calls.map(([, body]) => body.client_event_id);
    expect(a).toBe(b); // the retry is the same event
    expect(screen.queryByText(zh.study.pendingSync(1))).toBeNull();

    // nothing due is left (the summary asked the deck again) → another round: both decks again (what was graded is at the
    // back now) → the start screen
    await vi.waitFor(() => screen.getByText(zh.bank.study.dueDone));
    expect(getBankStudyDeck).toHaveBeenCalledTimes(3);
    serve({ learning: deckOf('learning', [1], 0) }, [card(1)]);
    fireEvent.click(button(zh.bank.study.again));
    await vi.waitFor(() => screen.getByText(zh.bank.study.allReviewed));
    expect(getBankStudyDeck).toHaveBeenCalledTimes(5);
    expect(screen.queryByText(zh.bank.study.finished(1))).toBeNull();
    expect(sizes()).toHaveLength(3); // the start screen
  });

  it('a transient failure does not hold the session up: the next cards go on and the retry finishes the card', async () => {
    serve({ learning: deckOf('learning', [1, 2, 3]) }, [card(1), card(2), card(3)]);
    vi.mocked(gradeBankStudy).mockRejectedValueOnce(new ApiError('rate_limited', 429, ''));
    await startSession();
    await waitForCard(1);
    gradeByKey('2');
    await waitForCard(2);
    await flush();
    expect(screen.getByText(zh.study.position(1, 3))).toBeTruthy();
    expect(screen.queryByText(zh.study.pendingSync(1))).toBeNull(); // one late grade with a card on screen is no backlog
    await advance(1_500);
    await vi.waitFor(() => screen.getByText(zh.study.position(2, 3)));
    expect(gradeCalls()).toEqual([[1, 'hard'], [1, 'hard']]);
    expect(shown(2)).not.toBeNull();
  });

  it('409 invalid_transition drops the card (N − 1); any other error toasts and the card returns to the front', async () => {
    serve({ learning: deckOf('learning', [1, 2, 3]) }, [card(1), card(2), card(3)]);
    vi.mocked(gradeBankStudy)
      .mockRejectedValueOnce(new ApiError('invalid_transition', 409, '', { from: 'mastered', action: 'good', reason: 'not_in_deck' }))
      .mockRejectedValueOnce(new ApiError('validation_error', 400, 'REFUSED'));
    await startSession();
    await waitForCard(1);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.study.position(1, 2)));
    expect(shown(2)).not.toBeNull();

    gradeByKey('3');
    await vi.waitFor(() => screen.getByText('REFUSED'));
    await waitForCard(2); // back in front, to be graded again
    expect(screen.getByText(zh.study.position(1, 2))).toBeTruthy();
    gradeByKey('3');
    await waitForCard(3);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(2)));
  });

  it('409 item_already_graded resends the same grade once under a new event id; a second such answer is an error', async () => {
    serve({ learning: deckOf('learning', [1, 2]) }, [card(1), card(2)]);
    const already = () => new ApiError('item_already_graded', 409, 'ALREADY');
    vi.mocked(gradeBankStudy).mockRejectedValueOnce(already());
    await startSession();
    await waitForCard(1);
    gradeByKey('2');
    await vi.waitFor(() => screen.getByText(zh.study.position(2, 2)));
    expect(gradeCalls()).toEqual([[1, 'hard'], [1, 'hard']]);
    const [a, b] = vi.mocked(gradeBankStudy).mock.calls.map(([, body]) => body.client_event_id);
    expect(a).not.toBe(b);
    expect(screen.queryByText('ALREADY')).toBeNull();

    vi.mocked(gradeBankStudy).mockRejectedValueOnce(already()).mockRejectedValueOnce(already());
    await waitForCard(2);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText('ALREADY'));
    expect(gradeBankStudy).toHaveBeenCalledTimes(4); // one resend, not a loop
    await waitForCard(2);
  });

  // ---- the size of a session and the summary ------------------------------------------------------------
  it('the chosen size is kept on the device: 100, the page gone and back → 100 is selected and a deck of 120 starts as a group of 100; a stored value that is no size means 50', async () => {
    const ids = range(1, 120);
    serve({ learning: deckOf('learning', ids, 120, 120) }, ids.map((id) => card(id)));
    const first = renderPage();
    await vi.waitFor(() => button(zh.bank.study.start));
    fireEvent.click(screen.getByRole('radio', { name: zh.bank.study.sizes.count(100) }));
    expect(sizes().map((r) => r.getAttribute('aria-checked'))).toEqual(['false', 'true', 'false']);
    expect(JSON.parse(window.localStorage.getItem('wd.bankStudySize') ?? 'null')).toBe(100); // the number, not the control's string
    first.unmount();

    const second = renderPage();
    await vi.waitFor(() => button(zh.bank.study.start));
    expect(sizes().map((r) => r.getAttribute('aria-checked'))).toEqual(['false', 'true', 'false']);
    fireEvent.click(button(zh.bank.study.start));
    await waitForCard(1);
    expect(screen.getByText(zh.study.position(1, 100))).toBeTruthy();
    second.unmount();

    for (const stored of ['"huge"', '75', '{"size":100}', '{broken']) {
      window.localStorage.setItem('wd.bankStudySize', stored);
      const view = renderPage();
      await vi.waitFor(() => button(zh.bank.study.start));
      expect(sizes().map((r) => r.getAttribute('aria-checked'))).toEqual(['true', 'false', 'false']);
      view.unmount();
    }
  });

  it('a group of 50 out of 120: the head counts the answered cards of the group, nothing beyond the 50th id is fetched, and the summary follows the 50th answer', async () => {
    const ids = range(1, 120);
    serve({ learning: deckOf('learning', ids, 120, 120) }, ids.map((id) => card(id)));
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) => (body.grade === 'again' ? stepped(id, at(10 * MIN)) : answer(id)));
    await startSession();
    await waitForCard(1);
    expect(screen.getByText(zh.study.position(1, 50))).toBeTruthy();
    expect(screen.getByRole('progressbar').getAttribute('aria-valuemax')).toBe('50');
    gradeByKey('1'); // into its 10-minute step: answered, not finished — the head of a group counts it all the same
    await vi.waitFor(() => screen.getByText(zh.study.position(2, 50)));
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('1');

    // what endpoint 130 answers after the group: word 1 still in its step, in front, and the 70 words not walked
    serve({ learning: deckOf('learning', [1, ...range(51, 120), ...range(2, 50)], 71, 71) }, ids.map((id) => card(id)));
    for (const id of range(2, 50)) {
      await waitForCard(id);
      gradeByKey('3');
      await flush();
    }
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(50)));
    expect(Math.max(...fetchedIds())).toBe(50);
    expect(gradeBankStudy).toHaveBeenCalledTimes(50);
    expect(screen.queryByRole('progressbar')).toBeNull(); // no head counter above the summary
    expect(screen.queryByText(zh.study.position(50, 50))).toBeNull();
    expect(gradesLine()).toBe(`${zh.study.again} 1 · ${zh.study.good} 49`);
    expect(screen.getByText(zh.study.waiting(1, 10))).toBeTruthy();
    expect(queryButton(zh.study.reviewNow)).not.toBeNull();
    await vi.waitFor(() => screen.getByText(zh.bank.study.dueLeft(71, 6))); // 71 × 5 s: the minutes of the today page
    expect(button(zh.bank.study.next(50))).toBeTruthy();
    expect(queryButton(zh.bank.study.again)).toBeNull();
  });

  it('all that is due — 3 of 5 pending — is a group of 3; its summary: the title, the grades by first answer, the median seconds, nothing due left, another round', async () => {
    serve({ learning: deckOf('learning', [1, 2, 3, 4, 5], 5, 3) }, range(1, 5).map((id) => card(id)));
    renderPage();
    await vi.waitFor(() => button(zh.bank.study.start));
    fireEvent.click(screen.getByRole('radio', { name: zh.bank.study.sizes.due }));
    expect(JSON.parse(window.localStorage.getItem('wd.bankStudySize') ?? 'null')).toBe('all');
    fireEvent.click(button(zh.bank.study.start));
    await waitForCard(1);
    expect(screen.getByText(zh.study.position(1, 3))).toBeTruthy();
    await advance(4_400);
    gradeByKey('2');
    await waitForCard(2);
    await advance(2_000);
    gradeByKey('3');
    await waitForCard(3);
    serve({ learning: deckOf('learning', [4, 5, 1, 2, 3], 2, 0) }, []);
    await advance(9_000);
    gradeByKey('1');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(3)));
    expect(fetchedIds()).toEqual([1, 2, 3]);
    expect(gradesLine()).toBe(`${zh.study.again} 1 · ${zh.study.hard} 1 · ${zh.study.good} 1`); // the order of the daily session end
    // about 4.4 s, 2 s and 9 s on the cards: the median of what was posted, with one decimal — not the mean (5.1 s)
    const posted = vi.mocked(gradeBankStudy).mock.calls.map(([, body]) => body.elapsed_ms ?? 0).sort((a, b) => a - b);
    const median = posted[1] ?? 0;
    expect(median).toBeGreaterThanOrEqual(4_400);
    expect(median).toBeLessThan(4_600);
    expect(screen.getByText(zh.bank.study.pace((Math.round(median / 100) / 10).toFixed(1)))).toBeTruthy();
    await vi.waitFor(() => screen.getByText(zh.bank.study.dueDone));
    expect(screen.queryByText(zh.study.waiting(1, 10))).toBeNull();
    expect(queryButton(zh.study.reviewNow)).toBeNull();
    expect((button(zh.bank.study.again) as HTMLButtonElement).disabled).toBe(false); // nothing due is left: no next group of due words
  });

  it('with "all that is due" kept on the device the next group is cut by it too: 4 pending, 3 of them due → the button says 3 and starts a group of 3', async () => {
    window.localStorage.setItem('wd.bankStudySize', JSON.stringify('all'));
    const library = range(1, 6).map((id) => card(id));
    serve({ learning: deckOf('learning', [1, 2], 2, 2) }, library);
    await startSession();
    await waitForCard(1);
    gradeByKey('3');
    await waitForCard(2);
    serve({ learning: deckOf('learning', [3, 4, 5, 6, 1, 2], 4, 3) }, library); // after the group: word 6 is pending but not due
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.dueLeft(3, 1)));
    fireEvent.click(button(zh.bank.study.next(3))); // the default 50 would say 4 …
    await waitForCard(3);
    expect(screen.getByText(zh.study.position(1, 3))).toBeTruthy(); // … and walk the four as the rest of the deck, uncut
    expect(fetchedIds()).toEqual([1, 2, 3, 4, 5]);
  });

  it('the summary of the known deck says how many were not walked today, without minutes, and its button starts the next group at once; with nothing left it says so and offers another round', async () => {
    const library = range(1, 5).map((id) => knownCard(id));
    serve({ known: deckOf('known', [1, 2, 3]) }, library);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number) => answer(id, { state: 'known', mine: knownMine(id), preview: KNOWN_PREVIEW }));
    await startSession('/bank/study?state=known');
    await waitForCard(1);
    gradeByKey('3');
    expect(shown(2)).not.toBeNull(); // on screen with the tap, so its time runs from here to the millisecond
    await advance(9_960);
    gradeByKey('3');
    expect(shown(3)).not.toBeNull();
    serve({ known: deckOf('known', [4, 5, 1, 2, 3], 2) }, library);
    await advance(9_960);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(3)));
    expect(vi.mocked(gradeBankStudy).mock.calls.map(([, body]) => body.elapsed_ms).slice(1)).toEqual([9_960, 9_960]);
    expect(screen.getByText(zh.bank.study.pace('10'))).toBeTruthy(); // the median, 9.96 s: whole seconds from 10 s on, not "10.0"
    const left = await vi.waitFor(() => screen.getByText(zh.bank.study.pendingLeft(2)));
    expect(left.textContent).toBe(zh.bank.study.pendingLeft(2)); // the count alone: these words have no schedule
    expect(getBankStudyDeck).toHaveBeenLastCalledWith('known', expect.anything());

    fireEvent.click(button(zh.bank.study.next(2)));
    await waitForCard(4); // no start screen in between
    expect(queryButton(zh.bank.study.start)).toBeNull();
    expect(fetchedIds()).toEqual([1, 2, 3, 4, 5]);
    expect(screen.getByText(zh.study.position(4, 5))).toBeTruthy(); // the whole rest of the deck: the deck's own numbers
    expect(getBankStudyDeck).toHaveBeenCalledTimes(3); // the next group starts from the summary's answer

    serve({ known: deckOf('known', [1, 2, 3, 4, 5], 0) }, library);
    gradeByKey('3');
    await waitForCard(5);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.allReviewed)); // on the summary, as on the start screen
    expect(screen.getByText(zh.bank.study.finished(2))).toBeTruthy();
    expect(screen.queryByText(zh.bank.study.pendingLeft(0))).toBeNull();
    expect((button(zh.bank.study.again) as HTMLButtonElement).disabled).toBe(false);
  });

  it('while the summary asks for the deck its primary button waits, disabled; a failed request leaves no line and another round, through the start screen', async () => {
    serve({ learning: deckOf('learning', [1], 1, 1) }, [card(1)]);
    await startSession();
    await waitForCard(1);
    const later = deferred<BankStudyDeck>();
    vi.mocked(getBankStudyDeck).mockImplementation(() => later.promise);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(1)));
    const waitingButton = button(zh.bank.study.again) as HTMLButtonElement;
    expect([waitingButton.disabled, waitingButton.getAttribute('aria-busy')]).toEqual([true, 'true']);
    fireEvent.click(waitingButton);
    expect(screen.getByText(zh.bank.study.finished(1))).toBeTruthy(); // nothing happened
    expect(exits()).toHaveLength(2); // the way out does not wait

    await act(async () => later.reject(new ApiError('network', 0, '')));
    expect((button(zh.bank.study.again) as HTMLButtonElement).disabled).toBe(false);
    for (const line of [zh.bank.study.dueDone, zh.bank.study.allReviewed, zh.bank.study.dueLeft(1, 1)]) expect(screen.queryByText(line)).toBeNull();
    expect(screen.queryByText(zh.errors.network)).toBeNull(); // the summary stands without the line
    serve({ learning: deckOf('learning', [1], 0) }, [card(1)]);
    fireEvent.click(button(zh.bank.study.again));
    await vi.waitFor(() => screen.getByText(zh.bank.study.allReviewed));
    expect(sizes()).toHaveLength(3);
  });

  it('the next group leaves out the cards whose 10-minute step is not over, shows its real size, and offers them once their time has come', async () => {
    const library = range(1, 5).map((id) => card(id));
    serve({ learning: deckOf('learning', [1, 2, 3], 3, 3) }, library);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) => (body.grade === 'again' ? stepped(id, at(10 * MIN)) : answer(id)));
    await startSession();
    await waitForCard(1);
    gradeByKey('1'); // word 1 goes into its step
    await waitForCard(2);
    gradeByKey('3');
    await waitForCard(3);
    serve({ learning: deckOf('learning', [1, 4, 5, 2, 3], 3, 3) }, library); // the step word leads the deck; 4 and 5 are due
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.dueLeft(3, 1))); // word 1 is still due
    expect(screen.getByText(zh.study.waiting(1, 10))).toBeTruthy();
    expect(queryButton(zh.bank.study.next(3))).toBeNull();
    fireEvent.click(button(zh.bank.study.next(2))); // … but not in the group

    await waitForCard(4);
    expect(fetchedIds()).toEqual([1, 2, 3, 4, 5]);
    expect(screen.getByText(zh.study.position(1, 2))).toBeTruthy();
    gradeByKey('3');
    await waitForCard(5);
    serve({ learning: deckOf('learning', [1, 2, 3, 4, 5], 1, 1) }, library); // only the step word is left
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.dueLeft(1, 1)));
    expect(shown(1)).toBeNull(); // the group ended without it
    expect(screen.getByText(zh.bank.study.finished(2))).toBeTruthy();
    expect(queryButton(zh.bank.study.next(1))).toBeNull(); // a group of nothing is not offered
    expect((button(zh.bank.study.again) as HTMLButtonElement).disabled).toBe(false);
    expect(screen.queryByText(zh.study.waiting(1, 10))).toBeNull(); // this group parked nothing

    await advance(10 * MIN + 1_000); // the step is over while the summary is open
    expect(queryButton(zh.bank.study.again)).toBeNull();
    fireEvent.click(button(zh.bank.study.next(1)));
    await waitForCard(1);
  });

  it('a step that ended while the next group was walked frees its word at once on that group\'s summary', async () => {
    const library = range(1, 4).map((id) => card(id));
    serve({ learning: deckOf('learning', [1, 2], 2, 2) }, library);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) => (body.grade === 'again' ? stepped(id, at(10 * MIN)) : answer(id)));
    await startSession();
    await waitForCard(1);
    gradeByKey('1');
    await waitForCard(2);
    serve({ learning: deckOf('learning', [1, 3, 4, 2], 3, 3) }, library);
    gradeByKey('3');
    fireEvent.click(await vi.waitFor(() => button(zh.bank.study.next(2))));
    await waitForCard(3);
    gradeByKey('3');
    await waitForCard(4);
    await advance(11 * MIN); // a slow card: the step of word 1 runs out meanwhile
    serve({ learning: deckOf('learning', [1, 2, 3, 4], 1, 1) }, library);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.dueLeft(1, 1)));
    expect(button(zh.bank.study.next(1))).toBeTruthy(); // not held back by a clock that stood still during the group
    expect(queryButton(zh.bank.study.again)).toBeNull();
  });

  it('with every due word in its step the summary offers another round, not a group of nothing, and "review now" stays', async () => {
    serve({ learning: deckOf('learning', [1], 1, 1) }, [card(1)]);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number) => stepped(id, at(10 * MIN)));
    await startSession();
    await waitForCard(1);
    gradeByKey('1');
    await vi.waitFor(() => screen.getByText(zh.bank.study.dueLeft(1, 1)));
    expect(screen.getByText(zh.study.waiting(1, 10))).toBeTruthy();
    expect(queryButton(zh.bank.study.next(1))).toBeNull();
    expect((button(zh.bank.study.again) as HTMLButtonElement).disabled).toBe(false);
    fireEvent.click(button(zh.study.reviewNow));
    await waitForCard(1);
  });

  it('the summary asks for the deck each time it shows and forgets the answer when it goes: a late answer to an abandoned request is ignored, an old answer never starts a group', async () => {
    const library = range(1, 5).map((id) => card(id));
    serve({ learning: deckOf('learning', [1, 2], 2, 2) }, library);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) => (body.grade === 'again' ? stepped(id, at(10 * MIN)) : answer(id)));
    await startSession();
    await waitForCard(1);
    gradeByKey('1');
    await waitForCard(2);
    const first = deferred<BankStudyDeck>();
    serve({ learning: deckOf('learning', [1, 3, 4, 2], 3, 3) }, library); // what the second request will get
    vi.mocked(getBankStudyDeck).mockImplementationOnce(() => first.promise); // the summary's first request hangs
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.study.waiting(1, 10)));
    expect(getBankStudyDeck).toHaveBeenCalledTimes(3);
    expect((button(zh.bank.study.again) as HTMLButtonElement).disabled).toBe(true);

    fireEvent.click(button(zh.study.reviewNow)); // the summary goes: its request is abandoned
    await waitForCard(1);
    gradeByKey('1'); // into the step once more
    await vi.waitFor(() => screen.getByText(zh.bank.study.dueLeft(3, 1)));
    expect(getBankStudyDeck).toHaveBeenCalledTimes(4);
    expect(button(zh.bank.study.next(2))).toBeTruthy(); // 3 and 4; word 1 is in its step
    await act(async () => first.resolve(deckOf('learning', [1, 3, 4, 5, 2], 4, 4))); // the answer nobody waits for any more
    expect(screen.queryByText(zh.bank.study.dueLeft(4, 1))).toBeNull();
    expect(screen.getByText(zh.bank.study.dueLeft(3, 1))).toBeTruthy();
    expect(button(zh.bank.study.next(2))).toBeTruthy();

    const third = deferred<BankStudyDeck>();
    vi.mocked(getBankStudyDeck).mockImplementationOnce(() => third.promise);
    fireEvent.click(button(zh.study.reviewNow));
    await waitForCard(1);
    gradeByKey('3'); // out of the step
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(2)));
    expect(getBankStudyDeck).toHaveBeenCalledTimes(5);
    // the second answer went with the summary it was asked for: no line and no group from it while the third is on its way
    expect(screen.queryByText(zh.bank.study.dueLeft(3, 1))).toBeNull();
    expect(queryButton(zh.bank.study.next(2))).toBeNull();
    expect((button(zh.bank.study.again) as HTMLButtonElement).disabled).toBe(true);
    // a deck that still lists word 1 as due (graded elsewhere, say): its last answer had no step, so nothing holds it back
    await act(async () => third.resolve(deckOf('learning', [1, 3, 4, 2], 3, 3)));
    expect(screen.getByText(zh.bank.study.dueLeft(3, 1))).toBeTruthy();
    fireEvent.click(button(zh.bank.study.next(3)));
    await waitForCard(1);
    expect(fetchedIds()).toEqual([1, 2, 1, 3, 4]); // the next group's cards are fetched afresh
  });

  it('a summary left open asks for the deck again when the tab comes back to the front, not when it goes to the background: the button waits meanwhile, the line and the next group follow the new answer; the listener is there only under the summary', async () => {
    const added = vi.spyOn(document, 'addEventListener');
    const removed = vi.spyOn(document, 'removeEventListener');
    const count = (calls: unknown[][]) => calls.filter(([type]) => type === 'visibilitychange').length;
    /** The visibilitychange listeners on the document right now. */
    const listening = () => count(added.mock.calls) - count(removed.mock.calls);
    const library = range(1, 5).map((id) => card(id));
    serve({ learning: deckOf('learning', [1], 1, 1) }, library);
    const view = await startSession();
    await waitForCard(1);
    expect(listening()).toBe(0);
    serve({ learning: deckOf('learning', [2, 3, 4, 1], 3, 3) }, library);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.dueLeft(3, 1)));
    expect(button(zh.bank.study.next(3))).toBeTruthy();
    expect(getBankStudyDeck).toHaveBeenCalledTimes(3);
    expect(listening()).toBe(1);

    setVisibility('hidden'); // to the background: nothing is asked, nothing changes
    await advance(5_000);
    expect(getBankStudyDeck).toHaveBeenCalledTimes(3);
    expect(button(zh.bank.study.next(3))).toBeTruthy();

    // back later: words 2 and 3 were graded elsewhere meanwhile, word 5 came due
    const fresh = deferred<BankStudyDeck>();
    vi.mocked(getBankStudyDeck).mockImplementation(() => fresh.promise);
    setVisibility('visible');
    expect(getBankStudyDeck).toHaveBeenCalledTimes(4);
    expect(getBankStudyDeck).toHaveBeenLastCalledWith('learning', expect.anything());
    // the old answer is forgotten while the new one is on its way: no line, and the button waits — no group from the old order
    expect(screen.queryByText(zh.bank.study.dueLeft(3, 1))).toBeNull();
    expect(queryButton(zh.bank.study.next(3))).toBeNull();
    const waitingButton = button(zh.bank.study.again) as HTMLButtonElement;
    expect([waitingButton.disabled, waitingButton.getAttribute('aria-busy')]).toEqual([true, 'true']);
    expect(listening()).toBe(1); // still the one listener
    await act(async () => fresh.resolve(deckOf('learning', [4, 5, 1, 2, 3], 2, 2)));
    expect(screen.getByText(zh.bank.study.dueLeft(2, 1))).toBeTruthy();
    fireEvent.click(button(zh.bank.study.next(2)));
    await waitForCard(4); // the first word of the new order, not word 2
    expect(fetchedIds()).toEqual([1, 4, 5]);

    // the summary is gone and its listener with it: a return to the tab asks for nothing
    expect(listening()).toBe(0);
    setVisibility('hidden');
    setVisibility('visible');
    expect(getBankStudyDeck).toHaveBeenCalledTimes(4);

    serve({ learning: deckOf('learning', [1, 2, 3, 4, 5], 0) }, library);
    gradeByKey('3');
    await waitForCard(5);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.allReviewed)); // nothing pending on the learning deck: this line, not "nothing due is left"
    expect(screen.queryByText(zh.bank.study.dueDone)).toBeNull();
    expect(listening()).toBe(1);
    view.unmount(); // … and the listener goes with the page
    expect(listening()).toBe(0);
  });

  it('no summary while the last grade is held behind its undo, although an earlier card is in its step: nothing can replace the session before the grade went out', async () => {
    serve({ known: deckOf('known', [1, 2]) }, [knownCard(1), knownCard(2)]);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number) => stepped(id, at(10 * MIN)));
    const { container } = await startSession('/bank/study?state=known');
    await waitForCard(1);
    gradeByKey('2');
    await advance(5_100); // sent, answered: word 1 is in its step
    expect(gradeCalls()).toEqual([[1, 'hard']]);
    await waitForCard(2);
    gradeByKey('1'); // the last card: held for 5 s
    expect(screen.getByText(zh.bank.study.toLearning)).toBeTruthy();
    for (const wait of [0, 4_000]) {
      await advance(wait);
      expect(container.querySelector('.study-page__waiting[aria-busy="true"]')).not.toBeNull();
      expect(screen.queryByText(zh.bank.study.finished(1))).toBeNull();
      expect(screen.queryByText(zh.study.waiting(1, 10))).toBeNull();
      for (const name of [zh.bank.study.again, zh.study.reviewNow]) expect(queryButton(name)).toBeNull();
      expect(getBankStudyDeck).toHaveBeenCalledTimes(2); // the summary's request waits with it
      expect(gradeBankStudy).toHaveBeenCalledTimes(1);
    }
    await advance(1_200);
    expect(gradeCalls()).toEqual([[1, 'hard'], [2, 'again']]); // the held grade went out
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(2)));
    expect(gradesLine()).toBe(`${zh.study.again} 1 · ${zh.study.hard} 1`);
    expect(queryButton(zh.study.reviewNow)).not.toBeNull();
    expect(getBankStudyDeck).toHaveBeenCalledTimes(3);
  });

  it('no summary while the last grade waits for its retry, although an earlier card is in its step: the sync note shows, and the summary counts the card once it is answered', async () => {
    serve({ learning: deckOf('learning', [1, 2]) }, [card(1), card(2)]);
    vi.mocked(gradeBankStudy).mockResolvedValueOnce(stepped(1, at(10 * MIN))).mockRejectedValueOnce(new ApiError('network', 0, ''));
    const { container } = await startSession();
    await waitForCard(1);
    gradeByKey('1');
    await waitForCard(2);
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.study.pendingSync(1)));
    expect(container.querySelector('.study-page__waiting[aria-busy="true"]')).not.toBeNull();
    expect(screen.queryByText(zh.bank.study.finished(1))).toBeNull();
    for (const name of [zh.bank.study.again, zh.study.reviewNow]) expect(queryButton(name)).toBeNull();
    expect(getBankStudyDeck).toHaveBeenCalledTimes(2);

    await advance(2_000); // the retry
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(2)));
    expect(gradesLine()).toBe(`${zh.study.again} 1 · ${zh.study.good} 1`);
    expect(screen.queryByText(zh.study.pendingSync(1))).toBeNull();
    expect(gradeCalls()).toEqual([[1, 'again'], [2, 'good'], [2, 'good']]);
  });

  it('the next group takes the mastered undo toast of the last one with it', async () => {
    const suggested = (id: number) => card(id, { mine: mine(id, { srs: { ...mine(id).srs, mastery_suggested: true } }) });
    const library = [card(1), suggested(2), card(3), card(4)];
    serve({ learning: deckOf('learning', [1, 2], 2, 2) }, library);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) =>
      body.grade === 'master' ? answer(id, { state: 'mastered', mine: mine(id, { state: 'mastered', mastered_at: T0 }) }) : answer(id),
    );
    await startSession();
    await waitForCard(1);
    gradeByKey('3');
    await waitForCard(2);
    serve({ learning: deckOf('learning', [3, 4, 1], 2, 2) }, library);
    key(' ');
    key('4');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(2)));
    expect(gradesLine()).toBe(`${zh.study.good} 1 · ${zh.study.master} 1`);
    expect(toasts()).toContain(zh.study.mastered);
    fireEvent.click(await vi.waitFor(() => button(zh.bank.study.next(2))));
    expect(toasts()).not.toContain(zh.study.mastered); // its undo could only reach into a session that is gone
    await waitForCard(3);
    expect(markWord).not.toHaveBeenCalled();
  });

  // ---- a card of the known set -----------------------------------------------------------------------
  it('a card of the known set has no mastered button, key 4 does nothing, no SRS line; remembered is sent at once', async () => {
    serve({ known: deckOf('known', [1, 2]) }, [knownCard(1), knownCard(2)]);
    await startSession('/bank/study?state=known');
    await waitForCard(1);
    fireEvent.click(button(zh.study.reveal));
    expect(queryButton(zh.study.master)).toBeNull();
    expect(screen.queryByText(zh.study.srsNew, { exact: false })).toBeNull();
    expect(screen.queryByText(new RegExp(zh.study.nextLabel))).toBeNull();
    expect(button(zh.study.again).textContent).toContain('TO-LEARNING'); // the buttons keep their preview
    expect(button(zh.study.good).textContent).toContain('STAYS-KNOWN');
    key('4');
    expect(document.querySelector('dialog.confirm[open]')).toBeNull();
    expect(gradeBankStudy).not.toHaveBeenCalled();

    vi.mocked(gradeBankStudy).mockImplementation(async (id: number) => answer(id, { state: 'known', mine: knownMine(id), preview: KNOWN_PREVIEW }));
    key('3');
    expect(gradeCalls()).toEqual([[1, 'good']]); // no delay for a grade that changes nothing
    await vi.waitFor(() => screen.getByText(zh.study.position(2, 2)));
    expect(screen.queryByText(zh.bank.study.toLearning)).toBeNull();
  });

  it('unfamiliar on a card of the known set is held 5 s behind an undo toast: key U cancels it locally and the card is back in front', async () => {
    serve({ known: deckOf('known', [1, 2]) }, [knownCard(1), knownCard(2)]);
    await startSession('/bank/study?state=known');
    await waitForCard(1);
    gradeByKey('1');
    expect(screen.getByText(zh.bank.study.toLearning)).toBeTruthy();
    expect(shown(2)).not.toBeNull();
    await advance(3_000);
    expect(gradeBankStudy).not.toHaveBeenCalled();
    key(' '); // card 2 was turned meanwhile
    key('u');
    expect(shown(1)).not.toBeNull(); // back in front, front face
    expect(queryButton(zh.study.reveal)).not.toBeNull();
    expect(screen.getByText(zh.common.undone)).toBeTruthy();
    expect(screen.queryByText(zh.bank.study.toLearning)).toBeNull();
    await advance(10_000);
    expect(gradeBankStudy).not.toHaveBeenCalled(); // nothing was ever sent
    expect(screen.getByText(zh.study.position(1, 2))).toBeTruthy();
    gradeByKey('3');
    await waitForCard(2); // the card that was showing is next
  });

  it('the undo button of the toast does the same; without an undo the grade goes out after 5 s and the word comes back as a learning card', async () => {
    serve({ known: deckOf('known', [1]) }, [knownCard(1)]);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) => (body.grade === 'good' ? answer(id) : stepped(id, at(10 * MIN))));
    await startSession('/bank/study?state=known');
    await waitForCard(1);
    gradeByKey('2');
    expect(shown(1)).toBeNull();
    expect(screen.queryByText(zh.bank.study.finished(0))).toBeNull(); // held: not the end
    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await waitForCard(1);
    expect(gradeBankStudy).not.toHaveBeenCalled();

    gradeByKey('2');
    await advance(4_900);
    expect(gradeBankStudy).not.toHaveBeenCalled();
    await advance(200);
    expect(gradeCalls()).toEqual([[1, 'hard']]);
    await vi.waitFor(() => screen.getByText(zh.study.waiting(1, 10)));
    key('u'); // too late: nothing to undo, and no card on screen anyway
    fireEvent.click(button(zh.study.reviewNow));
    await waitForCard(1);
    fireEvent.click(button(zh.study.reveal));
    expect(queryButton(zh.study.master)).not.toBeNull(); // a learning card now: mastered and the SRS line are back
    expect(screen.getByText(new RegExp(zh.study.nextLabel))).toBeTruthy();
    expect(button(zh.study.again).textContent).toContain('P-AGAIN');
  });

  it('a held grade is sent at once when another one starts, and when the page unmounts', async () => {
    serve({ known: deckOf('known', [1, 2, 3]) }, [knownCard(1), knownCard(2), knownCard(3)]);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number) => stepped(id, at(10 * MIN)));
    const view = await startSession('/bank/study?state=known');
    await waitForCard(1);
    gradeByKey('2');
    await advance(1_000);
    expect(gradeBankStudy).not.toHaveBeenCalled();
    gradeByKey('1'); // card 2: the first held grade goes out now
    expect(gradeCalls()).toEqual([[1, 'hard']]);
    expect(screen.getAllByText(zh.bank.study.toLearning)).toHaveLength(1); // one undo toast: the latest
    await advance(1_000);
    expect(gradeBankStudy).toHaveBeenCalledTimes(1);
    view.unmount();
    expect(gradeCalls()).toEqual([[1, 'hard'], [2, 'again']]);
    await advance(10_000);
    expect(gradeBankStudy).toHaveBeenCalledTimes(2); // the hold timer died with the page
  });

  it('the undo toast of a held grade is on screen at once, in front of three toasts the page did not raise, and its undo works; none of them is cut short', async () => {
    serve({ known: deckOf('known', [1, 2]) }, [knownCard(1), knownCard(2)]);
    await startSession('/bank/study?state=known');
    await waitForCard(1);
    // three pronunciation failures of the card's speak button, say: raised through the hook, no id, 5 s each
    act(() => {
      for (const n of [1, 2, 3]) outside.current?.error(`VOICE-${n}`);
    });
    expect(toasts()).toEqual(['VOICE-1', 'VOICE-2', 'VOICE-3']); // the viewport shows three: one more toast would wait in the queue
    await advance(1_000);
    gradeByKey('2'); // held — its 5 s run from now, so its undo must not wait behind them
    expect(toasts()).toEqual([zh.bank.study.toLearning, 'VOICE-1', 'VOICE-2']); // in front; the third is out of view, not gone
    await advance(3_000);
    expect(gradeBankStudy).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await waitForCard(1);
    expect(toasts()).toEqual(['VOICE-1', 'VOICE-2', 'VOICE-3']); // all three still there, the third on screen again
    await advance(1_100);
    expect(toasts()).toEqual(['VOICE-3', zh.common.undone]); // the first two had their 5 s; the page's own notice came after them

    // grade, undo, grade, undo … in a second: every held grade shows its own undo at once, whatever notices have piled up
    for (let i = 0; i < 4; i++) {
      gradeByKey('2');
      expect(toasts()[0]).toBe(zh.bank.study.toLearning);
      key('u');
      expect(toasts()).not.toContain(zh.bank.study.toLearning);
      await advance(300);
    }
    await advance(10_000);
    expect(gradeBankStudy).not.toHaveBeenCalled(); // undone in time, every one of them: nothing was ever sent
  });

  it('the mastered undo toasts are not cut short by the undo toast of a held grade: the one pushed out of view comes back, and the oldest still undoes its card', async () => {
    const suggested = (id: number) => card(id, { mine: mine(id, { srs: { ...mine(id).srs, mastery_suggested: true } }) });
    // a deck of the known set whose first words have entered study meanwhile: learning cards, then a known one
    serve({ known: deckOf('known', [1, 2, 3, 4, 5]) }, [suggested(1), suggested(2), suggested(3), knownCard(4), knownCard(5)]);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number) => answer(id, { state: 'mastered', mine: mine(id, { state: 'mastered', mastered_at: T0 }) }));
    vi.mocked(markWord).mockImplementation(async (id: number) => ({ word_id: id, state: 'learning', mine: mine(id), status: 'restored' }));
    await startSession('/bank/study?state=known');
    for (const id of [1, 2, 3]) {
      await waitForCard(id);
      key(' ');
      key('4');
      await flush();
    }
    await waitForCard(4);
    expect(toasts()).toEqual([zh.study.mastered, zh.study.mastered, zh.study.mastered]); // the viewport is full
    gradeByKey('1'); // held
    expect(toasts()).toEqual([zh.bank.study.toLearning, zh.study.mastered, zh.study.mastered]);
    key('u'); // taken back: its toast goes, and the three mastered ones are on screen as before
    expect(toasts()).toEqual([zh.study.mastered, zh.study.mastered, zh.study.mastered]);
    fireEvent.click(screen.getAllByRole('button', { name: zh.common.undo })[0]!); // the oldest: word 1
    await vi.waitFor(() => expect(markWord).toHaveBeenCalledWith(1, { action: 'restore', context: 'bank' }));
    expect(markWord).toHaveBeenCalledTimes(1);
    await waitForCard(1);
  });

  // ---- mastered ---------------------------------------------------------------------------------------
  it('mastered asks first, then undo of the confirmed grade restores on the server and puts a freshly fetched card in front', async () => {
    serve({ learning: deckOf('learning', [1, 2]) }, [card(1), card(2)]);
    const masteredPreview: Record<Grade, string> = { again: 'GONE', hard: 'GONE', good: 'GONE', master: 'GONE', skip: 'GONE' };
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) =>
      body.grade === 'master' ? answer(id, { state: 'mastered', mine: mine(id, { state: 'mastered', mastered_at: T0 }), preview: masteredPreview, next_due_zh: 'GONE' }) : answer(id),
    );
    vi.mocked(markWord).mockResolvedValue({ word_id: 1, state: 'learning', mine: mine(1), status: 'restored' });
    await startSession();
    await waitForCard(1);
    key(' ');
    key('4'); // not suggested → confirm dialog
    expect(gradeBankStudy).not.toHaveBeenCalled();
    const dialog = document.querySelector('dialog.confirm') as HTMLElement;
    fireEvent.click(within(dialog).getByRole('button', { name: zh.study.master }));
    expect(gradeCalls()).toEqual([[1, 'master']]);
    await vi.waitFor(() => screen.getByText(zh.study.position(2, 2))); // counted as finished
    expect(shown(2)).not.toBeNull();
    expect(screen.getByText(zh.study.mastered)).toBeTruthy();

    serve({}, [card(1, { preview: { ...PREVIEW, good: 'FRESH-GOOD' } })]);
    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await vi.waitFor(() => expect(markWord).toHaveBeenCalledWith(1, { action: 'restore', context: 'bank' }));
    await waitForCard(1); // in front again
    expect(vi.mocked(getBankStudyCards).mock.calls.at(-1)?.[0]).toEqual([1]);
    await vi.waitFor(() => screen.getByText(zh.study.restored));
    expect(invalidateTodayBadge).toHaveBeenCalledTimes(1); // the restore may have re-opened an item of today's list
    expect(screen.getByText(zh.study.position(1, 2))).toBeTruthy(); // out of the count again
    fireEvent.click(button(zh.study.reveal));
    expect(button(zh.study.good).textContent).toContain('FRESH-GOOD'); // not the previews of the mastered row
    expect(button(zh.study.good).textContent).not.toContain('GONE');
  });

  it('undo of a confirmed mastered whose card the server no longer hands out leaves the card out; a failed restore says why', async () => {
    serve({ learning: deckOf('learning', [1, 2]) }, [card(1), card(2)]);
    const suggested = (id: number) => card(id, { mine: mine(id, { srs: { ...mine(id).srs, mastery_suggested: true } }) });
    serve({ learning: deckOf('learning', [1, 2]) }, [suggested(1), suggested(2)]);
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number) => answer(id, { state: 'mastered', mine: mine(id, { state: 'mastered', mastered_at: T0 }) }));
    vi.mocked(markWord).mockResolvedValueOnce({ word_id: 1, state: 'learning', mine: mine(1), status: 'restored' }).mockRejectedValueOnce(new ApiError('undo_expired', 409, ''));
    await startSession();
    await waitForCard(1);
    key(' ');
    key('4'); // suggested → at once, no dialog
    expect(document.querySelector('dialog.confirm[open]')).toBeNull();
    await vi.waitFor(() => screen.getByText(zh.study.position(2, 2)));

    serve({}, []); // endpoint 131 leaves the id out
    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await vi.waitFor(() => screen.getByText(zh.study.restored)); // the server did restore it: it comes first next time
    expect(shown(2)).not.toBeNull();
    expect(shown(1)).toBeNull();
    expect(screen.getByText(zh.study.position(2, 2))).toBeTruthy();

    await advance(9_000); // the first toast is gone
    key(' ');
    key('4');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(2)));
    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await vi.waitFor(() => screen.getByText(zh.errors.undoExpired));
    expect(screen.getByText(zh.bank.study.finished(2))).toBeTruthy();
    expect(invalidateTodayBadge).toHaveBeenCalledTimes(1); // the first restore only: a refused one changed nothing
  });

  it('undo of a mastered grade whose answer was lost: the event is withdrawn, and the server — asked to restore, best effort — really takes it back', async () => {
    const suggested = (id: number) => card(id, { mine: mine(id, { srs: { ...mine(id).srs, mastery_suggested: true } }) });
    serve({ learning: deckOf('learning', [1, 2]) }, [suggested(1), suggested(2)]);
    const server = { mastered: false };
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) => {
      if (id !== 1) return answer(id);
      if (server.mastered) throw new ApiError('invalid_transition', 409, '', { from: 'mastered', action: body.grade, reason: 'not_in_deck' });
      if (body.grade !== 'master') return answer(id);
      server.mastered = true; // recorded …
      throw new ApiError('network', 0, ''); // … but the answer never arrives
    });
    vi.mocked(markWord).mockImplementation(async () => {
      if (!server.mastered) throw new ApiError('undo_expired', 409, '');
      server.mastered = false;
      return { word_id: 1, state: 'learning', mine: mine(1), status: 'restored' };
    });
    await startSession();
    await waitForCard(1);
    key(' ');
    key('4');
    await waitForCard(2);
    await flush();
    expect(gradeCalls()).toEqual([[1, 'master']]);

    serve({}, [card(1, { preview: { ...PREVIEW, good: 'FRESH-GOOD' } })]);
    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await waitForCard(1); // in front again once the restore and its fresh card are there
    await vi.waitFor(() => expect(markWord).toHaveBeenCalledWith(1, { action: 'restore', context: 'bank' }));
    await vi.waitFor(() => screen.getByText(zh.study.restored));
    expect(server.mastered).toBe(false); // the word is really back
    expect(invalidateTodayBadge).toHaveBeenCalledTimes(1);
    expect(vi.mocked(getBankStudyCards).mock.calls.at(-1)?.[0]).toEqual([1]); // and its card is the restored row's
    await advance(15_000); // past every backoff step: the cancelled event is never re-sent
    expect(gradeCalls()).toEqual([[1, 'master']]);
    expect(screen.getByText(zh.study.position(1, 2))).toBeTruthy();
    fireEvent.click(button(zh.study.reveal));
    expect(button(zh.study.good).textContent).toContain('FRESH-GOOD');
    key('3'); // a card of the deck again: its grade is taken, not refused with 409 and dropped
    await vi.waitFor(() => screen.getByText(zh.study.position(2, 2)));
    expect(gradeCalls()).toEqual([[1, 'master'], [1, 'good']]);
  });

  it.each([
    ['the restore reaches the server at once and only its answer is slow (a grade of the card would be accepted, and the answer would then pull the finished card back)', 'at-request'],
    ['the restore is slow to reach the server (a grade of the card would be refused with 409 and the card dropped)', 'at-answer'],
  ] as const)('undo of a mastered grade whose answer was lost keeps the card off screen until the restore and the fresh card are there — %s', async (_race, taken) => {
    const suggested = (id: number) => card(id, { mine: mine(id, { srs: { ...mine(id).srs, mastery_suggested: true } }) });
    serve({ learning: deckOf('learning', [1, 2, 3]) }, [suggested(1), card(2), card(3)]);
    const server = { mastered: false };
    vi.mocked(gradeBankStudy).mockImplementation(async (id: number, body) => {
      if (id !== 1) return answer(id);
      if (server.mastered) throw new ApiError('invalid_transition', 409, '', { from: 'mastered', action: body.grade, reason: 'not_in_deck' });
      if (body.grade !== 'master') return answer(id);
      server.mastered = true; // recorded …
      throw new ApiError('network', 0, ''); // … but the answer never arrives
    });
    const restore = deferred<MarkResponse>();
    vi.mocked(markWord).mockImplementation(() => {
      if (taken === 'at-request') server.mastered = false;
      return restore.promise;
    });
    await startSession();
    await waitForCard(1);
    key(' ');
    key('4');
    await waitForCard(2);
    await flush();
    expect(gradeCalls()).toEqual([[1, 'master']]);

    const refetch = deferred<{ items: BankStudyCard[] }>();
    vi.mocked(getBankStudyCards).mockImplementation(() => refetch.promise);
    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await flush();
    expect(markWord).toHaveBeenCalledTimes(1);
    expect(shown(1)).toBeNull(); // the restore is on its way: the card is not back, so no grade of it can race the restore
    expect(shown(2)).not.toBeNull();
    gradeByKey('3'); // the learner goes on with the card in front
    await vi.waitFor(() => screen.getByText(zh.study.position(2, 3)));
    expect(gradeCalls()).toEqual([[1, 'master'], [2, 'good']]);
    await advance(15_000); // past every backoff step: the withdrawn event is never re-sent …
    expect(gradeCalls()).toEqual([[1, 'master'], [2, 'good']]);
    expect(shown(1)).toBeNull(); // … and no clock brings the card back
    expect(shown(3)).not.toBeNull();
    expect(screen.queryByText(zh.study.restored)).toBeNull();

    await act(async () => {
      server.mastered = false;
      restore.resolve({ word_id: 1, state: 'learning', mine: mine(1), status: 'restored' } as MarkResponse);
    });
    expect(vi.mocked(getBankStudyCards).mock.calls.at(-1)?.[0]).toEqual([1]);
    expect(shown(1)).toBeNull(); // restored on the server, but its fresh card is still on its way
    expect(shown(3)).not.toBeNull();
    await act(async () => refetch.resolve({ items: [card(1, { preview: { ...PREVIEW, good: 'FRESH-GOOD' } })] }));
    await waitForCard(1); // in front now, with the restored row's card
    expect(screen.getByText(zh.study.restored)).toBeTruthy();
    expect(invalidateTodayBadge).toHaveBeenCalledTimes(1);
    expect(screen.getByText(zh.study.position(2, 3))).toBeTruthy(); // nothing of it was finished, nothing dropped
    fireEvent.click(button(zh.study.reveal));
    expect(button(zh.study.good).textContent).toContain('FRESH-GOOD');
    key('3'); // graded once, and taken: neither refused with 409 nor shown a second time
    await waitForCard(3);
    await vi.waitFor(() => screen.getByText(zh.study.position(3, 3)));
    await advance(15_000);
    expect(shown(1)).toBeNull();
    gradeByKey('3');
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(3)));
    expect(gradeCalls()).toEqual([[1, 'master'], [2, 'good'], [1, 'good'], [3, 'good']]);
  });

  it.each([
    ['fails', () => Promise.reject(new ApiError('network', 0, ''))],
    ['leaves the word out', () => Promise.resolve({ items: [] })],
  ] as const)('undo of a mastered grade whose answer was lost, restored on the server while the fetch of its fresh card %s: the card goes back in front as it was before the mark', async (_case, refetch) => {
    const suggested = (id: number) => card(id, { mine: mine(id, { srs: { ...mine(id).srs, mastery_suggested: true } }) });
    serve({ learning: deckOf('learning', [1, 2]) }, [suggested(1), card(2)]);
    vi.mocked(gradeBankStudy).mockRejectedValueOnce(new ApiError('network', 0, ''));
    vi.mocked(markWord).mockResolvedValue({ word_id: 1, state: 'learning', mine: mine(1), status: 'restored' } as MarkResponse);
    await startSession();
    await waitForCard(1);
    key(' ');
    key('4');
    await waitForCard(2);
    await flush();
    vi.mocked(getBankStudyCards).mockImplementation(refetch);
    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await vi.waitFor(() => screen.getByText(zh.study.restored));
    expect(vi.mocked(getBankStudyCards).mock.calls.at(-1)?.[0]).toEqual([1]);
    expect(shown(1)).not.toBeNull(); // not left parked for ever: the card of before the mark
    expect(screen.getByText(zh.study.position(1, 2))).toBeTruthy();
    expect(invalidateTodayBadge).toHaveBeenCalledTimes(1);
    await advance(15_000);
    expect(gradeCalls()).toEqual([[1, 'master']]); // never re-sent
    gradeByKey('3');
    await waitForCard(2); // the card that was showing is next
    expect(gradeCalls()).toEqual([[1, 'master'], [1, 'good']]);
  });

  it.each([
    ['409 undo_expired: the server never had the mark', () => new ApiError('undo_expired', 409, 'NOTHING-TO-UNDO'), zh.study.restored],
    ['a failure that says nothing about the server', () => new ApiError('network', 0, ''), zh.common.undone],
  ] as const)('undo after a failed attempt with a slow restore that fails — %s: the card stays off screen until then, then the old card is back in front; meanwhile the last card of a session shows neither the end nor a grade to sync', async (_case, failure, notice) => {
    const suggested = (id: number) => card(id, { mine: mine(id, { srs: { ...mine(id).srs, mastery_suggested: true } }) });
    serve({ learning: deckOf('learning', [1]) }, [suggested(1)]);
    vi.mocked(gradeBankStudy).mockRejectedValueOnce(new ApiError('network', 0, ''));
    const restore = deferred<MarkResponse>();
    vi.mocked(markWord).mockImplementation(() => restore.promise);
    const { container } = await startSession();
    await waitForCard(1);
    key(' ');
    key('4');
    await vi.waitFor(() => screen.getByText(zh.study.pendingSync(1))); // the attempt failed: the mark waits for its retry
    expect(gradeBankStudy).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await flush();
    expect(markWord).toHaveBeenCalledTimes(1);
    expect(shown(1)).toBeNull(); // not back before the server has been asked
    expect(container.querySelector('.study-page__waiting[aria-busy="true"]')).not.toBeNull();
    expect(screen.queryByText(zh.study.pendingSync(1))).toBeNull(); // the event is withdrawn: nothing waits to be sent
    expect(screen.queryByText(zh.bank.study.finished(0))).toBeNull();
    expect(queryButton(zh.study.reviewNow)).toBeNull();
    await advance(15_000); // past every backoff step
    expect(gradeBankStudy).toHaveBeenCalledTimes(1);
    expect(shown(1)).toBeNull();

    await act(async () => restore.reject(failure()));
    await waitForCard(1); // the card as it was before the mark
    expect(screen.getByText(notice)).toBeTruthy();
    expect(screen.queryByText('NOTHING-TO-UNDO')).toBeNull();
    expect(getBankStudyCards).toHaveBeenCalledTimes(1); // no refetch
    expect(invalidateTodayBadge).not.toHaveBeenCalled();
    expect(screen.getByText(zh.study.position(1, 1))).toBeTruthy();
    gradeByKey('3'); // and it can be graded again
    await vi.waitFor(() => screen.getByText(zh.bank.study.finished(1)));
    expect(gradeCalls()).toEqual([[1, 'master'], [1, 'good']]);
  });

  it.each(['undo_expired', 'invalid_transition'])('undo after a failed attempt the server never saw: the restore answers 409 %s and the local cancel stands — no retry, no refetch', async (code) => {
    const suggested = (id: number) => card(id, { mine: mine(id, { srs: { ...mine(id).srs, mastery_suggested: true } }) });
    serve({ learning: deckOf('learning', [1, 2]) }, [suggested(1), suggested(2)]);
    vi.mocked(gradeBankStudy).mockRejectedValueOnce(new ApiError('network', 0, ''));
    vi.mocked(markWord).mockRejectedValue(new ApiError(code, 409, 'NOTHING-TO-UNDO'));
    await startSession();
    await waitForCard(1);
    key(' ');
    key('4');
    await vi.waitFor(() => screen.getByText(zh.study.mastered));
    await flush();
    expect(gradeBankStudy).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await vi.waitFor(() => screen.getByText(zh.study.restored)); // nothing was ever removed: the word is in the bank
    expect(markWord).toHaveBeenCalledTimes(1); // asked once: an attempt was sent, its answer may have been all that was lost
    expect(markWord).toHaveBeenCalledWith(1, { action: 'restore', context: 'bank' });
    expect(screen.queryByText('NOTHING-TO-UNDO')).toBeNull(); // the refusal is the expected answer, not an error to show
    await waitForCard(1);
    await advance(15_000); // past every backoff step: the cancelled event is never re-sent
    expect(gradeBankStudy).toHaveBeenCalledTimes(1);
    expect(getBankStudyCards).toHaveBeenCalledTimes(1); // no refetch either
    expect(invalidateTodayBadge).not.toHaveBeenCalled();
    expect(screen.getByText(zh.study.position(1, 2))).toBeTruthy();
  });

  it('undo after a failed attempt when the restore fails too: the local cancel stands and the page claims no more than that', async () => {
    const suggested = (id: number) => card(id, { mine: mine(id, { srs: { ...mine(id).srs, mastery_suggested: true } }) });
    serve({ learning: deckOf('learning', [1, 2]) }, [suggested(1), suggested(2)]);
    vi.mocked(gradeBankStudy).mockRejectedValueOnce(new ApiError('network', 0, ''));
    vi.mocked(markWord).mockRejectedValue(new ApiError('network', 0, ''));
    await startSession();
    await waitForCard(1);
    key(' ');
    key('4');
    await vi.waitFor(() => screen.getByText(zh.study.mastered));
    await flush();

    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await vi.waitFor(() => screen.getByText(zh.common.undone));
    expect(markWord).toHaveBeenCalledTimes(1);
    expect(screen.queryByText(zh.study.restored)).toBeNull(); // what the server holds is not known
    await waitForCard(1);
    expect(getBankStudyCards).toHaveBeenCalledTimes(1);
    expect(invalidateTodayBadge).not.toHaveBeenCalled();
    await advance(15_000);
    expect(gradeBankStudy).toHaveBeenCalledTimes(1);
    expect(markWord).toHaveBeenCalledTimes(1); // best effort: asked once
  });

  it('undo while the mastered grade is in flight waits for the answer and then restores on the server', async () => {
    const suggested = (id: number) => card(id, { mine: mine(id, { srs: { ...mine(id).srs, mastery_suggested: true } }) });
    serve({ learning: deckOf('learning', [1, 2]) }, [suggested(1), suggested(2)]);
    const inFlight = deferred<BankStudyGrade>();
    vi.mocked(gradeBankStudy).mockImplementationOnce(() => inFlight.promise);
    vi.mocked(markWord).mockResolvedValue({ word_id: 1, state: 'learning', mine: mine(1), status: 'restored' });
    await startSession();
    await waitForCard(1);
    key(' ');
    key('4');
    await waitForCard(2);
    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await flush();
    expect(markWord).not.toHaveBeenCalled(); // the grade may still land: nothing is decided yet
    expect(shown(2)).not.toBeNull();
    await act(async () => inFlight.resolve(answer(1, { state: 'mastered', mine: mine(1, { state: 'mastered', mastered_at: T0 }) })));
    await vi.waitFor(() => expect(markWord).toHaveBeenCalledWith(1, { action: 'restore', context: 'bank' }));
    await waitForCard(1);
  });

  // ---- content (as on the daily study) ----------------------------------------------------------------
  it('generate-examples asks for the content and the queued card is polled until it is ready', async () => {
    serve({ learning: deckOf('learning', [1]) }, [card(1, { content_state: 'failed' })]);
    vi.mocked(requestWordContent).mockResolvedValue({ job_id: 9, state: 'queued' });
    vi.mocked(getWordContent).mockResolvedValue({
      state: 'ready',
      eta_s: null,
      deferred_until: null,
      content: { word: 'w1', valid: true, meaning_zh: 'MEANING-ZH', meaning_en: 'm', examples: [{ en: 'A w1 example.', zh: 'EX-ZH' }], collocations: [], mnemonic_zh: null, image_keywords: [], image_alt_zh: null, difficulty: 1, version: 1, prompt_version: 'content_v1', model: 'm', created_at: T0 },
    } as never);
    await startSession();
    await waitForCard(1);
    fireEvent.click(button(zh.study.reveal));
    fireEvent.click(button(zh.word.generateExamples));
    await vi.waitFor(() => screen.getByText(zh.study.contentPending));
    expect(requestWordContent).toHaveBeenCalledWith(1);
    expect(getWordContent).not.toHaveBeenCalled();
    await advance(5_100);
    await vi.waitFor(() => screen.getByText(/^MEANING-ZH/));
    expect(getWordContent).toHaveBeenCalledWith(1);
    expect(screen.queryByText(zh.study.contentPending)).toBeNull();
  });
});

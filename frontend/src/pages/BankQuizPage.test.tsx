// BankQuizPage render tests (FRONTEND §5.11, API.md 134) — the spot check of the bank:
//  * one request for the questions; the route is bare, so every screen (loading, error, empty, question, result) carries the exit,
//    and the head's exit of the first three hands the router state back like every other link to the free review;
//  * a question shows the word, the prompt, four options and its place; a tap disables the options, marks the right one and a
//    wrong tap, fills the status line and brings the button that moves on (the last question's leads to the result);
//  * the first answer of a question stands (a second tap, a second key), keys 1–4 choose, P speaks, and the focus goes to the
//    button that moves on; a tap right after the screen changed is dropped — on an option (the first one of another quiz
//    included), on the result's buttons and on the result's exit link;
//  * the result: the count, the caveat always, the alarm only from 8 questions on and at 60 % or less, all right without a list,
//    the wrong words as plain text (no link in the list), a short quiz says so above its first question and nowhere else
//    (nine questions do, ten do not);
//  * taking the quiz — to the end or leaving in the middle — sends nothing and stores nothing; the only writes are the buttons
//    of the wrong words: `{client_event_id, grade: 'again'}` at once, the same id on a retry, one request for a double tap,
//    the done text, the 409 row, a toast and the button kept for any other failure (the toast also when the quiz is gone by
//    then), the today dot after `via: 'today'`;
//  * after a word of the known set was sent back the result links to the free review of the learning set, after the exit;
//  * another quiz asks the endpoint again and starts from the first question with nothing left of the last one;
//  * the router state is carried through: back on the free review after a quiz, its exit reads what it read before.
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/api/client';
import type { BankQuiz, BankQuizQuestion, BankStudyDeck, BankStudyGrade, BankStudyState, Grade, UserWord } from '@/api/types';
import { ToastProvider } from '@/components/ui/Toast';
import { TAP_LOCK_MS } from '@/hooks/useTapLock';
import { zh } from '@/i18n/zh';

vi.mock('@/api/endpoints', () => ({
  getBankQuiz: vi.fn(),
  gradeBankStudy: vi.fn(),
  // the free review, for the round trip through its start screen
  getBankStudyDeck: vi.fn(),
  getBankStudyCards: vi.fn(),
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
vi.mock('@/hooks/useSpeech', async (importOriginal) => ({ ...(await importOriginal<typeof import('@/hooks/useSpeech')>()), speak: vi.fn(() => true) }));

import { getBankQuiz, getBankStudyDeck, gradeBankStudy } from '@/api/endpoints';
import { invalidateTodayBadge } from '@/components/layout/AppLayout';
import { speak } from '@/hooks/useSpeech';
import BankQuizPage from './BankQuizPage';
import BankStudyPage from './BankStudyPage';

const T0 = '2026-12-01T12:00:00.000Z';
const LETTERS = ['a', 'b', 'c', 'd'] as const;
/** The text of option `i` (0–3) of word `id` — ASCII stand-ins: the page shows the glosses as they come. */
const opt = (id: number, i: number) => `w${id}-${LETTERS[i]}`;

/** Question `id`: the word `w<id>` with the options `w<id>-a` … `w<id>-d`, the right one at `answer`. */
function question(id: number, answer = 0, over: Partial<BankQuizQuestion> = {}): BankQuizQuestion {
  return { word_id: id, display: `w${id}`, phonetic: null, options: LETTERS.map((_, i) => opt(id, i)), answer, ...over };
}
/** A quiz of the words 1 … n (or the given ids), every right option first. */
function quizOf(state: BankStudyState, ids: number | number[]): BankQuiz {
  const list = typeof ids === 'number' ? Array.from({ length: ids }, (_, i) => i + 1) : ids;
  return { state, questions: list.map((id) => question(id)) };
}

const mine = (id: number): UserWord => ({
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
  srs: { ease: 2.3, interval_days: 3, step: 1, repetitions: 2, lapses: 1, consecutive_good: 0, due_at: T0, last_graded_at: T0, mastery_suggested: false },
  times_pushed: 1,
  times_added: 1,
  added_at: T0,
  first_added_at: T0,
  mastered_at: null,
});
const PREVIEW: Record<Grade, string> = { again: 'P-AGAIN', hard: 'P-HARD', good: 'P-GOOD', master: 'P-MASTER', skip: 'P-SKIP' };
const graded = (id: number, over: Partial<BankStudyGrade> = {}): BankStudyGrade => ({
  word_id: id,
  state: 'learning',
  mine: mine(id),
  requeue_at: T0,
  next_due_zh: 'NEXT',
  mastery_suggested: false,
  preview: PREVIEW,
  via: 'bank',
  duplicate: false,
  ...over,
});
const deckOf = (state: BankStudyState, ids: number[]): BankStudyDeck => ({ state, total: ids.length, pending: ids.length, due: 0, ids });

const button = (name: string) => screen.getByRole('button', { name });
const link = (name: string) => screen.queryAllByRole('link', { name });
const options = () => within(screen.getByRole('list', { name: zh.bank.quiz.prompt })).getAllByRole('button') as HTMLButtonElement[];
const word = () => screen.getByRole('heading', { level: 1 }).textContent;
const verdict = () => document.querySelector('.bank-quiz__verdict')?.textContent ?? null;
const toasts = () => Array.from(document.querySelectorAll('.toast__msg')).map((m) => m.textContent);
/** The row of a wrong word on the result. */
const row = (id: number) => screen.getByText(`w${id}`, { selector: '.bank-quiz__row-word' }).closest('li')!;
const gradeCalls = () => vi.mocked(gradeBankStudy).mock.calls.map(([id, body]) => [id, body.grade]);
/** Lets the tap lock of the last screen change run out. */
const settle = () => vi.advanceTimersByTime(TAP_LOCK_MS + 1);

function Probe() {
  const location = useLocation();
  return <output data-testid="location">{`${location.pathname}${location.search}|${JSON.stringify(location.state)}`}</output>;
}

function renderPage(entry: string | { pathname: string; search?: string; state?: unknown } = '/bank/quiz') {
  return render(
    <MemoryRouter initialEntries={[entry]}>
      <ToastProvider>
        <Routes>
          <Route path="/bank/quiz" element={<BankQuizPage />} />
          <Route path="/bank/study" element={<BankStudyPage />} />
          <Route path="*" element={null} />
        </Routes>
        <Probe />
      </ToastProvider>
    </MemoryRouter>,
  );
}

/** Answers the question on screen with option `i` and moves on (to the next question, or to the result after the last). */
function answer(i: number) {
  settle();
  fireEvent.click(options()[i]!);
  fireEvent.click(screen.getByRole('button', { name: new RegExp(`^(${zh.bank.quiz.next}|${zh.bank.quiz.seeResult})$`) }));
}
/** Renders the page, waits for the first question and answers every question: option 0 is right, `wrong` ids get option 1. */
async function finish(quiz: BankQuiz, wrong: number[] = [], entry?: Parameters<typeof renderPage>[0]) {
  vi.mocked(getBankQuiz).mockResolvedValue(quiz);
  const view = renderPage(entry ?? `/bank/quiz?state=${quiz.state}`);
  await screen.findByRole('heading', { level: 1, name: 'w' + quiz.questions[0]!.word_id });
  for (const q of quiz.questions) answer(wrong.includes(q.word_id) ? 1 : 0);
  settle();
  return view;
}

describe('BankQuizPage', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] }); // the tap lock reads the clock; everything else runs on real timers
    vi.setSystemTime(new Date(T0));
    window.localStorage.clear();
    vi.mocked(getBankQuiz).mockReset();
    vi.mocked(gradeBankStudy).mockReset().mockImplementation(async (id: number) => graded(id));
    vi.mocked(invalidateTodayBadge).mockClear();
    vi.mocked(speak).mockClear();
    h.settings.auto_pronounce = false;
  });
  afterEach(() => {
    vi.useRealTimers();
    window.localStorage.clear();
  });

  // ---- loading, error, empty ------------------------------------------------------------------------
  it('asks endpoint 134 once for the set the URL names (anything else is the learning set) and carries the exit while it loads', async () => {
    let resolve!: (quiz: BankQuiz) => void;
    vi.mocked(getBankQuiz).mockImplementation(() => new Promise<BankQuiz>((r) => (resolve = r)));
    const view = renderPage('/bank/quiz?state=bogus');
    expect(document.title).toContain(zh.bank.quiz.title);
    expect(document.querySelector('.bank-quiz')?.getAttribute('aria-busy')).toBe('true');
    expect(link(zh.bank.study.backToBank).map((a) => a.getAttribute('href'))).toEqual(['/bank']);
    expect(getBankQuiz).toHaveBeenCalledTimes(1);
    expect(vi.mocked(getBankQuiz).mock.calls[0]?.[0]).toBe('learning');
    resolve(quizOf('learning', 10));
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(getBankQuiz).toHaveBeenCalledTimes(1);
    expect(screen.getByText(zh.study.position(1, 10))).toBeTruthy();
    expect(screen.queryByText(zh.bank.quiz.few(10))).toBeNull(); // a full quiz has no line about its size
    view.unmount();

    vi.mocked(getBankQuiz).mockClear().mockResolvedValue(quizOf('known', 10));
    renderPage('/bank/quiz?state=known');
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(vi.mocked(getBankQuiz).mock.calls.map((c) => c[0])).toEqual(['known']);
  });

  it('a failed load shows the error with a retry and the exit; the retry asks again', async () => {
    vi.mocked(getBankQuiz).mockRejectedValueOnce(new ApiError('network', 0, '')).mockResolvedValue(quizOf('learning', 3));
    renderPage();
    await screen.findByText(zh.errors.network);
    expect(link(zh.bank.study.backToBank)).toHaveLength(1);
    fireEvent.click(button(zh.common.retry));
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(getBankQuiz).toHaveBeenCalledTimes(2);
  });

  it('zero questions: the empty state of the set, with the exit as its one action — and nothing to answer', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue({ state: 'learning', questions: [] });
    const view = renderPage('/bank/quiz?state=learning');
    await screen.findByText(zh.bank.quiz.empty.learning);
    expect(screen.queryByRole('heading')).toBeNull();
    expect(screen.queryByRole('list')).toBeNull();
    expect(link(zh.bank.study.backToBank).map((a) => a.getAttribute('href'))).toEqual(['/bank']);
    fireEvent.click(button(zh.bank.study.backToBank));
    expect(screen.getByTestId('location').textContent).toBe('/bank|null');
    view.unmount();

    // the known set, entered from the free review that was entered from today: the action hands that state back
    vi.mocked(getBankQuiz).mockResolvedValue({ state: 'known', questions: [] });
    renderPage({ pathname: '/bank/quiz', search: '?state=known', state: { from: 'study', back: { from: 'today' } } });
    await screen.findByText(zh.bank.quiz.empty.known);
    vi.mocked(getBankStudyDeck).mockImplementation(async (state: BankStudyState) => deckOf(state, []));
    fireEvent.click(button(zh.bank.quiz.backToStudy));
    expect(screen.getByTestId('location').textContent).toBe('/bank/study?state=known|{"from":"today"}');
  });

  it('the exit in the head of the loading, error and empty screens hands the router state back: today, the free review, the quiz, and back', async () => {
    const entry = { pathname: '/bank/quiz', search: '?state=known', state: { from: 'study', back: { from: 'today' } } };
    const back = '/bank/study?state=known|{"from":"today"}';
    vi.mocked(getBankStudyDeck).mockImplementation(async (state: BankStudyState) => deckOf(state, []));
    /** The one link of that name on these screens is the head's. */
    const leave = () => {
      expect(link(zh.bank.quiz.backToStudy).map((a) => [a.className, a.getAttribute('href')])).toEqual([['study-page__exit', '/bank/study?state=known']]);
      expect(screen.getByTestId('location').textContent).toBe('/bank/quiz?state=known|{"from":"study","back":{"from":"today"}}');
      fireEvent.click(link(zh.bank.quiz.backToStudy)[0]!);
      expect(screen.getByTestId('location').textContent).toBe(back);
    };

    // loading: the questions never come
    vi.mocked(getBankQuiz).mockImplementation(() => new Promise<BankQuiz>(() => {}));
    let view = renderPage(entry);
    expect(document.querySelector('.bank-quiz')?.getAttribute('aria-busy')).toBe('true');
    leave();
    view.unmount();

    // error
    vi.mocked(getBankQuiz).mockReset().mockRejectedValue(new ApiError('network', 0, ''));
    view = renderPage(entry);
    await screen.findByText(zh.errors.network);
    leave();
    view.unmount();

    // empty
    vi.mocked(getBankQuiz).mockReset().mockResolvedValue({ state: 'known', questions: [] });
    renderPage(entry);
    await screen.findByText(zh.bank.quiz.empty.known);
    leave();
    // … where the exit of the free review reads what it read before the quiz
    await screen.findByText(zh.bank.study.empty.known);
    expect(link(zh.common.backToToday)[0]?.getAttribute('href')).toBe('/today');
    expect(link(zh.bank.study.backToBank)).toHaveLength(0);
  });

  // ---- a question -----------------------------------------------------------------------------------
  it('a question shows the word, the prompt, four numbered options and its place; a tap marks right and wrong, says so and brings the next button', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue({ state: 'learning', questions: [question(1, 2, { phonetic: 'wʌn' }), question(2, 0)] });
    renderPage();
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(screen.getByText('/wʌn/')).toBeTruthy();
    expect(screen.getByText(zh.study.position(1, 2))).toBeTruthy();
    expect(options().map((b) => b.textContent)).toEqual(['1w1-a', '2w1-b', '3w1-c', '4w1-d']);
    expect(options().map((b) => b.disabled)).toEqual([false, false, false, false]);
    expect(document.querySelector('.bank-quiz__verdict')?.getAttribute('role')).toBe('status');
    expect(verdict()).toBe(''); // the live region is there before the answer
    expect(screen.queryByRole('button', { name: zh.bank.quiz.next })).toBeNull();

    fireEvent.click(options()[1]!); // w1-b, wrong: the word's own meaning is w1-c
    expect(options().map((b) => b.disabled)).toEqual([true, true, true, true]);
    expect(options().map((b) => b.className)).toEqual([
      'bank-quiz__option',
      'bank-quiz__option bank-quiz__option--wrong',
      'bank-quiz__option bank-quiz__option--right',
      'bank-quiz__option',
    ]);
    // never colour alone: each of the two carries a mark
    expect(options().map((b) => b.querySelectorAll('svg.bank-quiz__mark').length)).toEqual([0, 1, 1, 0]);
    expect(verdict()).toBe(zh.bank.quiz.wrong);
    expect(document.activeElement).toBe(button(zh.bank.quiz.next)); // Enter / Space move on

    fireEvent.click(button(zh.bank.quiz.next));
    expect(word()).toBe('w2');
    expect(screen.getByText(zh.study.position(2, 2))).toBeTruthy();
    expect(options().map((b) => b.disabled)).toEqual([false, false, false, false]);
    expect(verdict()).toBe('');
    settle();
    fireEvent.click(options()[0]!); // right
    expect(options().map((b) => b.className)).toEqual(['bank-quiz__option bank-quiz__option--right', 'bank-quiz__option', 'bank-quiz__option', 'bank-quiz__option']);
    expect(verdict()).toBe(zh.bank.quiz.right);
    expect(screen.queryByRole('button', { name: zh.bank.quiz.next })).toBeNull();
    expect(document.activeElement).toBe(button(zh.bank.quiz.seeResult)); // the last question's button leads to the result
    fireEvent.click(button(zh.bank.quiz.seeResult));
    expect(word()).toBe(zh.bank.quiz.result(1, 2));
    expect(gradeBankStudy).not.toHaveBeenCalled(); // taking the quiz wrote nothing
  });

  it('the first answer of a question stands: a double tap, a tap on another option or a second key change nothing — and a double tap on the next button moves on once', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('learning', 3));
    renderPage();
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    // two taps before the page could draw the first one (one act = one render): the options are not disabled yet
    act(() => {
      options()[0]!.click();
      options()[1]!.click();
    });
    fireEvent.click(options()[1]!); // … and one after: disabled by now
    fireEvent.keyDown(window, { key: '3' });
    expect(verdict()).toBe(zh.bank.quiz.right);
    expect(options().map((b) => b.className.includes('--wrong'))).toEqual([false, false, false, false]);
    const moveOn = button(zh.bank.quiz.next);
    act(() => {
      moveOn.click();
      moveOn.click();
    });
    expect(word()).toBe('w2'); // not the third question
    fireEvent.keyDown(window, { key: '1' });
    fireEvent.click(button(zh.bank.quiz.next));
    expect(word()).toBe('w3');
    fireEvent.keyDown(window, { key: '2' });
    fireEvent.keyDown(window, { key: '1' });
    expect(verdict()).toBe(zh.bank.quiz.wrong);
    fireEvent.click(button(zh.bank.quiz.seeResult));
    expect(word()).toBe(zh.bank.quiz.result(2, 3)); // one answer per question: the first of each
  });

  it('a tap right after the screen changed is dropped — the second half of a double tap on the next button — while a key is taken at once', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('learning', 3));
    renderPage();
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    fireEvent.click(options()[0]!);
    fireEvent.click(button(zh.bank.quiz.next));
    fireEvent.click(options()[3]!); // lands where the next button was
    expect(verdict()).toBe('');
    expect(options().map((b) => b.disabled)).toEqual([false, false, false, false]);
    vi.advanceTimersByTime(TAP_LOCK_MS - 1);
    fireEvent.click(options()[3]!);
    expect(verdict()).toBe('');
    vi.advanceTimersByTime(2);
    fireEvent.click(options()[3]!);
    expect(verdict()).toBe(zh.bank.quiz.wrong);
    fireEvent.click(button(zh.bank.quiz.next));
    fireEvent.keyDown(window, { key: '1' }); // keys are never locked
    expect(verdict()).toBe(zh.bank.quiz.right);
  });

  it('keys 1–4 choose the options in order and P speaks the word; the word is spoken on show only with auto-pronounce on', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue({ state: 'learning', questions: [question(1, 3), question(2, 1), question(3, 0)] });
    const view = renderPage();
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(speak).not.toHaveBeenCalled();
    fireEvent.keyDown(window, { key: 'p' });
    expect(vi.mocked(speak).mock.calls).toEqual([['w1', 'en-US']]);
    fireEvent.keyDown(window, { key: '4' });
    expect(verdict()).toBe(zh.bank.quiz.right);
    expect(options()[3]!.className).toContain('--right');
    fireEvent.click(button(zh.bank.quiz.next));
    fireEvent.keyDown(window, { key: '2' });
    expect(verdict()).toBe(zh.bank.quiz.right);
    fireEvent.click(button(zh.bank.quiz.next));
    fireEvent.keyDown(window, { key: '3' });
    expect(options().map((b) => b.className.includes('--wrong'))).toEqual([false, false, true, false]);
    fireEvent.click(button(zh.bank.quiz.seeResult));
    vi.mocked(speak).mockClear();
    fireEvent.keyDown(window, { key: 'p' }); // no question on screen: the keys are off
    fireEvent.keyDown(window, { key: '1' });
    expect(speak).not.toHaveBeenCalled();
    expect(word()).toBe(zh.bank.quiz.result(2, 3));
    view.unmount();

    h.settings.auto_pronounce = true;
    renderPage();
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(vi.mocked(speak).mock.calls).toEqual([['w1', 'en-US']]);
    fireEvent.keyDown(window, { key: '1' });
    fireEvent.click(button(zh.bank.quiz.next));
    expect(vi.mocked(speak).mock.calls).toEqual([['w1', 'en-US'], ['w2', 'en-US']]);
  });

  // ---- the result -----------------------------------------------------------------------------------
  it('ten questions, seven right: the count, the caveat, no alarm, the three wrong words with their meaning, the choice made and one button each', async () => {
    await finish(quizOf('learning', 10), [2, 5, 9]);
    expect(word()).toBe(zh.bank.quiz.result(7, 10));
    expect(document.activeElement).toBe(screen.getByRole('heading', { level: 1 })); // the score takes the focus the button dropped
    expect(screen.getByText(zh.bank.quiz.caveat)).toBeTruthy();
    expect(screen.queryByText(zh.bank.quiz.alarm.learning)).toBeNull();
    expect(screen.queryByText(zh.bank.quiz.allRight)).toBeNull();
    expect(screen.queryByText(zh.bank.quiz.few(10))).toBeNull();
    const list = screen.getByRole('region', { name: zh.bank.quiz.wrongList });
    const words = within(list).getAllByRole('listitem').map((li) => li.querySelector('.bank-quiz__row-word')!);
    expect(words.map((w) => w.textContent)).toEqual(['w2', 'w5', 'w9']);
    // the word is text, not a link: nothing in the list leads away from the result
    expect(words.map((w) => [w.tagName, w.getAttribute('lang')])).toEqual([['SPAN', 'en'], ['SPAN', 'en'], ['SPAN', 'en']]);
    expect(within(list).queryAllByRole('link')).toEqual([]);
    expect(within(row(5)).getByText(opt(5, 0))).toBeTruthy(); // the word's own meaning
    expect(within(row(5)).getByText(zh.bank.quiz.picked(opt(5, 1)))).toBeTruthy();
    expect(within(list).getAllByRole('button').map((b) => b.textContent)).toEqual([zh.bank.quiz.toAgain, zh.bank.quiz.toAgain, zh.bank.quiz.toAgain]);
    expect(screen.getByText(zh.bank.quiz.hint.learning)).toBeTruthy();
    expect(button(zh.bank.quiz.again)).toBeTruthy();
    expect(link(zh.bank.study.backToBank).map((a) => a.getAttribute('href'))).toEqual(['/bank', '/bank']); // the head's exit and the result's
    expect(gradeBankStudy).not.toHaveBeenCalled();
    expect(window.localStorage.length).toBe(0); // nothing is kept of a quiz
  });

  it('the alarm shows from 8 questions on and at 60 % or less — in the words of the set —, never for a shorter quiz', async () => {
    const cases: [BankStudyState, number, number[], boolean][] = [
      ['learning', 10, [1, 2, 3, 4], true], // 6 of 10: on the line
      ['learning', 10, [1, 2, 3], false], // 7 of 10
      ['known', 8, [1, 2, 3, 4], true], // 4 of 8
      ['known', 8, [1, 2, 3], false], // 5 of 8 is 62.5 %
      ['learning', 9, [1, 2, 3, 4], true], // 5 of 9
      ['learning', 7, [1, 2, 3, 4, 5, 6, 7], false], // 0 of 7: too short to say anything
    ];
    for (const [state, n, wrong, alarm] of cases) {
      const view = await finish(quizOf(state, n), wrong);
      expect(word()).toBe(zh.bank.quiz.result(n - wrong.length, n));
      expect(screen.queryAllByText(zh.bank.quiz.alarm[state])).toHaveLength(alarm ? 1 : 0);
      expect(screen.getByText(zh.bank.quiz.caveat)).toBeTruthy();
      view.unmount();
    }
  });

  it('all right: the line that says so, no list, no hint, no button that writes; the caveat stays', async () => {
    await finish(quizOf('known', 10));
    expect(word()).toBe(zh.bank.quiz.result(10, 10));
    expect(screen.getByText(zh.bank.quiz.allRight)).toBeTruthy();
    expect(screen.getByText(zh.bank.quiz.caveat)).toBeTruthy();
    expect(screen.queryByRole('region', { name: zh.bank.quiz.wrongList })).toBeNull();
    expect(screen.queryByText(zh.bank.quiz.hint.known)).toBeNull();
    expect(screen.getAllByRole('button').map((b) => b.textContent)).toEqual([zh.bank.quiz.again]);
    expect(gradeBankStudy).not.toHaveBeenCalled();
  });

  it('fewer than ten: the quiz runs with what there is, says so above the first question only, and counts out of that many', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('learning', 3));
    renderPage();
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(screen.getByText(zh.bank.quiz.few(3))).toBeTruthy();
    expect(screen.getByText(zh.study.position(1, 3))).toBeTruthy();
    answer(0);
    expect(word()).toBe('w2');
    expect(screen.queryByText(zh.bank.quiz.few(3))).toBeNull();
    answer(1);
    answer(0);
    expect(word()).toBe(zh.bank.quiz.result(2, 3));
    expect(screen.queryByText(zh.bank.quiz.few(3))).toBeNull();
    expect(button(zh.bank.quiz.again)).toBeTruthy(); // always offered
  });

  it('the line of a short quiz stands above nine questions and not above ten', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('learning', 9));
    const view = renderPage();
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(screen.getByText(zh.study.position(1, 9))).toBeTruthy();
    expect(document.querySelector('.bank-quiz__few')?.textContent).toBe(zh.bank.quiz.few(9));
    view.unmount();

    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('learning', 10));
    renderPage();
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(screen.getByText(zh.study.position(1, 10))).toBeTruthy();
    expect(document.querySelector('.bank-quiz__few')).toBeNull();
  });

  // ---- the buttons of the wrong words (endpoint 132) --------------------------------------------------
  it('a wrong word of the learning set: one tap posts an `again` for it at once, the row then says it is recorded; the other rows keep their button', async () => {
    await finish(quizOf('learning', 10), [4, 7]);
    let resolve!: (res: BankStudyGrade) => void;
    vi.mocked(gradeBankStudy).mockImplementationOnce(() => new Promise<BankStudyGrade>((r) => (resolve = r)));
    const send = within(row(4)).getByRole('button', { name: zh.bank.quiz.toAgain }) as HTMLButtonElement;
    // a double tap, both halves before the page could draw the button as busy: one request
    act(() => {
      send.click();
      send.click();
    });
    expect(gradeBankStudy).toHaveBeenCalledTimes(1);
    const [id, body] = vi.mocked(gradeBankStudy).mock.calls[0]!;
    expect(id).toBe(4);
    expect(Object.keys(body).sort()).toEqual(['client_event_id', 'grade']); // no elapsed time: the card was never shown
    expect(body.grade).toBe('again');
    expect(body.client_event_id).toMatch(/^[0-9a-f-]{36}$/);
    expect(send.disabled).toBe(true); // in flight
    expect(send.getAttribute('aria-busy')).toBe('true');
    fireEvent.click(send);
    expect(gradeBankStudy).toHaveBeenCalledTimes(1);
    resolve(graded(4));
    await within(row(4)).findByText(zh.bank.quiz.doneAgain);
    expect(within(row(4)).queryByRole('button')).toBeNull();
    expect(within(row(7)).getByRole('button', { name: zh.bank.quiz.toAgain })).toBeTruthy();
    expect(invalidateTodayBadge).not.toHaveBeenCalled(); // a grade outside today's list
    expect(screen.queryByRole('link', { name: new RegExp(zh.bank.tabs.learning) })).toBeNull(); // the learning result needs no other way to its deck
    expect(toasts()).toEqual([]);
  });

  it('a failed request toasts and leaves the button; the retry sends the same client_event_id, so a lost answer cannot record a second lapse', async () => {
    await finish(quizOf('learning', 10), [4, 7]);
    vi.mocked(gradeBankStudy)
      .mockRejectedValueOnce(new ApiError('network', 0, '')) // perhaps recorded, the answer lost
      .mockRejectedValueOnce(new ApiError('internal_error', 500, ''))
      .mockResolvedValueOnce(graded(4, { duplicate: true }));
    const send = () => within(row(4)).getByRole('button', { name: zh.bank.quiz.toAgain }) as HTMLButtonElement;
    fireEvent.click(send());
    await waitFor(() => expect(toasts()).toEqual([zh.errors.network]));
    expect(send().disabled).toBe(false); // the button stays
    expect(within(row(4)).queryByText(zh.bank.quiz.doneAgain)).toBeNull();
    fireEvent.click(send());
    await waitFor(() => expect(toasts()).toHaveLength(2));
    expect(send().disabled).toBe(false);
    fireEvent.click(send());
    await within(row(4)).findByText(zh.bank.quiz.doneAgain);
    const ids = vi.mocked(gradeBankStudy).mock.calls.map(([, body]) => body.client_event_id);
    expect(ids).toHaveLength(3);
    expect(new Set(ids).size).toBe(1);
    // another row has its own id
    fireEvent.click(within(row(7)).getByRole('button', { name: zh.bank.quiz.toAgain }));
    await within(row(7)).findByText(zh.bank.quiz.doneAgain);
    expect(vi.mocked(gradeBankStudy).mock.calls[3]![1].client_event_id).not.toBe(ids[0]);
    expect(gradeCalls()).toEqual([[4, 'again'], [4, 'again'], [4, 'again'], [7, 'again']]);
  });

  it('409 invalid_transition: the word has left the set — the row says so in the words of the set, without a button and without a toast', async () => {
    for (const state of ['learning', 'known'] as const) {
      const view = await finish(quizOf(state, 10), [3]);
      vi.mocked(gradeBankStudy).mockRejectedValueOnce(new ApiError('invalid_transition', 409, '', { reason: 'not_in_deck' }));
      fireEvent.click(within(row(3)).getByRole('button'));
      await within(row(3)).findByText(zh.bank.quiz.gone[state]);
      expect(within(row(3)).queryByRole('button')).toBeNull();
      expect(toasts()).toEqual([]);
      expect(screen.queryByRole('link', { name: new RegExp(zh.bank.tabs.learning) })).toBeNull(); // nothing was sent back
      view.unmount();
    }
  });

  it('a grade that went to the daily list (via today) makes the shell check the today dot again — also when the page is gone by then', async () => {
    const view = await finish(quizOf('learning', 10), [4, 7]);
    vi.mocked(gradeBankStudy).mockResolvedValueOnce(graded(4, { via: 'today' }));
    fireEvent.click(within(row(4)).getByRole('button'));
    await within(row(4)).findByText(zh.bank.quiz.doneAgain);
    expect(invalidateTodayBadge).toHaveBeenCalledTimes(1);

    let resolve!: (res: BankStudyGrade) => void;
    vi.mocked(gradeBankStudy).mockImplementationOnce(() => new Promise<BankStudyGrade>((r) => (resolve = r)));
    fireEvent.click(within(row(7)).getByRole('button'));
    view.unmount();
    resolve(graded(7, { via: 'today' }));
    await waitFor(() => expect(invalidateTodayBadge).toHaveBeenCalledTimes(2));
  });

  it('a tap on a row button right after the result came on screen is dropped: the double tap on the last button cannot send a word back', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('known', 2));
    renderPage('/bank/quiz?state=known');
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    answer(1);
    answer(1); // the result is on screen, the lock armed
    fireEvent.click(within(row(1)).getByRole('button', { name: zh.bank.quiz.toLearning }));
    fireEvent.click(button(zh.bank.quiz.again));
    expect(gradeBankStudy).not.toHaveBeenCalled();
    expect(getBankQuiz).toHaveBeenCalledTimes(1);
    expect(word()).toBe(zh.bank.quiz.result(0, 2));
    settle();
    fireEvent.click(within(row(1)).getByRole('button', { name: zh.bank.quiz.toLearning }));
    expect(gradeCalls()).toEqual([[1, 'again']]);
  });

  it('a tap on the exit link of the result right after it came on screen is dropped: the double tap on the last button cannot leave a result nobody read', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('learning', 2));
    renderPage('/bank/quiz?state=learning');
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    answer(1);
    answer(1); // the result is on screen, the lock armed
    const here = '/bank/quiz?state=learning|null';
    const exit = () => link(zh.bank.study.backToBank)[1]!; // the result's, beside the button for another quiz; [0] is the head's
    expect(exit().className).toContain('btn');
    fireEvent.click(exit());
    expect(screen.getByTestId('location').textContent).toBe(here);
    vi.advanceTimersByTime(TAP_LOCK_MS - 1);
    fireEvent.click(exit());
    expect(screen.getByTestId('location').textContent).toBe(here);
    expect(word()).toBe(zh.bank.quiz.result(0, 2)); // the result is still there
    vi.advanceTimersByTime(2);
    fireEvent.click(exit());
    expect(screen.getByTestId('location').textContent).toBe('/bank|null');
  });

  it('a wrong word of the known set: the button moves it into study, the row says so, and the result then links to the free review of the learning set', async () => {
    await finish(quizOf('known', 10), [2, 6], { pathname: '/bank/quiz', search: '?state=known', state: { from: 'study', back: { from: 'today' } } });
    expect(screen.getByText(zh.bank.quiz.hint.known)).toBeTruthy();
    const toLearning = () => screen.queryByRole('link', { name: `${zh.bank.study.title} · ${zh.bank.tabs.learning}` });
    expect(toLearning()).toBeNull(); // nothing was sent back yet
    expect(link(zh.bank.quiz.backToStudy).map((a) => a.getAttribute('href'))).toEqual(['/bank/study?state=known', '/bank/study?state=known']);
    fireEvent.click(within(row(6)).getByRole('button', { name: zh.bank.quiz.toLearning }));
    await within(row(6)).findByText(zh.bank.study.toLearning);
    expect(gradeCalls()).toEqual([[6, 'again']]);
    expect(within(row(2)).getByRole('button', { name: zh.bank.quiz.toLearning })).toBeTruthy();
    expect(toLearning()?.getAttribute('href')).toBe('/bank/study?state=learning');
    // it comes after the exit, so the two actions that were there keep their places when it appears
    expect(Array.from(document.querySelectorAll('.bank-quiz__actions > *')).map((el) => el.textContent)).toEqual([
      zh.bank.quiz.again,
      zh.bank.quiz.backToStudy,
      `${zh.bank.study.title} · ${zh.bank.tabs.learning}`,
    ]);
    // … and that link hands back the state the free review was entered with
    vi.mocked(getBankStudyDeck).mockImplementation(async (state: BankStudyState) => deckOf(state, [1]));
    fireEvent.click(toLearning()!);
    expect(screen.getByTestId('location').textContent).toBe('/bank/study?state=learning|{"from":"today"}');
  });

  // ---- another quiz, leaving ---------------------------------------------------------------------------
  it('another quiz asks the endpoint again and starts from the first question: nothing answered, nothing sent, new rows', async () => {
    await finish(quizOf('learning', 10), [1, 2]);
    fireEvent.click(within(row(1)).getByRole('button'));
    await within(row(1)).findByText(zh.bank.quiz.doneAgain);
    const firstId = vi.mocked(gradeBankStudy).mock.calls[0]![1].client_event_id;
    // a request of the old result still on its way when the next quiz is asked for
    let fail!: (e: unknown) => void;
    vi.mocked(gradeBankStudy).mockImplementationOnce(() => new Promise<BankStudyGrade>((_, reject) => (fail = reject)));
    fireEvent.click(within(row(2)).getByRole('button'));

    let resolve!: (quiz: BankQuiz) => void;
    vi.mocked(getBankQuiz).mockImplementation(() => new Promise<BankQuiz>((r) => (resolve = r)));
    fireEvent.click(button(zh.bank.quiz.again));
    await act(async () => fail(new ApiError('network', 0, '')));
    expect(toasts()).toEqual([zh.errors.network]); // the tap was taken: its failure is told although the quiz with the row is gone
    expect(getBankQuiz).toHaveBeenCalledTimes(2);
    expect(vi.mocked(getBankQuiz).mock.calls[1]?.[0]).toBe('learning');
    expect(screen.queryByRole('heading')).toBeNull(); // the skeleton, with the exit
    expect(link(zh.bank.study.backToBank)).toHaveLength(1);
    resolve(quizOf('learning', [1, 21, 22])); // word 1 once more
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(screen.getByText(zh.study.position(1, 3))).toBeTruthy();
    expect(options().map((b) => b.disabled)).toEqual([false, false, false, false]);
    expect(verdict()).toBe('');
    answer(1);
    answer(0);
    answer(0);
    expect(word()).toBe(zh.bank.quiz.result(2, 3));
    // the row of word 1 is a new row: its button is back, and a tap sends a new event
    settle();
    fireEvent.click(within(row(1)).getByRole('button', { name: zh.bank.quiz.toAgain }));
    await within(row(1)).findByText(zh.bank.quiz.doneAgain);
    expect(vi.mocked(gradeBankStudy).mock.calls.map(([id]) => id)).toEqual([1, 2, 1]);
    expect(vi.mocked(gradeBankStudy).mock.calls[2]![1].client_event_id).not.toBe(firstId);
  });

  it('a double tap on the button for another quiz cannot answer its first question: the tap lock is the page\'s and outlives the quiz', async () => {
    await finish(quizOf('learning', 10)); // all right, the lock of the last question run out
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('learning', [21, 22, 23]));
    fireEvent.click(button(zh.bank.quiz.again));
    await screen.findByRole('heading', { level: 1, name: 'w21' }); // the answer is there before the second half of the double tap
    expect(getBankQuiz).toHaveBeenCalledTimes(2);
    fireEvent.click(options()[1]!); // lands where the button was
    expect(verdict()).toBe('');
    expect(options().map((b) => b.disabled)).toEqual([false, false, false, false]);
    vi.advanceTimersByTime(TAP_LOCK_MS - 1);
    fireEvent.click(options()[1]!);
    expect(verdict()).toBe('');
    vi.advanceTimersByTime(2);
    fireEvent.click(options()[1]!);
    expect(verdict()).toBe(zh.bank.quiz.wrong);
  });

  it('leaving in the middle asks nothing, sends nothing and keeps nothing', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('learning', 10));
    renderPage('/bank/quiz?state=learning');
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    answer(1);
    answer(0);
    settle();
    fireEvent.click(options()[2]!); // the third question answered, its feedback on screen
    expect(link(zh.bank.study.backToBank)).toHaveLength(1);
    fireEvent.click(link(zh.bank.study.backToBank)[0]!);
    expect(screen.getByTestId('location').textContent).toBe('/bank|null');
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(gradeBankStudy).not.toHaveBeenCalled();
    expect(getBankQuiz).toHaveBeenCalledTimes(1);
    expect(window.localStorage.length).toBe(0);
    expect(toasts()).toEqual([]);
  });

  // ---- where the page leads back to --------------------------------------------------------------------
  it('entered from the bank (or by URL) every exit leads to the bank; entered from the free review they lead back to that deck with the state it was entered with', async () => {
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('known', 1));
    const view = renderPage({ pathname: '/bank/quiz', search: '?state=known', state: { from: 'bank' } });
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(link(zh.bank.study.backToBank).map((a) => a.getAttribute('href'))).toEqual(['/bank']);
    expect(link(zh.bank.quiz.backToStudy)).toHaveLength(0);
    view.unmount();

    renderPage({ pathname: '/bank/quiz', search: '?state=known', state: { from: 'study', back: { from: 'today' } } });
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(link(zh.bank.study.backToBank)).toHaveLength(0);
    expect(link(zh.bank.quiz.backToStudy).map((a) => a.getAttribute('href'))).toEqual(['/bank/study?state=known']);
    answer(0);
    expect(link(zh.bank.quiz.backToStudy)).toHaveLength(2); // the head's and the result's
    vi.mocked(getBankStudyDeck).mockImplementation(async (state: BankStudyState) => deckOf(state, [1]));
    settle(); // the result's exit is under the tap lock of the last button
    fireEvent.click(link(zh.bank.quiz.backToStudy)[1]!);
    expect(screen.getByTestId('location').textContent).toBe('/bank/study?state=known|{"from":"today"}');
  });

  it('the round trip: today → the free review → its spot-check entry → the quiz → back, and the exit of the free review still leads to today', async () => {
    vi.mocked(getBankStudyDeck).mockImplementation(async (state: BankStudyState) => (state === 'known' ? deckOf(state, [1, 2, 3]) : deckOf(state, [])));
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('known', 2));
    renderPage({ pathname: '/bank/study', search: '?state=known', state: { from: 'today' } });
    const entry = await screen.findByRole('link', { name: zh.bank.quiz.entry });
    expect(entry.getAttribute('href')).toBe('/bank/quiz?state=known');
    expect(entry.className).toBe('btn btn--secondary btn--md btn--block');
    // under the start button, inside the start card
    expect(entry.previousElementSibling).toBe(button(zh.bank.study.start));
    expect(link(zh.common.backToToday).map((a) => a.getAttribute('href'))).toEqual(['/today']);
    fireEvent.click(entry);
    expect(screen.getByTestId('location').textContent).toBe('/bank/quiz?state=known|{"from":"study","back":{"from":"today"}}');
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    expect(vi.mocked(getBankQuiz).mock.calls.map((c) => c[0])).toEqual(['known']);
    fireEvent.click(link(zh.bank.quiz.backToStudy)[0]!);
    expect(screen.getByTestId('location').textContent).toBe('/bank/study?state=known|{"from":"today"}');
    await screen.findByRole('link', { name: zh.bank.quiz.entry });
    expect(link(zh.common.backToToday).map((a) => a.getAttribute('href'))).toEqual(['/today']);
    expect(link(zh.bank.study.backToBank)).toHaveLength(0);

    // the other deck is empty: its empty state has no entry
    fireEvent.click(screen.getAllByRole('tab')[0]!);
    expect(screen.getByText(zh.bank.study.empty.learning)).toBeTruthy();
    expect(screen.queryByRole('link', { name: zh.bank.quiz.entry })).toBeNull();
  });

  it('the entry of the free review, entered from the bank: the quiz leads back to the free review, whose exit still leads to the bank', async () => {
    vi.mocked(getBankStudyDeck).mockImplementation(async (state: BankStudyState) => deckOf(state, [1, 2, 3]));
    vi.mocked(getBankQuiz).mockResolvedValue(quizOf('learning', 2));
    renderPage('/bank/study');
    fireEvent.click(await screen.findByRole('link', { name: zh.bank.quiz.entry }));
    expect(screen.getByTestId('location').textContent).toBe('/bank/quiz?state=learning|{"from":"study","back":null}');
    await screen.findByRole('heading', { level: 1, name: 'w1' });
    fireEvent.click(link(zh.bank.quiz.backToStudy)[0]!);
    expect(screen.getByTestId('location').textContent).toBe('/bank/study?state=learning|null');
    await screen.findByRole('link', { name: zh.bank.quiz.entry });
    expect(link(zh.bank.study.backToBank).map((a) => a.getAttribute('href'))).toEqual(['/bank']);
  });
});

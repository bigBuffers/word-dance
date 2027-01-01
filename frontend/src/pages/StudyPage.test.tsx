// StudyPage render tests (FRONTEND §5.1.3 / §5.1.6):
//  * a grade event left over from a previous load whose re-post fails transiently re-enters the backoff loop
//    (it is not parked forever);
//  * undo of a mastered grade keeps the server's restored `mine`, so the re-opened card previews as before;
//  * undo while the master grade is still unacknowledged cancels the event locally (no server restore, no retry);
//  * a double tap on a screen card's verdict button grades one card; keys stay unlocked;
//  * both StudyCard sites (live card, read-only replay) get `onlyStages={settings.stages}` (PLAN §6 S4): header chips =
//    my target stages plus the word's lowest stage;
//  * both sites get `imageWord={settings.image_word}` (docs/MEMORY_CARDS_DESIGN.md §3.7): off → a memory card's picture is
//    asked for without its word layer, and its hook is the mnemonic line;
//  * the session-end card shows the load line (§5.1.7) above its buttons while it offers more: read again each time the card
//    appears, the group counted from the words still waiting now, no button changed; the card's first appearance waits for
//    the read (LOAD_SETTLE_MS at most), so the line comes with the buttons; no group is offered once a request added nothing.
import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/api/client';
import type { GradeResponse, ImageMeta, StudyItem, TodayCounts, TodayResponse, UserWord } from '@/api/types';
import { ToastProvider } from '@/components/ui/Toast';
import { LOAD_SETTLE_MS } from '@/hooks/useBankLoad';
import { TAP_LOCK_MS } from '@/hooks/useTapLock';
import { studyCheers } from '@/i18n/studyCheers';
import { zh } from '@/i18n/zh';

vi.mock('@/api/endpoints', () => ({
  getToday: vi.fn(),
  getBatch: vi.fn(),
  gradeItem: vi.fn(),
  markWord: vi.fn(),
  completeToday: vi.fn(),
  buildToday: vi.fn(),
  getWordContent: vi.fn(),
  requestMore: vi.fn(),
  requestWordContent: vi.fn(),
  getBank: vi.fn(),
}));
const h = vi.hoisted(() => ({ settings: { timezone: 'UTC', auto_pronounce: false, accent: 'en-US', zh_examples: 'tap', dance_mode: 'full', image_word: true, show_images: false, stages: ['xs', 'cet6'] } }));
vi.mock('@/auth/AuthContext', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/auth/AuthContext')>();
  const fake = { user: { id: 1 }, settings: h.settings };
  return { ...actual, useAuth: () => fake, useOptionalAuth: () => fake };
});
vi.mock('@/components/layout/AppLayout', () => ({ setTodayUngraded: () => undefined }));

import { completeToday, getBank, gradeItem, getToday, markWord, requestMore } from '@/api/endpoints';
import StudyPage, { PENDING_GRADES_KEY } from './StudyPage';

const T0 = '2026-10-28T08:00:00.000Z';
const image: ImageMeta = { id: null, url: '/media/card/1.svg', kind: 'card', provider: 'card_svg', mime: 'image/svg+xml', width: 800, height: 500, alt_zh: null, attribution: null, dancing: false, word_layer: false, hook_zh: null, note_zh: null };
const counts: TodayCounts = { total: 2, done: 0, review: 0, review_done: 0, new: 2, new_done: 0, screen: 0, screen_done: 0, extra: 0, extra_done: 0, pending_content: 0, deferred_reviews: 0 };

function mine(id: number, over: Partial<UserWord> = {}): UserWord {
  return {
    id: 100 + id,
    word_id: 100 + id,
    state: 'new',
    origin: 'browse',
    priority: 50,
    note: null,
    input_text: null,
    needs_attention: false,
    attention_msg: null,
    suggested_word: null,
    srs: { ease: 2.5, interval_days: 0, step: 0, repetitions: 0, lapses: 0, consecutive_good: 0, due_at: null, last_graded_at: null, mastery_suggested: false },
    times_pushed: 1,
    times_added: 1,
    added_at: T0,
    first_added_at: T0,
    mastered_at: null,
    ...over,
  };
}

function item(id: number, over: Partial<StudyItem> = {}): StudyItem {
  return {
    item_id: id,
    kind: 'new',
    position: id,
    result: null,
    skip_count: 0,
    requeue_at: null,
    word: {
      id: 100 + id,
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
      my_state: 'new',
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
    ...over,
  };
}

function today(items: StudyItem[]): TodayResponse {
  return {
    status: 'published',
    local_date: '2026-10-28',
    push_time: '08:00',
    next_push_at: null,
    can_build_now: false,
    streak_days: 1,
    goal_met: false,
    added: null,
    previous_open_batch: null,
    suggestions_open: 0,
    batch: {
      id: 7,
      local_date: '2026-10-28',
      timezone: 'UTC',
      status: 'published',
      trigger: 'scheduler',
      gradable: true,
      counts: { ...counts, total: items.length, new: items.length },
      items,
      assigned_item_ids: [], extra_rounds: 0,
      can_request_more: false,
      built_at: T0,
      published_at: T0,
      completed_at: null,
    },
  } as TodayResponse;
}

const graded = (id: number, result: string, over: Partial<GradeResponse> = {}): GradeResponse => ({
  item: { item_id: id, result, skip_count: 0, requeue_at: null },
  mine: null,
  next_due_zh: zh.study.nextDue.tomorrow,
  mastery_suggested: false,
  today: counts,
  duplicate: false,
  study_item: null,
  ...over,
});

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

function renderStudy() {
  return render(
    <MemoryRouter initialEntries={['/study']}>
      <ToastProvider>
        <StudyPage />
      </ToastProvider>
    </MemoryRouter>,
  );
}

describe('StudyPage', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] });
    vi.setSystemTime(new Date(T0));
    window.localStorage.clear();
    vi.mocked(completeToday).mockResolvedValue({ summary: { local_date: '2026-10-28', review: 0, new: 1, extra: 0, screen: 0, again: 0, hard: 0, good: 1, mastered: 0, known: 0, unfamiliar: 0, study_minutes: 1, streak_days: 1, goal_met: true, next_push_at: null, can_request_more: false } } as never);
  });
  afterEach(() => {
    vi.useRealTimers();
    window.localStorage.clear();
  });

  it('a stored grade whose re-post fails transiently is retried with backoff instead of parking the card forever', async () => {
    const created = new Date(Date.parse(T0) - 60_000).toISOString();
    window.localStorage.setItem(PENDING_GRADES_KEY, JSON.stringify({ batchId: 7, events: [{ client_event_id: 'ev-stuck', item_id: 1, grade: 'good', elapsed_ms: 1500, created_at: created, attempts: 0, next_attempt_at: created }] }));
    vi.mocked(getToday).mockResolvedValue(today([item(1)]));
    vi.mocked(gradeItem)
      .mockRejectedValueOnce(new ApiError('internal_error', 503, ''))
      .mockImplementation(async (id: number) => graded(id, 'good'));
    renderStudy();

    await vi.waitFor(() => expect(gradeItem).toHaveBeenCalledTimes(1)); // the flush
    await vi.waitFor(() => expect(screen.getByText(zh.study.waiting(1, 10))).toBeTruthy()); // card parked while the grade is unacknowledged
    const stored = JSON.parse(window.localStorage.getItem(PENDING_GRADES_KEY) ?? 'null') as { events: { attempts: number }[] };
    expect(stored.events[0]?.attempts).toBe(1); // the failed flush counts as an attempt → eligible for the retry loop

    await advance(2_000); // first backoff step is 1 s
    await vi.waitFor(() => expect(gradeItem).toHaveBeenCalledTimes(2));
    await advance(2_000);
    expect(window.localStorage.getItem(PENDING_GRADES_KEY)).toBeNull();
    expect(screen.queryByText(zh.study.waiting(1, 10))).toBeNull();
    await vi.waitFor(() => expect(completeToday).toHaveBeenCalledTimes(1));
  });

  it.each(['ready', 'pending'])('undoing the last mastered word removes the streak and reopens the session with a %s summary', async (status) => {
    let release!: () => void;
    const barrier = new Promise<void>((resolve) => { release = resolve; });
    if (status === 'pending') {
      const complete = vi.mocked(completeToday).getMockImplementation()!;
      vi.mocked(completeToday).mockImplementationOnce(() => barrier.then(() => complete()));
    }
    vi.mocked(getToday).mockResolvedValue(today([item(1), item(2), item(3)]));
    vi.mocked(gradeItem).mockImplementation(async (id, body) => graded(id, body.grade));
    vi.mocked(markWord).mockResolvedValue({ word_id: 103, state: 'new', mine: mine(3), status: 'restored' });
    renderStudy();
    for (const id of [1, 2, 3]) {
      await vi.waitFor(() => screen.getByRole('group', { name: 'w' + id }));
      fireEvent.keyDown(window, { key: ' ' });
      fireEvent.keyDown(window, { key: id === 3 ? '4' : '3' });
      await flush();
    }
    fireEvent.click(within(screen.getByRole('alertdialog')).getByRole('button', { name: zh.study.master }));
    await vi.waitFor(() => expect(completeToday).toHaveBeenCalledTimes(1));
    if (status === 'ready') await vi.waitFor(() => screen.getByText(zh.study.summary.title));
    expect(screen.getByText(studyCheers.streak(3))).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await vi.waitFor(() => screen.getByRole('group', { name: 'w3' }));
    await act(async () => release());
    expect(screen.getByRole('group', { name: 'w3' })).toBeTruthy();
    expect(screen.queryByText(zh.study.summary.title)).toBeNull();
    expect(screen.queryByText(studyCheers.streak(3))).toBeNull();
  });

  it('undo of a mastered grade keeps the restored `mine` so the re-opened card previews like a new card again', async () => {
    const [w1, w2] = [item(1), item(2)];
    vi.mocked(getToday).mockResolvedValue(today([w1, w2]));
    vi.mocked(gradeItem).mockImplementation(async (id: number, body) =>
      body.grade === 'master'
        ? graded(id, 'master', { next_due_zh: zh.study.nextDue.mastered, mine: mine(id, { state: 'mastered', mastered_at: T0, srs: { ...mine(id).srs, due_at: null } }) })
        : graded(id, 'good'),
    );
    vi.mocked(markWord).mockResolvedValue({ word_id: 101, state: 'new', mine: mine(1), status: 'restored' });
    renderStudy();

    await vi.waitFor(() => screen.getByRole('group', { name: 'w1' }));
    fireEvent.click(button(zh.study.reveal));
    fireEvent.click(button(zh.study.master)); // not suggested → confirm dialog
    const dialog = document.querySelector('dialog.confirm') as HTMLElement;
    fireEvent.click(within(dialog).getByRole('button', { name: zh.study.master }));
    await vi.waitFor(() => expect(gradeItem).toHaveBeenCalledWith(1, expect.objectContaining({ grade: 'master' })));
    await flush();
    await vi.waitFor(() => screen.getByRole('group', { name: 'w2' }));

    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await vi.waitFor(() => expect(markWord).toHaveBeenCalledWith(101, { action: 'restore', context: 'today' }));
    await vi.waitFor(() => screen.getByRole('group', { name: 'w1' })); // re-inserted at the cursor
    await vi.waitFor(() => screen.getByText(zh.study.restored));
    fireEvent.click(button(zh.study.reveal));
    expect(screen.queryByText(zh.study.lastMastered('').trim(), { exact: false })).toBeNull();
    const good = button(zh.study.good);
    expect(good.textContent).toContain(zh.study.nextDue.tenMin); // learning step of a new card
    expect(good.textContent).not.toContain(zh.study.nextDue.tomorrow); // what the stale mastered row would preview
  });

  it('undo while the master grade is still unacknowledged cancels the event locally: no server restore, no retry', async () => {
    const suggested = (id: number) => item(id, { kind: 'review', mine: mine(id, { state: 'learning', srs: { ease: 2.5, interval_days: 20, step: 0, repetitions: 5, lapses: 0, consecutive_good: 5, due_at: T0, last_graded_at: null, mastery_suggested: true } }) });
    vi.mocked(getToday).mockResolvedValue(today([suggested(1), suggested(2)]));
    vi.mocked(gradeItem)
      .mockRejectedValueOnce(new ApiError('network', 0, ''))
      .mockImplementation(async (id: number) => graded(id, 'master', { next_due_zh: zh.study.nextDue.mastered }));
    renderStudy();

    await vi.waitFor(() => screen.getByRole('group', { name: 'w1' }));
    fireEvent.click(button(zh.study.reveal));
    fireEvent.click(button(zh.study.master)); // suggested → immediate 8-s undo toast
    await vi.waitFor(() => screen.getByText(zh.study.mastered));
    await vi.waitFor(() => expect(gradeItem).toHaveBeenCalledTimes(1));
    await flush();

    fireEvent.click(screen.getByRole('button', { name: zh.common.undo }));
    await vi.waitFor(() => screen.getByText(zh.study.restored));
    expect(markWord).not.toHaveBeenCalled(); // nothing to restore server-side
    await vi.waitFor(() => screen.getByRole('group', { name: 'w1' })); // card re-opened at the cursor
    await advance(15_000); // past every backoff step: the cancelled event is never re-sent
    expect(gradeItem).toHaveBeenCalledTimes(1);
    expect(window.localStorage.getItem(PENDING_GRADES_KEY)).toBeNull();
    expect(screen.getByText(zh.history.completed(0, 2))).toBeTruthy();
  });

  it('a double tap on a screen card grades one card; taps work after the lock and keys are never locked', async () => {
    const screenItem = (id: number) => item(id, { kind: 'screen', mine: null });
    vi.mocked(getToday).mockResolvedValue(today([screenItem(1), screenItem(2), screenItem(3)]));
    vi.mocked(gradeItem).mockImplementation(async (id: number, body) => graded(id, String(body.grade), { next_due_zh: zh.study.nextDue.mastered }));
    renderStudy();

    await vi.waitFor(() => screen.getByRole('group', { name: 'w1' }));
    fireEvent.click(button(zh.study.known));
    expect(screen.queryByRole('group', { name: 'w2' })).not.toBeNull(); // advanced at once
    fireEvent.click(button(zh.study.known)); // w2's button, under the finger
    await flush();
    expect(vi.mocked(gradeItem).mock.calls.map((c) => c[0])).toEqual([1]);
    expect(screen.queryByRole('group', { name: 'w2' })).not.toBeNull();

    await advance(TAP_LOCK_MS + 50);
    fireEvent.click(button(zh.study.known));
    await flush();
    expect(vi.mocked(gradeItem).mock.calls.map((c) => c[0])).toEqual([1, 2]);
    fireEvent.keyDown(window, { key: '1' }); // keyboard right after a tap: intended rapid flow
    await flush();
    expect(vi.mocked(gradeItem).mock.calls.map((c) => c[0])).toEqual([1, 2, 3]);
  });

  it('passes my target stages to both StudyCard sites: the live card and the read-only replay narrow the header chips alike', async () => {
    const wide = item(1, { word: { ...item(1).word, stages: ['zk', 'gk', 'cet4', 'cet6'], stage_min: 2 } });
    const chipTexts = () => within(screen.getByRole('list', { name: zh.word.examTags })).getAllByRole('listitem').map((li) => li.textContent);
    const expected = [zh.stages.zk, zh.stages.cet6]; // settings.stages = ['xs', 'cet6'] + the lowest stage zk; gk / cet4 hidden

    // the live card of today's gradable batch
    const live = today([wide]);
    vi.mocked(getToday).mockResolvedValue(live);
    const session = renderStudy();
    await vi.waitFor(() => screen.getByRole('group', { name: 'w1' }));
    expect(chipTexts()).toEqual(expected);
    session.unmount();

    // the read-only replay of an older batch (`batch.gradable: false` → the other StudyCard site, back face)
    vi.mocked(getToday).mockResolvedValue({ ...live, batch: { ...live.batch!, gradable: false } });
    renderStudy();
    await vi.waitFor(() => screen.getByRole('group', { name: 'w1' }));
    expect(chipTexts()).toEqual(expected);
  });

  it('passes image_word to both StudyCard sites: off → a memory card is asked for without its word layer, its hook is the mnemonic line', async () => {
    const memoryCard: ImageMeta = { ...image, id: 8, url: '/media/images/ab/0123.svg', kind: 'svg', provider: 'claude_svg', alt_zh: 'SCENE-ZH', word_layer: true, hook_zh: 'HOOK-ZH', note_zh: 'NOTE-ZH' };
    const src = () => (screen.getByRole('img') as HTMLImageElement).getAttribute('src');
    const live = today([item(1, { image: memoryCard })]);
    h.settings.show_images = true;
    try {
      for (const [imageWord, expected] of [[false, '/media/images/ab/0123.svg?plain=1'], [true, '/media/images/ab/0123.svg']] as const) {
        h.settings.image_word = imageWord;
        // the live card of today's gradable batch, revealed
        vi.mocked(getToday).mockResolvedValue(live);
        const session = renderStudy();
        await vi.waitFor(() => screen.getByRole('group', { name: 'w1' }));
        expect(screen.queryByRole('img')).toBeNull(); // the front shows no picture
        fireEvent.click(button(zh.study.reveal));
        expect(src()).toBe(expected);
        expect(screen.getByText('HOOK-ZH')).toBeTruthy();
        session.unmount();

        // the read-only replay of an older batch (the other StudyCard site, back face)
        vi.mocked(getToday).mockResolvedValue({ ...live, batch: { ...live.batch!, gradable: false } });
        const replay = renderStudy();
        await vi.waitFor(() => screen.getByRole('group', { name: 'w1' }));
        expect(src()).toBe(expected);
        expect(screen.getByText('NOTE-ZH')).toBeTruthy();
        replay.unmount();
      }
    } finally {
      h.settings.show_images = false;
      h.settings.image_word = true;
    }
  });
});

describe('StudyPage: the load line of the session-end card (FRONTEND §5.1.7)', () => {
  const summaryOf = (canMore: boolean) => ({ summary: { local_date: '2026-10-28', review: 0, new: 1, extra: 0, screen: 0, again: 0, hard: 0, good: 1, mastered: 0, known: 0, unfamiliar: 0, study_minutes: 1, streak_days: 1, goal_met: true, next_push_at: null, can_request_more: canMore } });
  const bank = (pending: number, due: number) => ({ items: [], total: pending + due, page: 1, page_size: 1, counts: { new: pending, learning: due, mastered: 0, known: 0, removed: 0, attention: 0, due_today: due } });
  /** Grades the card on screen `good` with a final answer (keys are never tap-locked). */
  const gradeGood = async (name: string) => {
    await vi.waitFor(() => screen.getByRole('group', { name }));
    fireEvent.click(button(zh.study.reveal));
    fireEvent.keyDown(window, { key: '3' });
    await flush();
  };
  const line = () => document.querySelector('.summary__actions')?.previousElementSibling;

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] });
    vi.setSystemTime(new Date(T0));
    window.localStorage.clear();
    vi.mocked(getBank).mockReset();
    vi.mocked(gradeItem).mockImplementation(async (id: number) => graded(id, 'good', { mine: mine(id, { state: 'learning' }) }));
  });
  afterEach(() => {
    vi.useRealTimers();
    window.localStorage.clear();
  });

  it('sits right above the buttons, counts the group from the words that still wait, and leaves the buttons as they were', async () => {
    vi.mocked(getToday).mockResolvedValue(today([item(1), item(2)])); // both waiting words when the batch was loaded
    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    vi.mocked(getBank).mockResolvedValue(bank(5, 12) as never);
    renderStudy();
    await gradeGood('w1');
    expect(getBank).not.toHaveBeenCalled(); // asked for with the card, not before
    await gradeGood('w2');

    await vi.waitFor(() => expect(line()?.textContent).toBe(`${zh.load.counts(5, 12)} · ${zh.load.moreCost(5, 15, 35)}`)); // not 3: the two graded words wait no more
    expect(line()?.className).toBe('summary__meta muted');
    expect(vi.mocked(getBank).mock.calls[0]?.[0]).toEqual({ state: 'active', page_size: 1 });
    expect(screen.getByRole('button', { name: zh.today.moreNew }).className).toContain('btn--primary');
    expect(screen.getByRole('button', { name: zh.today.moreScreen }).className).toContain('btn--secondary');
  });

  it('says so when no waiting word can be added', async () => {
    vi.mocked(getToday).mockResolvedValue(today([item(1)]));
    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    vi.mocked(getBank).mockResolvedValue(bank(0, 902) as never);
    renderStudy();
    await gradeGood('w1');
    await vi.waitFor(() => expect(line()?.textContent).toBe(`${zh.load.counts(0, 902)} · ${zh.load.nothingToAdd}`));
  });

  it('is neither asked for nor shown on a card without the "more" buttons, and is absent when the read fails', async () => {
    vi.mocked(getToday).mockResolvedValue(today([item(1)]));
    vi.mocked(completeToday).mockResolvedValue(summaryOf(false) as never);
    const first = renderStudy();
    await gradeGood('w1');
    await vi.waitFor(() => screen.getByText(zh.study.summary.title));
    await flush();
    expect(getBank).not.toHaveBeenCalled();
    expect(line()?.className).not.toBe('summary__meta muted');
    first.unmount();

    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    vi.mocked(getBank).mockRejectedValue(new ApiError('internal_error', 503, ''));
    renderStudy();
    await gradeGood('w1');
    await vi.waitFor(() => expect(getBank).toHaveBeenCalledTimes(1));
    await flush();
    expect(screen.getByRole('button', { name: zh.today.moreNew })).toBeTruthy();
    expect(line()?.className).not.toBe('summary__meta muted');
  });

  it('is read again each time the card appears', async () => {
    const first = today([item(1)]);
    vi.mocked(getToday).mockResolvedValue(first);
    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    vi.mocked(getBank).mockResolvedValue(bank(12, 3) as never);
    renderStudy();
    await gradeGood('w1');
    await vi.waitFor(() => expect(line()?.textContent).toBe(`${zh.load.counts(12, 3)} · ${zh.load.moreCost(10, 30, 70)}`));

    // one more group: the session goes on with the appended word, and its end reads the bank again
    const more = today([item(1, { result: 'good', mine: mine(1, { state: 'learning' }) }), item(2, { kind: 'extra' })]);
    vi.mocked(requestMore).mockResolvedValue({ ...more, added: 1 });
    vi.mocked(getBank).mockResolvedValue(bank(11, 4) as never);
    fireEvent.click(screen.getByRole('button', { name: zh.today.moreNew }));
    await gradeGood('w2');
    await vi.waitFor(() => expect(line()?.textContent).toBe(`${zh.load.counts(11, 4)} · ${zh.load.moreCost(10, 30, 70)}`));
    expect(getBank).toHaveBeenCalledTimes(2);
    expect(vi.mocked(requestMore).mock.calls).toEqual([[{ source: 'new' }]]); // no count sent
  });

  it('offers no group once a "more new words" request added nothing, until a later one adds a word; "more screen words" does not count', async () => {
    const done = item(1, { result: 'good', mine: mine(1, { state: 'learning' }) });
    const offer = `${zh.load.counts(2, 3)} · ${zh.load.moreCost(2, 6, 14)}`;
    vi.mocked(getToday).mockResolvedValue(today([item(1)]));
    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    vi.mocked(getBank).mockResolvedValue(bank(2, 3) as never); // two waiting words that no group takes
    renderStudy();
    await gradeGood('w1');
    await vi.waitFor(() => expect(line()?.textContent).toBe(offer));

    vi.mocked(requestMore).mockResolvedValue({ ...today([done]), added: 0 });
    fireEvent.click(screen.getByRole('button', { name: zh.today.moreScreen }));
    await vi.waitFor(() => expect(completeToday).toHaveBeenCalledTimes(2)); // nothing came: the day is complete again, the card returns
    await vi.waitFor(() => expect(line()?.textContent).toBe(offer)); // no screen word left says nothing about the waiting words

    fireEvent.click(screen.getByRole('button', { name: zh.today.moreNew }));
    await vi.waitFor(() => expect(line()?.textContent).toBe(`${zh.load.counts(2, 3)} · ${zh.load.nothingToAdd}`));
    expect(screen.getAllByText(zh.today.nothingMore)).toHaveLength(2); // the toast as before
    expect(screen.getByRole('button', { name: zh.today.moreNew }).hasAttribute('disabled')).toBe(false); // display only

    vi.mocked(requestMore).mockResolvedValue({ ...today([done, item(2, { kind: 'extra' })]), added: 1 });
    fireEvent.click(screen.getByRole('button', { name: zh.today.moreNew }));
    await gradeGood('w2');
    await vi.waitFor(() => expect(line()?.textContent).toBe(offer));
  });

  it('offers a group again once more words wait than at the request that added nothing; screened words that do not wait change nothing', async () => {
    const done = item(1, { result: 'good', mine: mine(1, { state: 'learning' }) });
    const none = `${zh.load.counts(1, 3)} · ${zh.load.nothingToAdd}`;
    /** One more group of two screen words, each answered by `key`; resolves when the card that follows has read the bank. */
    const screenTwo = async (shown: StudyItem[], ids: [number, number], key: '1' | '2', reads: number) => {
      vi.mocked(requestMore).mockResolvedValue({ ...today([...shown, ...ids.map((id) => item(id, { kind: 'screen', mine: null }))]), added: 2 });
      fireEvent.click(screen.getByRole('button', { name: zh.today.moreScreen }));
      for (const id of ids) {
        await vi.waitFor(() => screen.getByRole('group', { name: `w${id}` }));
        fireEvent.keyDown(window, { key });
        await flush();
      }
      await vi.waitFor(() => expect(getBank).toHaveBeenCalledTimes(reads));
      await flush();
    };
    vi.mocked(getToday).mockResolvedValue(today([item(1)]));
    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    vi.mocked(getBank).mockResolvedValue(bank(1, 3) as never); // one waiting word that no group takes
    renderStudy();
    await gradeGood('w1');
    await vi.waitFor(() => expect(line()?.textContent).toBe(`${zh.load.counts(1, 3)} · ${zh.load.moreCost(1, 3, 7)}`));
    vi.mocked(requestMore).mockResolvedValue({ ...today([done]), added: 0 });
    fireEvent.click(screen.getByRole('button', { name: zh.today.moreNew }));
    await vi.waitFor(() => expect(line()?.textContent).toBe(none));

    // two screened words marked known: a group was added, but no more words wait than before
    vi.mocked(gradeItem).mockImplementation(async (id: number) => graded(id, 'known', { mine: mine(id, { state: 'known' }) }));
    await screenTwo([done], [2, 3], '1', 3);
    expect(line()?.textContent).toBe(none);

    // two more marked unfamiliar on a day without room for new words: no study row, they wait in the bank, and a group takes them
    const known = [2, 3].map((id) => item(id, { kind: 'screen', result: 'known', mine: mine(id, { state: 'known' }) }));
    vi.mocked(gradeItem).mockImplementation(async (id: number) => graded(id, 'unfamiliar', { mine: mine(id) }));
    vi.mocked(getBank).mockResolvedValue(bank(3, 3) as never);
    await screenTwo([done, ...known], [4, 5], '2', 4);
    expect(line()?.textContent).toBe(`${zh.load.counts(3, 3)} · ${zh.load.moreCost(3, 9, 21)}`);
  });

  it('remembers nothing of a request that added nothing while the load was unknown: the line of the next card offers its group', async () => {
    vi.mocked(getToday).mockResolvedValue(today([item(1)]));
    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    vi.mocked(getBank).mockRejectedValueOnce(new ApiError('internal_error', 503, '')).mockResolvedValue(bank(2, 3) as never);
    renderStudy();
    await gradeGood('w1');
    await vi.waitFor(() => screen.getByRole('button', { name: zh.today.moreNew })); // the card without the line: the read failed
    expect(line()?.className).not.toBe('summary__meta muted');

    vi.mocked(requestMore).mockResolvedValue({ ...today([item(1, { result: 'good', mine: mine(1, { state: 'learning' }) })]), added: 0 });
    fireEvent.click(screen.getByRole('button', { name: zh.today.moreNew }));
    // no count was known at that answer, so nothing says these two cannot be added: the offer stands, and a tap corrects it
    await vi.waitFor(() => expect(line()?.textContent).toBe(`${zh.load.counts(2, 3)} · ${zh.load.moreCost(2, 6, 14)}`));
  });
});

describe('StudyPage: the session-end card waits for its load line (FRONTEND §5.1.7)', () => {
  const summaryOf = (canMore: boolean) => ({ summary: { local_date: '2026-10-28', review: 0, new: 1, extra: 0, screen: 0, again: 0, hard: 0, good: 1, mastered: 0, known: 0, unfamiliar: 0, study_minutes: 1, streak_days: 1, goal_met: true, next_push_at: null, can_request_more: canMore } });
  const bank = (pending: number, due: number) => ({ items: [], total: pending + due, page: 1, page_size: 1, counts: { new: pending, learning: due, mastered: 0, known: 0, removed: 0, attention: 0, due_today: due } });
  /** A bank read the test answers by hand. */
  const heldRead = () => {
    let resolve!: (value: unknown) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise((res, rej) => {
      resolve = res;
      reject = rej;
    });
    vi.mocked(getBank).mockReturnValueOnce(promise as never);
    return { resolve, reject };
  };
  /** Grades the only open card `good` with a final answer and waits until the day was completed. */
  const finish = async (name: string, completions: number) => {
    await vi.waitFor(() => screen.getByRole('group', { name }));
    fireEvent.click(button(zh.study.reveal));
    fireEvent.keyDown(window, { key: '3' });
    await flush();
    await vi.waitFor(() => expect(completeToday).toHaveBeenCalledTimes(completions));
    await flush();
  };
  const title = () => screen.queryByText(zh.study.summary.title);
  const moreNew = () => screen.queryByRole('button', { name: zh.today.moreNew });
  const line = () => document.querySelector('.summary__actions')?.previousElementSibling;
  const placeholder = () => document.querySelector('.study-page__waiting[aria-busy="true"]');

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] });
    vi.setSystemTime(new Date(T0));
    window.localStorage.clear();
    vi.mocked(getBank).mockReset();
    vi.mocked(completeToday).mockReset();
    vi.mocked(gradeItem).mockImplementation(async (id: number) => graded(id, 'good', { mine: mine(id, { state: 'learning' }) }));
    vi.mocked(getToday).mockResolvedValue(today([item(1)]));
  });
  afterEach(() => {
    vi.useRealTimers();
    window.localStorage.clear();
  });

  it('neither the card nor a button is drawn before the read has answered; then the card comes with its line, and the exit works throughout', async () => {
    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    const read = heldRead();
    renderStudy();
    await finish('w1', 1);
    expect(getBank).toHaveBeenCalledTimes(1);
    expect(title()).toBeNull();
    expect(moreNew()).toBeNull();
    expect(document.querySelector('.summary__actions')).toBeNull();
    expect(placeholder()).not.toBeNull(); // what the page shows while it completes the day
    const exit = screen.getByRole('link', { name: zh.common.backToToday }); // one link: the head's, the card has its own
    expect(exit.closest('.study-page__head')).not.toBeNull();

    await act(async () => read.resolve(bank(5, 12)));
    expect(placeholder()).toBeNull();
    expect(title()).not.toBeNull();
    expect(moreNew()).not.toBeNull();
    expect(line()?.className).toBe('summary__meta muted');
    expect(line()?.textContent).toBe(`${zh.load.counts(5, 12)} · ${zh.load.moreCost(5, 15, 35)}`);
  });

  it('a failing read gives the card without the line', async () => {
    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    const read = heldRead();
    renderStudy();
    await finish('w1', 1);
    expect(title()).toBeNull();

    await act(async () => read.reject(new ApiError('internal_error', 503, '')));
    expect(title()).not.toBeNull();
    expect(moreNew()).not.toBeNull();
    expect(line()?.className).not.toBe('summary__meta muted');
  });

  it('a read that never answers holds the card back for LOAD_SETTLE_MS at most; its late answer adds the line', async () => {
    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    const read = heldRead();
    renderStudy();
    await finish('w1', 1);
    await advance(LOAD_SETTLE_MS / 2);
    expect(title()).toBeNull();

    await advance(LOAD_SETTLE_MS / 2);
    expect(title()).not.toBeNull();
    expect(moreNew()).not.toBeNull();
    expect(line()?.className).not.toBe('summary__meta muted');

    await act(async () => read.resolve(bank(0, 902)));
    expect(line()?.textContent).toBe(`${zh.load.counts(0, 902)} · ${zh.load.nothingToAdd}`);
  });

  it('a card without the "more" buttons does not wait: it is drawn when the day is completed, and no read is made', async () => {
    vi.mocked(completeToday).mockResolvedValue(summaryOf(false) as never);
    renderStudy();
    await finish('w1', 1);
    expect(title()).not.toBeNull();
    expect(placeholder()).toBeNull();
    expect(moreNew()).toBeNull();
    expect(getBank).not.toHaveBeenCalled();
  });

  it('only the first appearance waits: the next card is drawn at once with the numbers it had, then with the new ones', async () => {
    vi.mocked(completeToday).mockResolvedValue(summaryOf(true) as never);
    vi.mocked(getBank).mockResolvedValueOnce(bank(12, 3) as never);
    renderStudy();
    await finish('w1', 1);
    expect(line()?.textContent).toBe(`${zh.load.counts(12, 3)} · ${zh.load.moreCost(10, 30, 70)}`);

    const read = heldRead();
    vi.mocked(requestMore).mockResolvedValue({ ...today([item(1, { result: 'good', mine: mine(1, { state: 'learning' }) }), item(2, { kind: 'extra' })]), added: 1 });
    fireEvent.click(screen.getByRole('button', { name: zh.today.moreNew }));
    await finish('w2', 2);
    expect(getBank).toHaveBeenCalledTimes(2); // read again, still unanswered
    expect(title()).not.toBeNull();
    expect(line()?.textContent).toBe(`${zh.load.counts(12, 3)} · ${zh.load.moreCost(10, 30, 70)}`);

    await act(async () => read.resolve(bank(11, 4)));
    expect(line()?.textContent).toBe(`${zh.load.counts(11, 4)} · ${zh.load.moreCost(10, 30, 70)}`);
  });
});

describe('StudyPage word dance (FRONTEND §5.1.1, §6.5; element.animate stubbed)', () => {
  const spec = { version: 1 as const, letters: ['w', '1'], stress: 0, marks: { double: [] as [number, number][], silent: [] as number[] }, semantic: null, source: 'rule' as const };
  const danced = (id: number, over: Partial<StudyItem> = {}): StudyItem => {
    const it = item(id, over);
    it.word = { ...it.word, dance: spec };
    return it;
  };
  let animate: ReturnType<typeof vi.fn>;
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] });
    vi.setSystemTime(new Date(T0));
    window.localStorage.clear();
    animate = vi.fn(() => ({ finished: Promise.resolve(), cancel: () => undefined }));
    Object.defineProperty(Element.prototype, 'animate', { value: animate, configurable: true, writable: true });
  });
  afterEach(() => {
    delete (Element.prototype as unknown as { animate?: unknown }).animate;
    vi.useRealTimers();
    window.localStorage.clear();
  });

  it('a new card dances on show (autoplay) and shows the syllable chips; key P replays it', async () => {
    vi.mocked(getToday).mockResolvedValue(today([danced(1)]));
    const { container } = renderStudy();
    await vi.waitFor(() => expect(container.querySelector('.dword')).not.toBeNull());
    expect(within(screen.getByRole('list', { name: zh.word.syllables })).getAllByRole('listitem').map((c) => c.textContent)).toEqual(['w', '1']);
    const steps = animate.mock.calls.length;
    expect(steps).toBeGreaterThan(0); // the mount-time autoplay of the first exposure
    fireEvent.keyDown(window, { key: 'p' });
    await flush();
    expect(animate.mock.calls.length).toBe(2 * steps);
  });

  it('a review past its third repetition dances on show like a new card; a screen item dances too and key P replays it', async () => {
    vi.mocked(getToday).mockResolvedValue(today([danced(1, { kind: 'review', mine: mine(1, { state: 'learning', srs: { ...mine(1).srs, repetitions: 7, interval_days: 30 } }) })]));
    const first = renderStudy();
    await vi.waitFor(() => expect(first.container.querySelector('.dword')).not.toBeNull());
    expect(screen.getByRole('list', { name: zh.word.syllables })).toBeTruthy();
    const reviewSteps = animate.mock.calls.length;
    expect(reviewSteps).toBeGreaterThan(0); // no "first three reviews only" any more: every card dances when it shows
    first.unmount();
    animate.mockClear();

    vi.mocked(getToday).mockResolvedValue(today([danced(1, { kind: 'screen' })])); // the spec spells w1
    const second = renderStudy();
    await vi.waitFor(() => expect(second.container.querySelector('.dword')).not.toBeNull());
    expect(screen.getByRole('heading', { level: 2 }).textContent).toBe('w1');
    expect(within(screen.getByRole('list', { name: zh.word.syllables })).getAllByRole('listitem').map((c) => c.textContent)).toEqual(['w', '1']);
    const steps = animate.mock.calls.length;
    expect(steps).toBe(reviewSteps); // the same spelling + stress dance on a recommended word's first show
    fireEvent.keyDown(window, { key: 'p' });
    await flush();
    expect(animate.mock.calls.length).toBe(2 * steps);
  });
});

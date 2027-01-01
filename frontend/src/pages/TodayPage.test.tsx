// TodayPage (FRONTEND §5.3 / §5.9 / §5.10). Listen belongs on the progress or done card.
// Three main actions keep study, discovery and free review available. Discover opens a
// choice of extra new words, extra screening or manual stage selection.
// Existing batches render immediately. Without a batch the bank read distinguishes
// the empty bank from the scheduled push, subject to LOAD_SETTLE_MS.
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/api/client';
import type { BankCounts, BankResponse, ImageMeta, ItemKind, StudyItem, TodayCounts, TodayResponse, UserState } from '@/api/types';
import { ToastProvider } from '@/components/ui/Toast';
import { todayActions } from '@/i18n/todayActions';
import { zh } from '@/i18n/zh';

vi.mock('@/api/endpoints', () => ({
  getToday: vi.fn(), getBank: vi.fn(), buildToday: vi.fn(), requestMore: vi.fn(),
  companion: vi.fn().mockRejectedValue(new Error('Report unavailable')),
}));
const h = vi.hoisted(() => ({ settings: { push_time: '08:00', max_reviews: 60 } as { push_time: string; max_reviews?: number } }));
vi.mock('@/auth/AuthContext', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/auth/AuthContext')>();
  const fake = () => ({ user: { id: 1 }, settings: h.settings });
  return { ...actual, useAuth: fake, useOptionalAuth: fake };
});
vi.mock('@/components/layout/AppLayout', () => ({ setTodayUngraded: () => undefined, hasUngradedItems: () => false }));

import { buildToday, getBank, getToday, requestMore } from '@/api/endpoints';
import { LOAD_SETTLE_MS } from '@/hooks/useBankLoad';
import TodayPage from './TodayPage';

const T0 = '2026-11-12T00:00:00.000Z';
const image: ImageMeta = { id: null, url: '/media/card/1.svg', kind: 'card', provider: 'card_svg', mime: 'image/svg+xml', width: 800, height: 500, alt_zh: null, attribution: null, dancing: false, word_layer: false, hook_zh: null, note_zh: null };

let nextId = 0;
/**
 * `n` batch items of one kind as GET /api/today serialises them: `state` is the word's state in the bank now (null = not in it:
 * an unmarked screen item), `result` the item's final grade (null = not graded yet).
 */
function items(n: number, kind: ItemKind, state: UserState | null, result: string | null = null): StudyItem[] {
  return Array.from({ length: n }, (): StudyItem => {
    const id = (nextId += 1);
    return {
      item_id: id,
      kind,
      position: id,
      result,
      skip_count: 0,
      requeue_at: null,
      word: {
        id: 100 + id, lemma: `w${id}`, display: `w${id}`, kind: 'word', phonetic: null, translation_short: 'x', stages: ['cet4'], stage_min: 4, cet6_star: false,
        frq: null, collins: null, oxford: null, difficulty: null, is_public: true, is_valid_english: true, my_state: state, content_state: 'none', image_state: 'none',
        definition: null, translation: null, pos: null, forms: [], confusables: [], dance: null,
      },
      mine: state === null ? null : {
        id: 100 + id, word_id: 100 + id, state, origin: 'browse', priority: 50, note: null, input_text: null, needs_attention: false, attention_msg: null, suggested_word: null,
        srs: { ease: 2.5, interval_days: 0, step: 0, repetitions: 0, lapses: 0, consecutive_good: 0, due_at: null, last_graded_at: null, mastery_suggested: false },
        times_pushed: 1, times_added: 1, added_at: T0, first_added_at: T0, mastered_at: null,
      },
      content: null,
      content_state: 'none',
      content_deferred_until: null,
      image,
    };
  });
}

/** The counts GET /api/today reports for these items: per kind, graded ones included. */
function countsOf(list: StudyItem[]): TodayCounts {
  const of = (kind: ItemKind) => list.filter((it) => it.kind === kind);
  const graded = (rows: StudyItem[]) => rows.filter((it) => it.result !== null).length;
  return {
    total: list.length, done: graded(list), review: of('review').length, review_done: graded(of('review')), new: of('new').length, new_done: graded(of('new')),
    screen: of('screen').length, screen_done: graded(of('screen')), extra: of('extra').length, extra_done: graded(of('extra')), pending_content: 0, deferred_reviews: 0,
  };
}

function today(list: StudyItem[] | null, over: Partial<TodayResponse> = {}): TodayResponse {
  return {
    status: list ? 'published' : 'none',
    local_date: '2026-11-12',
    push_time: '08:00',
    next_push_at: null,
    can_build_now: true,
    streak_days: 2,
    goal_met: false,
    added: null,
    previous_open_batch: null,
    suggestions_open: 0,
    batch: list
      ? { id: 7, local_date: '2026-11-12', timezone: 'UTC', status: 'published', trigger: 'scheduler', gradable: true, counts: countsOf(list), items: list, assigned_item_ids: [], extra_rounds: 0, can_request_more: true, built_at: T0, published_at: T0, completed_at: null }
      : null,
    ...over,
  };
}

/** What the bank read answers: `total` active words and the live counts (all zero unless given). */
function bank(total = 3, counts: Partial<BankCounts> = {}): BankResponse {
  return { items: [], total, page: 1, page_size: 1, counts: { new: 0, learning: 0, mastered: 0, known: 0, removed: 0, attention: 0, due_today: 0, ...counts } };
}

async function renderToday(data: TodayResponse, bankTotal = 3, counts: Partial<BankCounts> = {}) {
  vi.mocked(getToday).mockResolvedValue(data);
  vi.mocked(getBank).mockResolvedValue(bank(bankTotal, counts));
  const view = render(
    <MemoryRouter initialEntries={['/today']}>
      <ToastProvider>
        <TodayPage />
      </ToastProvider>
    </MemoryRouter>,
  );
  await screen.findByText(zh.today.streak(2));
  return view;
}

const listenLink = () => screen.queryByRole('link', { name: zh.today.listen });

function discoverChoice(name: string) {
  fireEvent.click(screen.getByRole('button', { name: todayActions.discover }));
  const sheet = within(screen.getByRole('dialog', { name: todayActions.discover }));
  return sheet.getByRole('button', { name });
}

describe('TodayPage: the listen entry', () => {
  it('sits on the progress card while the batch is unfinished', async () => {
    await renderToday(today([...items(2, 'review', 'learning', 'good'), ...items(3, 'review', 'learning'), ...items(4, 'new', 'new'), ...items(3, 'screen', null)]));
    const cta = screen.getByRole('link', { name: zh.today.resume });
    const entry = listenLink();
    expect(entry?.getAttribute('href')).toBe('/listen');
    expect(entry?.classList.contains('btn--secondary')).toBe(true);
    expect(entry?.closest('.today__hero-body')).not.toBeNull();
    expect(cta.closest('.today__actions')).not.toBeNull();
    expect(cta.getAttribute('href')).toBe('/study');
  });

  it('is offered for extra words alone, and not for a batch of screen items only', async () => {
    const first = await renderToday(today(items(3, 'extra', 'learning')));
    expect(listenLink()).not.toBeNull();
    first.unmount();
    await renderToday(today(items(15, 'screen', null)));
    expect(screen.getByRole('link', { name: zh.today.start })).toBeTruthy();
    expect(listenLink()).toBeNull();
  });

  it('stays on the done card: words already studied can still be listened to', async () => {
    await renderToday(today([...items(5, 'review', 'learning', 'good'), ...items(4, 'new', 'learning', 'good')], { goal_met: true }));
    const card = screen.getByText(zh.today.done).closest('.today__done');
    expect(card).not.toBeNull();
    expect(listenLink()?.closest('.today__done')).toBe(card);
    expect(listenLink()?.className).toBe('btn btn--secondary btn--md');
    expect(screen.queryByRole('link', { name: zh.today.resume })).toBeNull(); // everything graded: nothing to resume
  });

  it('is not offered when every word of the day has left the bank — the playlist would be empty — and is back with one that returned', async () => {
    const gone = [
      ...items(2, 'review', 'mastered', 'master'), // graded so on the card
      ...items(1, 'new', 'mastered', 'good'), // marked so on its word page after the grade
      ...items(1, 'extra', 'removed', 'good'), // taken out of the bank after the grade
      ...items(1, 'screen', 'known', 'known'),
      ...items(1, 'screen', 'new', 'unfamiliar'), // in the bank, but with today's batch full it is studied from tomorrow: no `new` row today
    ];
    const first = await renderToday(today(gone, { goal_met: true }));
    expect(screen.getByText(zh.today.done)).toBeTruthy();
    expect(listenLink()).toBeNull();
    first.unmount();
    await renderToday(today([...gone, ...items(1, 'review', 'new', 'master')], { goal_met: true })); // graded so, then added again: the word's state decides, not the grade
    expect(listenLink()?.closest('.today__done')).not.toBeNull();
  });

  it('is absent before a batch exists', async () => {
    await renderToday(today(null));
    expect(screen.getByText(zh.today.notYet('08:00'))).toBeTruthy();
    expect(listenLink()).toBeNull();
  });
});

describe('TodayPage: the free-review links', () => {
  const links = () => screen.queryAllByRole('link', { name: zh.today.freeReview });

  it('one link in the actions row while the batch is unfinished, to the learning deck', async () => {
    await renderToday(today([...items(3, 'review', 'learning'), ...items(2, 'new', 'new')]));
    expect(links().map((a) => a.getAttribute('href'))).toEqual(['/bank/study?state=learning']);
    expect(links()[0]?.classList.contains('btn--secondary')).toBe(true);
    const discover = screen.getByRole('button', { name: todayActions.discover });
    const study = screen.getByRole('link', { name: zh.today.start });
    const row = study.closest('.today__actions')!;
    expect(Array.from(row.children)).toEqual([study, discover, links()[0]]);
    expect(discover.getAttribute('aria-haspopup')).toBe('dialog');
    expect(screen.queryByRole('button', { name: zh.today.moreNew })).toBeNull();
    fireEvent.click(discover);
    const sheet = within(screen.getByRole('dialog', { name: todayActions.discover }));
    expect(sheet.getByRole('button', { name: zh.today.moreNew })).toBeTruthy();
    expect(sheet.getByRole('button', { name: zh.today.moreScreen })).toBeTruthy();
    expect(sheet.getByRole('link', { name: todayActions.stage }).getAttribute('href')).toBe('/screen');
    expect(requestMore).not.toHaveBeenCalled();
  });

  it('keeps one independent review link on a completed day, even when nothing is left to listen to', async () => {
    const first = await renderToday(today(items(4, 'review', 'learning', 'good'), { goal_met: true }));
    const card = screen.getByText(zh.today.done).closest('.today__done');
    expect(links()).toHaveLength(1);
    expect(links()[0]?.closest('.today__actions')).not.toBeNull();
    expect(listenLink()?.closest('.today__done')).toBe(card);
    first.unmount();

    await renderToday(today(items(2, 'review', 'mastered', 'master'), { goal_met: true }));
    expect(listenLink()).toBeNull();
    expect(links()).toHaveLength(1);
    expect(links()[0]?.closest('.today__actions')).not.toBeNull();
    expect(links()[0]?.getAttribute('href')).toBe('/bank/study?state=learning');
  });

  it('before a batch exists: among the links while the bank holds a word, absent while it is empty', async () => {
    const first = await renderToday(today(null));
    const link = await screen.findByRole('link', { name: zh.today.freeReview }); // after the bank probe
    expect(link.getAttribute('href')).toBe('/bank/study?state=learning');
    expect(link.closest('.today__links')).not.toBeNull();
    expect(links()).toHaveLength(1);
    first.unmount();

    await renderToday(today(null), 0);
    await screen.findByText(zh.today.emptyBank);
    expect(links()).toHaveLength(0);
  });

  it('carries the router state `{ from: \'today\' }`, which the page turns into its exit', async () => {
    function Landed() {
      const location = useLocation();
      return <output data-testid="landed">{`${location.pathname}${location.search}|${JSON.stringify(location.state)}`}</output>;
    }
    vi.mocked(getToday).mockResolvedValue(today(items(2, 'review', 'learning')));
    vi.mocked(getBank).mockResolvedValue(bank());
    render(
      <MemoryRouter initialEntries={['/today']}>
        <ToastProvider>
          <Routes>
            <Route path="/today" element={<TodayPage />} />
            <Route path="/bank/study" element={<Landed />} />
          </Routes>
        </ToastProvider>
      </MemoryRouter>,
    );
    fireEvent.click(await screen.findByRole('link', { name: zh.today.freeReview }));
    expect(screen.getByTestId('landed').textContent).toBe('/bank/study?state=learning|{"from":"today"}');
  });
});

describe('TodayPage: the due line', () => {
  const dueLink = (n: number) => screen.queryByRole('link', { name: zh.load.dueLine(n, Math.max(1, Math.round((n * 5) / 60))) });

  it('one link in the hero while more is due than the list still holds: the live count, its minutes, the learning deck', async () => {
    await renderToday(today([...items(3, 'review', 'learning'), ...items(2, 'new', 'new')]), 3, { due_today: 902 });
    const link = screen.getByRole('link', { name: zh.load.dueLine(902, 75) });
    expect(link.getAttribute('href')).toBe('/bank/study?state=learning');
    expect(link.className).toBe('today__due');
    expect(link.closest('.today__hero-body')).not.toBeNull();
    expect(screen.getAllByRole('link', { name: zh.today.freeReview })).toHaveLength(1); // the link of the actions row stays
  });

  it('is hidden while every due word waits in the list, and shows with the first one outside it', async () => {
    const list = () => today([...items(3, 'review', 'learning'), ...items(1, 'review', 'learning', 'good')]);
    const first = await renderToday(list(), 3, { due_today: 3 });
    expect(dueLink(3)).toBeNull();
    first.unmount();
    await renderToday(list(), 3, { due_today: 4 });
    expect(dueLink(4)).not.toBeNull();
  });

  it('cards left in their 10-minute step count as held by the list; an ungraded extra outside the step does not', async () => {
    const inStep = items(2, 'new', 'learning').map((it) => ({ ...it, mine: { ...it.mine!, srs: { ...it.mine!.srs, step: 1 as const } } }));
    const first = await renderToday(today(inStep), 3, { due_today: 2 });
    expect(dueLink(2)).toBeNull();
    first.unmount();
    await renderToday(today(items(2, 'extra', 'learning')), 3, { due_today: 2 }); // assigned practice of words that are not due
    expect(dueLink(2)).not.toBeNull();
  });

  it('stays in the hero on a finished day, with the separate review action below', async () => {
    await renderToday(today(items(4, 'review', 'learning', 'good'), { goal_met: true }), 3, { due_today: 842 });
    expect(dueLink(842)?.closest('.today__hero')).not.toBeNull();
    expect(dueLink(842)?.textContent).toBe(zh.load.dueLine(842, 70));
    expect(screen.getByText(zh.today.done)).toBeTruthy();
    const review = screen.getByRole('link', { name: zh.today.freeReview });
    expect(review.closest('.today__actions')).not.toBeNull();
    expect(review.getAttribute('href')).toBe(dueLink(842)?.getAttribute('href'));
  });

  it('is absent when nothing is due, and the build-time snapshot of deferred reviews is no longer shown', async () => {
    const list = items(3, 'review', 'learning');
    const data = today(list);
    data.batch!.counts = { ...data.batch!.counts, deferred_reviews: 842 };
    const view = await renderToday(data);
    expect(view.container.querySelector('.today__due')).toBeNull();
    expect(view.container.textContent).not.toContain('842');
  });

  it('before a batch exists: shown between the card and the links only when more is due than a day\'s list holds', async () => {
    const first = await renderToday(today(null), 1008, { due_today: 902 });
    const link = screen.getByRole('link', { name: zh.load.dueLine(902, 75) });
    expect(link.previousElementSibling?.className).toBe('today__none card');
    expect(link.nextElementSibling?.className).toBe('today__links');
    first.unmount();

    const second = await renderToday(today(null), 80, { due_today: 61 }); // settings.max_reviews is 60
    expect(dueLink(61)).not.toBeNull();
    second.unmount();
    const third = await renderToday(today(null), 80, { due_today: 60 });
    expect(third.container.querySelector('.today__due')).toBeNull();
    third.unmount();
    const fourth = await renderToday(today(null), 0);
    await screen.findByText(zh.today.emptyBank);
    expect(fourth.container.querySelector('.today__due')).toBeNull();
  });

  it('before a batch exists and with settings that carry no cap, a day\'s list is taken as 60 words', async () => {
    h.settings = { push_time: '08:00' };
    try {
      const first = await renderToday(today(null), 80, { due_today: 61 });
      expect(dueLink(61)).not.toBeNull();
      first.unmount();
      const second = await renderToday(today(null), 80, { due_today: 60 });
      expect(second.container.querySelector('.today__due')).toBeNull();
    } finally {
      h.settings = { push_time: '08:00', max_reviews: 60 };
    }
  });

  it('carries the router state `{ from: \'today\' }` like the other links to the deck', async () => {
    function Landed() {
      const location = useLocation();
      return <output data-testid="landed">{`${location.pathname}${location.search}|${JSON.stringify(location.state)}`}</output>;
    }
    vi.mocked(getToday).mockResolvedValue(today(items(2, 'review', 'learning', 'good'), { goal_met: true }));
    vi.mocked(getBank).mockResolvedValue(bank(3, { due_today: 30 }));
    render(
      <MemoryRouter initialEntries={['/today']}>
        <ToastProvider>
          <Routes>
            <Route path="/today" element={<TodayPage />} />
            <Route path="/bank/study" element={<Landed />} />
          </Routes>
        </ToastProvider>
      </MemoryRouter>,
    );
    fireEvent.click(await screen.findByRole('link', { name: zh.load.dueLine(30, 3) }));
    expect(screen.getByTestId('landed').textContent).toBe('/bank/study?state=learning|{"from":"today"}');
  });

  it('a failed bank read leaves the page as it was: no line, no note, no error toast', async () => {
    vi.mocked(getToday).mockResolvedValue(today([...items(3, 'review', 'learning'), ...items(2, 'new', 'new')]));
    vi.mocked(getBank).mockRejectedValue(new ApiError('internal_error', 503, ''));
    const view = render(
      <MemoryRouter initialEntries={['/today']}>
        <ToastProvider>
          <TodayPage />
        </ToastProvider>
      </MemoryRouter>,
    );
    await screen.findByText(zh.today.streak(2));
    expect(view.container.querySelector('.today__due')).toBeNull();
    expect(view.container.querySelector('.today__actions')?.previousElementSibling?.className).not.toBe('today__note muted');
    expect(screen.getByRole('link', { name: zh.today.start })).toBeTruthy();
    expect(document.querySelector('.toast')).toBeNull();
  });
});

describe('TodayPage: the load note above the actions row', () => {
  const note = (container: HTMLElement) => container.querySelector('.today__actions')?.previousElementSibling;

  it('says what waits, what is due and what one more group of ten costs over the month', async () => {
    const view = await renderToday(today(items(3, 'review', 'learning')), 1008, { new: 25, due_today: 902 });
    expect(note(view.container)?.className).toBe('today__note muted');
    expect(note(view.container)?.textContent).toBe(`${zh.load.counts(25, 902)} · ${zh.load.moreCost(10, 30, 70)}`);
  });

  it('counts only the waiting words that are not in today\'s list yet, and says so when none is left', async () => {
    const first = await renderToday(today([...items(4, 'new', 'new'), ...items(2, 'extra', 'new')]), 10, { new: 10 });
    expect(note(first.container)?.textContent).toBe(`${zh.load.counts(10, 0)} · ${zh.load.moreCost(4, 12, 28)}`);
    first.unmount();
    const second = await renderToday(today([...items(4, 'new', 'new'), ...items(2, 'extra', 'new')]), 6, { new: 6, due_today: 5 });
    expect(note(second.container)?.textContent).toBe(`${zh.load.counts(6, 5)} · ${zh.load.nothingToAdd}`);
    second.unmount();
    const third = await renderToday(today(items(4, 'review', 'learning', 'good'), { goal_met: true }), 902, { due_today: 902 }); // the owner's day
    expect(note(third.container)?.textContent).toBe(`${zh.load.counts(0, 902)} · ${zh.load.nothingToAdd}`);
  });

  it('is absent while the list takes no further group', async () => {
    const data = today(items(3, 'review', 'learning'));
    data.batch!.can_request_more = false;
    const view = await renderToday(data, 30, { new: 25, due_today: 3 });
    expect(note(view.container)?.className).not.toBe('today__note muted');
  });

  it('changes neither the request of the button nor its toast when nothing was added', async () => {
    const data = today(items(3, 'review', 'learning'));
    await renderToday(data, 3, { due_today: 3 });
    vi.mocked(requestMore).mockResolvedValue({ ...data, added: 0 });
    const button = discoverChoice(zh.today.moreNew);
    expect(button.className).toContain('btn--secondary');
    fireEvent.click(button);
    expect(await screen.findByText(zh.today.nothingMore)).toBeTruthy();
    expect(vi.mocked(requestMore).mock.calls).toEqual([[{ source: 'new' }]]); // the server's default group, no count sent
  });

  it('offers no group once a "more new words" request added nothing, until a later one adds a word; "more screen words" does not count', async () => {
    const list = items(3, 'review', 'learning');
    const data = today(list);
    const view = await renderToday(data, 5, { new: 2, due_today: 3 }); // two waiting words that no group takes
    const offer = `${zh.load.counts(2, 3)} · ${zh.load.moreCost(2, 6, 14)}`;
    expect(note(view.container)?.textContent).toBe(offer);

    vi.mocked(requestMore).mockResolvedValue({ ...data, added: 0 });
    fireEvent.click(discoverChoice(zh.today.moreScreen));
    expect(await screen.findByText(zh.today.nothingMore)).toBeTruthy();
    expect(vi.mocked(requestMore).mock.lastCall).toEqual([{ source: 'screen' }]);
    expect(note(view.container)?.textContent).toBe(offer); // no screen word left says nothing about the waiting words

    fireEvent.click(discoverChoice(zh.today.moreNew));
    await waitFor(() => expect(note(view.container)?.textContent).toBe(`${zh.load.counts(2, 3)} · ${zh.load.nothingToAdd}`));
    expect(screen.getAllByText(zh.today.nothingMore)).toHaveLength(2); // the toast as before
    const retry = discoverChoice(zh.today.moreNew);
    expect(retry.hasAttribute('disabled')).toBe(false); // manual retry remains available

    const longer = today([...list, ...items(1, 'extra', 'new')]);
    vi.mocked(getToday).mockResolvedValue(longer);
    vi.mocked(requestMore).mockResolvedValue({ ...longer, added: 1 });
    fireEvent.click(retry);
    await waitFor(() => expect(note(view.container)?.textContent).toBe(`${zh.load.counts(2, 3)} · ${zh.load.moreCost(1, 3, 7)}`));
  });
});

describe('TodayPage: first paint and return to the tab', () => {
  const setVisibility = (state: DocumentVisibilityState) => {
    Object.defineProperty(document, 'visibilityState', { value: state, configurable: true });
    act(() => {
      document.dispatchEvent(new Event('visibilitychange'));
    });
  };
  afterEach(() => {
    vi.useRealTimers();
    Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true });
  });
  const extraChip = (container: HTMLElement) => container.querySelector('.today__chip--extra .today__chip-count')?.textContent;

  it('renders the summary and study link immediately and reserves only the load note until the bank answers', async () => {
    let answer!: (value: BankResponse) => void;
    vi.mocked(getToday).mockResolvedValue(today(items(3, 'review', 'learning')));
    vi.mocked(getBank).mockReturnValue(new Promise<BankResponse>((resolve) => (answer = resolve)));
    const view = render(
      <MemoryRouter initialEntries={['/today']}>
        <ToastProvider>
          <TodayPage />
        </ToastProvider>
      </MemoryRouter>,
    );
    await waitFor(() => expect(getToday).toHaveBeenCalled());
    await act(async () => {
      await Promise.resolve();
    });
    expect(getToday).toHaveBeenCalledWith(expect.any(AbortSignal), 'summary');
    expect(screen.getByRole('link', { name: zh.today.start }).getAttribute('href')).toBe('/study');
    expect(view.container.querySelector('.today__load-placeholder')).not.toBeNull();
    expect(view.container.querySelector('.today__due')).toBeNull();

    await act(async () => answer(bank(1008, { new: 25, due_today: 902 })));
    expect(view.container.querySelector('.today__load-placeholder')).toBeNull();
    expect(screen.getByRole('link', { name: zh.today.start })).toBeTruthy();
    expect(screen.getByRole('link', { name: zh.load.dueLine(902, 75) })).toBeTruthy();
  });

  it('the load placeholder expires after LOAD_SETTLE_MS while the existing batch stays usable', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] });
    const advance = (ms: number) =>
      act(async () => {
        await vi.advanceTimersByTimeAsync(ms);
      });
    let answer!: (value: BankResponse) => void;
    vi.mocked(getToday).mockResolvedValue(today(items(3, 'review', 'learning')));
    vi.mocked(getBank).mockReturnValue(new Promise<BankResponse>((resolve) => (answer = resolve)));
    const view = render(
      <MemoryRouter initialEntries={['/today']}>
        <ToastProvider>
          <TodayPage />
        </ToastProvider>
      </MemoryRouter>,
    );
    await advance(LOAD_SETTLE_MS - 1);
    expect(view.container.querySelector('.today__load-placeholder')).not.toBeNull();
    expect(screen.getByRole('link', { name: zh.today.start })).toBeTruthy();

    await advance(1);
    expect(view.container.querySelector('.today__load-placeholder')).toBeNull();
    expect(screen.getByRole('link', { name: zh.today.start })).toBeTruthy();
    expect(view.container.querySelector('.today__chip--review .today__chip-count')?.textContent).toBe('0/3');
    expect(screen.getByRole('button', { name: todayActions.discover })).toBeTruthy();
    expect(view.container.querySelector('.today__due')).toBeNull();
    expect(view.container.querySelector('.today__actions')?.previousElementSibling?.className).not.toBe('today__note muted');

    await act(async () => answer(bank(1008, { new: 25, due_today: 902 }))); // late: the lines are added to the drawn page
    expect(screen.getByRole('link', { name: zh.load.dueLine(902, 75) })).toBeTruthy();
    expect(view.container.querySelector('.today__actions')?.previousElementSibling?.textContent).toBe(`${zh.load.counts(25, 902)} · ${zh.load.moreCost(10, 30, 70)}`);
  });

  it('waits for an empty-bank decision only before a batch exists and bounds the wait', async () => {
    vi.useFakeTimers();
    let answer!: (value: BankResponse) => void;
    vi.mocked(getToday).mockResolvedValue(today(null));
    vi.mocked(getBank).mockReturnValue(new Promise((resolve) => (answer = resolve)));
    const view = render(
      <MemoryRouter initialEntries={['/today']}>
        <ToastProvider><TodayPage /></ToastProvider>
      </MemoryRouter>,
    );
    await act(async () => { await vi.advanceTimersByTimeAsync(LOAD_SETTLE_MS - 1); });
    expect(view.container.querySelector('section[aria-busy="true"]')).not.toBeNull();
    expect(screen.queryByText(zh.today.notYet('08:00'))).toBeNull();
    await act(async () => { await vi.advanceTimersByTimeAsync(1); });
    expect(screen.getByText(zh.today.notYet('08:00'))).toBeTruthy();
    await act(async () => answer(bank(0)));
    expect(screen.getByText(zh.today.emptyBank)).toBeTruthy();
    expect(screen.queryByText(zh.today.notYet('08:00'))).toBeNull();
  });

  it('an older reload still in flight cannot put the old list back after "more" has answered', async () => {
    const short = today(items(3, 'review', 'learning'));
    const view = await renderToday(short, 30, { new: 25 });
    let stale!: (value: TodayResponse) => void;
    vi.mocked(getToday).mockReturnValueOnce(new Promise<TodayResponse>((resolve) => (stale = resolve))); // the reload of the return, held up on its way
    setVisibility('hidden');
    setVisibility('visible');
    expect(getToday).toHaveBeenCalledTimes(2);

    const longer = today([...short.batch!.items, ...items(10, 'extra', 'new')]);
    vi.mocked(getToday).mockResolvedValue(longer); // what the server says from now on
    vi.mocked(requestMore).mockResolvedValue({ ...longer, added: 10 });
    fireEvent.click(discoverChoice(zh.today.moreNew));
    await waitFor(() => expect(extraChip(view.container)).toBe('0/10'));

    await act(async () => stale(short)); // the older answer arrives last
    expect(extraChip(view.container)).toBe('0/10');
    expect(getToday).toHaveBeenCalledTimes(3); // the list was read once more after the answer, which gave the older request up
  });

  it('nor after "build now" has answered', async () => {
    await renderToday(today(null), 30);
    let stale!: (value: TodayResponse) => void;
    vi.mocked(getToday).mockReturnValueOnce(new Promise<TodayResponse>((resolve) => (stale = resolve)));
    setVisibility('hidden');
    setVisibility('visible');
    expect(getToday).toHaveBeenCalledTimes(2);

    const built = today(items(3, 'review', 'learning'));
    vi.mocked(getToday).mockResolvedValue(built);
    vi.mocked(buildToday).mockResolvedValue(built);
    fireEvent.click(screen.getByRole('button', { name: zh.today.buildNow }));
    await screen.findByRole('link', { name: zh.today.start });

    await act(async () => stale(today(null)));
    expect(screen.getByRole('link', { name: zh.today.start })).toBeTruthy();
    expect(screen.queryByRole('button', { name: zh.today.buildNow })).toBeNull();
    expect(getToday).toHaveBeenCalledTimes(3);
  });

  it('reloads the list and the load together when the tab is shown again, not when it is hidden', async () => {
    await renderToday(today(items(3, 'review', 'learning')), 1008, { due_today: 902 });
    expect(getToday).toHaveBeenCalledTimes(1);
    expect(getBank).toHaveBeenCalledTimes(1);

    setVisibility('hidden');
    expect(getToday).toHaveBeenCalledTimes(1);
    expect(getBank).toHaveBeenCalledTimes(1);

    vi.mocked(getBank).mockResolvedValue(bank(1008, { due_today: 802 })); // a hundred reviewed on another device
    setVisibility('visible');
    expect(await screen.findByRole('link', { name: zh.load.dueLine(802, 67) })).toBeTruthy();
    expect(getToday).toHaveBeenCalledTimes(2);
    expect(getBank).toHaveBeenCalledTimes(2);
    expect(screen.queryByRole('link', { name: zh.load.dueLine(902, 75) })).toBeNull();
  });

  it('after a "more new words" request that added nothing, a return to the tab offers a group again only when more words wait than then', async () => {
    const data = today(items(3, 'review', 'learning'));
    const view = await renderToday(data, 5, { new: 2, due_today: 3 }); // two waiting words that no group takes
    const note = () => view.container.querySelector('.today__actions')?.previousElementSibling?.textContent;
    vi.mocked(requestMore).mockResolvedValue({ ...data, added: 0 });
    fireEvent.click(discoverChoice(zh.today.moreNew));
    await waitFor(() => expect(note()).toBe(`${zh.load.counts(2, 3)} · ${zh.load.nothingToAdd}`));

    const longer = today([...data.batch!.items, ...items(2, 'screen', null)]); // a group of screen words says nothing about the waiting ones
    vi.mocked(getToday).mockResolvedValue(longer);
    vi.mocked(requestMore).mockResolvedValue({ ...longer, added: 2 });
    fireEvent.click(discoverChoice(zh.today.moreScreen));
    await waitFor(() => expect(view.container.querySelector('.today__chip--screen')).not.toBeNull());
    expect(note()).toBe(`${zh.load.counts(2, 3)} · ${zh.load.nothingToAdd}`);

    vi.mocked(getBank).mockResolvedValue(bank(4, { new: 2, due_today: 2 })); // a review done on another device: as many wait as before
    setVisibility('hidden');
    setVisibility('visible');
    await waitFor(() => expect(note()).toBe(`${zh.load.counts(2, 2)} · ${zh.load.nothingToAdd}`));

    vi.mocked(getBank).mockResolvedValue(bank(6, { new: 4, due_today: 2 })); // two words marked there: a group takes them
    setVisibility('hidden');
    setVisibility('visible');
    await waitFor(() => expect(note()).toBe(`${zh.load.counts(4, 2)} · ${zh.load.moreCost(4, 12, 28)}`));
  });

  it('remembers nothing of a request that added nothing while the load was unknown: the note of a later read offers its group', async () => {
    const data = today(items(3, 'review', 'learning'));
    vi.mocked(getToday).mockResolvedValue(data);
    vi.mocked(getBank).mockRejectedValue(new ApiError('internal_error', 503, ''));
    const view = render(
      <MemoryRouter initialEntries={['/today']}>
        <ToastProvider>
          <TodayPage />
        </ToastProvider>
      </MemoryRouter>,
    );
    await screen.findByText(zh.today.streak(2));
    vi.mocked(requestMore).mockResolvedValue({ ...data, added: 0 });
    fireEvent.click(discoverChoice(zh.today.moreNew));
    expect(await screen.findByText(zh.today.nothingMore)).toBeTruthy();

    vi.mocked(getBank).mockResolvedValue(bank(5, { new: 2, due_today: 3 }));
    setVisibility('hidden');
    setVisibility('visible');
    // no count was known at that answer, so nothing says these two cannot be added: the offer stands, and a tap corrects it
    await waitFor(() => expect(view.container.querySelector('.today__actions')?.previousElementSibling?.textContent).toBe(`${zh.load.counts(2, 3)} · ${zh.load.moreCost(2, 6, 14)}`));
  });
});

describe('TodayPage — assigned words', () => {
  it('lists the words that answer an assignment with their progress, and nothing when there are none', async () => {
    const list = [...items(2, 'new', 'new'), ...items(1, 'review', 'learning')].map((it, i) => ({ ...it, item_id: i + 1, word: { ...it.word, display: `word${i + 1}` } }));
    list[1] = { ...list[1]!, result: 'good' };
    const data = today(list);
    data.batch!.assigned_item_ids = [list[0]!.item_id, list[1]!.item_id];
    const view = await renderToday(data);
    expect(screen.getByText(zh.today.assigned)).toBeTruthy();
    expect(screen.getByText(zh.today.assignedProgress(1, 2), { exact: false })).toBeTruthy();
    expect(screen.getByText(`${list[0]!.word.display} · ${list[1]!.word.display}`)).toBeTruthy();
    view.unmount();
    await renderToday(today(items(1, 'new', 'new')));
    expect(screen.queryByText(zh.today.assigned)).toBeNull();
  });
});

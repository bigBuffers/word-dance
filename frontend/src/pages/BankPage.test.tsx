import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { getBank } from '@/api/endpoints';
import type { BankItem, BankResponse, UserWord, WordDetail } from '@/api/types';
import { briefOf } from '@/components/bank/AttentionBadge';
import { zh } from '@/i18n/zh';
import BankPage, { rowBelongsToTab } from './BankPage';

const learningRow: UserWord = {
  id: 11,
  word_id: 1,
  state: 'learning',
  origin: 'browse',
  priority: 50,
  note: null,
  input_text: null,
  needs_attention: false,
  attention_msg: null,
  suggested_word: null,
  srs: { ease: 2.5, interval_days: 3, step: 0, repetitions: 4, lapses: 1, consecutive_good: 2, due_at: '2099-01-01T00:00:00Z', last_graded_at: null, mastery_suggested: false },
  times_pushed: 3,
  times_added: 1,
  added_at: '2026-10-20T00:00:00Z',
  first_added_at: '2026-10-20T00:00:00Z',
  mastered_at: null,
};
const bankItem: BankItem = {
  id: 1,
  lemma: 'abandon',
  display: 'abandon',
  kind: 'word',
  phonetic: null,
  translation_short: 'v. give up',
  stages: ['cet4'],
  stage_min: 4,
  cet6_star: false,
  frq: 1000,
  collins: 3,
  oxford: true,
  difficulty: 2,
  is_public: true,
  is_valid_english: true,
  my_state: 'learning',
  content_state: 'none',
  image_state: 'none',
  mine: learningRow,
};
const bankResponse: BankResponse = { items: [bankItem], page: 1, page_size: 50, total: 1, counts: { new: 0, learning: 1, mastered: 0, known: 0, removed: 0, attention: 0, due_today: 0 } };

vi.mock('@/api/endpoints', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/api/endpoints')>()),
  getBank: vi.fn(() => Promise.resolve(bankResponse)),
  markWord: vi.fn(() => new Promise(() => undefined)),
}));
const auth = vi.hoisted(() => ({ user: { onboarding_state: 'done' } }));
vi.mock('@/auth/AuthContext', () => {
  // the rows narrow their stage chips to `settings.stages` (`onlyStages`, PLAN §6 S4); `user.onboarding_state` gates the free-review entry
  const fake = { user: auth.user, settings: { timezone: 'Asia/Shanghai', accent: 'en-US', stages: ['xs', 'cet6'] }, counters: { suggestions_open: 0, attention: 0 }, refreshCounters: vi.fn(() => Promise.resolve()) };
  return { useAuth: () => fake, useOptionalAuth: () => fake };
});

describe('BankPage', () => {
  afterEach(() => {
    vi.mocked(getBank).mockImplementation(() => Promise.resolve(bankResponse));
  });

  it('names the sort control "sort", not its first option, and keeps that name after a change', async () => {
    render(
      <MemoryRouter>
        <BankPage />
      </MemoryRouter>,
    );
    const sort = (await screen.findByRole('combobox', { name: zh.common.sort })) as HTMLSelectElement;
    fireEvent.change(sort, { target: { value: 'due' } });
    expect(sort.value).toBe('due');
    expect(screen.getByRole('combobox', { name: zh.common.sort })).toBe(sort);
    expect(screen.queryByRole('combobox', { name: zh.bank.sort.added })).toBeNull();
  });

  it('the reset confirmation names the word in its title and explains the consequence', async () => {
    render(
      <MemoryRouter>
        <BankPage />
      </MemoryRouter>,
    );
    fireEvent.click(await screen.findByRole('button', { name: `${zh.common.more} · abandon` }));
    fireEvent.click(await screen.findByRole('button', { name: zh.word.reset }));
    const dialog = document.querySelector('dialog.confirm') as HTMLElement;
    expect(dialog.querySelector('.confirm__title')?.textContent).toBe(`${zh.word.reset} · abandon`);
    expect(dialog.querySelector('.confirm__message')?.textContent).toBe(zh.word.resetConfirm);
  });

  it('narrows each row\'s stage chips to my target stages plus the word\'s lowest stage (`onlyStages={settings.stages}`)', async () => {
    const wide: BankItem = { ...bankItem, stages: ['zk', 'gk', 'cet4', 'cet6'], stage_min: 2 };
    vi.mocked(getBank).mockResolvedValue({ ...bankResponse, items: [wide] });
    render(
      <MemoryRouter>
        <BankPage />
      </MemoryRouter>,
    );
    const chips = within(await screen.findByRole('list', { name: zh.word.examTags })).getAllByRole('listitem');
    expect(chips.map((li) => li.textContent)).toEqual([zh.stages.zk, zh.stages.cet6]); // settings.stages = ['xs', 'cet6'] + the lowest stage zk; gk / cet4 hidden
  });
});

describe('BankPage: the free-review, listen and spot-check entries (FRONTEND §5.7 / §5.9 / §5.10 / §5.11)', () => {
  const entry = () => screen.queryByRole('link', { name: zh.bank.study.title });
  const listen = () => screen.queryByRole('link', { name: zh.listen.title });
  const quiz = () => screen.queryByRole('link', { name: zh.bank.quiz.entry });
  const tab = (key: 'new' | 'learning' | 'mastered' | 'known' | 'removed' | 'attention') => screen.getByRole('tab', { name: new RegExp(`^${zh.bank.tabs[key]}`) });
  const serve = (over: Partial<BankResponse>, counts: Partial<BankResponse['counts']>) =>
    vi.mocked(getBank).mockImplementation(() => Promise.resolve({ ...bankResponse, ...over, counts: { ...bankResponse.counts, ...counts } }));
  const renderBank = async () => {
    render(
      <MemoryRouter>
        <BankPage />
      </MemoryRouter>,
    );
    await screen.findByText(zh.bank.counts(1)); // the list — and with it the tab counts — has arrived
  };
  afterEach(() => {
    vi.mocked(getBank).mockImplementation(() => Promise.resolve(bankResponse));
    auth.user.onboarding_state = 'done';
    window.localStorage.clear();
  });

  it('sits in the filter row of the learning and known tabs only and leads to that deck', async () => {
    serve({}, { new: 4, learning: 1, mastered: 2, known: 9, removed: 1, attention: 1 });
    await renderBank();
    expect(entry()).toBeNull(); // the page opens on the new tab
    fireEvent.click(tab('learning'));
    const learning = entry();
    expect(learning?.getAttribute('href')).toBe('/bank/study?state=learning');
    expect(learning?.className).toBe('btn btn--primary btn--sm');
    expect(learning?.closest('.bank__filters')).not.toBeNull();
    fireEvent.click(tab('known'));
    expect(entry()?.getAttribute('href')).toBe('/bank/study?state=known');
    for (const other of ['new', 'mastered', 'removed', 'attention'] as const) {
      fireEvent.click(tab(other));
      expect(entry()).toBeNull();
    }
  });

  it('is hidden while the tab holds no word, and goes by the tab\'s count — not by what a search left in the list', async () => {
    serve({}, { learning: 0, known: 3 });
    await renderBank();
    fireEvent.click(tab('learning'));
    expect(entry()).toBeNull(); // a link cannot be disabled: it is not rendered
    serve({ items: [], total: 0 }, { learning: 0, known: 3 }); // a search that matches nothing
    fireEvent.click(tab('known'));
    await screen.findByText(zh.bank.counts(0));
    expect(entry()?.getAttribute('href')).toBe('/bank/study?state=known');
  });

  it('is not offered before onboarding: the route would send the user to /welcome', async () => {
    auth.user.onboarding_state = 'screen';
    serve({}, { learning: 1, known: 9 });
    await renderBank();
    fireEvent.click(tab('learning'));
    expect(screen.getByRole('tab', { selected: true }).textContent).toContain(zh.bank.tabs.learning);
    expect(entry()).toBeNull();
    fireEvent.click(tab('known'));
    expect(entry()).toBeNull();
  });

  it('the listen link sits before the spot-check and free-review links on the learning and known tabs only, in one wrapper, and leads to that set', async () => {
    serve({}, { new: 4, learning: 1, mastered: 2, known: 9, removed: 1, attention: 1 });
    await renderBank();
    expect(listen()).toBeNull(); // the page opens on the new tab
    fireEvent.click(tab('learning'));
    const learning = listen();
    expect(learning?.getAttribute('href')).toBe('/listen?source=learning');
    expect(learning?.className).toBe('btn btn--secondary btn--sm');
    // one wrapper, so a narrow row wraps the three together instead of dropping one of them alone
    expect(learning?.parentElement?.className).toBe('bank__entries');
    expect(learning?.parentElement?.parentElement?.className).toBe('bank__filters');
    expect(Array.from(learning?.parentElement?.children ?? []).map((a) => a.textContent)).toEqual([zh.listen.title, zh.bank.quiz.entry, zh.bank.study.title]);
    expect(entry()?.parentElement).toBe(learning?.parentElement);
    fireEvent.click(tab('known'));
    expect(listen()?.getAttribute('href')).toBe('/listen?source=known');
    for (const other of ['new', 'mastered', 'removed', 'attention'] as const) {
      fireEvent.click(tab(other));
      expect(listen()).toBeNull();
      expect(document.querySelector('.bank__entries')).toBeNull();
    }
  });

  it("the listen link carries the router state { from: 'bank' }: the listen page's exits then lead back here", async () => {
    serve({}, { learning: 1, known: 9 });
    function Arrived() {
      const location = useLocation();
      return <output data-testid="arrived">{`${location.pathname}${location.search}|${JSON.stringify(location.state)}`}</output>;
    }
    render(
      <MemoryRouter initialEntries={['/bank']}>
        <Routes>
          <Route path="/bank" element={<BankPage />} />
          <Route path="/listen" element={<Arrived />} />
        </Routes>
      </MemoryRouter>,
    );
    await screen.findByText(zh.bank.counts(1));
    fireEvent.click(tab('known'));
    fireEvent.click(listen()!);
    expect(screen.getByTestId('arrived').textContent).toBe('/listen?source=known|{"from":"bank"}');
  });

  it("the spot-check link sits between the two, small and secondary, leads to the quiz of that set and carries { from: 'bank' }: the quiz's exit then leads back here", async () => {
    serve({}, { new: 4, learning: 1, mastered: 2, known: 9, removed: 1, attention: 1 });
    function Arrived() {
      const location = useLocation();
      return <output data-testid="arrived">{`${location.pathname}${location.search}|${JSON.stringify(location.state)}`}</output>;
    }
    render(
      <MemoryRouter initialEntries={['/bank']}>
        <Routes>
          <Route path="/bank" element={<BankPage />} />
          <Route path="/bank/quiz" element={<Arrived />} />
        </Routes>
      </MemoryRouter>,
    );
    await screen.findByText(zh.bank.counts(1));
    expect(quiz()).toBeNull(); // the page opens on the new tab
    fireEvent.click(tab('learning'));
    expect(quiz()?.getAttribute('href')).toBe('/bank/quiz?state=learning');
    expect(quiz()?.className).toBe('btn btn--secondary btn--sm');
    expect(quiz()?.parentElement?.className).toBe('bank__entries');
    for (const other of ['new', 'mastered', 'removed', 'attention'] as const) {
      fireEvent.click(tab(other));
      expect(quiz()).toBeNull();
    }
    fireEvent.click(tab('known'));
    fireEvent.click(quiz()!);
    expect(screen.getByTestId('arrived').textContent).toBe('/bank/quiz?state=known|{"from":"bank"}');
  });

  it('the spot-check link is hidden with the other two: at count 0 — whatever a search left in the list — and before onboarding', async () => {
    serve({}, { learning: 0, known: 3 });
    await renderBank();
    fireEvent.click(tab('learning'));
    expect(quiz()).toBeNull();
    serve({ items: [], total: 0 }, { learning: 0, known: 3 }); // a search that matches nothing
    fireEvent.click(tab('known'));
    await screen.findByText(zh.bank.counts(0));
    expect(quiz()?.getAttribute('href')).toBe('/bank/quiz?state=known');
    auth.user.onboarding_state = 'screen'; // the route would send the user to /welcome
    fireEvent.click(tab('learning'));
    fireEvent.click(tab('known'));
    expect(screen.getByRole('tab', { selected: true }).textContent).toContain(zh.bank.tabs.known);
    expect(quiz()).toBeNull();
  });

  it('the listen link is hidden with the free-review link: at count 0 — whatever a search left in the list — and before onboarding', async () => {
    serve({}, { learning: 0, known: 3 });
    await renderBank();
    fireEvent.click(tab('learning'));
    expect(listen()).toBeNull();
    serve({ items: [], total: 0 }, { learning: 0, known: 3 }); // a search that matches nothing
    fireEvent.click(tab('known'));
    await screen.findByText(zh.bank.counts(0));
    expect(listen()?.getAttribute('href')).toBe('/listen?source=known');
    auth.user.onboarding_state = 'screen'; // the route would send the user to /welcome
    fireEvent.click(tab('learning'));
    fireEvent.click(tab('known'));
    expect(screen.getByRole('tab', { selected: true }).textContent).toContain(zh.bank.tabs.known);
    expect(listen()).toBeNull();
  });
});

describe('rowBelongsToTab', () => {
  it('matches the state tabs on mine.state and the attention tab on needs_attention', () => {
    expect(rowBelongsToTab('new', { state: 'new', needs_attention: false })).toBe(true);
    expect(rowBelongsToTab('learning', { state: 'new', needs_attention: false })).toBe(false);
    expect(rowBelongsToTab('attention', { state: 'new', needs_attention: true })).toBe(true);
    expect(rowBelongsToTab('attention', { state: 'new', needs_attention: false })).toBe(false);
    expect(rowBelongsToTab('removed', { state: 'removed', needs_attention: true })).toBe(true);
  });
});

describe('briefOf', () => {
  it('strips the detail-only fields so the list row keeps the WordBrief shape', () => {
    const word: WordDetail['word'] = {
      id: 1,
      lemma: 'abandon',
      display: 'abandon',
      kind: 'word',
      phonetic: null,
      translation_short: 'give up',
      stages: ['cet4'],
      stage_min: 4,
      cet6_star: false,
      frq: 1,
      collins: null,
      oxford: null,
      difficulty: null,
      is_public: true,
      is_valid_english: true,
      my_state: 'new',
      content_state: 'none',
      image_state: 'none',
      definition: 'def',
      translation: 'long translation',
      pos: 'v',
      exam_tags: ['cet4'],
      bnc: 10,
      forms: [{ form: 'abandoned', kind: 'p' }],
      source: 'seed',
      confusables: ['abundant'], dance: null,
    };
    const brief = briefOf(word);
    expect(brief).toEqual({
      id: 1,
      lemma: 'abandon',
      display: 'abandon',
      kind: 'word',
      phonetic: null,
      translation_short: 'give up',
      stages: ['cet4'],
      stage_min: 4,
      cet6_star: false,
      frq: 1,
      collins: null,
      oxford: null,
      difficulty: null,
      is_public: true,
      is_valid_english: true,
      my_state: 'new',
      content_state: 'none',
      image_state: 'none',
    });
    expect('confusables' in brief).toBe(false);
  });
});

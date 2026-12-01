// FRONTEND §5.4 on /screen/:stage: a double tap on a verdict button must not judge the card that advanced under
// the finger (the deck advances optimistically), while discrete key presses stay unlocked; toast / progress copy.
// And the card between two batches: the waiting and due counts of the bank (read once, plus the words this visit added),
// the reviews those words will ask for, the button unchanged and — only with a pile beyond a day's list — the link to the
// free review under it.
import { act, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/api/client';
import type { BankResponse, ScreenResponse, UserWord, WordBrief } from '@/api/types';
import { ToastProvider } from '@/components/ui/Toast';
import { TAP_LOCK_MS } from '@/hooks/useTapLock';
import { zh } from '@/i18n/zh';

vi.mock('@/api/endpoints', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/api/endpoints')>()),
  getScreenNext: vi.fn(),
  postScreenVerdict: vi.fn(),
  markWord: vi.fn(),
  getBank: vi.fn(),
}));
const h = vi.hoisted(() => ({ settings: { accent: 'en-US' } as { accent: string; max_reviews?: number } }));
vi.mock('@/auth/AuthContext', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/auth/AuthContext')>()),
  useAuth: () => ({ settings: h.settings }),
  useOptionalAuth: () => null,
}));

import { getBank, getScreenNext, markWord, postScreenVerdict } from '@/api/endpoints';
import ScreenRunPage from './ScreenRunPage';

const brief = (id: number, display: string): WordBrief => ({
  id,
  lemma: display,
  display,
  kind: 'word',
  phonetic: null,
  translation_short: `${display}-zh`,
  stages: ['cet4'],
  stage_min: 4,
  cet6_star: false,
  frq: null,
  collins: null,
  oxford: null,
  difficulty: null,
  is_public: true,
  is_valid_english: true,
  my_state: null,
  content_state: 'none',
  image_state: 'none',
});

const response = (wordId: number, verdict: ScreenResponse['verdict']): ScreenResponse => ({ word_id: wordId, verdict, mine: null, added_to_today: false, study_item: null, today: null, duplicate: false });
/** The answer to a stored "unfamiliar": the word is in the bank now, waiting to be learned. */
const added = (wordId: number): ScreenResponse => ({ ...response(wordId, 'unfamiliar'), mine: { word_id: wordId, state: 'new' } as UserWord });
const bank = (pending: number, due: number): BankResponse => ({
  items: [], total: pending + due, page: 1, page_size: 1,
  counts: { new: pending, learning: due, mastered: 0, known: 0, removed: 0, attention: 0, due_today: due },
});

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/screen/cet4']}>
      <ToastProvider>
        <Routes>
          <Route path="/screen/:stage" element={<ScreenRunPage />} />
          <Route path="/screen" element={<div>screen-index</div>} />
        </Routes>
      </ToastProvider>
    </MemoryRouter>,
  );
}

const settle = (ms = 30) => act(async () => new Promise((r) => setTimeout(r, ms)));
const knownButton = () => screen.getByRole('button', { name: new RegExp(`^${zh.study.known}`) });
const unfamiliarButton = () => screen.getByRole('button', { name: new RegExp(`^${zh.study.unfamiliar}`) });
const posted = () => vi.mocked(postScreenVerdict).mock.calls.map((c) => c[0].word_id);

describe('ScreenRunPage', () => {
  beforeEach(() => {
    vi.mocked(getScreenNext).mockResolvedValue({ items: [brief(1, 'alpha'), brief(2, 'beta'), brief(3, 'gamma')].map((word) => ({ word, phonetic: null })), remaining: 3 });
    vi.mocked(postScreenVerdict).mockImplementation(async (body) => response(body.word_id, body.verdict));
    vi.mocked(getBank).mockRejectedValue(new ApiError('internal_error', 503, '')); // the card and the toasts as they were without the load
    h.settings = { accent: 'en-US' };
  });

  it('a double tap posts one verdict; the next tap counts again after the lock', async () => {
    renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    fireEvent.click(knownButton());
    expect(screen.queryByRole('group', { name: 'beta' })).not.toBeNull(); // optimistic advance
    fireEvent.click(knownButton()); // beta's button, under the finger
    await settle();
    expect(posted()).toEqual([1]);
    expect(screen.queryByRole('group', { name: 'beta' })).not.toBeNull();
    await settle(TAP_LOCK_MS + 50);
    fireEvent.click(knownButton());
    await settle();
    expect(posted()).toEqual([1, 2]);
    expect(screen.queryByRole('group', { name: 'gamma' })).not.toBeNull();
  });

  it('discrete key presses are never locked and auto-repeat is ignored', async () => {
    renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    await settle(); // let the useKeyboard effect register its window listener
    fireEvent.keyDown(window, { key: '1' });
    fireEvent.keyDown(window, { key: '1' });
    fireEvent.keyDown(window, { key: '1', repeat: true });
    await settle();
    expect(posted()).toEqual([1, 2]);
  });

  it('shows the shared known toast and the "screened this round" line, never a bare total', async () => {
    vi.mocked(getScreenNext).mockResolvedValue({ items: [{ word: brief(1, 'alpha'), phonetic: null }], remaining: 10 });
    renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    fireEvent.click(knownButton());
    expect(await screen.findByText(zh.screen.markedKnown('alpha'))).toBeTruthy();
    expect(screen.getByText(zh.screen.screenedCount(1))).toBeTruthy();
    expect(screen.queryByText(zh.bank.counts(1))).toBeNull();
    expect(screen.getByRole('button', { name: zh.screen.another })).toBeTruthy();
    expect(screen.getByText(zh.screen.screenedCount(1)).parentElement?.children).toHaveLength(2); // the line and the button, nothing else
  });

  it('an exhausted stage on a fresh visit shows no zero count under the all-done message', async () => {
    vi.mocked(getScreenNext).mockResolvedValue({ items: [], remaining: 0 });
    renderPage();
    await screen.findByText(zh.screen.allDone);
    expect(screen.queryByText(zh.screen.screenedCount(0))).toBeNull();
    expect(screen.queryByText(zh.bank.counts(0))).toBeNull();
  });
});

describe('ScreenRunPage: the card between two batches', () => {
  const card = () => document.querySelector('.screen-run__between');
  const lines = () => Array.from(card()?.children ?? []).map((el) => el.textContent);
  /** Judges the card on screen by key (keys are never tap-locked) and waits for the answer. */
  const press = async (key: '1' | '2') => {
    fireEvent.keyDown(window, { key });
    await settle();
  };

  beforeEach(() => {
    h.settings = { accent: 'en-US', max_reviews: 60 };
    vi.mocked(getScreenNext).mockResolvedValue({ items: [brief(1, 'alpha'), brief(2, 'beta'), brief(3, 'gamma')].map((word) => ({ word, phonetic: null })), remaining: 40 });
    vi.mocked(postScreenVerdict).mockImplementation(async (body) => (body.verdict === 'unfamiliar' ? added(body.word_id) : response(body.word_id, body.verdict)));
    vi.mocked(markWord).mockResolvedValue({ word_id: 1, state: null, mine: null, status: 'restored' } as never);
  });

  it('shows the counts with the words added in this visit and what they will cost; the button is where and how it was', async () => {
    vi.mocked(getBank).mockResolvedValue(bank(9, 20));
    renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    await settle();
    await press('2'); // alpha: added
    await press('1'); // beta: known
    await press('2'); // gamma: added
    expect(lines()).toEqual([zh.screen.screenedCount(3), zh.load.counts(11, 20), zh.load.addedCost(2, 6, 14), zh.screen.another]);
    const again = screen.getByRole('button', { name: zh.screen.another });
    expect(again.className).toContain('btn--primary');
    expect(again.className).toContain('btn--lg');
    expect(card()?.querySelector('a')).toBeNull(); // 20 due is within a day's list
    expect(getBank).toHaveBeenCalledTimes(1); // read once, at the start of the visit
    expect(vi.mocked(getBank).mock.calls[0]?.[0]).toEqual({ state: 'active', page_size: 1 });
  });

  it('has no cost line when the visit added nothing, and takes an undone word out of the count again', async () => {
    vi.mocked(getBank).mockResolvedValue(bank(9, 20));
    renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    await settle();
    await press('1');
    await press('1');
    await press('2'); // gamma: added …
    expect(lines()).toEqual([zh.screen.screenedCount(3), zh.load.counts(10, 20), zh.load.addedCost(1, 3, 7), zh.screen.another]);
    const undo = screen.getAllByRole('button', { name: new RegExp(`^${zh.common.undo}`) }).at(-1); // the newest toast is gamma's
    fireEvent.click(undo!); // … and taken back
    await settle();
    await screen.findByRole('group', { name: 'gamma' });
    await press('1');
    expect(lines()).toEqual([zh.screen.screenedCount(3), zh.load.counts(9, 20), zh.screen.another]);
  });

  it('a duplicate answer adds nothing to the count', async () => {
    vi.mocked(getBank).mockResolvedValue(bank(9, 20));
    vi.mocked(postScreenVerdict).mockImplementation(async (body) => ({ ...added(body.word_id), duplicate: true }));
    renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    await settle();
    await press('2');
    await press('2');
    await press('2');
    expect(lines()).toEqual([zh.screen.screenedCount(3), zh.load.counts(9, 20), zh.screen.another]);
  });

  it('an "unfamiliar" on a word that is already being learned adds nothing to the count: only words now waiting are counted', async () => {
    vi.mocked(getBank).mockResolvedValue(bank(9, 20));
    vi.mocked(postScreenVerdict).mockImplementation(async (body) => ({ ...response(body.word_id, body.verdict), mine: { word_id: body.word_id, state: 'learning' } as UserWord }));
    renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    await settle();
    await press('2');
    await press('2');
    await press('2');
    expect(lines()).toEqual([zh.screen.screenedCount(3), zh.load.counts(9, 20), zh.screen.another]); // no cost line
  });

  it('with more due than a day\'s list holds, one secondary link to the free review sits under the unchanged button', async () => {
    vi.mocked(getBank).mockResolvedValue(bank(0, 61));
    vi.mocked(getScreenNext).mockResolvedValue({ items: [{ word: brief(1, 'alpha'), phonetic: null }], remaining: 40 });
    const first = renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    await settle();
    await press('1');
    const again = screen.getByRole('button', { name: zh.screen.another });
    expect(again.className).toContain('btn--primary');
    const link = screen.getByRole('link', { name: zh.today.freeReview });
    expect(link.getAttribute('href')).toBe('/bank/study?state=learning');
    expect(link.className).toBe('btn btn--secondary btn--md');
    expect(again.nextElementSibling).toBe(link);
    expect(card()?.lastElementChild).toBe(link);
    first.unmount();

    vi.mocked(getBank).mockResolvedValue(bank(0, 60)); // exactly a day's list: not large
    const second = renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    await settle();
    await press('1');
    expect(screen.queryByRole('link', { name: zh.today.freeReview })).toBeNull();
    second.unmount();

    h.settings = { accent: 'en-US' }; // the cap is unknown: never called large
    vi.mocked(getBank).mockResolvedValue(bank(0, 902));
    renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    await settle();
    await press('1');
    expect(lines()).toEqual([zh.screen.screenedCount(1), zh.load.counts(0, 902), zh.screen.another]);
  });

  it('stays as it was when the bank read fails, also after words were added', async () => {
    vi.mocked(getBank).mockRejectedValue(new ApiError('internal_error', 503, ''));
    renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    await settle();
    await press('2');
    await press('2');
    await press('1');
    expect(lines()).toEqual([zh.screen.screenedCount(3), zh.screen.another]);
  });

  it('keeps the three toasts of an "unfamiliar" verdict as they were', async () => {
    vi.mocked(getBank).mockResolvedValue(bank(400, 902));
    vi.mocked(postScreenVerdict).mockImplementation(async (body) => {
      if (body.word_id === 1) return { ...added(1), today: { total: 10 } as never }; // a batch exists and its quota is full
      if (body.word_id === 2) return { ...added(2), added_to_today: true, today: { total: 11 } as never }; // appended to today's batch
      return added(body.word_id); // no batch today
    });
    renderPage();
    await screen.findByRole('group', { name: 'alpha' });
    await settle();
    fireEvent.click(unfamiliarButton());
    expect(await screen.findByText(zh.screen.addedTomorrow)).toBeTruthy(); // no day count
    expect(screen.queryByText(zh.screen.addedToday)).toBeNull();
    expect(screen.queryByText(zh.screen.addedBank)).toBeNull();
    await press('2'); // beta
    expect(screen.getByText(zh.screen.addedToday)).toBeTruthy();
    expect(screen.queryByText(zh.screen.addedBank)).toBeNull();
    await press('2'); // gamma
    expect(screen.getByText(zh.screen.addedBank)).toBeTruthy();
    expect(screen.getAllByText(zh.screen.addedTomorrow)).toHaveLength(1);
    expect(screen.getAllByText(zh.screen.addedToday)).toHaveLength(1);
  });
});

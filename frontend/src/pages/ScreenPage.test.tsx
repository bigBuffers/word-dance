// ScreenPage (FRONTEND §2, PLAN §6 S4): one stage card per `GET /api/stages` row, ordered by STAGE_ORDER — five cards
// after the primary-school stage. The card count is pinned to STAGE_ORDER so a frontend / backend stage mismatch is red.
// Under the subtitle (FRONTEND §5.4): the waiting and due counts of the bank and, while words wait, the days the daily
// new-word quota needs for them — nothing while both counts are zero or unknown.
import { act, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/api/client';
import type { BankResponse, StageInfo } from '@/api/types';
import { STAGE_INDEX, STAGE_ORDER } from '@/components/word/StageChips';
import { zh } from '@/i18n/zh';

vi.mock('@/api/endpoints', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/api/endpoints')>()),
  getStages: vi.fn(),
  getBank: vi.fn(),
}));
const h = vi.hoisted(() => ({ auth: null as { settings: { daily_new_count: number } } | null }));
vi.mock('@/auth/AuthContext', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/auth/AuthContext')>()),
  useOptionalAuth: () => h.auth,
}));

import { getBank, getStages } from '@/api/endpoints';
import ScreenPage from './ScreenPage';

/** One row per stage, the way the server builds them from schemas.STAGE_ORDER (API.md 19: 5 rows). */
const rows: StageInfo[] = STAGE_ORDER.map((stage) => ({
  stage,
  index: STAGE_INDEX[stage],
  name_zh: zh.stages[stage],
  total: 100 * STAGE_INDEX[stage],
  new_only_total: 50,
  unfamiliar: 1,
  known: 2,
  mastered: 3,
  unseen: 90,
}));

const bank = (pending: number, due: number): BankResponse => ({
  items: [], total: pending + due, page: 1, page_size: 1,
  counts: { new: pending, learning: due, mastered: 0, known: 0, removed: 0, attention: 0, due_today: due },
});

describe('ScreenPage', () => {
  beforeEach(() => {
    h.auth = null;
    vi.mocked(getBank).mockResolvedValue(bank(0, 0));
  });

  it('renders one card per stage in canonical order, each linking to its screening run', async () => {
    vi.mocked(getStages).mockResolvedValue({ items: [...rows].reverse() }); // server order must not matter
    render(
      <MemoryRouter>
        <ScreenPage />
      </MemoryRouter>,
    );
    const cards = await screen.findAllByRole('link');
    expect(cards).toHaveLength(STAGE_ORDER.length);
    expect(cards).toHaveLength(5);
    expect(cards.map((a) => a.getAttribute('href'))).toEqual(STAGE_ORDER.map((s) => `/screen/${s}`));
    expect(cards.map((a) => a.querySelector('.stage-card__name')?.textContent)).toEqual(STAGE_ORDER.map((s) => zh.stages[s]));
    expect(cards[0]?.querySelector('.stage-card__full')?.textContent).toBe(zh.stages.xsFull);
    expect(screen.getAllByText(zh.screen.remaining(90))).toHaveLength(5);
  });

  it('drops rows the client does not know (a newer server) instead of rendering a blank card', async () => {
    vi.mocked(getStages).mockResolvedValue({ items: [...rows, { ...rows[0]!, stage: 'xx' as StageInfo['stage'] }] });
    render(
      <MemoryRouter>
        <ScreenPage />
      </MemoryRouter>,
    );
    expect(await screen.findAllByRole('link')).toHaveLength(STAGE_ORDER.length);
  });
});

describe('ScreenPage: the load line', () => {
  /** The paragraph right under the subtitle, once the stage cards are drawn and the bank read has had its turn. */
  async function loadLine(response: BankResponse | ApiError, dailyNew: number | null): Promise<Element | null> {
    h.auth = dailyNew === null ? null : { settings: { daily_new_count: dailyNew } };
    vi.mocked(getStages).mockResolvedValue({ items: rows });
    if (response instanceof ApiError) vi.mocked(getBank).mockRejectedValue(response);
    else vi.mocked(getBank).mockResolvedValue(response);
    const view = render(
      <MemoryRouter>
        <ScreenPage />
      </MemoryRouter>,
    );
    await screen.findAllByRole('link');
    await waitFor(() => expect(getBank).toHaveBeenCalledTimes(1));
    await act(async () => new Promise((r) => setTimeout(r, 0))); // the answer (or the failure) has been rendered
    const line = screen.getByText(zh.screen.subtitle).nextElementSibling;
    view.unmount();
    vi.mocked(getBank).mockClear();
    return line;
  }

  it('shows what waits and what is due, with the days the daily quota needs for the waiting words', async () => {
    const line = await loadLine(bank(400, 902), 10);
    expect(line?.textContent).toBe(`${zh.load.counts(400, 902)} · ${zh.load.pace(10, 40)}`);
    expect(line?.className).toBe('muted screen__subtitle');
    expect((await loadLine(bank(11, 0), 10))?.textContent).toBe(`${zh.load.counts(11, 0)} · ${zh.load.pace(10, 2)}`);
  });

  it('stops after the counts when nothing waits, and says that a quota of zero schedules nothing', async () => {
    expect((await loadLine(bank(0, 902), 10))?.textContent).toBe(zh.load.counts(0, 902));
    expect((await loadLine(bank(400, 902), 0))?.textContent).toBe(`${zh.load.counts(400, 902)} · ${zh.load.paceOff}`);
  });

  it('stops after the counts when the quota is unknown (no session around the page)', async () => {
    expect((await loadLine(bank(400, 902), null))?.textContent).toBe(zh.load.counts(400, 902));
  });

  it('is absent while both counts are zero and when the bank read fails', async () => {
    expect(await loadLine(bank(0, 0), 10)).toBeNull();
    expect(await loadLine(new ApiError('internal_error', 503, ''), 10)).toBeNull();
  });
});

import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { companion } from '@/api/endpoints';
import type { CompanionReport } from '@/api/types';
import { buddy as t } from '@/i18n/companion';
import { zh } from '@/i18n/zh';
import { CompanionCard } from './CompanionCard';

vi.mock('@/api/endpoints', () => ({ companion: vi.fn() }));
const load = vi.mocked(companion);
const base = { userId: 1, date: '2027-01-07', guide: 'start' as const, finished: false };
const empty = { graded: 0, new_words: 0, reviews: 0, study_days: 0, study_ms: 0 };
const report: CompanionReport = {
  date: base.date, streak_days: 1, longest_streak: 7, mastered: 20,
  current: { graded: 16, new_words: 4, reviews: 8, study_days: 2, study_ms: 120000 },
  previous: { graded: 8, new_words: 2, reviews: 5, study_days: 2, study_ms: 40000 },
  trend: Array.from({ length: 7 }, (_, i) => ({
    date: '2027-01-0' + (i + 1), graded: i % 6 === 0 ? 8 : 0, new_words: i % 6 === 0 ? 2 : 0,
    reviews: i % 6 === 0 ? 4 : 0, study_ms: i % 6 === 0 ? 60000 : 0,
  })),
};

afterEach(() => {
  load.mockReset();
  window.localStorage.clear();
});

describe('CompanionCard', () => {
  it('greets each learner on their own calendar date and closes the report on account changes', async () => {
    load.mockResolvedValue(report);
    const page = render(<CompanionCard {...base} />);
    await screen.findByText(t.open);
    expect(screen.getByText(t.welcome)).toBeTruthy();
    fireEvent.click(screen.getByText(t.open));
    expect(screen.getByRole('dialog')).toBeTruthy();
    load.mockResolvedValueOnce({ ...report, mastered: 0, current: empty, longest_streak: 0, streak_days: 0 });
    page.rerender(<CompanionCard {...base} userId={2} guide="discover" />);
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(screen.queryByText(t.progress(20, 100))).toBeNull();
    await screen.findByText(t.discover);
    page.rerender(<CompanionCard {...base} />);
    await screen.findByText(t.look(t.growing[1]));
    expect(screen.queryByText(t.welcome)).toBeNull();
    const date = '2027-01-08';
    load.mockResolvedValue({ ...report, date });
    page.rerender(<CompanionCard {...base} date={date} />);
    await screen.findByText(t.open);
    expect(screen.getByText(t.welcome)).toBeTruthy();
  });

  it('counts distinct daily words without retries and keeps earned badges after a broken streak', async () => {
    load.mockResolvedValue(report);
    render(<CompanionCard {...base} />);
    fireEvent.click(await screen.findByText(t.open));
    const details = within(screen.getByRole('dialog', { name: t.title }));
    expect(details.getByText(t.moreWords(5))).toBeTruthy();
    expect(details.getByText(t.more(80, t.growing[2]))).toBeTruthy();
    expect(details.getAllByRole('img')).toHaveLength(7);
    expect(details.getByRole('img', { name: t.day(base.date, 2, 4) })).toBeTruthy();
    expect(details.getByText(t.time(120000))).toBeTruthy();
    expect(details.getByText(t.time(40000))).toBeTruthy();
    expect(details.getByText(t.earned)).toBeTruthy();
    expect(details.getByText(t.locked)).toBeTruthy();
    fireEvent.click(details.getByRole('button', { name: zh.common.close }));
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('shows both badges and a completed last growth stage', async () => {
    load.mockResolvedValue({ ...report, mastered: 4000, longest_streak: 30 });
    render(<CompanionCard {...base} finished />);
    fireEvent.click(await screen.findByText(t.open));
    expect(screen.getByText(t.celebrate)).toBeTruthy();
    expect(screen.getByText(t.max)).toBeTruthy();
    expect(screen.getAllByText(t.earned)).toHaveLength(2);
  });

  it('ignores a late response from the previous account and fails quietly', async () => {
    let finish!: (value: CompanionReport) => void;
    load.mockReturnValueOnce(new Promise((resolve) => { finish = resolve; })).mockRejectedValueOnce(new Error('offline'));
    const page = render(<CompanionCard {...base} />);
    page.rerender(<CompanionCard {...base} userId={2} />);
    await waitFor(() => expect(load).toHaveBeenCalledTimes(2));
    await act(async () => finish(report));
    expect(screen.queryByText(t.open)).toBeNull();
    expect(screen.queryByRole('alert')).toBeNull();
  });
});

// SessionSummary (FRONTEND §5.1.7): the load line is one muted paragraph right above the buttons, present only when the
// page hands it in, and it changes no button — the first "more" button stays the primary one.
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { describe, expect, it } from 'vitest';
import type { SessionSummary as SessionSummaryDto } from '@/api/types';
import { zh } from '@/i18n/zh';
import { SessionSummary } from './SessionSummary';

const summary: SessionSummaryDto = {
  local_date: '2026-12-01', review: 26, new: 10, extra: 0, screen: 15, again: 2, hard: 9, good: 24, mastered: 1, known: 9, unfamiliar: 6,
  study_minutes: 12, streak_days: 13, goal_met: true, next_push_at: null, can_request_more: true,
};

function renderSummary(loadLine?: string) {
  return render(
    <MemoryRouter>
      <SessionSummary summary={summary} onMoreNew={() => undefined} onMoreScreen={() => undefined} loadLine={loadLine} />
    </MemoryRouter>,
  );
}

const buttonClasses = () => [zh.today.moreNew, zh.today.moreScreen].map((name) => screen.getByRole('button', { name }).className);

describe('SessionSummary: the load line', () => {
  it('sits right above the buttons and leaves them as they are without it', () => {
    const text = `${zh.load.counts(25, 902)} · ${zh.load.moreCost(10, 30, 70)}`;
    const withLine = renderSummary(text);
    const line = screen.getByText(text);
    expect(line.className).toBe('summary__meta muted');
    expect(line.nextElementSibling?.className).toBe('summary__actions');
    const classes = buttonClasses();
    expect(classes[0]).toContain('btn--primary');
    withLine.unmount();

    const without = renderSummary();
    expect(without.container.querySelector('.summary__actions')?.previousElementSibling?.className).toBe('summary__meta'); // the streak line
    expect(buttonClasses()).toEqual(classes);
  });
});

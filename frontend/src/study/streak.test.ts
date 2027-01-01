import { describe, expect, it, vi } from 'vitest';
import { createStreak, type Milestone } from './streak';

function setup() {
  const announce = vi.fn<(event: Milestone | null) => void>();
  const streak = createStreak(announce);
  const good = (word: number) => {
    streak.submit(String(word), word, 'good');
    streak.confirm(String(word));
  };
  const counts = () => announce.mock.calls.flatMap(([entry]) => entry ? [entry.count] : []);
  return { announce, counts, streak, good };
}

describe('session encouragement', () => {
  it('counts each word once and celebrates three, five, then every ten confirmed successes', () => {
    const { good, streak, counts } = setup();
    good(1);
    good(2);
    streak.submit('requeue', 1, 'good');
    streak.confirm('requeue');
    streak.confirm('2');
    expect(counts()).toEqual([]);
    for (let i = 3; i <= 22; i += 1) good(i);
    expect(counts()).toEqual([3, 5, 10, 20]);
    streak.reset();
    good(1);
    good(2);
    expect(counts()).toEqual([3, 5, 10, 20]);
    good(3);
    expect(counts()).toEqual([3, 5, 10, 20, 3]);
  });

  it('waits for earlier answers, including retries with a replacement event id', () => {
    const { streak, good, announce, counts } = setup();
    good(1);
    streak.submit('old', 2, 'master');
    good(3);
    streak.resend('old', 'retry');
    streak.confirm('old');
    expect(announce).not.toHaveBeenCalled();
    streak.confirm('retry');
    streak.confirm('retry');
    expect(counts()).toEqual([3]);
    streak.undoMaster(2);
    expect(announce).toHaveBeenLastCalledWith(null);
    good(4);
    expect(counts()).toEqual([3, 3]);
  });

  it('ignores screening, skips, rejected or withdrawn attempts and stale responses after reset', () => {
    const { streak, good, counts } = setup();
    good(1);
    good(2);
    for (const grade of ['skip', 'known', 'unfamiliar'] as const) {
      streak.submit(grade, 3, grade);
      streak.confirm(grade);
    }
    streak.submit('rejected', 3, 'good');
    streak.cancel('rejected');
    streak.confirm('rejected');
    streak.submit('undone', 3, 'master');
    streak.undoMaster(3);
    streak.confirm('undone');
    expect(counts()).toEqual([]);
    good(3);
    streak.submit('old', 4, 'good');
    streak.reset();
    streak.confirm('old');
    good(1);
    good(2);
    expect(counts()).toEqual([3]);
  });

  it.each(['again', 'hard'] as const)('a late %s resets the run in tap order and a repeated word cannot repair it', (grade) => {
    const { good, streak, counts } = setup();
    good(1);
    good(2);
    streak.submit('held', 3, grade);
    good(4);
    good(5);
    streak.confirm('held');
    good(3);
    expect(counts()).toEqual([]);
    good(6);
    expect(counts()).toEqual([3]);
  });
});

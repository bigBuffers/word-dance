import type { Grade, ScreenVerdict } from '@/api/types';

type Attempt = { id: string; word: number; grade: Grade; confirmed: boolean };
export type Milestone = { id: string; count: number; kind: 'streak' | 'support' };

/**
 * A session-local count of distinct words remembered at the first grading.
 * Keep only the unanswered tail ordered by tap, so delayed HTTP replies (including
 * the five-second undo window in the known deck) cannot rearrange a streak.
 */
export function createStreak(announce: (milestone: Milestone | null) => void, onCount?: (count: number) => void) {
  const first = new Map<number, Attempt>();
  const pending = new Set<Attempt>();
  const streak = new Set<number>();
  let misses = 0;

  function advance() {
    for (const entry of pending) {
      if (!entry.confirmed) break;
      pending.delete(entry);
      misses = entry.grade === 'again' ? misses + 1 : 0;
      if (entry.grade === 'good' || entry.grade === 'master') {
        streak.add(entry.word);
        const count = streak.size;
        if (count === 3 || count === 5 || count % 10 === 0) announce({ id: entry.id, count, kind: 'streak' });
      } else {
        streak.clear();
        // Offer reassurance once per run, without publishing a failure count.
        announce(misses === 2 ? { id: entry.id, count: 0, kind: 'support' } : null);
      }
      onCount?.(streak.size);
    }
  }

  function find(id: string) {
    for (const entry of pending) if (entry.id === id) return entry;
  }

  return {
    reset() {
      first.clear();
      pending.clear();
      streak.clear();
      misses = 0;
      onCount?.(0);
      announce(null);
    },
    submit(id: string, word: number, grade: Grade | ScreenVerdict) {
      if (grade === 'skip' || grade === 'known' || grade === 'unfamiliar' || first.has(word)) return;
      const entry = { id, word, grade, confirmed: false };
      first.set(word, entry);
      pending.add(entry);
    },
    resend(id: string, replacement: string) {
      const entry = find(id);
      if (entry) entry.id = replacement;
    },
    confirm(id: string) {
      const entry = find(id);
      if (!entry) return;
      entry.confirmed = true;
      advance();
    },
    cancel(id: string) {
      const entry = find(id);
      if (!entry) return;
      pending.delete(entry);
      first.delete(entry.word);
      advance();
    },
    undoMaster(word: number) {
      const entry = first.get(word);
      if (entry?.grade !== 'master') return;
      pending.delete(entry);
      first.delete(word);
      if (streak.delete(word)) {
        onCount?.(streak.size);
        announce(null);
      }
      advance();
    },
  };
}

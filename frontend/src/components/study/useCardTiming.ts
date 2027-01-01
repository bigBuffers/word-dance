import { useCallback, useLayoutEffect, useRef } from 'react';
import { beginVisible, FIRST_CARD, markVisible, NEXT_CARD } from '@/perf/local';

/** A grade can run out of cards, or advance to an id whose page is still loading.
 * Ignore the former and measure the latter only when the actual card is mounted. */
export function useCardTiming(id: number | null, ready: boolean) {
  const graded = useRef<number | null>(null);
  useLayoutEffect(() => {
    if (id !== null && !ready) return;
    if (id !== null) {
      if (graded.current === null) markVisible(FIRST_CARD);
      else if (graded.current !== id) markVisible(NEXT_CARD);
    }
    graded.current = null;
  }, [id, ready]);
  return useCallback((from: number) => {
    graded.current = from;
    beginVisible(NEXT_CARD);
  }, []);
}

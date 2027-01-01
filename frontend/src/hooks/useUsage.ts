import { useEffect } from 'react';
import { reportUsage } from '@/api/endpoints';
import { readPref } from './useLocalPref';

export const USAGE_KEY = 'wd.shareUsage';

export function sampleFeatures(userId: number, listening = 0, large = readPref('wd.largeWords', false)) {
  if (readPref(USAGE_KEY, true) !== true) return;
  const standalone = window.matchMedia?.('(display-mode: standalone)')?.matches === true
    || (navigator as Navigator & { standalone?: boolean }).standalone === true;
  void reportUsage({
    user_id: userId, large_words: large === true, standalone,
    listening_seconds: Math.min(60, Math.max(0, Math.floor(listening))),
  }).catch(() => { /* Best-effort aggregates never block a learner. */ });
}

export function useFeatureSample(userId?: number) {
  useEffect(() => {
    if (!userId) return;
    let last = 0;
    const observe = () => {
      if (!document.hidden && Date.now() - last >= 15 * 60_000) {
        last = Date.now();
        sampleFeatures(userId);
      }
    };
    const timer = window.setTimeout(observe, 3500);
    document.addEventListener('visibilitychange', observe);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener('visibilitychange', observe);
    };
  }, [userId]);
}

export function useListeningTime(userId: number | null, playing: boolean) {
  useEffect(() => {
    if (!userId || !playing) return;
    let start = performance.now();
    const flush = () => {
      const now = performance.now();
      const elapsed = Math.floor((now - start) / 1000);
      if (elapsed > 0) {
        start += elapsed * 1000;
        sampleFeatures(userId, elapsed);
      }
    };
    const timer = window.setInterval(flush, 45_000);
    window.addEventListener('pagehide', flush);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener('pagehide', flush);
      flush();
    };
  }, [playing, userId]);
}

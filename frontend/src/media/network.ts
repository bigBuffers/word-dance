import { readPref } from '@/hooks/useLocalPref';

export const PRELOAD_KEY = 'wd.preload';
type Network = EventTarget & { saveData?: boolean; effectiveType?: string };
export const connection = (navigator as Navigator & { connection?: Network }).connection;

// Safari does not report RAM. Use the middle profile unless a device reports
// a smaller or larger budget. Bound the number of entries and their size.
const ram = (navigator as Navigator & { deviceMemory?: number }).deviceMemory ?? 4;
const MiB = 1024 * 1024;
export const mediaLimits = ram <= 2
  ? { cards: 4, segments: 4, pictures: 16, pictureBytes: 8 * MiB, clips: 32, clipBytes: 4 * MiB }
  : ram >= 8
    ? { cards: 8, segments: 16, pictures: 48, pictureBytes: 24 * MiB, clips: 96, clipBytes: 12 * MiB }
    : { cards: 6, segments: 12, pictures: 40, pictureBytes: 16 * MiB, clips: 80, clipBytes: 8 * MiB };

// iOS may provide no connection estimate. Two consecutive slow clip downloads
// shrink the next windows. Probe again after a short cooldown as networks change.
let slowClips = 0;
let reducedUntil = 0;

export function observeClipDownload(elapsedMs: number): void {
  slowClips = elapsedMs >= 1_200 ? slowClips + 1 : 0;
  if (slowClips >= 2) reducedUntil = Date.now() + 30_000;
}

export function mediaBudget(): number {
  if (!readPref(PRELOAD_KEY, true) || navigator.onLine === false || connection?.saveData || connection?.effectiveType?.includes('2g')) return 0;
  return connection?.effectiveType === '3g' || Date.now() < reducedUntil ? 1 : 2;
}

/** The study window includes the current card. On 3G queue two jobs at most. */
export function cardWindow(): number {
  const slots = mediaBudget();
  return slots === 2 ? mediaLimits.cards : slots * 2;
}

export function clipWindow(): number {
  const slots = mediaBudget();
  return slots === 2 ? mediaLimits.segments : slots * 2;
}

import { readPref } from '@/hooks/useLocalPref';

export const PRELOAD_KEY = 'wd.preload';
type Network = EventTarget & { saveData?: boolean; effectiveType?: string };
export const connection = (navigator as Navigator & { connection?: Network }).connection;

export function mediaBudget(): number {
  if (!readPref(PRELOAD_KEY, true) || navigator.onLine === false || connection?.saveData || connection?.effectiveType?.includes('2g')) return 0;
  return connection?.effectiveType === '3g' ? 1 : 2;
}

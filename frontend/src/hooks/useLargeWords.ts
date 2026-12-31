import { useLocalPref } from './useLocalPref';

/** A device preference like the listening options. No account or server migration required. */
export function useLargeWords() {
  const [enabled, setEnabled] = useLocalPref('wd.largeWords', false);
  return [enabled === true, setEnabled] as const;
}

import { useLayoutEffect, useState } from 'react';
import { readTabState, writeTabState } from './tabCache';

/** Keep committed filters in this session only. Drafts, row selections and open dialogs are transient. */
export function useListFilters<T extends object>(key: string, defaults: T) {
  const [filters, setFilters] = useState(() => readTabState<T>(key) ?? defaults);
  useLayoutEffect(() => writeTabState(key, filters), [key, filters]);
  const update = (changes: Partial<T>) => setFilters((prev) => ({ ...prev, ...changes }));
  return [filters, update] as const;
}

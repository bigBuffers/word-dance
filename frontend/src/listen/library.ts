import { getListenLibraryGroup } from '@/api/endpoints';
import type { ListenItem, ListenWord } from '@/api/types';
import { fetchTabData } from '@/hooks/tabCache';
import { groupSlice } from './groups';

/** Bank and dictionary rows are never assignments. */
export function toItem(word: ListenWord): ListenItem {
  return { ...word, item_id: word.word_id, kind: 'review', done: false, assigned: false };
}

export interface LibraryIndex {
  ids: number[];
  /** The initial GET's signal lives until the user leaves this source. */
  signal: AbortSignal;
}

/** Retrying the same page against an obsolete index cannot succeed. */
export class LibraryChanged extends Error {}

function checkedRows(rows: ListenWord[], index: number[], group: number): ListenItem[] {
  const ids = groupSlice(index, group);
  if (rows.length !== ids.length || rows.some((row, i) => row.word_id !== ids[i])) throw new LibraryChanged();
  return rows.map(toItem);
}

export async function openLibrary(signal: AbortSignal): Promise<{ items: ListenItem[]; library?: LibraryIndex }> {
  const first = await getListenLibraryGroup(0, signal);
  if (Array.isArray(first)) return { items: first.map(toItem) };
  if (!first.word_ids) throw new Error('Missing library index');
  return { items: checkedRows(first.items, first.word_ids, 0), library: { ids: first.word_ids, signal } };
}

/** A manual group switch can join a speculative read in progress. Validate
 * against the original order before playing (the server may have updated). */
export async function readLibraryGroup(library: LibraryIndex, group: number, signal: AbortSignal): Promise<ListenItem[]> {
  const page = await fetchTabData(`listen:library:${group}`, (s) => getListenLibraryGroup(group, s), signal);
  const items = Array.isArray(page) ? groupSlice(page, group) : page.items;
  return checkedRows(items, library.ids, group);
}

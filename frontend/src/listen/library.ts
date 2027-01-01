import { getListenLibraryGroup } from '@/api/endpoints';
import type { ListenItem, ListenWord } from '@/api/types';
import { discardTabData, readTabData } from '@/hooks/tabCache';
import { groupSlice } from './groups';
import { listenSnapshot } from './snapshot';

/** Bank and dictionary rows are never assignments. */
export function toItem(word: ListenWord): ListenItem {
  return { ...word, item_id: word.word_id, kind: 'review', done: false, assigned: false };
}

export interface LibraryIndex {
  ids: number[];
  key: string;
  /** The initial GET's signal lives until the user leaves this source. */
  signal: AbortSignal;
}

/** Retrying the same page against an obsolete index cannot succeed. */
export class LibraryChanged extends Error {}

function matches(rows: ListenWord[], ids: number[]): boolean {
  return rows.length === ids.length && rows.every((row, i) => row.word_id === ids[i]);
}

type FirstGroup = { items: ListenItem[]; ids?: number[] };

export async function openLibrary(signal: AbortSignal, audioKey: string): Promise<{ items: ListenItem[]; library?: LibraryIndex }> {
  const key = `listen:library:${audioKey}`;
  const first = await listenSnapshot<FirstGroup>(key, async (s) => {
    const page = await getListenLibraryGroup(0, s);
    if (Array.isArray(page)) return { items: page.map(toItem) };
    if (!page.word_ids) throw new Error('Missing library index');
    if (!matches(page.items, groupSlice(page.word_ids, 0))) throw new LibraryChanged();
    return { items: page.items.map(toItem), ids: page.word_ids };
  }, signal);
  // Only the data survives a visit. A prior page's aborted signal must not
  // cancel group changes or speculative reads made from a new player.
  return { items: first.items, library: first.ids ? { ids: first.ids, signal, key } : undefined };
}

/** A manual group switch can join a speculative read in progress. Validate
 * against the original order before playing (the server may have updated). */
export async function readLibraryGroup(library: LibraryIndex, group: number, signal: AbortSignal): Promise<ListenItem[]> {
  // A revalidated index can reorder an entire group. Keep only rows matching
  // the exact IDs this player expects, including for background reads.
  const ids = groupSlice(library.ids, group);
  const key = `${library.key}:${group}:${ids.join(',')}`;
  return listenSnapshot(key, async (s) => {
    const page = await getListenLibraryGroup(group, s);
    const rows = Array.isArray(page) ? groupSlice(page, group) : page.items;
    if (!matches(rows, ids)) {
      if (!s.aborted && readTabData<FirstGroup>(library.key)?.ids === library.ids) {
        discardTabData(library.key);
        discardTabData(key);
      }
      throw new LibraryChanged();
    }
    return rows.map(toItem);
  }, signal);
}

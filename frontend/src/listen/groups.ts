// listen/groups — the arithmetic of 磨耳朵 over a set of the bank (FRONTEND.md §5.9; docs/LISTEN_MODE_DESIGN.md §3.1 / §3.2 /
// §3.5; API.md 133): which source the URL names, the fixed groups of 20 a 学习中 / 已认识 set is cut into, and the bookmark —
// the word where the listener stopped, kept on the device per account and per set. No React and no audio; the only side effect
// is localStorage['wd.listenPos'] (through hooks/useLocalPref.ts, whose accessors swallow a storage that is blocked or holds no
// JSON). pages/ListenPage.tsx is a shell around these functions and the player.
//
// Groups and indexes are 0-based here and 1-based on screen. The player only ever holds one group, so `index` below is a place
// in the whole set unless a comment says otherwise.
import type { BankStudyState, ListenSource } from '@/api/types';
import { readPref, removePref, writePref } from '@/hooks/useLocalPref';

/** What `/listen` plays: today's list (endpoint 123) or one of the two bank sets (endpoint 133). */
export type { ListenSource } from '@/api/types';
export const LISTEN_SOURCES: readonly ListenSource[] = ['today', 'learning', 'known'];

/** `?source=` → the source: a missing value and anything else mean today's list. */
export function sourceOf(raw: string | null): ListenSource {
  return LISTEN_SOURCES.find((source) => source === raw) ?? 'today';
}

/** Words per group — fixed: about four or five minutes of 跟着听, and an answer sheet of 听写 that fits a page. */
export const GROUP_SIZE = 20;

/** How many groups a set of `total` words has (the last one is whatever remains; none for an empty set). */
export function groupCount(total: number, size: number = GROUP_SIZE): number {
  return total > 0 ? Math.ceil(total / size) : 0;
}

/** `index` held inside the set: 0 … total − 1 (0 for an empty set, and for anything that is not a finite number). */
export function clampIndex(index: number, total: number): number {
  if (!Number.isFinite(index)) return 0;
  return Math.max(0, Math.min(total - 1, Math.trunc(index)));
}

/** The group word `index` belongs to. */
export function groupOf(index: number, size: number = GROUP_SIZE): number {
  return Math.floor(Math.max(0, index) / size);
}

/** The words of group `group` as the half-open range [start, end) of the set; a group beyond the set is its last one. */
export function groupBounds(group: number, total: number, size: number = GROUP_SIZE): { start: number; end: number } {
  const start = clampIndex(group, groupCount(total, size)) * size;
  return { start, end: Math.min(total, start + size) };
}

/** The words of group `group` (a new array). */
export function groupSlice<T>(items: readonly T[], group: number, size: number = GROUP_SIZE): T[] {
  const { start, end } = groupBounds(group, items.length, size);
  return items.slice(start, end);
}

// ---- the bookmark ------------------------------------------------------------------------------------------------------

/**
 * localStorage key of the bookmarks (FRONTEND §3): one object `{[userId]: {learning?: ListenBookmark, known?: ListenBookmark}}`.
 * Per account because one device serves several (the app switches guardian ⇄ child without a sign-out), and never part of
 * `wd.listen` — that object is the options, shared by every source and rewritten whole on each change.
 */
export const LISTEN_POS_KEY = 'wd.listenPos';

/** Where the listener stopped in a set: the word, and its place in the set at that time (used when the word has left the set). */
export interface ListenBookmark {
  word_id: number;
  index: number;
}

export type ListenPositions = Record<string, Partial<Record<BankStudyState, ListenBookmark>>>;

const SETS: readonly BankStudyState[] = ['learning', 'known'];
const USER_KEY = /^[1-9]\d*$/;
/** A row id of the server: a positive integer. */
const isId = (value: unknown): value is number => Number.isSafeInteger(value) && (value as number) > 0;

function bookmarkOf(raw: unknown): ListenBookmark | null {
  if (raw === null || typeof raw !== 'object') return null;
  const { word_id, index } = raw as Record<string, unknown>;
  if (!isId(word_id) || !Number.isSafeInteger(index) || (index as number) < 0) return null;
  return { word_id, index: index as number };
}

/** Whatever localStorage['wd.listenPos'] holds → the bookmarks in it that are well-formed; everything else is dropped. */
export function sanitizePositions(raw: unknown): ListenPositions {
  const out: ListenPositions = {};
  if (raw === null || typeof raw !== 'object' || Array.isArray(raw)) return out;
  for (const [user, sets] of Object.entries(raw)) {
    if (!USER_KEY.test(user) || sets === null || typeof sets !== 'object') continue;
    const mine: Partial<Record<BankStudyState, ListenBookmark>> = {};
    for (const state of SETS) {
      const bookmark = bookmarkOf((sets as Record<string, unknown>)[state]);
      if (bookmark) mine[state] = bookmark;
    }
    if (Object.keys(mine).length > 0) out[user] = mine;
  }
  return out;
}

const stored = (): ListenPositions => sanitizePositions(readPref<unknown>(LISTEN_POS_KEY, null));

/** This account's bookmark of the set, or null (nothing stored, storage unreadable, another account's entry). */
export function readBookmark(userId: number, state: BankStudyState): ListenBookmark | null {
  return stored()[String(userId)]?.[state] ?? null;
}

/** Stores the bookmark; the other set and the other accounts keep theirs, and whatever was not a bookmark is gone after it. */
export function writeBookmark(userId: number, state: BankStudyState, bookmark: ListenBookmark): void {
  const next = bookmarkOf(bookmark);
  if (!isId(userId) || !next) return;
  const all = stored();
  all[String(userId)] = { ...all[String(userId)], [state]: next };
  writePref(LISTEN_POS_KEY, all);
}

/** Forgets this account's bookmark of the set (the set was heard to its end); the key goes with the last bookmark. */
export function clearBookmark(userId: number, state: BankStudyState): void {
  const all = stored();
  const mine = all[String(userId)];
  if (!mine?.[state]) return;
  delete mine[state];
  if (Object.keys(mine).length === 0) delete all[String(userId)];
  if (Object.keys(all).length === 0) removePref(LISTEN_POS_KEY);
  else writePref(LISTEN_POS_KEY, all);
}

/**
 * The bookmark's place in the set as it is now: where its word is — words join a set at the front and leave it anywhere, so
 * the stored place drifts and the word does not —, else the stored place, held inside a set that shrank. Null without a
 * bookmark or in an empty set.
 */
export function bookmarkIndex(bookmark: ListenBookmark | null, items: readonly { word_id: number }[]): number | null {
  if (!bookmark || items.length === 0) return null;
  const found = items.findIndex((item) => item.word_id === bookmark.word_id);
  return found >= 0 ? found : clampIndex(bookmark.index, items.length);
}

/** Where a set is entered: the group to open, the word of that group to start on, and — when a bookmark led there — the place in the set that is. */
export interface ResumePoint {
  group: number;
  offset: number;
  index: number | null;
}

/**
 * Where a set that has just arrived is entered. Without a bookmark: the first word of the first group (`index: null`). With
 * one: the group of the bookmarked word — at that word when `atWord` (跟着听), at the group's first word otherwise (听写: a
 * dictation is checked group by group, so it is taken from the top).
 */
export function resumePoint(bookmark: ListenBookmark | null, items: readonly { word_id: number }[], atWord: boolean, size: number = GROUP_SIZE): ResumePoint {
  const at = bookmarkIndex(bookmark, items);
  if (at === null) return { group: 0, offset: 0, index: null };
  const group = groupOf(at, size);
  const { start } = groupBounds(group, items.length, size);
  const offset = atWord ? at - start : 0;
  return { group, offset, index: start + offset };
}

/**
 * What the bookmark of a set should hold while group `group` is on stage: the word being read (`offset`: its place in the
 * group); once the group is finished, the first word of the next group; null once the last group is finished — the set was
 * heard to its end and the bookmark goes.
 */
export function standingAt(group: number, offset: number, finished: boolean, total: number, size: number = GROUP_SIZE): number | null {
  const { start, end } = groupBounds(group, total, size);
  if (finished) return end < total ? end : null;
  return Math.max(start, Math.min(end - 1, start + Math.trunc(offset)));
}

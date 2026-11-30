// listen/groups (FRONTEND §5.9): the source the URL names, the groups of 20 a bank set is cut into — count, bounds, the last
// short group, the group of a word —, and the bookmark in localStorage['wd.listenPos']: read / write / clear per account and per
// set, whatever else the key holds; where a bookmark leads in a set that has changed since; where a set is entered; and what
// the bookmark holds while a group plays and once it is finished.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  bookmarkIndex,
  clampIndex,
  clearBookmark,
  GROUP_SIZE,
  groupBounds,
  groupCount,
  groupOf,
  groupSlice,
  LISTEN_POS_KEY,
  LISTEN_SOURCES,
  readBookmark,
  resumePoint,
  sanitizePositions,
  sourceOf,
  standingAt,
  writeBookmark,
} from './groups';

const words = (n: number, firstId = 1) => Array.from({ length: n }, (_, i) => ({ word_id: firstId + i }));
const raw = () => window.localStorage.getItem(LISTEN_POS_KEY);
const held = () => JSON.parse(raw() ?? 'null') as unknown;

describe('sourceOf', () => {
  it('takes the three sources and reads everything else — a missing value included — as today', () => {
    expect(LISTEN_SOURCES).toEqual(['today', 'learning', 'known']);
    expect(sourceOf('today')).toBe('today');
    expect(sourceOf('learning')).toBe('learning');
    expect(sourceOf('known')).toBe('known');
    for (const other of [null, '', 'new', 'mastered', 'Learning', ' known', 'known ', 'today,known', 'toString', '__proto__']) expect(sourceOf(other)).toBe('today');
  });
});

describe('the groups of a set', () => {
  it('are 20 words each', () => {
    expect(GROUP_SIZE).toBe(20);
  });

  it('counts them: none for an empty set, one up to 20 words, and the remainder makes a last group', () => {
    expect([0, 1, 19, 20, 21, 40, 41, 983, 1643].map((n) => groupCount(n))).toEqual([0, 1, 1, 1, 2, 2, 3, 50, 83]);
    expect(groupCount(-3)).toBe(0);
    expect(groupCount(7, 3)).toBe(3);
  });

  it('bounds group k as [k·20, (k+1)·20), the last one ending with the set', () => {
    expect(groupBounds(0, 983)).toEqual({ start: 0, end: 20 });
    expect(groupBounds(1, 983)).toEqual({ start: 20, end: 40 });
    expect(groupBounds(48, 983)).toEqual({ start: 960, end: 980 });
    expect(groupBounds(49, 983)).toEqual({ start: 980, end: 983 }); // 983 = 49 × 20 + 3
    expect(groupBounds(0, 20)).toEqual({ start: 0, end: 20 });
    expect(groupBounds(1, 21)).toEqual({ start: 20, end: 21 }); // a last group of one word
    expect(groupBounds(0, 9)).toEqual({ start: 0, end: 9 });
    expect(groupBounds(2, 7, 3)).toEqual({ start: 6, end: 7 });
  });

  it('holds a group that is not in the set inside it', () => {
    expect(groupBounds(50, 983)).toEqual({ start: 980, end: 983 }); // beyond the last
    expect(groupBounds(-1, 983)).toEqual({ start: 0, end: 20 });
    expect(groupBounds(Number.NaN, 983)).toEqual({ start: 0, end: 20 });
    expect(groupBounds(3, 0)).toEqual({ start: 0, end: 0 }); // an empty set has no words in any group
  });

  it('every word is in exactly one group, in order, for sets around the group borders', () => {
    for (const total of [1, 19, 20, 21, 39, 40, 41, 100, 983]) {
      const seen: number[] = [];
      for (let g = 0; g < groupCount(total); g += 1) {
        const { start, end } = groupBounds(g, total);
        expect(end - start).toBeGreaterThan(0);
        expect(end - start).toBeLessThanOrEqual(GROUP_SIZE);
        for (let i = start; i < end; i += 1) {
          expect(groupOf(i)).toBe(g);
          seen.push(i);
        }
      }
      expect(seen).toEqual(Array.from({ length: total }, (_, i) => i));
    }
  });

  it('finds the group of a word', () => {
    expect([0, 19, 20, 39, 40, 982].map((i) => groupOf(i))).toEqual([0, 0, 1, 1, 2, 49]);
    expect(groupOf(-4)).toBe(0);
    expect(groupOf(7, 3)).toBe(2);
  });

  it('slices the words of a group without touching the set', () => {
    const set = words(45);
    expect(groupSlice(set, 0).map((w) => w.word_id)).toEqual(Array.from({ length: 20 }, (_, i) => i + 1));
    expect(groupSlice(set, 2).map((w) => w.word_id)).toEqual([41, 42, 43, 44, 45]);
    expect(groupSlice(set, 9).map((w) => w.word_id)).toEqual([41, 42, 43, 44, 45]); // held inside the set
    expect(groupSlice(words(9), 0)).toHaveLength(9);
    expect(groupSlice([], 0)).toEqual([]);
    expect(set).toHaveLength(45);
  });

  it('clamps an index into the set', () => {
    expect(clampIndex(5, 10)).toBe(5);
    expect(clampIndex(10, 10)).toBe(9);
    expect(clampIndex(999, 10)).toBe(9);
    expect(clampIndex(-1, 10)).toBe(0);
    expect(clampIndex(3.9, 10)).toBe(3);
    expect(clampIndex(4, 0)).toBe(0);
    expect(clampIndex(Number.NaN, 10)).toBe(0);
    expect(clampIndex(Number.POSITIVE_INFINITY, 10)).toBe(0);
  });
});

describe('the bookmark store', () => {
  beforeEach(() => window.localStorage.clear());
  afterEach(() => window.localStorage.clear());

  it('has nothing before anything was written', () => {
    expect(readBookmark(1, 'learning')).toBeNull();
    expect(readBookmark(1, 'known')).toBeNull();
    expect(raw()).toBeNull(); // reading writes nothing
  });

  it('keeps one bookmark per account and per set under the one key', () => {
    writeBookmark(1, 'learning', { word_id: 501, index: 47 });
    writeBookmark(1, 'known', { word_id: 77, index: 3 });
    writeBookmark(2, 'learning', { word_id: 9, index: 0 });
    expect(held()).toEqual({ '1': { learning: { word_id: 501, index: 47 }, known: { word_id: 77, index: 3 } }, '2': { learning: { word_id: 9, index: 0 } } });
    expect(readBookmark(1, 'learning')).toEqual({ word_id: 501, index: 47 });
    expect(readBookmark(1, 'known')).toEqual({ word_id: 77, index: 3 });
    expect(readBookmark(2, 'learning')).toEqual({ word_id: 9, index: 0 });
    expect(readBookmark(2, 'known')).toBeNull(); // the guardian's 已认识 is not the child's
    expect(readBookmark(3, 'learning')).toBeNull();
    expect(Object.keys(window.localStorage)).toEqual([LISTEN_POS_KEY]);
  });

  it('a later write replaces the bookmark of that account and set only', () => {
    writeBookmark(1, 'learning', { word_id: 501, index: 47 });
    writeBookmark(2, 'learning', { word_id: 9, index: 0 });
    writeBookmark(1, 'learning', { word_id: 502, index: 48 });
    expect(readBookmark(1, 'learning')).toEqual({ word_id: 502, index: 48 });
    expect(readBookmark(2, 'learning')).toEqual({ word_id: 9, index: 0 });
  });

  it('stores the two fields and nothing else of what it is handed', () => {
    writeBookmark(1, 'known', { word_id: 5, index: 2, display: 'secret' } as never);
    expect(held()).toEqual({ '1': { known: { word_id: 5, index: 2 } } });
  });

  it('writes nothing for an account or a bookmark that cannot be one', () => {
    writeBookmark(0, 'learning', { word_id: 5, index: 2 });
    writeBookmark(-1, 'learning', { word_id: 5, index: 2 });
    writeBookmark(1.5, 'learning', { word_id: 5, index: 2 });
    writeBookmark(Number.NaN, 'learning', { word_id: 5, index: 2 });
    writeBookmark(1, 'learning', { word_id: 0, index: 2 });
    writeBookmark(1, 'learning', { word_id: 5, index: -1 });
    writeBookmark(1, 'learning', { word_id: 5.5, index: 2 });
    writeBookmark(1, 'learning', { word_id: 5, index: Number.NaN });
    expect(raw()).toBeNull();
  });

  it('clears one bookmark, leaves the others, and removes the key with the last one', () => {
    writeBookmark(1, 'learning', { word_id: 501, index: 47 });
    writeBookmark(1, 'known', { word_id: 77, index: 3 });
    writeBookmark(2, 'known', { word_id: 8, index: 1 });
    clearBookmark(1, 'learning');
    expect(held()).toEqual({ '1': { known: { word_id: 77, index: 3 } }, '2': { known: { word_id: 8, index: 1 } } });
    clearBookmark(1, 'learning'); // nothing to clear: nothing rewritten
    clearBookmark(3, 'known');
    expect(held()).toEqual({ '1': { known: { word_id: 77, index: 3 } }, '2': { known: { word_id: 8, index: 1 } } });
    clearBookmark(1, 'known');
    expect(held()).toEqual({ '2': { known: { word_id: 8, index: 1 } } }); // an account without a bookmark has no entry
    clearBookmark(2, 'known');
    expect(raw()).toBeNull();
  });

  it('survives a key that holds no JSON, or JSON of another shape', () => {
    for (const junk of ['{oops', '', 'null', '7', '"text"', '[]', '[{"learning":{"word_id":1,"index":0}}]', '{"1":null}', '{"1":7}', '{"1":[]}', '{"1":{"learning":null}}', '{"mode":"follow","sentence":true}']) {
      window.localStorage.setItem(LISTEN_POS_KEY, junk);
      expect(readBookmark(1, 'learning')).toBeNull();
      expect(readBookmark(1, 'known')).toBeNull();
      clearBookmark(1, 'learning');
      expect(raw()).toBe(junk); // nothing of mine in it: left alone
    }
    window.localStorage.setItem(LISTEN_POS_KEY, '{oops');
    writeBookmark(1, 'learning', { word_id: 5, index: 2 });
    expect(held()).toEqual({ '1': { learning: { word_id: 5, index: 2 } } }); // the first write starts over
    expect(readBookmark(1, 'learning')).toEqual({ word_id: 5, index: 2 });
  });

  it('keeps the well-formed bookmarks of a damaged object and drops the rest on the next write', () => {
    window.localStorage.setItem(
      LISTEN_POS_KEY,
      JSON.stringify({
        '1': { learning: { word_id: 501, index: 47 }, known: { word_id: '77', index: 3 }, new: { word_id: 1, index: 0 } },
        '2': { learning: { word_id: 9, index: -1 }, known: { word_id: 8, index: 1.5 } },
        '03': { learning: { word_id: 4, index: 0 } },
        child: { learning: { word_id: 4, index: 0 } },
        '4': { learning: { word_id: 4 } },
        '5': { known: { word_id: 6, index: 2, extra: true } },
      }),
    );
    expect(readBookmark(1, 'learning')).toEqual({ word_id: 501, index: 47 });
    expect(readBookmark(1, 'known')).toBeNull(); // a word id that is no number
    expect(readBookmark(2, 'learning')).toBeNull(); // a negative place
    expect(readBookmark(2, 'known')).toBeNull(); // a place that is no integer
    expect(readBookmark(3, 'learning')).toBeNull(); // '03' is nobody's id
    expect(readBookmark(4, 'learning')).toBeNull(); // no place
    expect(readBookmark(5, 'known')).toEqual({ word_id: 6, index: 2 });
    writeBookmark(2, 'known', { word_id: 8, index: 1 });
    expect(held()).toEqual({ '1': { learning: { word_id: 501, index: 47 } }, '2': { known: { word_id: 8, index: 1 } }, '5': { known: { word_id: 6, index: 2 } } });
  });

  it('sanitizePositions returns an empty table for anything that is no object of accounts', () => {
    for (const junk of [null, undefined, 0, 'x', true, [], [{ learning: { word_id: 1, index: 0 } }], { a: 1 }, { '1': 'x' }, { '1': {} }, { '1': { learning: [] } }]) expect(sanitizePositions(junk)).toEqual({});
    expect(sanitizePositions({ '12': { known: { word_id: 3, index: 0 } } })).toEqual({ '12': { known: { word_id: 3, index: 0 } } });
  });

  it('a storage that throws reads as empty and swallows the writes', () => {
    const getItem = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    const setItem = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    expect(readBookmark(1, 'learning')).toBeNull();
    expect(() => writeBookmark(1, 'learning', { word_id: 5, index: 2 })).not.toThrow();
    expect(() => clearBookmark(1, 'learning')).not.toThrow();
    expect(setItem).toHaveBeenCalledTimes(1);
    getItem.mockRestore();
    setItem.mockRestore();
  });
});

describe('where a bookmark leads', () => {
  const set = words(45, 101); // word ids 101 … 145

  it('nowhere without a bookmark, or in an empty set', () => {
    expect(bookmarkIndex(null, set)).toBeNull();
    expect(bookmarkIndex({ word_id: 101, index: 0 }, [])).toBeNull();
  });

  it('to its word, wherever that is now', () => {
    expect(bookmarkIndex({ word_id: 130, index: 29 }, set)).toBe(29);
    expect(bookmarkIndex({ word_id: 130, index: 2 }, set)).toBe(29); // words joined the set in front of it since
    expect(bookmarkIndex({ word_id: 101, index: 40 }, set)).toBe(0); // or left it
    expect(bookmarkIndex({ word_id: 145, index: 0 }, set)).toBe(44);
  });

  it('to the stored place when the word has left the set, held inside a set that shrank', () => {
    expect(bookmarkIndex({ word_id: 999, index: 29 }, set)).toBe(29);
    expect(bookmarkIndex({ word_id: 999, index: 44 }, set)).toBe(44);
    expect(bookmarkIndex({ word_id: 999, index: 45 }, set)).toBe(44); // one past the end
    expect(bookmarkIndex({ word_id: 999, index: 982 }, set)).toBe(44);
    expect(bookmarkIndex({ word_id: 999, index: 982 }, words(1))).toBe(0);
  });
});

describe('where a set is entered', () => {
  const set = words(45, 101);

  it('at the first word of the first group without a bookmark', () => {
    expect(resumePoint(null, set, true)).toEqual({ group: 0, offset: 0, index: null });
    expect(resumePoint(null, set, false)).toEqual({ group: 0, offset: 0, index: null });
    expect(resumePoint({ word_id: 101, index: 3 }, [], true)).toEqual({ group: 0, offset: 0, index: null });
  });

  it('at the bookmarked word, in its group', () => {
    expect(resumePoint({ word_id: 130, index: 29 }, set, true)).toEqual({ group: 1, offset: 9, index: 29 });
    expect(resumePoint({ word_id: 120, index: 19 }, set, true)).toEqual({ group: 0, offset: 19, index: 19 }); // the last word of a group
    expect(resumePoint({ word_id: 121, index: 20 }, set, true)).toEqual({ group: 1, offset: 0, index: 20 }); // the first of the next
    expect(resumePoint({ word_id: 145, index: 44 }, set, true)).toEqual({ group: 2, offset: 4, index: 44 }); // in the short last group
    expect(resumePoint({ word_id: 101, index: 0 }, set, true)).toEqual({ group: 0, offset: 0, index: 0 });
  });

  it('at the first word of that group when the group is taken from the top', () => {
    expect(resumePoint({ word_id: 130, index: 29 }, set, false)).toEqual({ group: 1, offset: 0, index: 20 });
    expect(resumePoint({ word_id: 145, index: 44 }, set, false)).toEqual({ group: 2, offset: 0, index: 40 });
    expect(resumePoint({ word_id: 107, index: 6 }, set, false)).toEqual({ group: 0, offset: 0, index: 0 });
  });

  it('by the stored place, clamped, when the word is gone', () => {
    expect(resumePoint({ word_id: 999, index: 29 }, set, true)).toEqual({ group: 1, offset: 9, index: 29 });
    expect(resumePoint({ word_id: 999, index: 500 }, set, true)).toEqual({ group: 2, offset: 4, index: 44 }); // the last word of a set that shrank
    expect(resumePoint({ word_id: 999, index: 500 }, words(9), true)).toEqual({ group: 0, offset: 8, index: 8 }); // down to a single group
    expect(resumePoint({ word_id: 999, index: 500 }, set, false)).toEqual({ group: 2, offset: 0, index: 40 });
  });
});

describe('what the bookmark holds', () => {
  it('the word being read: its place in the set', () => {
    expect(standingAt(0, 0, false, 45)).toBe(0);
    expect(standingAt(0, 19, false, 45)).toBe(19);
    expect(standingAt(1, 0, false, 45)).toBe(20);
    expect(standingAt(1, 9, false, 45)).toBe(29);
    expect(standingAt(2, 4, false, 45)).toBe(44);
    expect(standingAt(0, 5, false, 9)).toBe(5); // a set of one group
  });

  it('never a word outside the group on stage', () => {
    expect(standingAt(2, 7, false, 45)).toBe(44); // the short group has five words
    expect(standingAt(1, -3, false, 45)).toBe(20);
    expect(standingAt(0, 25, false, 45)).toBe(19);
  });

  it('the first word of the next group once a group is finished', () => {
    expect(standingAt(0, 19, true, 45)).toBe(20);
    expect(standingAt(1, 19, true, 45)).toBe(40);
    expect(standingAt(0, 19, true, 21)).toBe(20); // a last group of one word
    expect(standingAt(0, 0, true, 45)).toBe(20); // whatever word the player stopped on
  });

  it('nothing once the last group is finished', () => {
    expect(standingAt(2, 4, true, 45)).toBeNull();
    expect(standingAt(0, 8, true, 9)).toBeNull();
    expect(standingAt(0, 19, true, 20)).toBeNull();
    expect(standingAt(1, 19, true, 40)).toBeNull();
  });
});

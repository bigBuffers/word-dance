// This is a day's public text, never an authenticated session. The offline
// reader is not allowed to populate API caches or authorize a network write.
import type { MeResponse } from '@/api/endpoints';
import type { StudyItem, TodayResponse } from '@/api/types';
import { readPref, removePref, writePref } from '@/hooks/useLocalPref';
import type { GradeEvent } from './queue';
import { localDateOf } from '@/utils/srsPreview';

export const LOCAL_STUDY = 'wd.localStudy';
const SLOT = 'local';
const DECK_CHANGED = 'wd.localDeckChange';
const STORE = 'recent';
const MAX_CARDS = 100;
export type LocalCard = {
  expected?: GradeEvent['expected'];
  id: number; word: number; display: string; phonetic: string | null; meaning: string;
  example: string; exampleZh: string; screen: boolean; due: string | null; skips: number;
};
export interface LocalDeck {
  owner: string; uid: number; createdAt: string; zone: string; day: string; batch: number;
  saved: number; accent: 'en-US' | 'en-GB'; cards: LocalCard[];
}
let connection: Promise<IDBDatabase> | undefined;
export function studyDatabase(): Promise<IDBDatabase> {
  return connection ??= new Promise<IDBDatabase>((resolve, reject) => {
    const request = indexedDB.open('wd.study.v1', 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE);
    request.onsuccess = () => {
      const db = request.result;
      db.onversionchange = db.onclose = () => { db.close(); connection = undefined; };
      resolve(db);
    };
    request.onerror = () => reject(request.error);
  }).catch((error: unknown) => { connection = undefined; throw error; });
}

let account: Pick<LocalDeck, 'owner' | 'uid' | 'createdAt' | 'zone' | 'accent'> | undefined;
const listeners = new Set<() => void>();
function notify() { for (const cb of listeners) cb(); }
export function observeDeck(update: () => void) {
  listeners.add(update);
  return () => { listeners.delete(update); };
}
function permission(): string {
  return readPref<string>(LOCAL_STUDY, '');
}
export function localStudyEnabled(): boolean {
  return !!account && permission() === account.owner;
}
export function localDeckValid(deck: LocalDeck): boolean {
  try {
    const age = Date.now() - deck.saved;
    return typeof deck.createdAt === 'string' && (deck.accent === 'en-US' || deck.accent === 'en-GB') &&
      deck.owner === JSON.stringify([deck.uid, deck.createdAt, deck.zone]) && deck.owner === permission() && Number.isSafeInteger(deck.uid) && deck.uid > 0 &&
      Number.isSafeInteger(deck.batch) && deck.batch > 0 && age >= 0 && age < 86_400_000 &&
      deck.day === localDateOf(new Date(), deck.zone);
  } catch { return false; }
}

// All read-modify-write operations run in a single transaction, including
// permission changes in other tabs and reconciliation with a later /me.
async function updateDeck(update: (old: LocalDeck | undefined) => LocalDeck | null | undefined) {
  try {
    const db = await studyDatabase();
    let changed = false;
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE, 'readwrite');
      const store = tx.objectStore(STORE);
      tx.oncomplete = () => resolve();
      tx.onabort = () => reject(tx.error);
      const read = store.get(SLOT);
      read.onsuccess = () => {
        const next = update(read.result as LocalDeck | undefined);
        changed = next !== undefined;
        if (next === null) store.delete(SLOT);
        else if (next) store.put(next, SLOT);
      };
    });
    if (changed) {
      notify();
      writePref(DECK_CHANGED, Date.now());
    }
    return true;
  } catch { return false; }
}

export async function readLocalDeck(): Promise<LocalDeck | undefined> {
  if (!permission()) return;
  try {
    const db = await studyDatabase();
    const deck = await new Promise<LocalDeck | undefined>((resolve, reject) => {
      const req = db.transaction(STORE).objectStore(STORE).get(SLOT);
      req.onsuccess = () => resolve(req.result as LocalDeck | undefined);
      req.onerror = () => reject(req.error);
    });
    if (!deck) return;
    if (!localDeckValid(deck) || !Array.isArray(deck.cards) || deck.cards.length > MAX_CARDS ||
        deck.cards.some((c) => !Number.isSafeInteger(c.id) || c.id <= 0 || !Number.isSafeInteger(c.word) ||
          typeof c.screen !== 'boolean' || typeof c.display !== 'string' || (c.due !== null && !Number.isFinite(Date.parse(c.due))) ||
          !Number.isSafeInteger(c.skips) || (c.expected && (![0, 1].includes(c.expected.step) ||
            (c.expected.last_graded_at !== null && !Number.isFinite(Date.parse(c.expected.last_graded_at))))) ||
          typeof c.meaning !== 'string' || typeof c.example !== 'string' || typeof c.exampleZh !== 'string' ||
          (c.phonetic !== null && typeof c.phonetic !== 'string'))) {
      void updateDeck((old) => old?.owner === deck.owner && old?.saved === deck.saved ? null : undefined);
      return;
    }
    return deck;
  } catch { return; }
}

export function disableLocalStudy() {
  const owner = permission();
  removePref(LOCAL_STUDY);
  notify();
  if (owner) void updateDeck((old) => old?.owner === owner && permission() !== owner ? null : undefined);
}
export function disconnectLocalStudy() {
  account = undefined;
  disableLocalStudy();
}
export function enableLocalStudy(): boolean {
  if (!account) return false;
  writePref(LOCAL_STUDY, account.owner);
  notify();
  return localStudyEnabled();
}

export function connectLocalStudy(me: MeResponse, owner: string) {
  if (permission() && permission() !== owner) disableLocalStudy();
  account = { owner, uid: me.user.id, createdAt: me.user.created_at, zone: me.settings.timezone, accent: me.settings.accent };
  if (!localStudyEnabled() || !me.landing) return;
  const { today, progress } = me.landing;
  // Reapply the server's order/due times before any offline replay. New
  // assignments need a subsequent full read before their text is available.
  void updateDeck((old) => {
    if (!old || old.owner !== owner) return;
    if (!localDeckValid(old) || !today.batch?.gradable || today.batch.id !== old.batch || !progress) return null;
    const byId = new Map(old.cards.map((card) => [card.id, card]));
    const cards = progress.flatMap(([id, word, result, skips, , step, due]) => {
      const card = byId.get(id);
      if (!card || word !== card.word || result !== null) return [];
      return [{ ...card, skips, due: step === 1 ? due : null }];
    });
    return cards.length ? { ...old, cards } : null;
  });
}

function project(it: StudyItem): LocalCard {
  const w = it.word;
  const example = it.content?.examples[0];
  return {
    ...(it.kind !== 'screen' && it.mine && { expected: { step: it.mine.srs.step, last_graded_at: it.mine.srs.last_graded_at } }),
    id: it.item_id, word: w.id, display: w.display, phonetic: w.phonetic,
    meaning: it.content?.meaning_zh || w.translation_short || w.translation || w.definition || '',
    example: example?.en ?? '', exampleZh: example?.zh ?? '', screen: it.kind === 'screen',
    due: it.requeue_at, skips: it.skip_count,
  };
}

export function saveLocalDeck(data: TodayResponse) {
  const who = account;
  if (!who || who.owner !== permission()) return;
  const batch = data.batch;
  const cards = batch?.gradable && batch.local_date === data.local_date && batch.items.length <= MAX_CARDS
    ? batch.items.filter((it) => it.word.is_public && it.result === null).map(project) : [];
  const next = batch && cards.length ? { ...who, saved: Date.now(), day: data.local_date, batch: batch.id, cards } : null;
  return updateDeck((old) => {
    if (who.owner !== permission() || account?.owner !== who.owner) return;
    if (!next || !localDeckValid(next)) return old?.owner === who.owner ? null : undefined;
    return next;
  });
}

export function reconcileLocalCard(id: number, result: string | null, due: string | null, skips: number, expected?: GradeEvent['expected']) {
  if (!localStudyEnabled()) return;
  const owner = account?.owner;
  return updateDeck((old) => {
    if (!old || old.owner !== owner || !localDeckValid(old) || !old.cards.some((c) => c.id === id)) return;
    const cards = old.cards.flatMap((card) => card.id !== id ? [card] : result === null ? [{ ...card, due, skips, expected: expected ?? card.expected }] : []);
    return cards.length ? { ...old, cards } : null;
  });
}
window.addEventListener('storage', (event) => {
  if (event.key === LOCAL_STUDY || event.key === DECK_CHANGED || event.key === null) notify();
});

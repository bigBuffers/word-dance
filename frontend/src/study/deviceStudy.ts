// A single short-lived snapshot. It is never a login credential or a source
// of truth for grades. Only the authenticated landing reply can unlock reuse.
import { STUDY_KEY } from '@/api/cacheChanges';
import type { MeResponse } from '@/api/endpoints';
import type { TodayResponse } from '@/api/types';
import { readPref } from '@/hooks/useLocalPref';
import { mirrorTabData, onTabReset, readTabData, tabSession, writeTabData } from '@/hooks/tabCache';
import { startTiming } from '@/perf/local';

export const DEVICE_STUDY = 'wd.deviceStudy';
const MAX_AGE = 5 * 60_000;
const STORE = 'recent';
type Entry = { owner: string; saved: number; data: TodayResponse };
let identity = '';
let revision = 0;
let restoring: Promise<void> | undefined;
let timer: ReturnType<typeof setTimeout> | undefined;
let connection: Promise<IDBDatabase> | undefined;

function database(): Promise<IDBDatabase> {
  return connection ??= new Promise<IDBDatabase>((resolve, reject) => {
    const request = indexedDB.open('wd.study.v1', 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE);
    request.onsuccess = () => {
      const db = request.result;
      db.onversionchange = () => { db.close(); connection = undefined; };
      db.onclose = () => { connection = undefined; };
      resolve(db);
    };
    request.onerror = () => reject(request.error);
  });
}

async function change(entry?: Entry) {
  const ticket = ++revision;
  clearTimeout(timer);
  try {
    const db = await database();
    if (ticket !== revision) return;
    const store = db.transaction(STORE, 'readwrite').objectStore(STORE);
    if (entry) {
      store.put(entry, 'today');
      timer = setTimeout(() => { if (ticket === revision) void change(); }, MAX_AGE);
    } else store.delete('today');
  } catch { /* Private browsing or a denied quota must never block learning. */ }
}

export function clearDeviceStudy() {
  identity = '';
  restoring = undefined;
  void change();
}

export function setDeviceStudy(enabled: boolean) {
  if (!enabled) void change();
  else save(readTabData(STUDY_KEY));
}

function save(value: unknown) {
  if (!identity || !readPref(DEVICE_STUDY, true)) return;
  const data = value as TodayResponse | undefined;
  const batch = data?.batch;
  if (!data || !batch?.gradable || !Array.isArray(batch.items) || batch.items.length > 100 || batch.counts.done >= batch.counts.total ||
      batch.items.some((item) => !item.word.is_public || item.word.confusables?.length || item.content_state === 'queued')) {
    void change();
    return;
  }
  // Omit personal notes, the original input and suggestions. The study
  // view uses the review state, never these editing fields.
  const items = batch.items.map((item) => ({
    ...item, mine: item.mine && {
      ...item.mine, note: null, input_text: null, attention_msg: null, suggested_word: null,
    },
  }));
  void change({ owner: identity, saved: Date.now(), data: { ...data, batch: { ...batch, items } } });
}

mirrorTabData(STUDY_KEY, save);
onTabReset((dayChanged) => {
  if (!identity) return;
  if (dayChanged) void change();
  else clearDeviceStudy();
});
window.addEventListener('storage', (event) => {
  if ((event.key === DEVICE_STUDY && !readPref(DEVICE_STUDY, true)) || event.key === null) void change();
});

type Landing = NonNullable<MeResponse['landing']>;
export function matchesLanding(data: TodayResponse, { today, progress }: Landing) {
  const batch = data.batch;
  const expected = today.batch;
  if (!expected?.gradable || !batch?.gradable || !progress || batch.id !== expected.id ||
      batch.local_date !== today.local_date || batch.timezone !== expected.timezone ||
      batch.built_at !== expected.built_at || batch.status !== expected.status ||
      batch.completed_at !== expected.completed_at || batch.counts.total !== expected.counts.total ||
      batch.counts.done !== expected.counts.done || batch.counts.pending_content !== expected.counts.pending_content ||
      batch.items.length !== progress.length || batch.items.length !== expected.counts.total) return false;
  const rows = new Map(batch.items.map((card) => [card.item_id, card]));
  if (rows.size !== progress.length || new Set(progress.map(([id]) => id)).size !== rows.size) return false;
  return progress.every(([id, word, result, skips, state, step, due]) => {
    const item = rows.get(id);
    return item?.word.is_public && item.word.id === word && item.result === result && item.skip_count === skips &&
      (item.mine?.state ?? null) === state && (item.mine?.srs.step ?? null) === step &&
      (item.mine?.srs.due_at ?? null) === due &&
      (!item.requeue_at || Date.parse(item.requeue_at) > Date.now());
  });
}

async function restore(landing: Landing) {
  const owner = tabSession();
  const ticket = revision;
  const finish = startTiming('resume');
  try {
    const db = await database();
    const entry = await new Promise<Entry | undefined>((resolve, reject) => {
      const req = db.transaction(STORE).objectStore(STORE).get('today');
      req.onsuccess = () => resolve(req.result as Entry | undefined);
      req.onerror = () => reject(req.error);
    });
    if (!entry || owner !== tabSession() || ticket !== revision || readTabData(STUDY_KEY)) return;
    const age = Date.now() - entry.saved;
    if (entry.owner !== identity || !(age >= 0 && age < MAX_AGE) || !matchesLanding(entry.data, landing)) {
      void change();
      return;
    }
    // A confirmed grade patches a row in place. Restore the server's latest
    // order (including skips and requeues) before showing the next card.
    const batch = entry.data.batch!;
    const byId = new Map(batch.items.map((item) => [item.item_id, item]));
    batch.items = landing.progress!.map(([id]) => byId.get(id)!);
    // Paint immediately but keep the ordinary background refresh on entry.
    writeTabData(STUDY_KEY, entry.data, owner, true);
    clearTimeout(timer);
    timer = setTimeout(() => { if (ticket === revision) void change(); }, MAX_AGE - age);
    finish();
  } catch { /* An unavailable or damaged snapshot is a cache miss. */ }
}

export function connectDeviceStudy(me: MeResponse, landing: boolean) {
  if (me.user.is_child || me.session?.guardian || me.user.onboarding_state !== 'done') {
    clearDeviceStudy();
    return;
  }
  identity = JSON.stringify([me.user.id, me.user.created_at, me.settings.timezone]);
  if (!landing) return;
  if (me.landing?.progress && readPref(DEVICE_STUDY, true)) {
    const pending = restore(me.landing);
    restoring = pending;
    void pending.finally(() => { if (restoring === pending) restoring = undefined; });
  } else void change();
}

/** Direct links can mount before the first database read settles. A blocked
 * database must never keep the route from going to the network. */
export async function waitForDeviceStudy(signal: AbortSignal) {
  if (!restoring) return;
  const owner = tabSession();
  let timeout: ReturnType<typeof setTimeout> | undefined;
  try {
    await Promise.race([restoring, new Promise<void>((resolve) => { timeout = setTimeout(resolve, 60); })]);
  } finally {
    clearTimeout(timeout);
  }
  if (signal.aborted || owner !== tabSession()) throw new DOMException('Session changed', 'AbortError');
}

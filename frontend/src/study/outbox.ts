// Each event has its own durable slot. A concurrent enqueue never overwrites a
// different event, and a late retry can only update metadata, never revive an
// acknowledged grade. Keep the old aggregate as a best-effort downgrade mirror.
import { ApiError, isApiError } from '@/api/client';
import { getBatch, gradeItem, type GradeBody } from '@/api/endpoints';
import type { GradeResponse } from '@/api/types';
import { tabAccountId, tabSession } from '@/hooks/tabCache';
import { readPref, removePref } from '@/hooks/useLocalPref';
import { reconcileLocalCard } from './localDeck';
import { backoffMs, type GradeEvent } from './queue';

export const PENDING_GRADES_KEY = 'wd.pendingGrades';
export type PendingGrade = GradeEvent & { batchId: number | null };
type Retry = Pick<GradeEvent, 'attempts' | 'next_attempt_at'>;
type Rejected = (event: PendingGrade, error: unknown) => void;

const volatile = new Map<string, PendingGrade>();
const volatileRetries = new Map<string, Retry>();
const flights = new Map<string, Promise<GradeResponse>>();
const listeners = new Set<(key: string) => void>();
const grades = new Set(['again', 'hard', 'good', 'master', 'skip', 'known', 'unfamiliar']);
let account: { uid: number; createdAt: string } | undefined;

/** SQLite may reuse an id after deletion. The creation instant is stable across sessions. */
export function configureGradeOwner(uid: number | null, createdAt?: string): void {
  account = uid !== null && createdAt ? { uid, createdAt } : undefined;
}

export function pendingGradesKey(uid: number | null = tabAccountId(), createdAt?: string): string {
  if (uid === null) return PENDING_GRADES_KEY;
  const stamp = createdAt ?? (account?.uid === uid ? account.createdAt : undefined);
  return PENDING_GRADES_KEY + ':' + uid + (stamp ? ':' + stamp : '');
}

const slot = (key: string, id: string) => key + ':event:' + id;
const retrySlot = (key: string, id: string) => key + ':retry:' + id;

function store(key: string, data: unknown): boolean {
  try {
    window.localStorage.setItem(key, JSON.stringify(data));
    return true;
  } catch { return false; }
}

function validRetry(value: Retry | null): value is Retry {
  return !!value && Number.isSafeInteger(value.attempts) && value.attempts >= 0 &&
    typeof value.next_attempt_at === 'string' && Number.isFinite(Date.parse(value.next_attempt_at));
}

function validProgress(value: GradeEvent['expected']): boolean {
  return value === undefined || ((value?.step === 0 || value?.step === 1) && (value.last_graded_at === null ||
    (typeof value.last_graded_at === 'string' && Number.isFinite(Date.parse(value.last_graded_at)))));
}

function validEvent(value: GradeEvent | null): value is GradeEvent {
  return !!value && typeof value.client_event_id === 'string' && /^[\w-]{1,128}$/.test(value.client_event_id) &&
    Number.isSafeInteger(value.item_id) && value.item_id > 0 && grades.has(value.grade) &&
    (value.elapsed_ms === null || (Number.isInteger(value.elapsed_ms) && value.elapsed_ms >= 0 && value.elapsed_ms <= 86_400_000)) &&
    typeof value.created_at === 'string' && Number.isFinite(Date.parse(value.created_at)) && validRetry(value) && validProgress(value.expected);
}

const validBatch = (id: number | null) => id === null || (Number.isSafeInteger(id) && id > 0);

function legacy(key: string): PendingGrade[] {
  const old = readPref<{ version?: number; events: GradeEvent[]; batchId: number | null } | null>(key, null);
  if (!old || old.version === 2 || !validBatch(old.batchId) || !Array.isArray(old.events)) return [];
  return old.events.filter(validEvent).map((ev) => ({ ...ev, batchId: old.batchId }));
}

function readSlot(key: string, id: string): PendingGrade | undefined {
  const path = slot(key, id);
  const event = volatile.get(path) ?? readPref<PendingGrade | null>(path, null);
  if (!validEvent(event) || event.client_event_id !== id || !validBatch(event.batchId)) return;
  const retryKey = retrySlot(key, id);
  const retry = volatileRetries.get(retryKey) ?? readPref<Retry | null>(retryKey, null);
  if (!validRetry(retry) || retry.attempts < event.attempts) return event;
  return { ...event, attempts: retry.attempts, next_attempt_at: retry.next_attempt_at };
}

export function readGrades(key = pendingGradesKey(), batchId?: number): PendingGrade[] {
  const events = new Map(legacy(key).map((ev) => [ev.client_event_id, ev]));
  const prefix = slot(key, '');
  const collect = (path: string | null) => {
    if (!path?.startsWith(prefix)) return;
    const entry = readSlot(key, path.slice(prefix.length));
    if (entry) events.set(entry.client_event_id, entry);
  };
  try {
    const storage = window.localStorage;
    for (let i = 0; i < storage.length; i++) collect(storage.key(i));
  } catch { /* Storage can be unavailable in private browsing. */ }
  for (const path of volatile.keys()) collect(path);
  return [...events.values()].filter((ev) => batchId === undefined || ev.batchId === batchId)
    .sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at));
}

export function hasPendingGrades(key = pendingGradesKey()): boolean {
  return readGrades(key).length > 0;
}

export function hasVolatileGrades(key = pendingGradesKey()): boolean {
  for (const path of volatile.keys()) if (path.startsWith(slot(key, ''))) return true;
  return false;
}

function persist(key: string, event: PendingGrade): boolean {
  const path = slot(key, event.client_event_id);
  if (store(path, event)) {
    volatile.delete(path);
    return true;
  }
  volatile.set(path, event);
  return false;
}

function changed(key: string, removed?: string): void {
  // Upgrade before replacing a legacy queue. A quota failure must leave
  // previously saved grades intact, even if the mirror no longer fits.
  const older = legacy(key).filter((ev) => ev.client_event_id !== removed);
  const ready = older.every((ev) => {
    const saved = readSlot(key, ev.client_event_id);
    return (saved && !volatile.has(slot(key, ev.client_event_id))) || persist(key, ev);
  });
  const events = readGrades(key).filter((ev) => ev.client_event_id !== removed);
  if (!events.length) removePref(key);
  else if (ready) {
    const batchId = events.every((ev) => ev.batchId === events[0]?.batchId) ? events[0]?.batchId : null;
    store(key, { version: 2, batchId, events });
  } else if (removed) store(key, { batchId: older[0]?.batchId, events: older });
  for (const listener of listeners) listener(key);
}

/** Save before advancing the card. False means no durable write was possible. */
export function enqueueGrade(key: string, batchId: number | null, ev: GradeEvent): boolean {
  if (!validEvent(ev) || !validBatch(batchId) || (tabAccountId() !== null && key !== pendingGradesKey())) return false;
  const previous = readSlot(key, ev.client_event_id);
  if (previous && (previous.item_id !== ev.item_id || previous.grade !== ev.grade || previous.batchId !== batchId)) return false;
  const durable = persist(key, previous ?? { ...ev, batchId });
  changed(key);
  return durable;
}

export function removeGrade(key: string, id: string): void {
  volatile.delete(slot(key, id));
  volatileRetries.delete(retrySlot(key, id));
  removePref(slot(key, id));
  removePref(retrySlot(key, id));
  changed(key, id);
}

export function retryGrade(key: string, ev: GradeEvent, delayMs = 0): void {
  const current = readSlot(key, ev.client_event_id) ?? legacy(key).find((e) => e.client_event_id === ev.client_event_id);
  if (!current) return;
  const attempts = current.attempts + 1;
  const next = new Date(Date.now() + Math.max(backoffMs(attempts), delayMs));
  const retry = { attempts, next_attempt_at: next.toISOString() };
  if (volatile.has(slot(key, ev.client_event_id))) persist(key, { ...current, ...retry });
  else {
    const path = retrySlot(key, ev.client_event_id);
    if (store(path, retry)) volatileRetries.delete(path);
    else volatileRetries.set(path, retry); // Even a full disk must respect backoff.
  }
  changed(key);
}

export function subscribeGrades(key: string, callback: (remote: boolean) => void): () => void {
  const local = (changedKey: string) => { if (key === changedKey) callback(false); };
  const remote = (e: StorageEvent) => {
    if (e.key === null || e.key === key || e.key.startsWith(slot(key, '')) || e.key.startsWith(retrySlot(key, ''))) callback(true);
  };
  listeners.add(local);
  window.addEventListener('storage', remote);
  return () => {
    listeners.delete(local);
    window.removeEventListener('storage', remote);
  };
}

/** Older queues have either a numeric uid or no account at all. Check each
 * batch against the signed-in account's history before transferring ownership. */
export async function claimLegacyGrades(key: string, signal: AbortSignal): Promise<void> {
  const uid = tabAccountId();
  if (uid === null || key !== pendingGradesKey() || signal.aborted || navigator.onLine === false) return;
  const owner = tabSession();
  const created = account?.uid === uid ? Date.parse(account.createdAt) : -Infinity;
  for (const source of [pendingGradesKey(uid, ''), PENDING_GRADES_KEY]) {
    if (signal.aborted || owner !== tabSession() || key !== pendingGradesKey()) return;
    if (source === key) continue;
    const old = legacy(source);
    const id = old[0]?.batchId;
    if (!id || old.some((ev) => Date.parse(ev.created_at) < created)) continue;
    const controller = new AbortController();
    const cancel = () => controller.abort();
    const timeout = window.setTimeout(cancel, 2_000);
    signal.addEventListener('abort', cancel, { once: true });
    try {
      const { batch } = await getBatch(id, controller.signal);
      if (controller.signal.aborted || owner !== tabSession() || key !== pendingGradesKey()) return;
      if (batch?.id !== id || !old.every((ev) => batch.items.some((it) => it.item_id === ev.item_id)) ||
          JSON.stringify(legacy(source)) !== JSON.stringify(old)) continue;
      if (old.every((ev) => enqueueGrade(key, id, ev))) removePref(source);
    } catch { /* Unverified data stays in place for the original account. */ }
    finally {
      window.clearTimeout(timeout);
      signal.removeEventListener('abort', cancel);
    }
  }
}

export function isTransient(error: unknown): boolean {
  // A freshly cached client can meet the previous API during a rollback.
  // Never strip the precondition or discard these grades on a schema mismatch.
  if (isApiError(error) && error.code === 'validation_error') {
    const fields = error.details?.fields;
    if (fields && typeof fields === 'object' && Object.hasOwn(fields, 'expected')) return true;
  }
  return !isApiError(error) || error.code === 'invalid_response' || error.code === 'onboarding_required' ||
    [0, 401, 403, 408, 425, 429].includes(error.status) || error.status >= 500;
}

function reconcile(id: number, result: string | null, due: string | null, skips: number, expected?: GradeEvent['expected']) {
  try { void reconcileLocalCard(id, result, due, skips, expected)?.catch(() => {}); }
  catch { /* A local copy cannot change a successful server receipt. */ }
}

async function deliver(key: string, event: GradeEvent, owner: number): Promise<GradeResponse> {
  const current = () => owner === tabSession() && key === pendingGradesKey();
  if (!current()) throw new DOMException('Session changed', 'AbortError');
  const id = event.client_event_id;
  const pending = readSlot(key, id) ?? legacy(key).find((ev) => ev.client_event_id === id);
  if (!pending || pending.item_id !== event.item_id || pending.grade !== event.grade) {
    // Another tab completed or cancelled this event while we waited for the lock.
    throw new ApiError('item_already_graded', 409, '', { reason: 'outbox_removed' });
  }
  const body: GradeBody = { client_event_id: id, grade: pending.grade };
  if (pending.elapsed_ms !== null) body.elapsed_ms = pending.elapsed_ms;
  try {
    if (navigator.onLine === false) throw new ApiError('network', 0, '');
    const stamp = account?.uid === tabAccountId() ? account?.createdAt : undefined;
    if (stamp && pending.expected && !['skip', 'known', 'unfamiliar'].includes(pending.grade)) {
      const { step, last_graded_at } = pending.expected;
      body.expected = { step, last_graded_at };
    }
    const result = stamp ? await gradeItem(pending.item_id, body, stamp) : await gradeItem(pending.item_id, body);
    if (!current()) throw new DOMException('Session changed', 'AbortError');
    if (result?.item?.item_id !== pending.item_id) throw new ApiError('invalid_response', 200, '');
    const srs = result.mine?.srs;
    reconcile(result.item.item_id, result.item.result, result.item.requeue_at, result.item.skip_count,
      srs ? { step: srs.step, last_graded_at: srs.last_graded_at } : undefined);
    removeGrade(key, id);
    return result;
  } catch (error) {
    if (!current()) throw new DOMException('Session changed', 'AbortError');
    if (isTransient(error)) {
      const seconds = isApiError(error) ? error.detailNumber('retry_after_s') ?? 0 : 0;
      retryGrade(key, pending, Math.min(86_400, seconds) * 1000);
    } else {
      if (isApiError(error) && (error.status === 404 || error.code === 'item_already_graded' || error.code === 'invalid_transition')) {
        reconcile(pending.item_id, 'closed', null, 0);
      }
      removeGrade(key, id);
    }
    throw error;
  }
}

async function exclusive<T>(name: string, work: () => Promise<T>): Promise<T> {
  let entered = false;
  try {
    if (navigator.locks) return await navigator.locks.request(name, () => {
      entered = true;
      return work();
    });
  } catch (error) {
    if (entered) throw error;
  }
  // Sandboxed and older browsers still have server-side event idempotency.
  return work();
}

export function sendGrade(key: string, event: GradeEvent): Promise<GradeResponse> {
  const name = slot(key, event.client_event_id);
  const running = flights.get(name);
  if (running) return running;
  const owner = tabSession();
  const job = exclusive(name, () => deliver(key, event, owner)).finally(() => flights.delete(name));
  flights.set(name, job);
  return job;
}

async function drain(key: string, signal: AbortSignal, force: boolean, rejected?: Rejected) {
  const owner = tabSession();
  for (const ev of readGrades(key)) {
    if (signal.aborted || navigator.onLine === false || owner !== tabSession() || key !== pendingGradesKey()) return;
    if (!force && Date.parse(ev.next_attempt_at) > Date.now()) continue;
    try {
      await sendGrade(key, ev);
    } catch (error) {
      if (signal.aborted || owner !== tabSession() || key !== pendingGradesKey()) return;
      if (isTransient(error)) return;
      if (isApiError(error) && error.details?.reason === 'outbox_removed') continue;
      rejected?.(ev, error);
    }
  }
}

/** Retry immediately before hydrating the in-session reducer. */
export async function flushStoredPending(key: string, signal: AbortSignal): Promise<PendingGrade[]> {
  await drain(key, signal, true);
  if (signal.aborted || key !== pendingGradesKey()) return [];
  return readGrades(key).map((ev) => ({ ...ev, attempts: Math.max(1, ev.attempts) }));
}

/** Caller schedules this only outside the live study route and after /me. */
export async function drainGrades(uid: number, signal: AbortSignal, force = false, onRejected?: Rejected): Promise<void> {
  if (uid !== tabAccountId() || signal.aborted || navigator.onLine === false) return;
  const key = pendingGradesKey(uid);
  await claimLegacyGrades(key, signal);
  await drain(key, signal, force, onRejected);
}

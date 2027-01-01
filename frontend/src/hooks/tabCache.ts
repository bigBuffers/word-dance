// In-memory only. Lifetimes cap how long a snapshot can paint while a newer
// answer is requested. Freshness bounds how long we can omit that request.
export const FRESH_MS = 10_000;
const MINUTE = 60_000;
const lifetimes: Record<string, number> = {
  today: 3, study: 5, companion: 5, bank: 5, vocab: 30, letters: 30, word: 30, listen: 10,
};
const MAX_ENTRIES = 64;
const snapshots = new Map<string, { value: unknown; saved: number; expires: number; stale: boolean }>();
const positions = new Map<string, unknown>();
const readers = new Map<() => void, string>();
type Flight = { controller: AbortController; result: Promise<unknown>; users: number };
const flights = new Map<string, Flight>();
const mirrors = new Map<string, (value: unknown) => void>();
/** Mirror only server-confirmed snapshots and invalidations. */
export function mirrorTabData(key: string, update: (value: unknown) => void) {
  mirrors.set(key, update);
}
let account: number | null = null;
let timezone = '';
let calendar: Intl.DateTimeFormat | undefined;
let day = '';
let session = 0;

export type CacheChange = 'keep' | 'discard' | 'recheck' | { value: unknown; recheck?: boolean };
export type CacheUpdate = (key: string, value: unknown) => CacheChange;

function invalidateTabData(update?: CacheUpdate): Set<string> {
  const changed = new Set<string>();
  for (const key of new Set([...snapshots.keys(), ...flights.keys(), ...readers.values()])) {
    const snapshot = snapshots.get(key);
    const change = update?.(key, snapshot?.value) ?? 'discard';
    if (change === 'keep') continue;
    changed.add(key);
    const flight = flights.get(key);
    flights.delete(key);
    flight?.controller.abort();
    if (change === 'discard') snapshots.delete(key);
    else if (snapshot) {
      // Patching one row mustn't extend the lifetime of other rows.
      if (change === 'recheck') snapshot.stale = true;
      else {
        snapshot.value = change.value;
        snapshot.stale ||= !!change.recheck;
      }
    }
    mirrors.get(key)?.(snapshots.get(key)?.value);
  }
  return changed;
}

export function watchTabReads(key: string, refresh: () => void): () => void {
  readers.set(refresh, key);
  return () => { readers.delete(refresh); };
}

/** The initiating view handles its own optimistic updates. A view opened during
 * the POST can already have finished loading the pre-write state. Refresh it too. */
export function beginTabWrite(): (update?: CacheUpdate) => void {
  const owner = tabSession();
  const existing = new Set(readers.keys());
  return (update) => {
    if (owner !== tabSession()) return;
    const changed = invalidateTabData(update);
    for (const [refresh, key] of readers) if (changed.has(key) && !existing.has(refresh)) refresh();
  };
}

const resetListeners = new Set<(dayChanged: boolean) => void>();

/** Module-owned media buffers must never follow a learner across sessions. */
export function onTabReset(clear: (dayChanged: boolean) => void): void {
  resetListeners.add(clear);
}

export function ownsTab(id: number): boolean {
  return id === account;
}

export function tabAccountId(): number | null {
  return account;
}

function reset(dayKey: string, dayChanged = false): void {
  day = dayKey;
  ++session;
  positions.clear();
  for (const clear of resetListeners) clear(dayChanged);
  invalidateTabData();
}

export function setTabAccount(id: number | null, zone = '', force = false): void {
  if (!force && id === account && timezone === zone) return;
  account = id;
  timezone = zone;
  try {
    calendar = id === null ? undefined : new Intl.DateTimeFormat('en-CA', { timeZone: zone || undefined });
  } catch {
    calendar = new Intl.DateTimeFormat('en-CA');
  }
  reset(calendar?.format(Date.now()) ?? '');
}

/** Use the learner's local day, including on resume after a suspended phone timer. */
export function tabSession(): number {
  const current = calendar?.format(Date.now()) ?? '';
  if (day !== current) reset(current, true);
  return session;
}

export function readTabState<T>(key: string): T | undefined {
  tabSession();
  return positions.get(key) as T | undefined;
}

export function writeTabState<T>(key: string, value: T, owner = tabSession()): void {
  if (account !== null && owner === tabSession()) positions.set(key, value);
}

export function readTabData<T>(key: string, maxAge?: number): T | undefined {
  tabSession();
  const entry = snapshots.get(key);
  const now = Date.now();
  if (!entry || entry.expires <= now || entry.saved > now) {
    snapshots.delete(key);
    return undefined;
  }
  if (maxAge !== undefined && (entry.stale || entry.saved + maxAge <= now)) return undefined;
  snapshots.delete(key);
  snapshots.set(key, entry);
  return entry.value as T;
}

export function writeTabData<T>(key: string, value: T, owner: number, restored = false): void {
  if (account === null || owner !== tabSession()) return;
  snapshots.delete(key);
  const saved = Date.now();
  const lifetime = lifetimes[key.split(':', 1)[0]!] ?? 0.5;
  snapshots.set(key, { value, saved, expires: saved + lifetime * MINUTE, stale: restored });
  if (!restored) mirrors.get(key)?.(value);
  if (snapshots.size > MAX_ENTRIES) snapshots.delete(snapshots.keys().next().value!);
}

export function discardTabData(key: string): void {
  snapshots.delete(key);
  mirrors.get(key)?.(undefined);
}

/** Share a GET, never its caller's cancellation signal. A write can invalidate a read
 * during a tab transition. A still-mounted reader retries against the new data. */
export async function fetchTabData<T>(key: string, fetcher: (signal: AbortSignal) => Promise<T>, signal: AbortSignal): Promise<T> {
  if (account === null) return fetcher(signal);
  const owner = tabSession();
  while (!signal.aborted && owner === tabSession()) {
    let flight = flights.get(key);
    if (!flight) {
      const controller = new AbortController();
      const result = fetcher(controller.signal).then((value) => {
        if (!controller.signal.aborted && owner === tabSession()) {
          writeTabData(key, value, owner);
        }
        return value;
      }).finally(() => {
        if (flights.get(key)?.controller === controller) flights.delete(key);
      });
      flight = { controller, result, users: 0 };
      flights.set(key, flight);
    }
    const shared = flight;
    ++shared.users;
    const release = () => {
      if (--shared.users === 0 && flights.get(key) === shared) {
        flights.delete(key);
        shared.controller.abort();
      }
    };
    signal.addEventListener('abort', release, { once: true });
    try {
      const value = await shared.result;
      if (!signal.aborted && !shared.controller.signal.aborted && owner === tabSession()) return value as T;
    } catch (error) {
      if (!shared.controller.signal.aborted) throw error;
    } finally {
      signal.removeEventListener('abort', release);
      if (!signal.aborted) release();
    }
  }
  throw new DOMException('Tab closed', 'AbortError');
}

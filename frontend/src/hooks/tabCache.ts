// In-memory only. The active account owns both the short-lived GETs and tab positions.
// A session change discards both, a write discards only the server data.
const MAX_AGE_MS = 30_000;
const MAX_ENTRIES = 16;
const snapshots = new Map<string, { value: unknown; expires: number }>();
const positions = new Map<string, unknown>();
const readers = new Set<() => void>();
type Flight = { controller: AbortController; result: Promise<unknown>; users: number };
const flights = new Map<string, Flight>();
let account: number | null = null;
let timezone = '';
let calendar: Intl.DateTimeFormat | undefined;
let day = '';
let session = 0;

function invalidateTabData(): void {
  snapshots.clear();
  for (const flight of flights.values()) flight.controller.abort();
  flights.clear();
}

export function watchTabReads(refresh: () => void): () => void {
  readers.add(refresh);
  return () => { readers.delete(refresh); };
}

/** The initiating view handles its own optimistic updates. A view opened during
 * the POST can already have finished loading the pre-write state. Refresh it too. */
export function beginTabWrite(): () => void {
  const owner = tabSession();
  const existing = new Set(readers);
  return () => {
    if (owner !== tabSession()) return;
    invalidateTabData();
    for (const refresh of readers) if (!existing.has(refresh)) refresh();
  };
}

const resetListeners = new Set<() => void>();

/** Module-owned media buffers must never follow a learner across sessions. */
export function onTabReset(clear: () => void): void {
  resetListeners.add(clear);
}

export function ownsTab(id: number): boolean {
  return id === account;
}

function reset(dayKey: string): void {
  day = dayKey;
  ++session;
  positions.clear();
  for (const clear of resetListeners) clear();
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
  if (day !== current) reset(current);
  return session;
}

export function readTabState<T>(key: string): T | undefined {
  tabSession();
  return positions.get(key) as T | undefined;
}

export function writeTabState<T>(key: string, value: T, owner = tabSession()): void {
  if (account !== null && owner === tabSession()) positions.set(key, value);
}

export function readTabData<T>(key: string, maxAge = MAX_AGE_MS): T | undefined {
  tabSession();
  const entry = snapshots.get(key);
  if (!entry || entry.expires <= Date.now()) {
    snapshots.delete(key);
    return undefined;
  }
  return entry.expires - MAX_AGE_MS + maxAge > Date.now() ? entry.value as T : undefined;
}

export function writeTabData<T>(key: string, value: T, owner: number): void {
  if (account === null || owner !== tabSession()) return;
  snapshots.delete(key);
  snapshots.set(key, { value, expires: Date.now() + MAX_AGE_MS });
  if (snapshots.size > MAX_ENTRIES) snapshots.delete(snapshots.keys().next().value!);
}

export function discardTabData(key: string): void {
  snapshots.delete(key);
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

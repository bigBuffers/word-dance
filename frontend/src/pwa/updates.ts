// The entry document is revalidated on each deployment. Its JS and CSS filenames
// change independently, even for releases without a new human-readable version.
import { useEffect, useSyncExternalStore } from 'react';
import { isNative } from '@/native/capacitor';

export interface Release {
  id: string;
  version: string;
  notes: string[];
}

export function readRelease(doc: Document): Release | null {
  if (!doc.querySelector('meta[name="application-name"][content="word-Dance"]') || !doc.getElementById('root')) return null;
  const js = doc.querySelector('script[type="module"][src]')?.getAttribute('src')?.match(/^\/assets\/index-([\w-]{6,64})\.js$/);
  const styles = Array.from(doc.querySelectorAll('link[rel="stylesheet"]'))
    .map((link) => link.getAttribute('href') ?? '')
    .filter((path) => /^\/assets\/[\w.-]+-[\w-]{6,64}\.css$/.test(path));
  if (!js || !styles.some((path) => path.startsWith('/assets/index-'))) return null;
  const version = doc.querySelector<HTMLMetaElement>('meta[name="wd-release"]')?.content ?? '';
  if (version && !/^\d{1,4}\.\d{1,4}\.\d{1,4}$/.test(version)) return null;
  const notes = Array.from(doc.querySelectorAll<HTMLMetaElement>('meta[name="wd-change"]'))
    .slice(0, 5).map((tag) => tag.content.trim().slice(0, 120)).filter(Boolean);
  // Older snapshots lack release metadata. Keep recognizing them after a rollback.
  return { id: [version, js[1], ...styles].join(':'), version, notes };
}

// Snapshot the initial styles before the router can load page-specific styles.
export const running = readRelease(document);
const listeners = new Set<() => void>();
let available: Release | null = null;
let pending: Promise<Release | null> | undefined;
let checkedAt = 0;

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useAvailableRelease() {
  return useSyncExternalStore(subscribe, () => available, () => null);
}

async function fetchRelease() {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 8000);
  try {
    // Fetch the SPA root, not /index.html (which may be cached as a static file).
    const response = await fetch('/', {
      cache: 'no-store', credentials: 'omit', mode: 'same-origin', redirect: 'error',
      signal: controller.signal, headers: { Accept: 'text/html' },
    });
    if (!response.ok || !response.headers.get('content-type')?.toLowerCase().startsWith('text/html')) return null;
    const html = await response.text();
    if (html.length > 65536) return null;
    const next = readRelease(new DOMParser().parseFromString(html, 'text/html'));
    if (next) {
      const changed = next.id !== running?.id ? next : null;
      if (available?.id !== changed?.id) {
        available = changed;
        listeners.forEach((fn) => fn());
      }
    }
    return next;
  } catch {
    // A network error or a captive portal cannot authorize a reload.
    return null;
  } finally {
    window.clearTimeout(timeout);
  }
}

export function checkForUpdate(): Promise<Release | null> {
  if (!running || navigator.onLine === false) return Promise.resolve(null);
  if (!pending) {
    checkedAt = Date.now();
    pending = fetchRelease().finally(() => { pending = undefined; });
  }
  return pending;
}

// The authenticated shell stays mounted during study and listening. Checks are
// silent here; only Today and the explicit controls in Settings can offer a reload.
export function useUpdateChecks(path: string) {
  useEffect(() => {
    if (!running || isNative()) return;
    let timer: number | undefined;
    const check = () => {
      window.clearTimeout(timer);
      // Keep release polling out of the first round of API and media reads.
      if (document.hidden || Date.now() - checkedAt < 60_000) return;
      timer = window.setTimeout(() => {
        if (!document.hidden && Date.now() - checkedAt >= 60_000) void checkForUpdate();
      }, 3500);
    };
    check();
    window.addEventListener('pageshow', check);
    window.addEventListener('online', check);
    document.addEventListener('visibilitychange', check);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener('pageshow', check);
      window.removeEventListener('online', check);
      document.removeEventListener('visibilitychange', check);
    };
  }, [path]);
}

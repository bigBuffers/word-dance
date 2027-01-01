import { clipExpiresAt } from '@/audio/clipBuffer';
import { clipUrl, warmServerAudio, type SpeechLang } from '@/audio/serverAudio';
import { onTabReset, tabSession } from '@/hooks/tabCache';
import { connection, mediaBudget, PRELOAD_KEY } from './network';

export interface MediaJob {
  key: string;
  run: (signal: AbortSignal) => Promise<void>;
  expiresAt?: () => number | undefined;
}

export function audioJob(text: string, accent: SpeechLang): MediaJob {
  const key = clipUrl(text, accent);
  return {
    key,
    async run(signal) {
      if (clipUrl(text, accent) === key) await warmServerAudio(text, accent, signal);
    },
    expiresAt: () => clipExpiresAt(key),
  };
}

type Entry = MediaJob & { users: number; near: number; playing: number; running?: AbortController; doneUntil: number };
const entries = new Map<string, Entry>();
let active = 0;

// Foreground fetches and play() never wait behind this speculative queue.
function pump(): void {
  tabSession();
  const limit = mediaBudget();
  // A quick skip can promote a clip that was at the back of the previous
  // window. Give the two nearest jobs the next free slots, preserving ties.
  const queue = [...entries.values()].sort((a, b) => Number(!!b.near) - Number(!!a.near));
  for (const entry of queue) {
    // A connection can downgrade after an entire fast-network window was queued.
    if (!limit || (limit === 1 && !entry.near) || (document.hidden && !entry.playing)) {
      entry.running?.abort();
      continue;
    }
    if (!entry.users || entry.running || active >= limit) continue;
    // Only re-arm a completed clip as it approaches playback. Never poll a
    // suspended page, retry a failed fetch here, or extend a private grant.
    if (entry.doneUntil && (!entry.near || Date.now() < entry.doneUntil)) continue;
    const controller = new AbortController();
    // A stalled speculative request must release its slot. Retry only on a
    // later window, never in a tight loop on an unreliable connection.
    const timeout = setTimeout(() => {
      entry.doneUntil = Infinity;
      controller.abort();
    }, 8_000);
    entry.running = controller;
    ++active;
    void Promise.resolve().then(() => {
      if (!controller.signal.aborted) return entry.run(controller.signal);
    }).catch(() => {
      // A demand load will use the normal error / retry path.
    }).finally(() => {
      clearTimeout(timeout);
      --active;
      entry.running = undefined;
      if (!controller.signal.aborted) entry.doneUntil = entry.expiresAt?.() ?? Infinity;
      pump();
    });
  }
}

onTabReset(() => {
  for (const entry of entries.values()) entry.running?.abort();
  entries.clear();
});

document.addEventListener('visibilitychange', pump);
window.addEventListener('online', pump);
window.addEventListener('offline', pump);
connection?.addEventListener?.('change', pump);
window.addEventListener('storage', (event) => {
  if (event.key === PRELOAD_KEY || event.key === null) pump();
});

/** Moving the window retains overlapping requests, including across React effects. */
export function scheduleMedia(jobs: readonly MediaJob[], options: { playing?: boolean } = {}): () => void {
  tabSession();
  const retained: Entry[] = [];
  for (const job of jobs) {
    let entry = entries.get(job.key);
    if (!entry) {
      entry = { ...job, users: 0, near: 0, playing: 0, doneUntil: 0 };
      entries.set(job.key, entry);
    }
    ++entry.users;
    if (retained.length < 2) ++entry.near;
    if (options.playing) ++entry.playing;
    retained.push(entry);
  }
  pump();
  return () => {
    for (const [index, entry] of retained.entries()) {
      if (index < 2) --entry.near;
      if (options.playing) --entry.playing;
      --entry.users;
    }
    // React releases the old effect immediately before installing the next one.
    queueMicrotask(() => {
      for (const entry of retained) {
        if (entry.users || entries.get(entry.key) !== entry) continue;
        entry.running?.abort();
        entries.delete(entry.key);
      }
    });
  };
}

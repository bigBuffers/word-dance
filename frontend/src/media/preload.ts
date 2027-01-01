import { clipUrl, warmServerAudio, type SpeechLang } from '@/audio/serverAudio';
import { onTabReset, tabSession } from '@/hooks/tabCache';
import { connection, mediaBudget, PRELOAD_KEY } from './network';

export interface MediaJob {
  key: string;
  run: (signal: AbortSignal) => Promise<void>;
}

export function audioJob(text: string, accent: SpeechLang): MediaJob {
  return { key: clipUrl(text, accent), run: (signal) => warmServerAudio(text, accent, signal) };
}

type Entry = MediaJob & { users: number; playing: number; running?: AbortController; done: boolean };
const entries = new Map<string, Entry>();
let active = 0;

// Foreground fetches and play() never wait behind this speculative queue.
function pump(): void {
  tabSession();
  const limit = mediaBudget();
  for (const entry of entries.values()) {
    if (!limit || (document.hidden && !entry.playing)) {
      entry.running?.abort();
      continue;
    }
    if (!entry.users || entry.done || entry.running || active >= limit) continue;
    const controller = new AbortController();
    // A stalled speculative request must release its slot. Retry only on a
    // later window, never in a tight loop on an unreliable connection.
    const timeout = setTimeout(() => {
      entry.done = true;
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
      entry.done ||= !controller.signal.aborted;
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
  for (const job of mediaBudget() === 1 ? jobs.slice(0, 2) : jobs) {
    let entry = entries.get(job.key);
    if (!entry) {
      entry = { ...job, users: 0, playing: 0, done: false };
      entries.set(job.key, entry);
    }
    ++entry.users;
    if (options.playing) ++entry.playing;
    retained.push(entry);
  }
  pump();
  return () => {
    for (const entry of retained) {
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

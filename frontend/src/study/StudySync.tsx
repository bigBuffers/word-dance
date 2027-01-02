import { useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/Button';
import { tabSession } from '@/hooks/tabCache';
import { localText as text } from '@/i18n/localStudy';
import { drainGrades, hasVolatileGrades, pendingGradesKey, readGrades, subscribeGrades } from './outbox';
import { refreshBatch } from './prepare';

export const STUDY_SYNCED = 'wd:study-synced';

/** The study reducer handles its own responses. On every other route
 * recover deliveries left by a reload, closing a card or an offline start. */
export function StudySync({ uid }: { uid: number }) {
  const key = pendingGradesKey(uid);
  const [count, setCount] = useState(() => readGrades(key).length);
  const [stale, setStale] = useState(false);
  const manual = useRef<() => void>(() => {});
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    let timer: number | undefined;
    let running = false;
    let changed = false;
    const schedule = () => {
      window.clearTimeout(timer);
      if (signal.aborted) return;
      const events = readGrades(key);
      setCount(events.length);
      if (running || !navigator.onLine || document.hidden) return;
      if (events.length) {
        const next = Math.min(...events.map((ev) => Date.parse(ev.next_attempt_at)));
        timer = window.setTimeout(() => void run(false), Math.max(200, next - Date.now()));
      } else if (changed) {
        changed = false;
        window.dispatchEvent(new Event(STUDY_SYNCED));
        void refreshBatch(signal).catch(() => {});
      }
    };
    const run = async (force: boolean) => {
      if (running || signal.aborted || document.hidden || !navigator.onLine || key !== pendingGradesKey()) return;
      const owner = tabSession();
      running = true;
      try {
        await drainGrades(uid, signal, force, () => { if (!signal.aborted) setStale(true); });
      } finally {
        running = false;
        if (owner === tabSession() && !signal.aborted) schedule();
      }
    };
    const kick = () => { void run(true); };
    manual.current = kick;
    const stop = subscribeGrades(key, () => { changed = true; schedule(); });
    window.addEventListener('online', kick);
    document.addEventListener('visibilitychange', schedule);
    void run(false);
    return () => {
      controller.abort();
      stop();
      window.clearTimeout(timer);
      window.removeEventListener('online', kick);
      document.removeEventListener('visibilitychange', schedule);
    };
  }, [key, uid]);
  if (!count && !stale) return null;
  return (
    <div className="app-banner" role="status">
      <span className="app-banner__text">{count ? hasVolatileGrades(key) ? text.ram : text.background(count) : text.stale}</span>
      {count > 0 ? <Button size="sm" variant="ghost" onClick={() => manual.current()}>{text.syncNow}</Button>
        : <Button size="sm" variant="ghost" onClick={() => setStale(false)}>{text.dismiss}</Button>}
    </div>
  );
}

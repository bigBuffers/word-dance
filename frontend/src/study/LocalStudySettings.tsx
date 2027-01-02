import { useEffect, useRef, useState } from 'react';
import { Button } from '@/components/ui/Button';
import { Switch } from '@/components/ui/Switch';
import { localText as text } from '@/i18n/localStudy';
import { offlineShellReady } from '@/pwa/shell';
import { disableLocalStudy, enableLocalStudy, localStudyEnabled, observeDeck, readLocalDeck, saveLocalDeck } from './localDeck';
import { refreshBatch } from './prepare';

export function LocalStudySettings() {
  const [enabled, setEnabled] = useState(localStudyEnabled);
  const [count, setCount] = useState(0);
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const request = useRef<AbortController | null>(null);
  useEffect(() => {
    let live = true;
    const update = () => {
      setEnabled(localStudyEnabled());
      void readLocalDeck().then((deck) => { if (live) setCount(deck?.cards.length ?? 0); });
    };
    const check = () => {
      update();
      if (localStudyEnabled()) void offlineShellReady().then((ok) => { if (live) setReady(ok); });
    };
    check();
    const stop = observeDeck(update);
    window.addEventListener('wd:shell-ready', check);
    document.addEventListener('visibilitychange', check);
    return () => {
      live = false;
      stop();
      request.current?.abort();
      window.removeEventListener('wd:shell-ready', check);
      document.removeEventListener('visibilitychange', check);
    };
  }, []);
  const prepare = async () => {
    request.current?.abort();
    setError('');
    if (!enableLocalStudy()) { setError(text.unavailable); return; }
    const controller = new AbortController();
    request.current = controller;
    const { signal } = controller;
    setBusy(true);
    try {
      const data = await refreshBatch(signal);
      if (signal.aborted || !localStudyEnabled()) return;
      if (!await saveLocalDeck(data)) throw new Error();
      const deck = await readLocalDeck();
      const shell = await offlineShellReady();
      if (signal.aborted || !localStudyEnabled()) return;
      setCount(deck?.cards.length ?? 0);
      setReady(shell);
    } catch {
      if (!signal.aborted) setError(text.prepareFailed);
    } finally {
      if (!signal.aborted) setBusy(false);
    }
  };
  return <div className="settings__row">
    <div>
      <Switch label={text.enable} description={text.hint} checked={enabled} onChange={(on) => {
        if (on) void prepare();
        else {
          request.current?.abort();
          disableLocalStudy();
          setError('');
          setBusy(false);
        }
      }} />
      {(enabled || error) && <p className="settings__hint" role="status">
        {error || (busy ? text.preparing : !count ? text.empty : !ready ? text.notReady : text.ready(count))}
      </p>}
      {enabled && <Button size="sm" variant="ghost" disabled={busy} onClick={() => void prepare()}>{text.refresh}</Button>}
    </div>
  </div>;
}

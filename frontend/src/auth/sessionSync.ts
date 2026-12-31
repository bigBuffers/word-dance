// Shared cookies can change in another browser window, including while this one
// is in the back/forward cache. The marker never contains an account id or cookie.
const KEY = 'wd.sessionChange';

function marker(): string | null {
  try { return localStorage.getItem(KEY); } catch { return null; }
}

export function watchSessionChanges(onChange: () => void) {
  let seen = marker();
  let channel: BroadcastChannel | undefined;
  try {
    if (typeof window.BroadcastChannel === 'function') channel = new window.BroadcastChannel(KEY);
  } catch { /* storage events still work in browsers without a usable channel */ }
  const observe = (next: string | null) => {
    if (next !== null && next === seen) return;
    seen = next;
    onChange();
  };
  const storage = (event: StorageEvent) => {
    if (event.key === KEY && event.newValue) observe(event.newValue);
  };
  const resume = (event: PageTransitionEvent) => {
    if (event.persisted) observe(marker());
  };
  if (channel) channel.onmessage = (event) => observe(event.data);
  else window.addEventListener('storage', storage);
  window.addEventListener('pageshow', resume);
  return {
    notify() {
      seen = String(Date.now()) + '-' + Math.random().toString(36).slice(2);
      try { localStorage.setItem(KEY, seen); } catch { /* storage blocked */ }
      channel?.postMessage(seen);
    },
    close() {
      channel?.close();
      window.removeEventListener('storage', storage);
      window.removeEventListener('pageshow', resume);
    },
  };
}

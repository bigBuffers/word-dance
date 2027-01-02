import { isNative } from '@/native/capacitor';

function serviceWorker() {
  if (!import.meta.env.PROD || isNative() || !window.isSecureContext) return;
  try { return navigator.serviceWorker; } catch { return; }
}

const entry = () => document.querySelector('script[type="module"][src]')?.getAttribute('src');

/** The shell is optional. Browsing and online study do not wait for registration. */
export function installShell() {
  const service = serviceWorker();
  if (!service) return;
  const ready = () => window.dispatchEvent(new Event('wd:shell-ready'));
  const register = () => {
    void service.register('/sw.js', { scope: '/', updateViaCache: 'none' })
      .then(() => service.ready).then(({ active }) => {
        active?.postMessage({ type: 'wd:shell-ensure', entry: entry() });
        ready();
      }).catch(() => {});
  };
  service.addEventListener('controllerchange', ready);
  service.addEventListener('message', (event) => {
    if (event.data === 'wd:shell-ready') ready();
  });
  if (document.readyState === 'complete') register();
  else window.addEventListener('load', register, { once: true });
  window.addEventListener('online', register);
}

/** Check this page's exact entry and all shell resources. This says nothing
 * about the separate, account-scoped availability of today's cards. */
export async function offlineShellReady(): Promise<boolean> {
  const service = serviceWorker();
  if (!service) return false;
  try {
    const worker = (await service.getRegistration('/'))?.active;
    if (!worker || worker.scriptURL !== new URL('/sw.js', location.origin).href) return false;
    return await new Promise<boolean>((resolve) => {
      const { port1, port2 } = new MessageChannel();
      const finish = (ready: boolean) => {
        window.clearTimeout(timeout);
        port1.close();
        resolve(ready);
      };
      const timeout = window.setTimeout(() => finish(false), 2000);
      port1.onmessage = (event) => finish(event.data === true);
      worker.postMessage({ type: 'wd:shell-check', entry: entry() }, [port2]);
    });
  } catch {
    return false;
  }
}

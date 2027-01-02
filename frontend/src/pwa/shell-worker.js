// Vite prepends VERSION and FILES (absolute paths and integrity hashes).
// This cache contains only a public HTML entry and its build-time dependencies.
// No response fetched for a visitor is ever written to it.
const prefix = 'word-dance-shell-';
const name = prefix + VERSION;
const routes = new Set(['/', '/today', '/study']);

async function populate() {
  const cache = await caches.open(name);
  // addAll is atomic. A captive portal, redirect, or deploy between requests
  // must not replace the last complete build with a mixture of releases.
  const requests = Array.from(FILES, ([path, integrity]) => new Request(path, {
    credentials: 'omit', mode: 'same-origin', redirect: 'error', referrerPolicy: 'no-referrer',
    cache: path === '/' ? 'no-store' : 'default', integrity,
  }));
  await cache.addAll(requests);
}

self.addEventListener('install', (event) => {
  event.waitUntil(populate().catch(async (error) => {
    await caches.delete(name);
    throw error;
  }).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((key) => key.startsWith(prefix) && key !== name).map((key) => caches.delete(key)));
    await self.clients.claim();
  })());
});

function cached(path) {
  return caches.match(path, { cacheName: name, ignoreVary: true }).catch(() => undefined);
}

async function documentResponse(request) {
  const html = await cached('/');
  if (!html) return fetch(request);
  if (self.navigator.onLine === false) return html;
  // Give a fast online release a chance to win. Bound a stalled connection,
  // with more time for an explicit reload after accepting an update.
  const reload = ['reload', 'no-cache', 'no-store'].includes(request.cache);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), reload ? 3000 : 180);
  try {
    const response = await fetch(request, { signal: controller.signal });
    if (response.status >= 500) return html;
    // fetch() resolves on headers. The small entry must also finish within
    // the deadline, otherwise a half-loaded page can strand the learner.
    if (response.ok) await response.clone().arrayBuffer();
    return response;
  } catch {
    return html;
  } finally {
    clearTimeout(timer);
  }
}

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET' || request.headers.has('range')) return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || url.search) return;
  if (request.mode === 'navigate') {
    if (routes.has(url.pathname)) event.respondWith(documentResponse(request));
  } else if (url.pathname !== '/' && FILES.has(url.pathname)) {
    // The app's fetch('/') checks for a new deployment and must always go online.
    event.respondWith(cached(url.pathname).then((response) => response ?? fetch(request)));
  }
});

// Storage pressure can evict a shell without removing its registration.
// Repair only the matching build, using the installation allowlist again.
let repairing;
self.addEventListener('message', (event) => {
  const check = event.data?.type === 'wd:shell-check';
  if (!check && event.data?.type !== 'wd:shell-ensure') return;
  event.waitUntil((async () => {
    if (!FILES.has(event.data.entry)) {
      event.ports[0]?.postMessage(false);
      return;
    }
    const cache = await caches.open(name);
    const keys = new Set((await cache.keys()).map((request) => new URL(request.url).pathname));
    const complete = Array.from(FILES.keys()).every((path) => keys.has(path));
    if (check) event.ports[0]?.postMessage(complete);
    if (!complete && self.navigator.onLine !== false) {
      repairing ??= populate().finally(() => { repairing = undefined; });
      await repairing;
      event.source?.postMessage('wd:shell-ready');
    }
  })().catch(() => event.ports[0]?.postMessage(false)));
});

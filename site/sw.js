const SHELL = 'nt-shell-v5';
const DATA = 'nt-data-v1';
const SHELL_FILES = [
  './',
  './index.html',
  './styles.css',
  './app.js',
  './logic.js',
  './manifest.webmanifest',
  './fonts/heebo-hebrew.woff2',
  './fonts/heebo-latin.woff2',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/apple-touch-icon.png',
];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(SHELL).then((c) => c.addAll(SHELL_FILES)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== SHELL && k !== DATA).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

async function notify(res) {
  try {
    const schedule = await res.clone().json();
    const clients = await self.clients.matchAll({ type: 'window' });
    for (const c of clients) c.postMessage({ type: 'schedule-updated', schedule });
  } catch {}
}

async function scheduleSWR(request) {
  const cache = await caches.open(DATA);
  const key = new URL(request.url).href.split('?')[0];
  const cached = await cache.match(key);
  const network = fetch(request.url, { cache: 'no-cache' })
    .then(async (res) => {
      if (res.ok) {
        await cache.put(key, res.clone());
        if (cached) notify(res);
      }
      return res;
    })
    .catch(() => null);
  if (cached) return cached;
  return (await network) || new Response('{}', { status: 503, headers: { 'Content-Type': 'application/json' } });
}

async function shellFirst(request) {
  const cache = await caches.open(SHELL);
  if (request.mode === 'navigate') {
    return (await cache.match('./index.html')) || fetch(request);
  }
  const hit = await cache.match(request, { ignoreSearch: true });
  if (hit) return hit;
  const res = await fetch(request);
  if (res.ok && new URL(request.url).origin === self.location.origin) cache.put(request, res.clone());
  return res;
}

self.addEventListener('fetch', (e) => {
  const { request } = e;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.pathname.endsWith('/schedule.json')) {
    e.respondWith(scheduleSWR(request));
  } else if (url.origin === self.location.origin) {
    e.respondWith(shellFirst(request));
  }
});

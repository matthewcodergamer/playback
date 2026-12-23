// App-shell cache so the interface and manifest work offline once loaded. Footage bytes are cached by
// AssetLoader in Cache Storage (blob URLs), so media never depends on this worker.
const SHELL = 'playback-shell-v2';
self.addEventListener('install', e => { self.skipWaiting(); });
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k.startsWith('playback-shell') && k !== SHELL) await caches.delete(k);   // old app shells
  await self.clients.claim();
})()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin || /\/(media|look)\//.test(u.pathname) && !u.pathname.includes('/js/')) return;
  // network-first for app files and data (fresh builds win), cache fallback offline
  // navigations cannot take a RequestInit; every other app file is revalidated so a new build always wins
  const net = e.request.mode === 'navigate' ? fetch(e.request) : fetch(e.request.url, { cache: 'no-cache', credentials: 'same-origin' });
  e.respondWith(net.then(r => { if (r.ok) { const c = r.clone(); caches.open(SHELL).then(s => s.put(e.request, c)); } return r; })
    .catch(() => caches.match(e.request)));
});

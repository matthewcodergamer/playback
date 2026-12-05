// App-shell cache so the interface and manifest work offline once loaded. Footage bytes are cached by
// AssetLoader in Cache Storage (blob URLs), so media never depends on this worker.
const SHELL = 'playback-shell-v1';
self.addEventListener('install', e => { self.skipWaiting(); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin || u.pathname.includes('/media/')) return;
  // network-first for app files and data (fresh builds win), cache fallback offline
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const c = r.clone(); caches.open(SHELL).then(s => s.put(e.request, c)); } return r; })
    .catch(() => caches.match(e.request)));
});

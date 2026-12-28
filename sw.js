// Keeps a copy of the app on the phone so the map opens underground with no signal.
// Alerts are never served from here: they always come fresh from the MTA.
const NAME = 'subway-map-1';
const FILES = ['./', 'index.html', 'map-data.js', 'manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(NAME).then(c => c.addAll(FILES.map(f => new Request(f, {cache: 'reload'})))).then(() => self.skipWaiting()));
});
// Clear out older copies of this app only: other apps can share the same web address.
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('subway-map-') && k !== NAME).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  // Show the saved copy at once, and ask the server for a newer one for next time.
  e.respondWith(caches.open(NAME).then(async c => {
    const hit = await c.match(e.request, {ignoreSearch: true});
    const fresh = fetch(e.request.url, {cache: 'no-cache'}).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; });
    if (hit) { e.waitUntil(fresh.catch(() => {})); return hit; }
    return fresh;
  }));
});

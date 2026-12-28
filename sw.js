// Keeps a copy of the app on the phone so the map opens underground with no signal.
// Alerts are never served from here: they always come fresh from the MTA.
//
// tools/stamp.py changes NAME whenever the app changes. The phone then downloads the whole new
// version in the background, all files together, and index.html switches to it when it is ready.
const NAME = 'subway-map-e40e51ca01';
const FILES = ['./', 'index.html', 'map-data.js', 'manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(NAME).then(c => Promise.all(FILES.map(async f => {
    const r = await fetch(f + '?v=' + NAME, {cache: 'reload'});   // the ending makes sure no server in between hands out an old copy
    if (!r.ok) throw Error(f + ' ' + r.status);
    await c.put(f, r);
  }))).then(() => self.skipWaiting()));
});
// Clear out older copies of this app only: other apps can share the same web address.
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('subway-map-') && k !== NAME).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(caches.open(NAME).then(c => c.match(e.request, {ignoreSearch: true})).then(hit => hit || fetch(e.request)));
});

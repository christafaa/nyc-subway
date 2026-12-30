// Keeps a copy of the app on the phone so the map opens underground with no signal.
// Alerts are never served from here: they always come fresh from the relay.
//
// tools/stamp.py fills in NAME and the code after each file name, a fingerprint of what is in it.
// When the app changes, the phone fetches the new version in the background, only the files that
// changed, and index.html switches to it when all of them are here.
const NAME = 'subway-map-24b3a67407';
const FILES = {
  './': 'ded8c80cf2',
  'index.html': 'ded8c80cf2',
  'map-data.js': '96ef5ef166',
  'streets.js': '3901393186',
  'manifest.webmanifest': 'b49b86b0ca',
  'icon-180.png': '1182b0b2df',
  'icon-192.png': '8da23284b7',
  'icon-512.png': '5ab765d693',
};
const fingerprint = async r => [...new Uint8Array(await crypto.subtle.digest('SHA-256', await r.clone().arrayBuffer()))].map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 10);

self.addEventListener('install', e => {
  e.waitUntil(caches.open(NAME).then(c => Promise.all(Object.entries(FILES).map(async ([f, code]) => {
    const key = f + '?v=' + code, r = await caches.match(key) || await fetch(key, {cache: 'reload'});   // already on the phone from the version before?
    if (!r.ok || await fingerprint(r) !== code) throw Error(f + ' is not the new one yet');              // then this version waits, and the phone tries again next time
    await c.put(key, r);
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

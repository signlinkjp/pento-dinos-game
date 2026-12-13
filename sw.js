/* PENTO DINOS — offline cache.
 * Core files are precached on install; every other asset (the 150 photos, the
 * cut-outs, the fonts) is cached the first time it is used, so a second launch
 * works without a network. */
const CACHE = 'pento-dinos-v111-park-viewport';
const CORE = [
  './', './index.html', './style.css', './config.js', './data.js', './engine.js',
  './pure.js', './locales.js', './progression.js', './photo-credits.js', './park3d.js',
  './assets/vendor/three.min.js', './app.js',
  './manifest.webmanifest', './icon-192.png', './icon-512.png', './icon-180.png',
  './assets/park/dino-park.webp', './assets/audio/park-theme.mp3',
  './assets/fonts/mplus-rounded-500.woff2', './assets/fonts/mplus-rounded-800.woff2',
];
self.addEventListener('install', e => e.waitUntil(
  caches.open(CACHE).then(c => c.addAll(CORE)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil((async () => {
  const keys = await caches.keys();
  await Promise.all(keys.filter(k => k.startsWith('pento-dinos-') && k !== CACHE).map(k => caches.delete(k)));
  await self.clients.claim();
})()));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  const request = e.request;
  if (request.mode === 'navigate') {
    e.respondWith(fetch(request).then(r => {
      if (r.ok) { const copy = r.clone(); e.waitUntil(caches.open(CACHE).then(c => c.put('./index.html', copy))); }
      return r;
    }).catch(() => caches.match('./index.html')));
    return;
  }
  e.respondWith(caches.match(request).then(hit => hit || fetch(request).then(r => {
    if (r.ok && (r.type === 'basic' || r.type === 'default')) {
      const copy = r.clone();
      e.waitUntil(caches.open(CACHE).then(c => c.put(request, copy)));
    }
    return r;
  })));
});

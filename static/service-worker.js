const CACHE = 'cannabis-cache-v1';
self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE).then(c => c.addAll([
      '/cannabis-app.html',
      '/manifest.json',
      '/service-worker.js'
    ]))
  );
});
self.addEventListener('fetch', e => {
  if (e.request.url.includes('/api/seeds')) {
    return e.respondWith(fetch(e.request));
  }
  e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request)));
});

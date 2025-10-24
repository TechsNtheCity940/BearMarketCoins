self.addEventListener('install', (e) => {
  e.waitUntil(caches.open('bearcoins-v1').then(cache => cache.addAll(['/','/pwa','/static/pwa.js'])));
});
self.addEventListener('fetch', (e) => {
  e.respondWith(caches.match(e.request).then(resp => resp || fetch(e.request)));
});
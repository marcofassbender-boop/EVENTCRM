// Offline-Cache. Bei jeder Änderung an der App VERSION erhöhen.
const VERSION = 'davos-v4';
const FILES = ['./', './index.html', './jsQR.js', './agenda.enc.json', './manifest.json', './icon-180.png', './icon-192.png', './icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
// Erst aus dem Cache (sofort, auch ohne Netz), im Hintergrund aktualisieren.
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  // Agenda: zuerst aus dem Netz (immer die neueste Fassung), ohne Netz die zuletzt geladene.
  if (new URL(req.url).pathname.endsWith('/agenda.enc.json')){
    e.respondWith(caches.open(VERSION).then(cache => fetch(req, { cache:'no-store' })
      .then(res => { if (res && res.ok) cache.put('./agenda.enc.json', res.clone()); return res; })
      .catch(() => cache.match('./agenda.enc.json').then(hit => hit || new Response('', { status:503 })))));
    return;
  }
  e.respondWith(caches.open(VERSION).then(async cache => {
    const hit = await cache.match(req, { ignoreSearch: true });
    const net = fetch(req).then(res => { if (res && res.ok) cache.put(req, res.clone()); return res; }).catch(() => null);
    return hit || (await net) || cache.match('./index.html');
  }));
});

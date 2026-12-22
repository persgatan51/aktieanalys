// Aktieanalys: appens filer sparas så att den startar utan nät. Höj CACHE när en fil läggs till eller tas bort.
const CACHE = 'aktie-v5';
const SHELL = ['/', '/app.css', '/config.js', '/vendor/supabase-2.45.4.js', '/cloud.js', '/rules.js', '/school.js', '/app.js', '/manifest.webmanifest', '/icons/icon-192.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE && k !== 'aktie-data').map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin || u.pathname === '/version.json') return;
  const cached = () => caches.open(CACHE).then(c => c.match(e.request.mode === 'navigate' ? '/' : e.request));
  const net = fetch(e.request).then(r => { if (r.ok && e.request.mode !== 'navigate') { const k = r.clone(); caches.open(CACHE).then(c => c.put(e.request, k)); } return r; });
  const slow = new Promise(r => setTimeout(r, 3500)).then(cached);
  e.respondWith(Promise.race([net.catch(cached), slow.then(r => r || net)]).then(r => r || Response.error()));
});

// オフラインでも開けるように、アプリ本体をキャッシュする
const CACHE = "allergy-finder-v16";
const FILES = ["./", "./index.html", "./manifest.webmanifest", "./privacy.html", "./icon.svg", "./icon-192.png", "./apple-touch-icon.png", "./data.js", "./stores.js", "./malls.js"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)));
  self.skipWaiting();
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))));
  self.clients.claim();
});
// ネット優先、つながらないときはキャッシュ
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(
    fetch(e.request).then(r => {
      const copy = r.clone();
      caches.open(CACHE).then(c => c.put(e.request, copy));
      return r;
    }).catch(() => caches.match(e.request))
  );
});

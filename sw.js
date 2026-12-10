// オフラインでも開けるように、アプリ本体をキャッシュする
const CACHE = "allergy-finder-v17";
const FILES = ["./", "./index.html", "./manifest.webmanifest", "./privacy.html", "./icon.svg", "./icon-192.png", "./apple-touch-icon.png", "./data.js", "./stores.js", "./malls.js"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES.map(u => new Request(u, { cache: "reload" })))));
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
    fetch(e.request, { cache: "no-cache" }).then(r => {   // ブラウザの短期キャッシュを使わず、更新を確かめる（古い data.js と新しい画面が混ざらないように）
      const copy = r.clone();
      caches.open(CACHE).then(c => c.put(e.request, copy));
      return r;
    }).catch(() => caches.match(e.request))
  );
});

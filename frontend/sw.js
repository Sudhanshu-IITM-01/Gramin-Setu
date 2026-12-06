const CACHE_NAME = "gramin-setu-v4";
const CORE_ASSETS = ["/", "/index.html", "/app.js?v=4", "/styles.css", "/manifest.json"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(CORE_ASSETS)).catch(() => null)
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  if (event.request.url.includes("/api/")) {
    return; // Never serve stale API responses; app.js handles offline queue explicitly
  }
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});

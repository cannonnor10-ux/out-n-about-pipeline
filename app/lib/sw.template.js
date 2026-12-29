/* Out N About service worker. Version __VERSION__ */
const VERSION = "ona-__VERSION__";
const SHELL = __SHELL__;
self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return; // map tiles and NWS go straight to the network, never cached
  // Never persist account data or replay stale photo metadata, even behind a same-origin proxy.
  if (req.cache === "no-store" || req.headers.has("authorization") ||
      /^\/(auth|rest|storage)\/v1\//.test(url.pathname)) return;
  if (url.pathname.startsWith("/tiles/") || req.headers.has("range")) return; // PMTiles range requests go straight to the network
  if (req.mode === "navigate") {
    // network first so new events show up, then the cached copy, then the offline page
    e.respondWith(fetch(req).then((res) => {
      const copy = res.clone(); caches.open(VERSION).then((c) => c.put(req, copy)); return res;
    }).catch(() => caches.match(req, { ignoreSearch: true }).then((r) => r || caches.match("/offline.html"))));
    return;
  }
  // assets: cache first, refresh in the background
  e.respondWith(caches.match(req).then((hit) => {
    const net = fetch(req).then((res) => {
      if (res.ok) { const copy = res.clone(); caches.open(VERSION).then((c) => c.put(req, copy)); }
      return res;
    }).catch(() => hit);
    return hit || net;
  }));
});

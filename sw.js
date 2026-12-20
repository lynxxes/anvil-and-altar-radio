/* Anvil & Altar Radio AA-2400 service worker — v20, Dec 20 2026.
   Design rule: NEVER serve a stale app. HTML and schedule.json are
   network-first (fresh dial daily 4 AM EST); cache is offline fallback only.
   Audio, Firebase and all cross-origin traffic pass straight through —
   range requests and live counters must never be intercepted. */
const VERSION = 'aa2400-v20-2026-12-20';
const CORE = [
  './',
  './index.html',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './apple-touch-icon.png',
  './og-image.jpg',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(VERSION)
      .then((cache) => cache.addAll(CORE))
      .then(() => self.skipWaiting())
      .catch(() => self.skipWaiting()) // install must never block the app
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

function networkFirst(request, fallbackUrl) {
  return fetch(request)
    .then((response) => {
      if (response && response.ok) {
        const copy = response.clone();
        caches.open(VERSION).then((cache) => cache.put(fallbackUrl || request, copy));
      }
      return response;
    })
    .catch(() => caches.match(fallbackUrl || request, { ignoreSearch: true })
      .then((hit) => hit || caches.match('./index.html')));
}

function staleWhileRevalidate(request) {
  return caches.open(VERSION).then((cache) =>
    cache.match(request, { ignoreSearch: true }).then((hit) => {
      const network = fetch(request)
        .then((response) => {
          if (response && response.ok) cache.put(request, response.clone());
          return response;
        })
        .catch(() => hit);
      return hit || network;
    })
  );
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET') return;
  if (request.headers.has('range')) return; // audio streaming: hands off
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return; // Firebase, fonts, audio CDNs
  if (url.pathname.endsWith('/stats.html')) return; // live stats: always network
  if (url.pathname.startsWith('/google')) return; // Search Console verification file

  if (request.mode === 'navigate') {
    // Deep links (?stn=031) and SEO pages: fresh HTML first, app shell offline.
    const isApp = url.pathname === '/' || url.pathname.endsWith('/index.html');
    event.respondWith(networkFirst(request, isApp ? './index.html' : undefined));
    return;
  }
  if (url.pathname.endsWith('/schedule.json')) {
    event.respondWith(networkFirst(request, './schedule.json'));
    return;
  }
  if (/\.(?:png|jpg|jpeg|ico|json|mp3)$/.test(url.pathname)) {
    event.respondWith(staleWhileRevalidate(request));
  }
});

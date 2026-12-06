/* 영단어장 서비스 워커 — 자동 생성(tools/gen_sw.py). 직접 고치지 마세요. */
const CACHE = 'juha-vocab-c3782214ac';
const SHELL = new URL('index.html', self.registration.scope).href;
const ASSETS = [
  './index.html',
  './data/vocab-data.js',
  './manifest.webmanifest',
  './icon-192.png',
  './icon-512.png',
  './icon-1024.png',
  './apple-touch-icon.png',
  './icon-32.png',
  './assets/ch1/01.jpg',
  './assets/ch1/02.jpg',
  './assets/ch1/03.jpg',
  './assets/ch1/04.jpg',
  './assets/ch1/05.jpg',
  './assets/ch1/06.jpg',
  './assets/ch1/07.jpg',
  './assets/ch1/08.jpg',
  './assets/ch1/09.jpg',
  './assets/ch1/10.jpg',
  './assets/ch1/11.jpg',
  './assets/ch1/12.jpg',
  './assets/ch1/13.jpg',
  './assets/ch1/14.jpg',
  './assets/ch1/15.jpg',
  './assets/ch1/16.jpg',
  './assets/ch1/17.jpg',
  './assets/ch1/18.jpg',
  './assets/ch1/19.jpg',
  './assets/ch1/20.jpg',
  './assets/ch1/v01.mp3',
  './assets/ch1/v02.mp3',
  './assets/ch1/v03.mp3',
  './assets/ch1/v04.mp3',
  './assets/ch1/v05.mp3',
  './assets/ch1/v06.mp3',
  './assets/ch1/v07.mp3',
  './assets/ch1/v08.mp3',
  './assets/ch1/v09.mp3',
  './assets/ch1/v10.mp3',
  './assets/ch1/v11.mp3',
  './assets/ch1/v12.mp3',
  './assets/ch1/v13.mp3',
  './assets/ch1/v14.mp3',
  './assets/ch1/v15.mp3',
  './assets/ch1/v16.mp3',
  './assets/ch1/v17.mp3',
  './assets/ch1/v18.mp3',
  './assets/ch1/v19.mp3',
  './assets/ch1/v20.mp3',
  './assets/ch2/01.jpg',
  './assets/ch2/02.jpg',
  './assets/ch2/03.jpg',
  './assets/ch2/04.jpg',
  './assets/ch2/05.jpg',
  './assets/ch2/06.jpg',
  './assets/ch2/07.jpg',
  './assets/ch2/08.jpg',
  './assets/ch2/09.jpg',
  './assets/ch2/10.jpg',
  './assets/ch2/11.jpg',
  './assets/ch2/12.jpg',
  './assets/ch2/13.jpg',
  './assets/ch2/14.jpg',
  './assets/ch2/15.jpg',
  './assets/ch2/16.jpg',
  './assets/ch2/17.jpg',
  './assets/ch2/18.jpg',
  './assets/ch2/19.jpg',
  './assets/ch2/20.jpg',
  './assets/ch2/21.jpg',
  './assets/ch2/v01.mp3',
  './assets/ch2/v02.mp3',
  './assets/ch2/v03.mp3',
  './assets/ch2/v04.mp3',
  './assets/ch2/v05.mp3',
  './assets/ch2/v06.mp3',
  './assets/ch2/v07.mp3',
  './assets/ch2/v08.mp3',
  './assets/ch2/v09.mp3',
  './assets/ch2/v10.mp3',
  './assets/ch2/v11.mp3',
  './assets/ch2/v12.mp3',
  './assets/ch2/v13.mp3',
  './assets/ch2/v14.mp3',
  './assets/ch2/v15.mp3',
  './assets/ch2/v16.mp3',
  './assets/ch2/v17.mp3',
  './assets/ch2/v18.mp3',
  './assets/ch2/v19.mp3',
  './assets/ch2/v20.mp3',
  './assets/ch2/v21.mp3',
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// 캐시 우선, 없으면 네트워크 → 받은 것은 캐시에 저장
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(SHELL, copy)).catch(() => {});
          return res;
        })
        .catch(() => caches.match(SHELL))
    );
    return;
  }

  e.respondWith(
    caches.match(req).then((hit) => {
      if (hit) return hit;
      return fetch(req).then((res) => {
        if (res && res.status === 200 && res.type === 'basic') {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      });
    })
  );
});

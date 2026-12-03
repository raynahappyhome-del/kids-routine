/* =========================================================
   주하 · 로하 우리집 루틴 — Service Worker
   정적 파일은 네트워크 우선 → 실패하면 캐시로 응답해요.
   Firebase(gstatic CDN, firestore.googleapis.com 등) 요청은
   가로채지도, 캐시하지도 않습니다. (실시간 동기화 보호)
   ========================================================= */
var CACHE_NAME = 'kids-routine-pwa-v3';
var CORE_ASSETS = [
  './',
  './index.html',
  './manifest.json',
  './firebase-config.js?v=3',
  './icon-192.png',
  './icon-512.png',
  './apple-touch-icon.png',
  './icon-32.png'
];

self.addEventListener('install', function(event){
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(function(cache){
        return cache.addAll(CORE_ASSETS.map(function(p){ return new Request(p, { cache: 'reload' }); }));
      })
      .then(function(){ return self.skipWaiting(); })
      .catch(function(err){ console.warn('[sw] precache failed', err); })
  );
});

self.addEventListener('activate', function(event){
  event.waitUntil(
    caches.keys()
      .then(function(keys){
        return Promise.all(keys.filter(function(k){ return k !== CACHE_NAME; }).map(function(k){ return caches.delete(k); }));
      })
      .then(function(){ return self.clients.claim(); })
  );
});

self.addEventListener('message', function(event){
  if(event.data === 'SKIP_WAITING') self.skipWaiting();
});

self.addEventListener('fetch', function(event){
  var req = event.request;
  if(req.method !== 'GET') return;

  var url = new URL(req.url);

  // 외부(Firebase SDK, Firestore 등) 요청은 그대로 네트워크로 보냅니다.
  if(url.origin !== self.location.origin) return;
  if(url.pathname.indexOf('/__/') !== -1) return;

  event.respondWith(networkFirst(req));
});

function networkFirst(req){
  return caches.open(CACHE_NAME).then(function(cache){
    // 온라인일 때는 브라우저 HTTP 캐시(최대 10분)에 기대지 않고 서버에 확인합니다.
    // (ETag 재검증이라 바뀐 파일만 새로 받아요. 실패하면 아래 캐시 폴백.)
    var fresh;
    try { fresh = new Request(req, { cache: 'no-cache' }); } catch(e) { fresh = req; }
    return fetch(fresh)
      .then(function(res){
        if(res && res.ok && (res.type === 'basic' || res.type === 'default')){
          cache.put(req, res.clone()).catch(function(){});
        }
        return res;
      })
      .catch(function(){
        return cache.match(req, { ignoreSearch: true }).then(function(hit){
          if(hit) return hit;
          if(req.mode === 'navigate'){
            return cache.match(new URL('./index.html', self.location).href).then(function(shell){
              if(shell) return shell;
              return cache.match(new URL('./', self.location).href);
            });
          }
          return new Response('지금은 오프라인이라 불러올 수 없어요.', {
            status: 503,
            headers: { 'Content-Type': 'text/plain; charset=utf-8' }
          });
        });
      });
  });
}

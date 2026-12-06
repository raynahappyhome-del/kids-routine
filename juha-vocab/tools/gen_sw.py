#!/usr/bin/env python3
"""sw.js 생성 — assets/ 아래 모든 그림·발음을 훑어 오프라인 캐시 목록을 만든다."""
import os, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import re
IDX = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
m = re.search(r'<script src="(data/vocab-data\.js[^"]*)"', IDX)
DATA_PATH = m.group(1) if m else 'data/vocab-data.js'

files = ['index.html', DATA_PATH, 'manifest.webmanifest',
         'icon-192.png', 'icon-512.png', 'icon-1024.png', 'apple-touch-icon.png', 'icon-32.png']

assets = os.path.join(ROOT, 'assets')
chapters = sorted(d for d in os.listdir(assets) if os.path.isdir(os.path.join(assets, d)))
for ch in chapters:
    d = os.path.join(assets, ch)
    for name in sorted(os.listdir(d)):
        if name.endswith(('.jpg', '.mp3')):
            files.append('assets/%s/%s' % (ch, name))

def path_of(f):
    return f.split('?')[0]

h = hashlib.sha1()
for f in files:
    h.update(f.encode())
    h.update(str(os.path.getsize(os.path.join(ROOT, path_of(f)))).encode())
ver = h.hexdigest()[:10]

lines = []
lines.append("/* 주하단어 서비스 워커 — 자동 생성(tools/gen_sw.py). 직접 고치지 마세요. */")
lines.append("const CACHE = 'juha-vocab-%s';" % ver)
lines.append("const SHELL = new URL('index.html', self.registration.scope).href;")
lines.append("const ASSETS = [")
for f in files:
    lines.append("  './%s'," % f)
lines.append("];")
lines.append("""
self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE)
      // 파일이 많아 하나가 실패해도 설치는 끝나도록 개별로 담는다
      .then((c) => Promise.all(ASSETS.map((u) => c.add(u).catch(() => {}))))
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
""")
open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write('\n'.join(lines))

# 등록 주소도 버전을 붙여, 새 서비스 워커가 HTTP 캐시에 가로막히지 않게 한다
idx2 = re.sub(r"register\('sw\.js[^']*'\)", "register('sw.js?v=%s')" % ver, IDX)
if idx2 != IDX:
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx2)
print('sw.js', ver, len(files), 'files', 'chapters:', len(chapters), 'data:', DATA_PATH)

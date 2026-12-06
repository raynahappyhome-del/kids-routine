#!/usr/bin/env python3
"""배포된 라이브 URL 검증 + 스크린샷 (모바일 390x844 / 와이드 1280x900)."""
import os, json, sys
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOT = os.path.join(BASE, 'shots')
os.makedirs(SHOT, exist_ok=True)
URL = sys.argv[1] if len(sys.argv) > 1 else 'https://raynahappyhome-del.github.io/kids-routine/juha-vocab/'
TAG = 'live'

MOBILE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
WIDE = dict(viewport={'width': 1280, 'height': 900}, device_scale_factor=1, locale='ko-KR')

res, fails = {}, []
def chk(name, cond, detail=None):
    res[name] = cond if detail is None else {'ok': cond, 'detail': detail}
    if not cond: fails.append(name)

with sync_playwright() as p:
    # ---------------- 모바일 ----------------
    b = p.chromium.launch()
    ctx = b.new_context(**MOBILE)
    pg = ctx.new_page()
    errs, bad = [], []
    pg.on('console', lambda m: errs.append((m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    pg.on('response', lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    pg.goto(URL, wait_until='load')
    pg.wait_for_timeout(1200)

    chk('url', pg.url == URL, pg.url)
    chk('title', pg.title() == '영단어장 · Five Children and It', pg.title())
    chk('cards_in_dom', pg.evaluate("document.querySelectorAll('#gridView .card').length") == 41)
    chk('ch1_visible_20', pg.evaluate("[...document.querySelectorAll('#gridView .card')].filter(e=>!e.classList.contains('hidden')).length") == 20,
        pg.evaluate("[...document.querySelectorAll('#gridView .card')].filter(e=>!e.classList.contains('hidden')).length"))

    tb = pg.evaluate("""() => {
      const t = document.getElementById('toolbar');
      const box = t.getBoundingClientRect(); const kids=[...t.children];
      const heights=kids.map(k=>k.getBoundingClientRect().height);
      const inside=kids.every(k=>{const r=k.getBoundingClientRect();return r.top>=box.top-1 && r.bottom<=box.bottom+1;});
      return {inside, scrollH:t.scrollHeight, maxChildH:Math.round(Math.max(...heights)),
              wrap:getComputedStyle(t).flexWrap, scrollW:t.scrollWidth, clientW:t.clientWidth};
    }""")
    chk('toolbar_one_row', tb['inside'] and tb['scrollH'] <= tb['maxChildH'] + 12 and tb['wrap'] == 'nowrap', tb)

    txt = pg.evaluate("document.body.innerText")
    chk('no_known_button', ('외웠어요' not in txt) and ('외운 것만' not in txt))
    chk('no_known_dom', pg.evaluate("document.querySelectorAll('.knownBtn,#btnKnownOnly,#fKnown').length") == 0)

    pos = pg.evaluate("[...document.querySelectorAll('#gridView .card:not(.hidden) .pos')].map(e=>e.textContent)")
    chk('pos_en_ch1', len(pos) == 20 and all('(' in x and x.endswith(')') for x in pos), pos[:3])
    chk('pos_kinds', set(pg.evaluate("[...document.querySelectorAll('#gridView .pos')].map(e=>e.textContent)")) >=
        {'명사(noun)', '동사(verb)', '형용사(adjective)', '부사(adverb)', '표현(phrase)'})

    exn = pg.evaluate("[...document.querySelectorAll('#gridView .card')].map(c=>c.querySelectorAll('.ex p').length)")
    chk('one_example_each', len(exn) == 41 and all(n == 1 for n in exn), sorted(set(exn)))
    chk('example_label', set(pg.evaluate("[...document.querySelectorAll('#gridView .ex .lbl')].map(e=>e.textContent)")) == {'EXAMPLE'})
    chk('no_examples_label', 'EXAMPLES' not in pg.evaluate("document.body.innerHTML"))

    chk('star_ch1_13', pg.evaluate("document.getElementById('card-lsc1-ch1-13').classList.contains('starred')"))
    chk('star_count_1', pg.eval_on_selector('#starTxt', 'e=>e.textContent.trim()') == '★ 1')

    # 이미지 로딩(끝까지 스크롤)
    for _ in range(10):
        pg.evaluate("window.scrollBy(0, window.innerHeight*0.85)")
        pg.wait_for_timeout(140)
    pg.wait_for_timeout(1600)
    imgs = pg.evaluate("[...document.querySelectorAll('#gridView .card:not(.hidden) img')].map(i=>({s:i.currentSrc||i.src,w:i.naturalWidth}))")
    chk('images_ch1_loaded', len(imgs) == 20 and all(i['w'] > 0 for i in imgs),
        {'count': len(imgs), 'broken': [i['s'] for i in imgs if i['w'] == 0]})
    pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(SHOT, 'live-390-ch1-grid.png'))

    # MP3 41개 실제 로딩
    audio = pg.evaluate("""async () => {
      const out = [];
      for (const ch of ['ch1','ch2']) {
        const nums = ch === 'ch1' ? 20 : 21;
        for (let i = 1; i <= nums; i++) {
          const n = String(i).padStart(2,'0');
          const u = 'assets/' + ch + '/v' + n + '.mp3';
          const r = await fetch(u, {method:'HEAD'});
          out.push([u, r.status, r.headers.get('content-type')]);
        }
      }
      return out;
    }""")
    chk('mp3_41_ok', len(audio) == 41 and all(s == 200 for u, s, c in audio), [a for a in audio if a[1] != 200])

    # Ch.2 체크 → 41 모아보기
    pg.click('.chPill[data-ch="lsc1-ch2"] .chk')
    pg.wait_for_timeout(400)
    chk('merged_41', pg.evaluate("[...document.querySelectorAll('#gridView .card')].filter(e=>!e.classList.contains('hidden')).length") == 41)
    chk('scope_merged', '모아보기' in pg.eval_on_selector('#scopeTxt', 'e=>e.textContent'))
    chk('star_ch2_12', pg.evaluate("document.getElementById('card-lsc1-ch2-12').classList.contains('starred')"))
    chk('star_count_2', pg.eval_on_selector('#starTxt', 'e=>e.textContent.trim()') == '★ 2')
    chk('only_one_example_merged', pg.evaluate("[...document.querySelectorAll('#gridView .card')].every(c=>c.querySelectorAll('.ex p').length===1)"))
    for _ in range(8):
        pg.evaluate("window.scrollBy(0, window.innerHeight*0.85)")
        pg.wait_for_timeout(130)
    pg.wait_for_timeout(1500)
    imgs2 = pg.evaluate("[...document.querySelectorAll('#gridView .card:not(.hidden) img')].map(i=>({s:i.currentSrc||i.src,w:i.naturalWidth}))")
    chk('images_41_loaded', len(imgs2) == 41 and all(i['w'] > 0 for i in imgs2),
        {'count': len(imgs2), 'broken': [i['s'] for i in imgs2 if i['w'] == 0]})
    pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(SHOT, 'live-390-merged-41.png'))

    # 단일 보기로 복귀
    pg.click('.chPill[data-ch="lsc1-ch1"] .chName'); pg.wait_for_timeout(350)
    chk('single_ch1_again', pg.evaluate("[...document.querySelectorAll('#gridView .card')].filter(e=>!e.classList.contains('hidden')).length") == 20)

    # 별표만 보기
    pg.click('#btnStarOnly'); pg.wait_for_timeout(300)
    chk('star_only_1', pg.evaluate("[...document.querySelectorAll('#gridView .card')].filter(e=>!e.classList.contains('hidden')).length") == 1)
    pg.click('#btnStarOnly'); pg.wait_for_timeout(250)

    # 플래시카드
    pg.click('#modeFlash'); pg.wait_for_timeout(500)
    chk('flash_total_20', pg.eval_on_selector('#fTotal', 'e=>e.textContent') == '20')
    chk('flash_pos', pg.eval_on_selector('#fPosF', 'e=>e.textContent') == '표현(phrase)')
    pg.screenshot(path=os.path.join(SHOT, 'live-390-flash-front.png'))
    pg.click('#btnFlip'); pg.wait_for_timeout(800)
    chk('flash_one_example', pg.evaluate("document.querySelectorAll('#fExB p').length") == 1)
    chk('flash_back_pos', pg.eval_on_selector('#fPosB', 'e=>e.textContent') == '표현(phrase)')
    pg.screenshot(path=os.path.join(SHOT, 'live-390-flash-back.png'))
    chk('no_known_in_flash', '외웠어요' not in pg.evaluate("document.body.innerText"))
    pg.click('#modeGrid'); pg.wait_for_timeout(300)

    # PWA: 매니페스트·서비스워커
    man = pg.evaluate("""async () => {
      const l = document.querySelector('link[rel=manifest]');
      const r = await fetch(l.href); const j = await r.json();
      return {href:l.href, status:r.status, name:j.name, display:j.display, start:j.start_url, scope:j.scope,
              icons:j.icons.map(i=>i.sizes)};
    }""")
    chk('manifest', man['status'] == 200 and man['display'] == 'standalone' and '192x192' in man['icons'] and '512x512' in man['icons'], man)
    sw = pg.evaluate("""async () => {
      if(!('serviceWorker' in navigator)) return {ok:false, why:'no sw'};
      const reg = await navigator.serviceWorker.ready;
      return {ok:true, scope:reg.scope, active:!!reg.active, script:(reg.active||{}).scriptURL||''};
    }""")
    chk('sw_registered', sw.get('ok') and sw.get('scope','').endswith('/juha-vocab/'), sw)
    chk('apple_meta', pg.evaluate("!!document.querySelector('meta[name=\"apple-mobile-web-app-capable\"][content=\"yes\"]') && !!document.querySelector('link[rel=\"apple-touch-icon\"]')"))

    # 새로고침 후에도 별표 유지 + 오프라인(캐시) 로드
    pg.reload(wait_until='load'); pg.wait_for_timeout(1200)
    chk('star_persist', pg.evaluate("document.getElementById('card-lsc1-ch1-13').classList.contains('starred')"))
    ctx.set_offline(True)
    pg.reload(wait_until='load'); pg.wait_for_timeout(1500)
    chk('offline_load', pg.evaluate("document.querySelectorAll('#gridView .card').length") == 41)
    off_img = pg.evaluate("()=>{const i=document.querySelector('#card-lsc1-ch1-1 img'); return i?i.naturalWidth:0}")
    chk('offline_image', off_img > 0, off_img)
    pg.screenshot(path=os.path.join(SHOT, 'live-390-offline.png'))
    ctx.set_offline(False)

    chk('console_errors_mobile', not errs, errs)
    chk('http_errors_mobile', not bad, bad)
    pg.close(); ctx.close(); b.close()

    # ---------------- 와이드 ----------------
    b2 = p.chromium.launch(); ctx2 = b2.new_context(**WIDE); pg2 = ctx2.new_page()
    errs2, bad2 = [], []
    pg2.on('console', lambda m: errs2.append((m.type, m.text)) if m.type == 'error' else None)
    pg2.on('pageerror', lambda e: errs2.append(('pageerror', str(e))))
    pg2.on('response', lambda r: bad2.append((r.status, r.url)) if r.status >= 400 else None)
    pg2.goto(URL, wait_until='load'); pg2.wait_for_timeout(1500)
    tb2 = pg2.evaluate("""() => { const t=document.getElementById('toolbar'); const box=t.getBoundingClientRect();
      const kids=[...t.children]; const heights=kids.map(k=>k.getBoundingClientRect().height);
      const inside=kids.every(k=>{const r=k.getBoundingClientRect();return r.top>=box.top-1 && r.bottom<=box.bottom+1;});
      return {inside, scrollH:t.scrollHeight, maxChildH:Math.round(Math.max(...heights)), scrollW:t.scrollWidth, clientW:t.clientWidth}; }""")
    chk('wide_toolbar_one_row', tb2['inside'] and tb2['scrollH'] <= tb2['maxChildH'] + 12, tb2)
    pg2.screenshot(path=os.path.join(SHOT, 'live-1280-ch1-grid.png'))
    pg2.click('.chPill[data-ch="lsc1-ch2"] .chk'); pg2.wait_for_timeout(700)
    pg2.screenshot(path=os.path.join(SHOT, 'live-1280-merged-41.png'))
    chk('wide_merged_41', pg2.evaluate("[...document.querySelectorAll('#gridView .card')].filter(e=>!e.classList.contains('hidden')).length") == 41)
    chk('console_errors_wide', not errs2, errs2)
    chk('http_errors_wide', not bad2, bad2)
    pg2.close(); ctx2.close(); b2.close()

print(json.dumps(res, ensure_ascii=False, indent=1))
print('\nFAILS:', fails if fails else 'none')
sys.exit(1 if fails else 0)

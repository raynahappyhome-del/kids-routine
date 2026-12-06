#!/usr/bin/env python3
"""로컬 검증 + 스크린샷 (390x844 / 1280x900)."""
import os, json, functools, http.server, socketserver, threading, sys
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOT = os.path.join(BASE, 'shots')
os.makedirs(SHOT, exist_ok=True)

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
class S(socketserver.TCPServer):
    allow_reuse_address = True

httpd = S(('127.0.0.1', 0), functools.partial(Q, directory=BASE))
PORT = httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % PORT

MOBILE = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
WIDE = dict(viewport={'width': 1280, 'height': 900}, device_scale_factor=1, locale='ko-KR')

res = {}
fails = []
def chk(name, cond, detail=None):
    res[name] = cond if detail is None else {'ok': cond, 'detail': detail}
    if not cond: fails.append(name)

def run(p, ctx_args, tag):
    b = p.chromium.launch()
    ctx = b.new_context(**ctx_args)
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(('console', m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    bad = []
    pg.on('response', lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    pg.goto(URL, wait_until='load')
    pg.wait_for_timeout(900)
    return b, ctx, pg, errs, bad

with sync_playwright() as p:
    # ---------- 모바일 ----------
    b, ctx, pg, errs, bad = run(p, MOBILE, 'm')

    chk('title', pg.title() == '영단어장 · Five Children and It', pg.title())
    chk('cards_in_dom', pg.evaluate("document.querySelectorAll('#gridView .card').length") == 41,
        pg.evaluate("document.querySelectorAll('#gridView .card').length"))
    vis = pg.evaluate("[...document.querySelectorAll('#gridView .card')].filter(e=>!e.classList.contains('hidden')).length")
    chk('ch1_visible_20', vis == 20, vis)
    chk('scope_ch1', pg.eval_on_selector('#scopeTxt', 'e=>e.textContent.strip()' if False else 'e=>e.textContent.trim()'))

    # 툴바 한 줄 (wrap 없음)
    tb = pg.evaluate("""() => {
      const t = document.getElementById('toolbar');
      const box = t.getBoundingClientRect();
      const kids = [...t.children];
      const heights = kids.map(k => k.getBoundingClientRect().height);
      const inside = kids.every(k => { const r = k.getBoundingClientRect();
        return r.top >= box.top - 1 && r.bottom <= box.bottom + 1; });
      return {inside, scrollH: t.scrollHeight, maxChildH: Math.round(Math.max(...heights)),
              height: Math.round(box.height), overflowX: getComputedStyle(t).overflowX,
              scrollW: t.scrollWidth, clientW: t.clientWidth, wrap: getComputedStyle(t).flexWrap};
    }""")
    chk('toolbar_one_row', tb['inside'] and tb['scrollH'] <= tb['maxChildH'] + 12 and tb['wrap'] == 'nowrap', tb)

    # 외웠어요 제거
    body_txt = pg.evaluate("document.body.innerText")
    chk('no_known_button', '외웠어요' not in body_txt and '외운 것만' not in body_txt)
    chk('no_known_btn_dom', pg.evaluate("document.querySelectorAll('.knownBtn,#btnKnownOnly,#fKnown,.prog').length") == 0)

    # 품사 영문 병기
    pos = pg.evaluate("[...document.querySelectorAll('#gridView .card:not(.hidden) .pos')].map(e=>e.textContent)")
    chk('pos_en_all', len(pos) == 20 and all(('(' in x and x.endswith(')')) for x in pos), pos[:3])
    chk('pos_kinds', set(pg.evaluate("[...document.querySelectorAll('#gridView .pos')].map(e=>e.textContent)")) >=
        {'명사(noun)', '동사(verb)', '형용사(adjective)', '부사(adverb)', '표현(phrase)'})

    # 예문 2개씩
    exn = pg.evaluate("[...document.querySelectorAll('#gridView .card')].map(c=>c.querySelectorAll('.ex p').length)")
    chk('one_example_each', len(exn) == 41 and all(n == 1 for n in exn), sorted(set(exn)))
    chk('example_label_single', set(pg.evaluate("[...document.querySelectorAll('#gridView .ex .lbl')].map(e=>e.textContent)")) == {'EXAMPLE'})

    # 기본 별표
    chk('default_star_ch1_13', pg.evaluate("document.getElementById('card-lsc1-ch1-13').classList.contains('starred')"))
    chk('star_count', pg.eval_on_selector('#starTxt', 'e=>e.textContent.trim()') == '★ 1', pg.eval_on_selector('#starTxt','e=>e.textContent.trim()'))

    # 스크롤 후 이미지 모두 로드
    for _ in range(10):
        pg.evaluate("window.scrollBy(0, window.innerHeight*0.85)")
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(1500)
    imgs = pg.evaluate("[...document.querySelectorAll('#gridView .card:not(.hidden) img')].map(i=>({s:i.currentSrc||i.src,w:i.naturalWidth,ok:i.complete}))")
    chk('images_ch1_loaded', len(imgs) == 20 and all(i['w'] > 0 for i in imgs),
        {'count': len(imgs), 'broken': [i['s'] for i in imgs if i['w'] == 0]})
    pg.evaluate("window.scrollTo(0,0)")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-ch1-grid.png'), full_page=False)

    # 오디오 41개 응답
    audio = pg.evaluate("""async () => {
      const ids = [...document.querySelectorAll('#gridView .card')].map(c=>c.id.replace('card-',''));
      const urls = ids.map(id => { const m = id.match(/lsc1-ch(\\d)-(\\d+)/); const n = m[2].padStart(2,'0');
        return 'assets/ch'+m[1]+'/v'+n+'.mp3'; });
      const out = [];
      for (const u of urls) { const r = await fetch(u, {method:'HEAD'}); out.push([u, r.status]); }
      return out;
    }""")
    chk('mp3_41_ok', len(audio) == 41 and all(s == 200 for u, s in audio), [a for a in audio if a[1] != 200])

    # Ch.2 체크 → 41 모아보기
    pg.click('.chPill[data-ch="lsc1-ch2"] .chk')
    pg.wait_for_timeout(350)
    vis2 = pg.evaluate("[...document.querySelectorAll('#gridView .card')].filter(e=>!e.classList.contains('hidden')).length")
    chk('merged_41', vis2 == 41, vis2)
    chk('scope_merged', '모아보기' in pg.eval_on_selector('#scopeTxt','e=>e.textContent'), pg.eval_on_selector('#scopeTxt','e=>e.textContent'))
    chk('default_star_ch2_12', pg.evaluate("document.getElementById('card-lsc1-ch2-12').classList.contains('starred')"))
    chk('star_count_2', pg.eval_on_selector('#starTxt', 'e=>e.textContent.trim()') == '★ 2', pg.eval_on_selector('#starTxt','e=>e.textContent.trim()'))
    for _ in range(10):
        pg.evaluate("window.scrollBy(0, window.innerHeight*0.85)")
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(1500)
    imgs2 = pg.evaluate("[...document.querySelectorAll('#gridView .card:not(.hidden) img')].map(i=>({s:i.currentSrc||i.src,w:i.naturalWidth}))")
    chk('images_41_loaded', len(imgs2) == 41 and all(i['w'] > 0 for i in imgs2),
        {'count': len(imgs2), 'broken': [i['s'] for i in imgs2 if i['w'] == 0]})
    pg.evaluate("window.scrollTo(0,0)")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-merged-41.png'))
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-toolbar.png'), clip={'x':0,'y':0,'width':390,'height':260})

    # Ch.1 이름 탭 → 단일 보기
    pg.click('.chPill[data-ch="lsc1-ch1"] .chName')
    pg.wait_for_timeout(300)
    vis3 = pg.evaluate("[...document.querySelectorAll('#gridView .card')].filter(e=>!e.classList.contains('hidden')).length")
    chk('single_ch1_again', vis3 == 20, vis3)

    # 별표만 보기
    pg.click('#btnStarOnly')
    pg.wait_for_timeout(300)
    vis4 = pg.evaluate("[...document.querySelectorAll('#gridView .card')].filter(e=>!e.classList.contains('hidden')).length")
    chk('star_only_1', vis4 == 1, vis4)
    pg.click('#btnStarOnly')
    pg.wait_for_timeout(200)

    # 순서 섞기
    ord_js = "()=>[...document.querySelectorAll('#gridView .card:not(.hidden)')].sort((a,b)=>+a.style.order-+b.style.order).map(c=>c.id).join(',')"
    first_before = pg.evaluate(ord_js)
    changed = False
    for _ in range(4):
        pg.click('#btnShuffle')
        pg.wait_for_timeout(250)
        if pg.evaluate(ord_js) != first_before:
            changed = True
            break
        pg.click('#btnShuffle')
        pg.wait_for_timeout(150)
    chk('shuffle_changes_order', changed)
    pg.click('#btnShuffle')
    pg.wait_for_timeout(200)

    # 플래시카드
    pg.click('#modeFlash')
    pg.wait_for_timeout(400)
    chk('flash_total_20', pg.eval_on_selector('#fTotal','e=>e.textContent') == '20', pg.eval_on_selector('#fTotal','e=>e.textContent'))
    chk('flash_pos', pg.eval_on_selector('#fPosF','e=>e.textContent') == '표현(phrase)', pg.eval_on_selector('#fPosF','e=>e.textContent'))
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-flash-front.png'))
    pg.click('#btnFlip')
    pg.wait_for_timeout(800)
    chk('flash_back_examples', pg.evaluate("document.querySelectorAll('#fExB p').length") == 1)
    chk('flash_back_pos', pg.eval_on_selector('#fPosB','e=>e.textContent') == '표현(phrase)')
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-flash-back.png'))
    chk('flash_back_fits', pg.evaluate("() => { const b=document.querySelector('.face.back'); return b.scrollHeight <= b.clientHeight + 2; }"),
        pg.evaluate("() => { const b=document.querySelector('.face.back'); return [b.scrollHeight, b.clientHeight]; }"))
    # 별표 토글 → 저장
    pg.click('#fStar')
    pg.wait_for_timeout(300)
    saved = pg.evaluate("localStorage.getItem('vocab-star-lsc1-ch1-1')")
    chk('star_saved', saved == '1', saved)
    chk('no_known_in_flash', '외웠어요' not in pg.evaluate("document.body.innerText"))
    pg.click('#fStar')  # 원복
    pg.wait_for_timeout(200)
    chk('star_unsaved_back', pg.evaluate("localStorage.getItem('vocab-star-lsc1-ch1-1')") == '0')
    pg.click('#modeGrid')
    pg.wait_for_timeout(300)

    chk('console_errors_mobile', not errs, errs)
    chk('http_errors_mobile', not bad, bad)
    pg.close(); ctx.close(); b.close()

    # ---------- 와이드 ----------
    b2, ctx2, pg2, errs2, bad2 = run(p, WIDE, 'w')
    tb2 = pg2.evaluate("""() => { const t=document.getElementById('toolbar');
      const box=t.getBoundingClientRect(); const kids=[...t.children];
      const heights=kids.map(k=>k.getBoundingClientRect().height);
      const inside=kids.every(k=>{const r=k.getBoundingClientRect();return r.top>=box.top-1 && r.bottom<=box.bottom+1;});
      return {inside, scrollH:t.scrollHeight, maxChildH:Math.round(Math.max(...heights)),
              scrollW:t.scrollWidth, clientW:t.clientWidth, wrap:getComputedStyle(t).flexWrap}; }""")
    chk('wide_toolbar_one_row', tb2['inside'] and tb2['scrollH'] <= tb2['maxChildH'] + 12, tb2)
    pg2.screenshot(path=os.path.join(SHOT, 'wide-1280-ch1-grid.png'))
    pg2.click('.chPill[data-ch="lsc1-ch2"] .chk')
    pg2.wait_for_timeout(500)
    pg2.screenshot(path=os.path.join(SHOT, 'wide-1280-merged-41.png'))
    chk('console_errors_wide', not errs2, errs2)
    chk('http_errors_wide', not bad2, bad2)
    pg2.close(); ctx2.close(); b2.close()

print(json.dumps(res, ensure_ascii=False, indent=1))
print('\nFAILS:', fails if fails else 'none')
sys.exit(1 if fails else 0)

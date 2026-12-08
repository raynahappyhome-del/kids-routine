#!/usr/bin/env python3
"""Lesson 1 영영사전 뜻(enDef) 카드 표시 검증 + 스크린샷 (390x844 / 1280x900)."""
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
    res[name] = cond if detail is None else {'ok': bool(cond), 'detail': detail}
    if not cond: fails.append(name)

def open_window(p, ctx_args):
    b = p.chromium.launch()
    ctx = b.new_context(**ctx_args)
    pg = ctx.new_page()
    errs, bad = [], []
    pg.on('console', lambda m: errs.append(('console', m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    pg.on('response', lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    pg.goto(URL, wait_until='load')
    pg.wait_for_timeout(900)
    return b, ctx, pg, errs, bad

# 데이터 기준 Lesson 1 단어 (five-v1~v3)
DATA_JS = """() => {
  const out = [];
  window.VOCAB_BOOK.books.forEach(b => b.sections.forEach(s => {
    if (s.id === 'five-l1') s.chapters.forEach(c => c.words.forEach(w =>
      out.push({id: w.id, ch: c.id, en: w.en, enDef: w.enDef || ''})));
  }));
  return out;
}"""

def visible_cards(pg):
    return pg.evaluate("""() => [...document.querySelectorAll('#gridView .card:not(.hidden)')].map(c => ({
        id: c.id.replace('card-',''),
        def: c.querySelector('.def') ? c.querySelector('.def').textContent.trim() : null,
        label: c.querySelector('.def .lbl') ? c.querySelector('.def .lbl').textContent.trim() : null,
        ko: c.querySelector('.ko') ? c.querySelector('.ko').textContent.trim() : null
    }))""")

def select_lesson1(pg):
    # 📘 Five 탭 → 모아보기 → Lesson 1 전체 → 적용하기
    pg.click('.bookTab:has-text("Five Children and It")')
    pg.wait_for_timeout(300)
    pg.click('.chPill >> nth=0')          # Voca 1 만 선택된 상태로
    pg.wait_for_timeout(300)
    pg.click('#btnMerge')
    pg.wait_for_timeout(400)
    pg.click('.mSec .quick:has-text("Lesson 1 전체")')
    pg.wait_for_timeout(300)
    pg.click('#mergeApply')
    pg.wait_for_timeout(500)

with sync_playwright() as p:
    b, ctx, pg, errs, bad = open_window(p, MOBILE)
    data = pg.evaluate(DATA_JS)
    chk('l1_word_count', len(data) == 36, len(data))
    missing = [d for d in data if not d['enDef'].strip()]
    chk('l1_every_word_has_enDef', not missing, missing)
    byid = {d['id']: d for d in data}

    # 기본 화면(Glossary Ch.1)에는 enDef 가 없으므로 .def 도 없어야 한다
    chk('glossary_has_no_def', pg.evaluate("document.querySelectorAll('#gridView .card:not(.hidden) .def').length") == 0,
        pg.evaluate("document.querySelectorAll('#gridView .card:not(.hidden) .def').length"))

    # Lesson 1 모아보기 = 36장
    select_lesson1(pg)
    cards = visible_cards(pg)
    chk('l1_visible_36', len(cards) == 36, len(cards))
    chk('l1_scope_label', 'Voca 1 + Voca 2 + Voca 3' in pg.eval_on_selector('#scopeTxt', 'e=>e.textContent'),
        pg.eval_on_selector('#scopeTxt', 'e=>e.textContent'))

    # 카드마다 영영 뜻 = 데이터 enDef
    diffs, nodes, labels = [], [], set()
    for c in cards:
        exp = byid.get(c['id'], {}).get('enDef', '')
        labels.add(c['label'])
        if not c['def']:
            nodes.append(c['id']); continue
        got = c['def'][len(c['label']):].strip() if c['label'] and c['def'].startswith(c['label']) else c['def']
        if got != exp:
            diffs.append({'id': c['id'], 'card': got, 'data': exp})
    chk('l1_def_node_all', not nodes, nodes)
    chk('l1_def_text_matches_data', not diffs, diffs[:4])
    chk('l1_def_label', labels == {'영영'}, labels)

    # 뜻 가리기 → 영영 뜻도 함께 숨김
    pg.click('#btnHide')
    pg.wait_for_timeout(300)
    hid = pg.evaluate("""() => [...document.querySelectorAll('#gridView .card:not(.hidden) .def')]
        .map(e => getComputedStyle(e).display)""")
    chk('hideko_hides_def', len(hid) == 36 and all(x == 'none' for x in hid), set(hid))
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-l1-grid-hideko.png'))
    pg.click('#btnHide')
    pg.wait_for_timeout(300)

    # 레이아웃: 카드 넘침/가로 스크롤 없음
    layout = pg.evaluate("""() => {
      const c = document.querySelector('#gridView .card:not(.hidden)');
      const d = c.querySelector('.def');
      return {scrollW: document.documentElement.scrollWidth, clientW: document.documentElement.clientWidth,
              cardW: Math.round(c.getBoundingClientRect().width),
              defW: Math.round(d.getBoundingClientRect().width),
              cardH: Math.round(c.getBoundingClientRect().height)};
    }""")
    chk('no_horizontal_overflow', layout['scrollW'] <= layout['clientW'] + 1, layout)
    chk('def_inside_card', layout['defW'] <= layout['cardW'], layout)

    # 스크롤하며 그림·카드 로드 확인 후 스크린샷
    for _ in range(12):
        pg.evaluate("window.scrollBy(0, window.innerHeight*0.8)")
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(1200)
    imgs = pg.evaluate("[...document.querySelectorAll('#gridView .card:not(.hidden) img')].map(i=>i.naturalWidth)")
    chk('l1_images_loaded', len(imgs) == 36 and all(w > 0 for w in imgs), {'n': len(imgs), 'broken': imgs.count(0)})
    pg.evaluate("window.scrollTo(0,0)")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-l1-grid.png'))
    pg.evaluate("document.querySelector('#card-five-v2-4').scrollIntoView({block:'center'})")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-l1-grid-mid.png'))

    # 툴바 한 줄 유지
    tb = pg.evaluate("""() => { const t = document.getElementById('toolbar');
      const box = t.getBoundingClientRect();
      const kids = [...t.children];
      const inside = kids.every(k => { const r = k.getBoundingClientRect();
        return r.top >= box.top - 1 && r.bottom <= box.bottom + 1; });
      return {inside, scrollH: t.scrollHeight, wrap: getComputedStyle(t).flexWrap}; }""")
    chk('toolbar_one_row', tb['inside'] and tb['wrap'] == 'nowrap', tb)

    # 한 장씩 보기
    pg.click('#modeFlash')
    pg.wait_for_timeout(500)
    chk('flash_total_36', pg.eval_on_selector('#fTotal', 'e=>e.textContent') == '36',
        pg.eval_on_selector('#fTotal', 'e=>e.textContent'))
    cur = pg.evaluate("() => { const t = document.getElementById('fPick'); return t.value; }")
    exp = byid.get(cur, {}).get('enDef', '')
    pg.click('#btnFlip')
    pg.wait_for_timeout(900)
    fdef = pg.evaluate("() => { const e = document.getElementById('fDefB'); return {txt: e.textContent.trim(), disp: getComputedStyle(e).display}; }")
    chk('flash_back_has_def', fdef['disp'] != 'none' and exp in fdef['txt'], {'pick': cur, 'card': fdef, 'data': exp})
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-l1-flash-back.png'))
    fit = pg.evaluate("() => { const b = document.querySelector('.face.back'); return [b.scrollHeight, b.clientHeight]; }")
    chk('flash_back_fits', fit[0] <= fit[1] + 2, fit)

    # 한 장씩에서도 뜻 가리기 → 영영 뜻 숨김
    pg.click('#modeGrid')
    pg.wait_for_timeout(250)
    pg.click('#btnHide')
    pg.wait_for_timeout(250)
    pg.click('#modeFlash')
    pg.wait_for_timeout(500)
    pg.click('#btnFlip')
    pg.wait_for_timeout(800)
    fdisp = pg.evaluate("() => getComputedStyle(document.getElementById('fDefB')).display")
    chk('hideko_hides_flash_def', fdisp == 'none', fdisp)
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-l1-flash-hideko.png'))
    pg.click('#modeGrid')
    pg.wait_for_timeout(200)
    pg.click('#btnHide')
    pg.wait_for_timeout(250)

    # 단어테스트(영영 뜻 제시) 정상 동작
    pg.click('#modeTest')
    pg.wait_for_timeout(500)
    pg.click('#tTypeEn')
    pg.wait_for_timeout(250)
    pg.click('#tPDef')
    pg.wait_for_timeout(350)
    n_items = pg.evaluate("document.querySelectorAll('#tlist .tItem').length")
    n_def = pg.evaluate("document.querySelectorAll('#tlist .tDef').length")
    chk('test_items_36', n_items == 36, n_items)
    chk('test_def_prompt_36', n_def == 36, n_def)
    pg.screenshot(path=os.path.join(SHOT, 'mobile-390-l1-test-def.png'))
    pg.click('#modeGrid')
    pg.wait_for_timeout(300)

    chk('console_errors_mobile', not errs, errs)
    chk('http_errors_mobile', not bad, bad)
    pg.close(); ctx.close(); b.close()

    # ---------- 와이드 ----------
    b2, ctx2, pg2, errs2, bad2 = open_window(p, WIDE)
    select_lesson1(pg2)
    chk('wide_l1_visible_36',
        pg2.evaluate("[...document.querySelectorAll('#gridView .card:not(.hidden)')].length") == 36,
        pg2.evaluate("[...document.querySelectorAll('#gridView .card:not(.hidden)')].length"))
    pg2.screenshot(path=os.path.join(SHOT, 'wide-1280-l1-grid.png'))
    chk('console_errors_wide', not errs2, errs2)
    chk('http_errors_wide', not bad2, bad2)
    pg2.close(); ctx2.close(); b2.close()

print(json.dumps(res, ensure_ascii=False, indent=1, default=list))
print('\nFAILS:', fails if fails else 'none')
sys.exit(1 if fails else 0)

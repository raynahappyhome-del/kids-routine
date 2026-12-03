# -*- coding: utf-8 -*-
"""
우리집 루틴 — '오늘의 별' 규칙 검증 (2026-12-03)

  1) 하루 최대 2개: 아침 1 + 저녁 1 (해제 후 재체크 중복 지급 없음)
  2) 등교(출발) 시간이 지나면 그 아이의 아침 별은 지급하지 않음
     - 체크는 가능, 별·축하 팝업만 막고 토스트로 안내
     - 카드 배지: ☀️⭐ 획득! / ⏰ 등교 시간 지남 (아침 별 마감)
  3) 자정이 지나면 획득 상태만 초기화(별 총 개수는 유지)

시각은 Playwright fake clock 으로 고정한다.
(Firebase 동기화는 이 테스트에서 끄고 '기기 단독 모드'로 검증 — 별 규칙과 무관)

실행:
  export LD_LIBRARY_PATH=/workspace/work/vocab/deps/root/usr/lib/x86_64-linux-gnu:/workspace/work/vocab/deps/root/lib/x86_64-linux-gnu:/workspace/work/vocab/deps/root2/lib/x86_64-linux-gnu:/workspace/work/vocab/deps/ex/lib/x86_64-linux-gnu:/workspace/work/sysroot/usr/lib/x86_64-linux-gnu
  python3 work/kids-routine-pwa/tests/test_star_rules.py
"""
import datetime
import functools
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = '/workspace/work/kids-routine-pwa'
OUT = '/workspace/downloads/pwa-star-rules'
PORT = 8796
os.makedirs(OUT, exist_ok=True)

checks = []
errors = []


def ok(name, cond, extra=''):
    checks.append((name, bool(cond), extra))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra) if extra != '' else ''))


class Q(socketserver.TCPServer):
    allow_reuse_address = True


class TestHandler(http.server.SimpleHTTPRequestHandler):
    """테스트용 — firebase-config.js 는 항상 비워 '기기 단독 모드'로만 실행.
    (Service Worker 가 page.route 를 우회해 실제 Firestore 에 쓰는 사고를 막는다.)"""
    def do_GET(self):
        if self.path.split('?')[0].endswith('/firebase-config.js'):
            body = b'window.FIREBASE_CONFIG=null;'
            self.send_response(200)
            self.send_header('Content-Type', 'application/javascript; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()

handler = functools.partial(TestHandler, directory=ROOT)
httpd = Q(('127.0.0.1', PORT), handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{PORT}/'

DAY = (2026, 12, 3)

MORNING_IDS = {
    'jua': ['wake', 'meal', 'brush', 'lotion', 'sun', 'vitamin', 'school'],
    'luha': ['wake', 'meal', 'brush', 'lotion', 'sun', 'vitamin', 'school'],
}
EVENING_IDS = {
    'jua': ['dinner', 'brush2', 'pajama', 'todo', 'homework', 'room', 'bag'],
    'luha': ['dinner', 'brush2', 'pajama', 'redpen', 'hangul'],
}


def new_page(browser, hh, mm, ss=0, w=1180, h=820, mobile=False, tag=''):
    ctx = browser.new_context(
        viewport={'width': w, 'height': h}, device_scale_factor=2,
        locale='ko-KR', timezone_id='Asia/Seoul', has_touch=True, is_mobile=mobile,
        user_agent=('Mozilla/5.0 (Linux; Android 14; SM-S911N) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36' if mobile else None),
    )
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errors.append(f'[{tag}] PAGEERROR {e}'))
    pg.on('console', lambda m: errors.append(f'[{tag}] CONSOLE.error {m.text}') if m.type == 'error' else None)
    pg.on('dialog', lambda d: d.accept())
    # 외부 Firebase 요청 없이 '기기 단독 모드'로 실행 (별 규칙 검증에 집중)
    pg.route('**/firebase-config.js*', lambda route: route.fulfill(
        status=200, content_type='application/javascript; charset=utf-8',
        body='window.FIREBASE_CONFIG=null;'))
    pg.clock.install(time=datetime.datetime(*DAY, hh, mm, ss))
    pg.goto(URL, wait_until='load')
    pg.wait_for_timeout(350)
    return ctx, pg


def badge(pg, kid, where='morning'):
    sel = (f'#morningGrid .kid-card[data-kid="{kid}"] [data-stars]' if where == 'morning'
           else f'#eveningCard .kid-card[data-kid="{kid}"] [data-stars]')
    return pg.inner_text(sel).replace('\n', ' ')


def star_state(pg, kid):
    return pg.evaluate('(k)=>RoutineApp.starStatus(k)', kid)


def click_items(pg, where, kid, ids):
    root = '#morningGrid' if where == 'morning' else '#eveningCard'
    for i in ids:
        pg.click(f'{root} .kid-card[data-kid="{kid}"] .item[data-id="{i}"]')
        pg.wait_for_timeout(45)


def open_settings(pg):
    pg.click('#settingsBtn')
    pg.wait_for_timeout(250)
    for d in '0000':
        pg.click(f'#pinPad .pin-key[data-k="{d}"]')
        pg.wait_for_timeout(50)
    pg.wait_for_timeout(400)


def set_time_input(pg, sel, value):
    pg.evaluate("""([sel, v]) => {
        const el = document.querySelector(sel);
        el.value = v;
        el.dispatchEvent(new Event('change', { bubbles: true }));
    }""", [sel, value])


def shot(pg, name):
    p = os.path.join(OUT, name)
    pg.screenshot(path=p)
    print('SHOT', p)


def strip_boxes(pg, where='morning'):
    root = '#morningGrid' if where == 'morning' else '#eveningCard'
    return pg.evaluate("""(root) => Array.from(document.querySelectorAll(root + ' .kid-card')).map(card => {
        const strip = card.querySelector('[data-stars]');
        const cr = card.getBoundingClientRect();
        const sr = strip ? strip.getBoundingClientRect() : null;
        const chips = strip ? Array.from(strip.children).map(c => {
            const r = c.getBoundingClientRect();
            return { text: c.textContent.trim(), left: r.left, right: r.right, top: r.top, h: r.height };
        }) : [];
        return {
          kid: card.dataset.kid,
          cardLeft: cr.left, cardRight: cr.right,
          stripTop: sr ? sr.top : null, stripH: sr ? sr.height : 0,
          chips: chips
        };
    })""", root)


with sync_playwright() as p:
    browser = p.chromium.launch(args=['--no-sandbox'])

    # =====================================================================
    # A. 08:10 — 출발 전: 아침 완료 → +1, 해제/재체크해도 +1 유지
    # =====================================================================
    print('\n=== A. 08:10 출발 전 아침 별 ===')
    ctx, pg = new_page(browser, 8, 10, tag='A')
    ok('A1 초기 배지: 오늘 0/2', '오늘 ⭐ 0/2' in badge(pg, 'jua'), badge(pg, 'jua'))
    ok('A2 초기 배지: 아침 도전', '☀️ 아침 별 도전!' in badge(pg, 'jua'))
    ok('A3 초기 배지: 저녁 도전', '🌙 저녁 별 도전!' in badge(pg, 'jua'))
    ok('A4 남은 시간 > 0 (08:20 출발)', pg.evaluate("RoutineApp.remaining('jua')") > 0,
       pg.evaluate("RoutineApp.remaining('jua')"))

    click_items(pg, 'morning', 'jua', MORNING_IDS['jua'])
    pg.clock.run_for(600)
    st = star_state(pg, 'jua')
    ok('A5 아침 별 +1 지급', pg.inner_text('#stampJuaCount') == '1', pg.inner_text('#stampJuaCount'))
    ok('A6 축하 팝업 표시', pg.evaluate("!document.querySelector('#celebrate').hidden"))
    ok('A7 배지: 1/2 + ☀️⭐ 획득', '오늘 ⭐ 1/2' in badge(pg, 'jua') and '☀️⭐ 획득!' in badge(pg, 'jua'),
       badge(pg, 'jua'))
    ok('A8 awarded.morning=true', st['morning'] is True and st['count'] == 1, st)
    pg.click('#celebrateBtn')
    pg.wait_for_timeout(150)

    # 해제 → 재체크 (중복 지급 없어야 함)
    click_items(pg, 'morning', 'jua', ['wake'])
    ok('A9 해제해도 별 개수 유지', pg.inner_text('#stampJuaCount') == '1', pg.inner_text('#stampJuaCount'))
    click_items(pg, 'morning', 'jua', ['wake'])
    pg.clock.run_for(800)
    ok('A10 재체크 후에도 +1 유지 (중복 없음)', pg.inner_text('#stampJuaCount') == '1',
       pg.inner_text('#stampJuaCount'))
    ok('A11 재체크 시 축하 팝업 없음', pg.evaluate("document.querySelector('#celebrate').hidden"))
    log = pg.evaluate("RoutineApp.state().stampLog")
    ok('A12 별 이력 1건만 기록', len(log) == 1 and '아침' in log[0]['why'] and log[0]['delta'] == 1, log)

    # 출발 시간이 지나도 이미 받은 아침 별은 유지 + 배지도 획득 유지
    pg.clock.fast_forward(11 * 60 * 1000)   # 08:21
    pg.wait_for_timeout(150)
    ok('A13 08:21 경과 후에도 획득 배지 유지',
       '☀️⭐ 획득!' in badge(pg, 'jua') and '마감' not in badge(pg, 'jua'), badge(pg, 'jua'))
    ok('A14 경과 후에도 별 1개', pg.inner_text('#stampJuaCount') == '1')

    # =====================================================================
    # B. 같은 날 저녁 완료 → +1 (하루 합계 2개 상한)
    # =====================================================================
    print('\n=== B. 같은 날 저녁 별 (하루 2개 상한) ===')
    pg.click('.tab[data-mode="evening"]')
    pg.wait_for_timeout(250)
    ok('B1 저녁 카드 배지에 아침 획득 표시', '☀️⭐ 획득!' in badge(pg, 'jua', 'evening'),
       badge(pg, 'jua', 'evening'))
    click_items(pg, 'evening', 'jua', EVENING_IDS['jua'])
    pg.clock.run_for(600)
    ok('B2 저녁 별 +1 → 총 2개', pg.inner_text('#stampJuaCount') == '2', pg.inner_text('#stampJuaCount'))
    ok('B3 배지 2/2 + 🌙⭐ 획득', '오늘 ⭐ 2/2' in badge(pg, 'jua', 'evening') and
       '🌙⭐ 획득!' in badge(pg, 'jua', 'evening'), badge(pg, 'jua', 'evening'))
    pg.click('#celebrateBtn')
    pg.wait_for_timeout(150)
    click_items(pg, 'evening', 'jua', ['dinner'])
    click_items(pg, 'evening', 'jua', ['dinner'])
    pg.clock.run_for(800)
    ok('B4 저녁 해제/재체크 중복 없음 (2개 유지)', pg.inner_text('#stampJuaCount') == '2',
       pg.inner_text('#stampJuaCount'))
    ok('B5 하루 상한 2개', pg.evaluate("RoutineApp.state().stamps.jua") == 2)
    shot(pg, '01-같은날-아침1-저녁1-2개.png')
    ctx.close()

    # =====================================================================
    # C. 08:25 — 출발 후: 아침 완료해도 별 없음, 토스트·마감 배지
    # =====================================================================
    print('\n=== C. 08:25 출발 후 아침 별 마감 ===')
    ctx, pg = new_page(browser, 8, 25, tag='C')
    ok('C1 남은 시간 < 0', pg.evaluate("RoutineApp.remaining('jua')") < 0,
       pg.evaluate("RoutineApp.remaining('jua')"))
    ok('C2 마감 배지 표시', '⏰ 등교 시간 지남 (아침 별 마감)' in badge(pg, 'jua'), badge(pg, 'jua'))
    ok('C3 배지 0/2', '오늘 ⭐ 0/2' in badge(pg, 'jua'))
    shot(pg, '02-출발후-아침별-마감.png')

    click_items(pg, 'morning', 'jua', MORNING_IDS['jua'])
    pg.clock.run_for(800)
    ok('C4 별 미지급 (+0)', pg.inner_text('#stampJuaCount') == '0', pg.inner_text('#stampJuaCount'))
    ok('C5 축하 팝업 없음', pg.evaluate("document.querySelector('#celebrate').hidden"))
    toast = pg.evaluate("document.querySelector('#toast').textContent")
    toast_on = pg.evaluate("document.querySelector('#toast').classList.contains('show')")
    ok('C6 마감 안내 토스트', toast_on and '등교 시간이 지나서 오늘 아침 별은 못 받았어요' in toast, toast)
    ok('C7 마감 배지 유지', '⏰ 등교 시간 지남 (아침 별 마감)' in badge(pg, 'jua'), badge(pg, 'jua'))
    ok('C8 체크 자체는 모두 완료 처리', pg.evaluate(
        "(()=>{const c=RoutineApp.state().day.checks.morning.jua;return ['wake','meal','brush','lotion','sun','vitamin','school'].every(i=>c[i])})()"))
    ok('C9 awarded.morning=false', star_state(pg, 'jua')['morning'] is False)
    ok('C10 다시 해제/재체크해도 0', (click_items(pg, 'morning', 'jua', ['wake']),
                                     click_items(pg, 'morning', 'jua', ['wake']),
                                     pg.inner_text('#stampJuaCount') == '0')[-1])

    # 저녁 별은 정상 지급 (아침 마감이 저녁 별을 막지 않음)
    pg.click('.tab[data-mode="evening"]')
    pg.wait_for_timeout(250)
    click_items(pg, 'evening', 'jua', EVENING_IDS['jua'])
    pg.clock.run_for(600)
    ok('C11 저녁 별 +1 (총 1)', pg.inner_text('#stampJuaCount') == '1', pg.inner_text('#stampJuaCount'))
    ok('C12 배지 1/2 + 마감 + 🌙⭐', '오늘 ⭐ 1/2' in badge(pg, 'jua', 'evening') and
       '⏰ 등교 시간 지남 (아침 별 마감)' in badge(pg, 'jua', 'evening') and
       '🌙⭐ 획득!' in badge(pg, 'jua', 'evening'), badge(pg, 'jua', 'evening'))
    ctx.close()

    # =====================================================================
    # D. 아이별 출발 시간 (08:22 / 주하 08:20 · 로하 08:25)
    # =====================================================================
    print('\n=== D. 아이별 출발 시간 각각 적용 ===')
    ctx, pg = new_page(browser, 8, 22, tag='D')
    open_settings(pg)
    set_time_input(pg, '#setPerChild', True)
    pg.check('#setPerChild')
    pg.wait_for_timeout(200)
    set_time_input(pg, '#setDepJua', '08:20')
    set_time_input(pg, '#setDepLuha', '08:25')
    pg.click('#settingsDone')
    pg.wait_for_timeout(300)
    ok('D1 주하 출발 08:20', pg.evaluate("RoutineApp.dep('jua')") == {'h': 8, 'm': 20},
       pg.evaluate("RoutineApp.dep('jua')"))
    ok('D2 로하 출발 08:25', pg.evaluate("RoutineApp.dep('luha')") == {'h': 8, 'm': 25},
       pg.evaluate("RoutineApp.dep('luha')"))
    ok('D3 08:22 주하는 마감', '⏰ 등교 시간 지남 (아침 별 마감)' in badge(pg, 'jua'), badge(pg, 'jua'))
    ok('D4 08:22 로하는 아직 도전', '☀️ 아침 별 도전!' in badge(pg, 'luha'), badge(pg, 'luha'))
    click_items(pg, 'morning', 'jua', MORNING_IDS['jua'])
    click_items(pg, 'morning', 'luha', MORNING_IDS['luha'])
    pg.clock.run_for(800)
    ok('D5 주하 별 0', pg.inner_text('#stampJuaCount') == '0', pg.inner_text('#stampJuaCount'))
    ok('D6 로하 별 1', pg.inner_text('#stampLuhaCount') == '1', pg.inner_text('#stampLuhaCount'))
    ok('D7 로하 배지 ☀️⭐ 획득', '☀️⭐ 획득!' in badge(pg, 'luha'), badge(pg, 'luha'))
    shot(pg, '03-아이별-출발시간-주하마감-로하획득.png')
    ctx.close()

    # =====================================================================
    # E. 자정 리셋 (23:59:30 → 00:01)
    # =====================================================================
    print('\n=== E. 자정 리셋 ===')
    ctx, pg = new_page(browser, 23, 59, 30, tag='E')
    pg.click('.tab[data-mode="evening"]')
    pg.wait_for_timeout(250)
    pg.click('#profileBar .profile[data-kid="luha"]')
    pg.wait_for_timeout(250)
    click_items(pg, 'evening', 'luha', EVENING_IDS['luha'])
    pg.clock.run_for(600)
    ok('E1 밤 저녁 별 +1', pg.inner_text('#stampLuhaCount') == '1', pg.inner_text('#stampLuhaCount'))
    pg.click('#celebrateBtn')
    pg.wait_for_timeout(150)
    day_before = pg.evaluate("RoutineApp.state().day.date")
    pg.clock.fast_forward(90 * 1000)   # 00:01
    pg.wait_for_timeout(250)
    day_after = pg.evaluate("RoutineApp.state().day.date")
    ok('E2 날짜 변경', day_after == '2026-12-04', [day_before, day_after])
    ok('E3 획득 상태 초기화', pg.evaluate("RoutineApp.state().day.awarded") == {
        'jua': {'morning': False, 'evening': False},
        'luha': {'morning': False, 'evening': False}})
    ok('E4 별 총 개수는 유지', pg.inner_text('#stampLuhaCount') == '1', pg.inner_text('#stampLuhaCount'))
    ok('E5 새 날 배지 0/2', '오늘 ⭐ 0/2' in badge(pg, 'luha', 'evening'), badge(pg, 'luha', 'evening'))
    ctx.close()

    # =====================================================================
    # F. 레이아웃 — 아이패드 가로/세로 · 모바일
    # =====================================================================
    print('\n=== F. 레이아웃 ===')
    layouts = [
        ('ipad-landscape', 1180, 820, False, '04-아이패드-가로.png'),
        ('ipad-portrait', 820, 1180, False, '05-아이패드-세로.png'),
        ('phone', 390, 844, True, '06-모바일.png'),
        ('ipad-1024', 1024, 768, False, '07-아이패드-1024x768.png'),
    ]
    for name, w, h, mobile, fname in layouts:
        ctx, pg = new_page(browser, 8, 10, w=w, h=h, mobile=mobile, tag='F-' + name)
        hscroll = pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        ok(f'F {name} 가로 스크롤 없음', hscroll,
           pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]"))
        boxes = strip_boxes(pg, 'morning')
        ok(f'F {name} 아침 카드 2장 + 별 배지', len(boxes) == 2 and all(b['stripH'] > 0 for b in boxes),
           [b['stripH'] for b in boxes])
        inside = all(c['left'] >= b['cardLeft'] - 1 and c['right'] <= b['cardRight'] + 1
                     for b in boxes for c in b['chips'])
        ok(f'F {name} 배지가 카드 밖으로 넘치지 않음', inside,
           [(c['text'], round(c['right'] - b['cardRight'], 1)) for b in boxes for c in b['chips']])
        chip_txt = sum(len(b['chips']) for b in boxes)
        ok(f'F {name} 배지 칩 3종 표시', chip_txt == 6, chip_txt)
        # 아침 완료 후에도 칩이 한 줄/두 줄 안에서 카드 폭 유지
        click_items(pg, 'morning', 'jua', MORNING_IDS['jua'])
        pg.clock.run_for(600)
        boxes2 = strip_boxes(pg, 'morning')
        jua = [b for b in boxes2 if b['kid'] == 'jua'][0]
        ok(f'F {name} 획득 후 배지 카드 안', all(c['right'] <= jua['cardRight'] + 1 for c in jua['chips']) and
           '오늘 ⭐ 1/2' in ' '.join(c['text'] for c in jua['chips']),
           [c['text'] for c in jua['chips']])
        pg.click('#celebrateBtn')
        pg.wait_for_timeout(120)
        shot(pg, fname)
        pg.click('.tab[data-mode="evening"]')
        pg.wait_for_timeout(300)
        eboxes = strip_boxes(pg, 'evening')
        ok(f'F {name} 저녁 카드 별 배지', len(eboxes) == 1 and eboxes[0]['stripH'] > 0 and
           all(c['left'] >= eboxes[0]['cardLeft'] - 1 and c['right'] <= eboxes[0]['cardRight'] + 1
               for c in eboxes[0]['chips']), eboxes[0]['chips'] if eboxes else None)
        ok(f'F {name} 저녁 화면 가로 스크롤 없음',
           pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
        shot(pg, fname.replace('.png', '-저녁.png'))
        ctx.close()

    browser.close()

httpd.shutdown()

print('\n--- console/page errors ---')
if errors:
    for e in errors:
        print(e)
else:
    print('(없음)')
ok('G 콘솔 오류 0건', len(errors) == 0, errors[:4])

print('\n--- summary ---')
failed = [c for c in checks if not c[1]]
print(f'{len(checks) - len(failed)}/{len(checks)} passed')
if failed:
    for name, _, extra in failed:
        print('FAILED:', name, '|', extra)

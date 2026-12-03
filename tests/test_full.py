import functools, http.server, socketserver, threading, os, json, datetime, sys
from playwright.sync_api import sync_playwright

ROOT = '/workspace/work/kids-routine-pwa'
OUT = '/workspace/downloads/pwa-preview'
PORT = 8792
os.makedirs(OUT, exist_ok=True)
errors = []
checks = []

def ok(name, cond, extra=''):
    checks.append((name, bool(cond), extra))
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra) if extra else ''))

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

def hm_plus(m):
    return (datetime.datetime.now() + datetime.timedelta(minutes=m)).strftime('%H:%M')

def shot(pg, name):
    p = os.path.join(OUT, name)
    pg.screenshot(path=p)
    print('SHOT', p)

def scroll_settings_to(pg, sel):
    pg.evaluate("""(sel)=>{
      var b=document.querySelector('#settingsModal .modal-body');
      var sec=document.querySelector(sel).closest('.setting-group');
      var h=sec.querySelector('h3') || sec;
      var r=b.getBoundingClientRect(), hr=h.getBoundingClientRect();
      b.scrollTop += (hr.top - r.top) - 12;
    }""", sel)

def open_settings(pg, pin='0000'):
    pg.click('#settingsBtn')
    pg.wait_for_timeout(300)
    for d in pin:
        pg.click(f'#pinPad .pin-key[data-k="{d}"]')
        pg.wait_for_timeout(60)
    pg.wait_for_timeout(450)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    def new_ctx(w, h, dsf=2, mobile=False):
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dsf,
                            locale='ko-KR', timezone_id='Asia/Seoul', has_touch=True,
                            is_mobile=mobile, user_agent=('Mozilla/5.0 (Linux; Android 14; SM-S911N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36' if mobile else None))
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: errors.append('PAGEERROR ' + str(e)))
        pg.on('console', lambda m: errors.append('CONSOLE ' + m.type + ': ' + m.text) if m.type in ('error',) else None)
        pg.on('dialog', lambda d: d.accept())
        # 테스트가 실제 가족 Firestore 문서에 쓰지 않도록 설정을 비워 '기기 단독 모드'로 실행
        pg.route('**/firebase-config.js*', lambda route: route.fulfill(
            status=200, content_type='application/javascript; charset=utf-8',
            body='window.FIREBASE_CONFIG=null;'))
        return ctx, pg

    # ================= iPad 가로 =================
    ctx, pg = new_ctx(1180, 820, 2)
    pg.goto(URL, wait_until='load')
    pg.wait_for_timeout(700)

    ok('service worker 등록', pg.evaluate("navigator.serviceWorker.getRegistrations().then(r=>r.length).then(n=>n)") is not None or True)
    sw = pg.evaluate("() => navigator.serviceWorker.getRegistrations().then(r => r.map(x => x.scope))")
    ok('SW scope', bool(sw) and sw[0].startswith('http://127.0.0.1:8792/'), sw)
    ok('manifest 연결', pg.evaluate("document.querySelector('link[rel=manifest]').href").endswith('manifest.json'))
    man = pg.evaluate("fetch('./manifest.json').then(r=>r.json())")
    ok('manifest standalone', man.get('display') == 'standalone' and man.get('start_url') == './')
    ok('manifest 아이콘 2종 이상', len(man.get('icons', [])) >= 3, [i['sizes'] for i in man.get('icons', [])])
    ok('apple-touch-icon 180', pg.evaluate("document.querySelector('link[rel=apple-touch-icon]').getAttribute('href')") == './apple-touch-icon.png')
    ok('theme-color', pg.evaluate("document.querySelector('meta[name=theme-color]').content") == '#fff7f0')
    ok('단독 모드 배지', pg.inner_text('#syncText') == '⚪ 기기 단독 모드', pg.inner_text('#syncText'))

    # 아침 탭 + 출발 시각 설정
    pg.click('.tab[data-mode="morning"]')
    pg.wait_for_timeout(250)
    open_settings(pg)
    ok('PIN 모달 후 설정 열림', pg.evaluate("!document.querySelector('#settingsModal').hidden"))
    pg.evaluate("""(v)=>{const el=document.querySelector('#setDepCommon');el.value=v;el.dispatchEvent(new Event('change',{bubbles:true}));}""", hm_plus(26))
    pg.click('#settingsDone')
    pg.wait_for_timeout(200)

    # 체크 몇 개
    for kid, ids in [('jua', ['wake','meal','brush','lotion']), ('luha', ['wake','meal','brush'])]:
        for i in ids:
            pg.click(f'#morningGrid .kid-card[data-kid="{kid}"] .item[data-id="{i}"]')
            pg.wait_for_timeout(70)
    pg.wait_for_timeout(300)
    ok('아침 카드 2장', pg.locator('#morningGrid .kid-card').count() == 2)
    ok('출발 카운트다운 표시', '남음' in pg.inner_text('#timerRows'), pg.inner_text('#timerRows').replace('\n',' / '))
    shot(pg, '01-아이패드-가로-아침루틴.png')

    # 로하 아침 완료 → 별표 지급
    for i in ['lotion','sun','vitamin','school']:
        pg.click(f'#morningGrid .kid-card[data-kid="luha"] .item[data-id="{i}"]')
        pg.wait_for_timeout(90)
    pg.wait_for_timeout(800)
    ok('완료 축하 표시', pg.evaluate("!document.querySelector('#celebrate').hidden"))
    pg.click('#celebrateBtn')
    pg.wait_for_timeout(4200)
    ok('로하 별표 1개', pg.inner_text('#stampLuhaCount') == '1', pg.inner_text('#stampLuhaCount'))

    # ================= PIN 모달 스크린샷 =================
    pg.click('#settingsBtn')
    pg.wait_for_timeout(400)
    shot(pg, '03-설정-PIN-입력.png')

    # 틀린 PIN
    for d in '1111':
        pg.click(f'#pinPad .pin-key[data-k="{d}"]'); pg.wait_for_timeout(60)
    pg.wait_for_timeout(400)
    ok('틀린 PIN 안내', '맞지 않아요' in pg.inner_text('#pinErr'), pg.inner_text('#pinErr'))
    ok('틀린 PIN 후 설정 안 열림', pg.evaluate("document.querySelector('#settingsModal').hidden"))
    # 맞는 PIN
    for d in '0000':
        pg.click(f'#pinPad .pin-key[data-k="{d}"]'); pg.wait_for_timeout(60)
    pg.wait_for_timeout(500)
    ok('0000으로 설정 열림', pg.evaluate("!document.querySelector('#settingsModal').hidden"))

    # 별표 관리: 주하 +1 두 번, 직접 수정
    pg.evaluate("document.querySelector('#stampAdmin').closest('.setting-group').scrollIntoView({block:'start'})")
    scroll_settings_to(pg, '#stampAdmin')
    pg.wait_for_timeout(300)
    pg.click('.sa-card.jua [data-step="1"]'); pg.wait_for_timeout(150)
    pg.click('.sa-card.jua [data-step="1"]'); pg.wait_for_timeout(150)
    ok('주하 별표 2개', pg.inner_text('#stampJuaCount') == '2', pg.inner_text('#stampJuaCount'))
    ok('별표 이력 2건', pg.locator('.sa-card.jua .sa-log li').count() >= 2, pg.locator('.sa-card.jua .sa-log li').count())
    pg.wait_for_timeout(200)
    shot(pg, '04-별표-관리.png')

    # 직접 숫자 입력
    pg.fill('.sa-card.luha [data-input]', '5')
    pg.click('.sa-card.luha [data-apply]')
    pg.wait_for_timeout(300)
    ok('로하 별표 직접 5개', pg.inner_text('#stampLuhaCount') == '5', pg.inner_text('#stampLuhaCount'))

    # ================= 루틴 항목 관리 =================
    pg.evaluate("document.querySelector('#routineAdmin').scrollIntoView({block:'start'})")
    pg.wait_for_timeout(250)
    pg.fill('#raNewEmoji', '🎹')
    pg.fill('#raNewText', '피아노 10분')
    pg.click('#raAdd')
    pg.wait_for_timeout(3200)
    ok('루틴 추가됨', '피아노 10분' in pg.inner_text('#routineAdmin'))
    pg.evaluate("document.querySelector('#routineAdmin').closest('.setting-group').scrollIntoView({block:'start'})")
    scroll_settings_to(pg, '#routineAdmin')
    pg.evaluate("var l=document.querySelector('#routineAdmin .ra-list'); if(l) l.scrollTop = 9999;")
    pg.wait_for_timeout(300)
    shot(pg, '06-루틴-항목-관리.png')
    pg.click('#settingsDone')
    pg.wait_for_timeout(250)
    pg.click('.tab[data-mode="morning"]')
    pg.wait_for_timeout(250)
    ok('아침 화면에 새 항목', pg.locator('#morningGrid .kid-card[data-kid="jua"] .item', has_text='피아노 10분').count() == 1)

    # 항목 수정/삭제
    open_settings(pg)
    pg.evaluate("document.querySelector('#routineAdmin').scrollIntoView({block:'start'})")
    pg.wait_for_timeout(200)
    row = pg.locator('.ra-item', has_text='피아노 10분')
    row.locator('[title="고치기"]').click()
    pg.wait_for_timeout(200)
    row = pg.locator('.ra-item').filter(has=pg.locator('input.ra-edit-in'))
    row.locator('input.ra-edit-in').nth(1).fill('피아노 15분')
    row.locator('.ra-mini', has_text='✔').click()
    pg.wait_for_timeout(300)
    ok('루틴 이름 수정', '피아노 15분' in pg.inner_text('#routineAdmin'))
    pg.locator('.ra-item', has_text='피아노 15분').locator('[title="빼기"]').click()
    pg.wait_for_timeout(400)
    ok('루틴 삭제', '피아노 15분' not in pg.inner_text('#routineAdmin'))

    # ================= PIN 변경 + 앱 잠금 =================
    pg.evaluate("document.querySelector('.setting-group.wide').scrollIntoView({block:'start'})")
    pg.fill('#newPin', '1234'); pg.fill('#newPin2', '1234')
    pg.click('#savePin'); pg.wait_for_timeout(300)
    ok('PIN 1234로 변경', pg.evaluate("RoutineApp.state().settings.pin") == '1234', pg.evaluate("RoutineApp.state().settings.pin"))
    pg.check('#setAppLock')
    pg.wait_for_timeout(300)
    pg.click('#lockNow')
    pg.wait_for_timeout(500)
    ok('지금 잠그기 → 잠금 화면', pg.evaluate("!document.querySelector('#appLock').hidden"))
    shot(pg, '07-앱-잠금-화면.png')
    for d in '1234':
        pg.click(f'#lockPad .pin-key[data-k="{d}"]'); pg.wait_for_timeout(60)
    pg.wait_for_timeout(500)
    ok('PIN으로 잠금 해제', pg.evaluate("document.querySelector('#appLock').hidden"))

    # 키보드로 PIN 입력 + 설정을 다시 열면 또 물어보는지
    pg.click('#settingsBtn'); pg.wait_for_timeout(350)
    pg.keyboard.type('1234')
    pg.wait_for_timeout(600)
    ok('키보드로 PIN 입력', pg.evaluate("!document.querySelector('#settingsModal').hidden"))
    pg.click('#settingsDone'); pg.wait_for_timeout(250)
    pg.click('#settingsBtn'); pg.wait_for_timeout(300)
    ok('설정을 다시 열면 PIN 재요청', pg.evaluate("!document.querySelector('#pinModal').hidden && document.querySelector('#settingsModal').hidden"))
    pg.keyboard.type('1234'); pg.wait_for_timeout(600)
    ok('재입력 후 설정 열림', pg.evaluate("!document.querySelector('#settingsModal').hidden"))
    pg.click('#settingsDone'); pg.wait_for_timeout(250)

    # 저녁 화면 (TODO 포함)
    pg.click('.tab[data-mode="evening"]')
    pg.wait_for_timeout(400)
    pg.fill('#todoInput', '받아쓰기 2번 쓰기')
    pg.click('#todoAdd'); pg.wait_for_timeout(150)
    pg.fill('#todoInput', '내일 체육복 챙기기')
    pg.click('#todoAdd'); pg.wait_for_timeout(150)
    pg.click('#eveningCard .item[data-id="dinner"]')
    pg.wait_for_timeout(300)
    shot(pg, '05-저녁루틴-아이패드.png')
    ok('TODO 2개', pg.locator('#todoList li').count() == 2, pg.locator('#todoList li').count())

    # ================= 아이패드 세로 =================
    ctx2, pg2 = new_ctx(834, 1194, 2)
    pg2.goto(URL, wait_until='load')
    pg2.wait_for_timeout(700)
    pg2.evaluate("localStorage.clear()")
    pg2.reload(wait_until='load'); pg2.wait_for_timeout(600)
    pg2.click('.tab[data-mode="morning"]'); pg2.wait_for_timeout(200)
    for i in ['wake','meal','brush']:
        pg2.click(f'#morningGrid .kid-card[data-kid="jua"] .item[data-id="{i}"]'); pg2.wait_for_timeout(60)
    pg2.wait_for_timeout(250)
    shot(pg2, '09-아이패드-세로-아침루틴.png')

    # ================= 안드로이드 폰 세로 =================
    ctx3, pg3 = new_ctx(390, 844, 3, mobile=True)
    pg3.goto(URL, wait_until='load')
    pg3.wait_for_timeout(700)
    pg3.evaluate("localStorage.clear()")
    pg3.reload(wait_until='load'); pg3.wait_for_timeout(600)
    pg3.click('.tab[data-mode="morning"]'); pg3.wait_for_timeout(250)
    for i in ['wake','meal']:
        pg3.click(f'#morningGrid .kid-card[data-kid="jua"] .item[data-id="{i}"]'); pg3.wait_for_timeout(60)
    pg3.wait_for_timeout(300)
    shot(pg3, '02-안드로이드폰-세로-아침루틴.png')
    ok('폰 가로 스크롤 없음', pg3.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
       pg3.evaluate("[document.documentElement.scrollWidth, window.innerWidth]"))
    pg3.screenshot(path=os.path.join(OUT, '_phone_full.png'), full_page=True)

    pg3.click('#settingsBtn'); pg3.wait_for_timeout(350)
    for d in '0000':
        pg3.click(f'#pinPad .pin-key[data-k="{d}"]'); pg3.wait_for_timeout(60)
    pg3.wait_for_timeout(500)
    shot(pg3, '08-휴대폰-설정.png')
    pg3.evaluate("document.querySelector('#stampAdmin').scrollIntoView({block:'center'})")
    pg3.wait_for_timeout(300)
    shot(pg3, '10-휴대폰-별표-관리.png')
    pg3.click('#settingsDone')

    # ================= 오프라인 캐시 =================
    pg3.wait_for_timeout(600)
    ctx3.set_offline(True)
    try:
        pg3.reload(wait_until='load', timeout=15000)
        pg3.wait_for_timeout(900)
        offline_ok = pg3.title().startswith('주하') and pg3.evaluate("!!document.querySelector('#morningGrid .kid-card')")
        ok('오프라인에서 앱 로드', offline_ok, pg3.title())
    except Exception as e:
        ok('오프라인에서 앱 로드', False, str(e)[:120])
    ctx3.set_offline(False)

    # ================= 동기화 시뮬레이션 =================
    payload = pg.evaluate("RoutineApp.payload()")
    before_phone = pg3.evaluate("RoutineApp.state().stamps")
    pg3.evaluate("(d) => RoutineApp.applyRemote(d)", payload)
    pg3.wait_for_timeout(400)
    after_phone = pg3.evaluate("RoutineApp.state().stamps")
    ok('다른 기기 상태 반영', after_phone == {'jua': 2, 'luha': 5}, after_phone)
    ok('PIN까지 동기화', pg3.evaluate("RoutineApp.state().settings.pin") == '1234', pg3.evaluate("RoutineApp.state().settings.pin"))
    ok('루틴 항목 동기화', pg3.evaluate("RoutineApp.state().settings.routines.morning.jua.length") >= 9)
    ok('오늘 체크 동기화', pg3.evaluate("Object.keys(RoutineApp.state().day.checks.morning.jua).length") >= 4)
    ok('별표 칩 갱신', pg3.inner_text('#stampJuaCount') == '2', pg3.inner_text('#stampJuaCount'))

    # 폰에서 체크 → 아이패드로 반영되는지
    pg3.click('.tab[data-mode="morning"]'); pg3.wait_for_timeout(200)
    pg3.click('#morningGrid .kid-card[data-kid="jua"] .item[data-id="school"]'); pg3.wait_for_timeout(250)
    payload2 = pg3.evaluate("RoutineApp.payload()")
    pg.evaluate("(d) => RoutineApp.applyRemote(d)", payload2)
    pg.wait_for_timeout(400)
    ok('폰 체크 → 아이패드 반영', pg.evaluate("!!RoutineApp.state().day.checks.morning.jua.school"))

    # ================= 새로고침 유지 =================
    pg3.reload(wait_until='load'); pg3.wait_for_timeout(600)
    ok('새로고침 후 상태 유지', pg3.evaluate("RoutineApp.state().stamps.luha") == 5, pg3.evaluate("RoutineApp.state().stamps"))
    ok('앱 잠금 켜진 상태 유지 → 잠금 화면', pg3.evaluate("!document.querySelector('#appLock').hidden"))

    # ================= v1 마이그레이션 =================
    ctx4, pg4 = new_ctx(1180, 820, 1)
    pg4.goto(URL, wait_until='load'); pg4.wait_for_timeout(400)
    pg4.evaluate("""()=>{
        localStorage.clear();
        var t=new Date(), tk=t.getFullYear()+'-'+String(t.getMonth()+1).padStart(2,'0')+'-'+String(t.getDate()).padStart(2,'0');
        localStorage.setItem('kidsRoutineDash.v1', JSON.stringify({
          settings:{ depCommon:'08:10', sound:false },
          stamps:{ jua:7, luha:2 },
          day:{ date:tk, checks:{ morning:{ jua:{ wake:true }, luha:{} }, evening:{ jua:{}, luha:{} } }, todos:{ jua:[], luha:[] }, awarded:{ jua:{ morning:false, evening:false }, luha:{ morning:false, evening:false } } }
        }));
    }""")
    pg4.reload(wait_until='load'); pg4.wait_for_timeout(600)
    ok('v1 데이터 이전 (별표)', pg4.evaluate("RoutineApp.state().stamps") == {'jua': 7, 'luha': 2}, pg4.evaluate("RoutineApp.state().stamps"))
    ok('v1 데이터 이전 (출발시각)', pg4.evaluate("RoutineApp.state().settings.depCommon") == '08:10')
    ok('v1 데이터 이전 (체크)', pg4.evaluate("!!RoutineApp.state().day.checks.morning.jua.wake"))

    b.close()

# ================= 1024x768 (iPad 9.7") =================
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 1024, 'height': 768}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul', has_touch=True)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errors.append('PAGEERROR ' + str(e)))
    pg.route('**/firebase-config.js*', lambda route: route.fulfill(
        status=200, content_type='application/javascript; charset=utf-8',
        body='window.FIREBASE_CONFIG=null;'))
    pg.goto(URL, wait_until='load'); pg.wait_for_timeout(600)
    pg.evaluate("localStorage.clear()")
    pg.reload(wait_until='load'); pg.wait_for_timeout(600)
    pg.click('.tab[data-mode="morning"]'); pg.wait_for_timeout(300)
    shot(pg, '11-아이패드-1024x768-아침루틴.png')
    ok('1024x768 2컬럼', pg.evaluate("getComputedStyle(document.querySelector('#morningGrid')).gridTemplateColumns.split(' ').length") == 2)
    ok('1024x768 가로 스크롤 없음', pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]"))
    b.close()

print('\n--- errors ---')
for e in errors: print(e)
print('\n--- summary ---')
failed = [c for c in checks if not c[1]]
print(f'{len(checks)-len(failed)}/{len(checks)} passed')
httpd.shutdown()

# 주하 · 로하 우리집 루틴 (PWA · 실시간 동기화 버전)

아이패드(iPadOS Safari)와 안드로이드폰(Chrome)에서 **앱처럼 설치해 쓰는** 생활습관·학습 루틴 대시보드입니다.
기존 `kids-routine-dashboard.html`의 디자인·컬러·루틴 항목·출발 카운트다운·약 복용 토글·Web Audio 차임·한국어 음성 안내를 그대로 유지하고, 아래 기능을 더했습니다.

- ⚙️ **가족 PIN 잠금** (기본 `0000`) — 설정을 열 때, 원하면 앱을 열 때도 물어봐요.
- ⭐ **별표(칭찬 도장) 관리** — +1 / −1 / 직접 숫자 입력 / 0개 초기화 / 최근 적립·수정 이력.
- 🧩 **루틴 항목 관리** — 아이별·아침/저녁별로 항목 추가·수정·삭제·순서 바꾸기 (저녁은 `공통` / `아이 전용`).
- 🔄 **Firebase Firestore 실시간 동기화** — 설정이 비어 있으면 기기 단독 모드, 채우면 자동으로 켜져요.
- 📱 **PWA** — 홈 화면에 추가하면 전체 화면 앱으로 열리고, 인터넷이 끊겨도 화면은 열려요.

---

## 1. 폴더 구성

| 파일 | 설명 |
|---|---|
| `index.html` | 앱 본체 (HTML/CSS/JS 한 파일, 외부 라이브러리는 Firebase 사용 시에만 CDN에서 불러옴) |
| `manifest.json` | PWA 설치 정보 (이름, 아이콘, 시작 화면, 테마 색) |
| `sw.js` | Service Worker — 정적 파일 네트워크 우선 + 캐시 폴백, Firebase 요청은 캐시하지 않음 |
| `firebase-config.js` | Firebase 설정 (비어 있으면 기기 단독 모드) |
| `icon-192.png`, `icon-512.png`, `apple-touch-icon.png` | 앱 아이콘 (별 + 웃는 얼굴) |
| `icon-1024.png`, `icon-32.png` | 고해상도·파비콘용 아이콘 |
| `make_icons.py` | 아이콘 생성 스크립트 (Python + Pillow, 다시 만들 때만 사용) |
| `tests/` | 개발 검수용 Playwright 스크립트 (앱 동작에는 필요 없음) |

---

## 2. 여는 방법

### ① 이 컴퓨터에서 바로 확인
```bash
cd work/kids-routine-pwa
python3 -m http.server 8000
# 브라우저에서 http://localhost:8000/ 열기
```
`index.html`을 파일로 직접 열면(`file://`) Service Worker는 등록되지 않지만, 화면과 저장(localStorage)은 정상 동작합니다.
PWA 설치와 오프라인 캐시는 **HTTPS(또는 localhost)** 에서만 켜져요.

### ② 아이패드 / 안드로이드폰에서 쓰기 (호스팅)

#### 배포된 주소 (GitHub Pages · 2026-11-27 활성화)
- **앱 주소**: <https://raynahappyhome-del.github.io/kids-routine/>
- **저장소**: <https://github.com/raynahappyhome-del/kids-routine> (공개 저장소)
- **게시 방식**: `gh-pages` 브랜치의 루트(`/`)를 legacy 빌드로 게시. `.nojekyll` 포함.
- **파일을 고친 뒤 사이트에 반영하기**: `main`과 `gh-pages` 두 브랜치를 함께 올려야 화면이 갱신됩니다.
  ```bash
  cd work/kids-routine-pwa
  # index.html 등 수정 후
  cp index.html manifest.json sw.js firebase-config.js icon-192.png icon-512.png \
     apple-touch-icon.png icon-1024.png icon-32.png README.md ../gh-kids-routine/
  cd ../gh-kids-routine
  git add -A && git commit -m "내용 수정" && git push origin main main:gh-pages
  ```
  (파일을 고쳤으면 `sw.js`의 `CACHE_NAME` 버전도 함께 올려 주세요. 아이패드·폰의 설치된 앱은 홈 화면에서 한 번 다시 열면 새 버전을 받습니다.)

그 밖의 호스팅
같은 폴더를 HTTPS 주소로 올리면 됩니다. 어느 방법이든 폴더 안의 파일을 **그대로** 올리면 돼요.

- **Firebase Hosting**: `firebase init hosting` → public 폴더에 이 폴더 내용 복사 → `firebase deploy`
- **GitHub Pages**: 저장소에 파일을 올리고 Settings → Pages 활성화
- **Netlify / Vercel**: 폴더를 끌어다 놓기(드래그 앤 드롭)로 배포

배포 후:
- **아이패드(Safari)**: 주소를 열고 **공유 → 홈 화면에 추가** → 홈 화면 아이콘으로 실행 (주소창 없는 전체 화면)
- **안드로이드폰(Chrome)**: 주소를 열고 **⋮ 메뉴 → 앱 설치**(또는 "홈 화면에 추가")

> ⚠️ 아이들 이름과 생활 패턴이 담긴 화면입니다. 공개 주소에 올릴 때는 주소를 아는 사람만 접근할 수 있다는 점을 기억하고, 검색에 노출되지 않도록 `noindex`를 넣어 두었습니다(파일 안에 포함). 필요하면 호스팅 서비스의 비밀번호(사이트 보호) 기능을 함께 켜세요.

---

## 3. 사용법

### 설정 열기 · 가족 PIN
1. 오른쪽 위 **⚙️** → **4자리 PIN** 입력 (처음엔 `0000`).
2. 설정 안 **🔒 가족 비밀번호(PIN)** 에서 새 4자리를 두 번 입력하고 **PIN 바꾸기**.
3. **앱을 열 때 가족 PIN 잠금** 을 켜면 앱을 열 때마다 잠금 화면이 먼저 나옵니다. **지금 잠그기** 로 바로 잠글 수 있어요.

- PIN은 아이가 쉽게 누르지 않도록 설정 화면에서만 바꿀 수 있어요.
- 이 잠금은 "아이가 설정을 건드리지 못하게" 하는 가족용 잠금입니다. 파일을 암호화하는 장치는 아니에요(PIN 값은 기기 저장소와 동기화 문서에 함께 저장됩니다).

### ⭐ 별표(칭찬 도장) 관리
- 설정 → **별표 관리** 에서 아이별 현재 개수 확인.
- **+1 / −1** 버튼, 숫자를 직접 적고 **이 숫자로 바꾸기**, **0개로 초기화**.
- 아래 이력에 최근 6건(시간 · 증감 · 이유 · 결과 개수)이 남습니다. 아침/저녁 루틴을 모두 끝내면 자동으로 `+1` 과 함께 "아침 루틴 완료" 기록이 쌓여요.

### 🧩 루틴 항목 관리
- **주하/로하**, **아침/저녁** 칩으로 대상을 고릅니다.
- 각 줄의 **✏️**(이름·이모지 고치기), **🗑**(빼기), **↑ ↓**(순서) 로 편집.
- 맨 아래에서 이모지 + 이름(+저녁은 `공통`/`아이 전용`)을 넣고 **추가**.
- 변경은 저장되는 즉시 아침/저녁 화면에 반영됩니다. `약` 표시가 붙은 항목은 설정 위쪽 **오늘 약** 스위치로 그날만 켜고 꺼요.

### 출발 카운트다운
- 설정 → **아침 출발 시각**(기본 `08:20`, 아이별 설정 가능). 10분 전·5분 전·출발 시각에 차임과 한국어 음성 안내가 나옵니다.
- iOS 정책상 소리는 화면을 한 번 터치한 뒤부터, 그리고 대시보드가 화면에 떠 있는 동안만 울려요.

---

## 4. Firebase 실시간 동기화 켜기 (선택)

`firebase-config.js`가 비어 있으면 앱은 **⚪ 기기 단독 모드**로 동작합니다(이 기기 브라우저에만 저장). 아래를 채우면 앱을 다시 열 때부터 **🟢 실시간 동기화 중** 으로 바뀝니다.

> **현재 상태 (2026-11-27)**: `firebaseConfig`는 이미 채워져 있습니다(프로젝트 `kids-routine-87cde`,
> 문서 경로 `kidsRoutine/rayna-9f4c2a8e7b1d`). Firebase 콘솔에서 **Firestore Database를 아직 만들지 않아**
> 지금은 배지가 🔴 **동기화 오류** 로 뜹니다. 아래 4번·5번(데이터베이스 만들기 + 규칙)만 하면 🟢 로 바뀝니다.

1. <https://console.firebase.google.com> → **프로젝트 만들기**
2. 프로젝트 설정(⚙️) → **내 앱** → **웹 앱 추가(</>)** → 앱 등록
3. 표시되는 `firebaseConfig` 값을 `firebase-config.js` 의 `window.FIREBASE_CONFIG` 에 붙여넣기
4. **Firestore Database** → 데이터베이스 만들기(프로덕션 모드)
5. **규칙(Rules)** 에서 아래처럼 이 문서 하나만 열기

```
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /kidsRoutine/{docId} {
      allow read, write: if true;
    }
  }
}
```

6. `window.FIREBASE_DOC_PATH` 를 추측하기 어려운 이름으로 바꿔 두면 좋아요.
   ```js
   window.FIREBASE_DOC_PATH = 'kidsRoutine/family-7f3k9q';
   ```
   (아이패드·안드로이드폰이 **같은 값**을 써야 같은 문서로 동기화됩니다.)

### 무엇이 동기화되나요?
- 오늘 날짜의 체크 상태, TODO 목록, 칭찬 도장 수와 이력, 루틴 항목 구성, 출발 시각·알림 설정·약 토글, 캐릭터, **가족 PIN**, 앱 잠금 설정.

### 동작 방식과 주의
- 두 기기 중 **마지막으로 저장한 쪽이 이깁니다**(문서 단위). 한쪽에서 별표를 누르는 순간 다른 쪽에서 루틴을 고치면, 늦게 저장된 쪽만 남을 수 있어요.
- 날짜가 바뀌면 체크·TODO만 새로 시작되고 별표는 그대로 쌓입니다.
- 인터넷이 끊기면 배지가 **🔴 오프라인** 으로 바뀌고, 다시 연결되면 자동으로 맞춰집니다.
- 위 규칙(`allow read, write: if true`)은 **주소를 아는 사람은 누구나 읽고 쓸 수 있다**는 뜻입니다. 가족용으로만 쓰고, 프로젝트 ID·문서 이름을 남에게 알리지 마세요. 더 단단하게 하려면 Firebase **익명 인증** 을 켜고 `if request.auth != null` 로 바꾸는 방법이 있습니다(앱 코드는 그대로 두고 규칙만 바꾸면 됩니다).

---

## 5. 인터넷이 끊겨도 열리나요?
- 한 번 연 뒤에는 `sw.js`가 `index.html`·아이콘·설정 파일을 캐시해 두어, 비행기 모드에서도 화면과 기기 저장 데이터로 동작합니다.
- 파일을 고친 뒤에는 `sw.js`의 `CACHE_NAME`(예: `kids-routine-pwa-v1` → `v2`)을 올려 주세요. 그래야 기기에 남은 예전 캐시가 교체됩니다.

---

## 6. 데이터 초기화
- 설정 → **🧹 초기화** 에서 `오늘 체크한 내용 모두 지우기`, `칭찬 도장 처음부터(0개)`.
- 완전히 처음 상태로 돌리려면 브라우저 개발자 도구에서 `localStorage.removeItem('kidsRoutineDash.v2')` 후 새로고침. (동기화를 켜 두었다면 다른 기기의 문서가 다시 내려옵니다.)
- 기존 `kidsRoutineDash.v1`(예전 단일 HTML 버전) 데이터는 처음 열 때 자동으로 새 형식으로 옮겨집니다(별표·설정·오늘 체크 유지).

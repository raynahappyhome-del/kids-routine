# 영단어장 · Five Children and It (LSC1)

초등 영어 단어를 그림 카드와 플래시카드로 익히는 PWA(설치형 웹 앱)입니다.
`Chapter 1`(20단어)과 `Chapter 2`(21단어)를 한 앱에서 단원별로, 또는 체크해서 모아 볼 수 있습니다.

- 주소: https://raynahappyhome-del.github.io/kids-routine/juha-vocab/
- 홈 화면에 추가하면 앱처럼 열리고, 한 번 열어 두면 인터넷 없이도 그림·발음이 나옵니다.

## 기능

- **단원 선택**: `Ch.1`, `Ch.2` 이름을 누르면 그 단원만, 왼쪽 네모(체크)를 누르면 여러 단원을 골라 **모아보기**(예: 41단어). `모두 모아보기` 버튼으로 한 번에 전부.
- **전체 카드 / 한 장씩(플래시카드)**: 카드를 톡 누르면 뜻·그림 설명·영어 예문이 나옵니다.
- **뜻 가리기 / 순서 섞기 / 별표만 보기**: 상단 툴바 한 줄에서 켜고 끕니다(좁은 화면은 옆으로 밀림).
- **품사 영문 병기**: `명사(noun)`, `동사(verb)`, `형용사(adjective)`, `부사(adverb)`, `표현(phrase)`.
- **그림 설명 + 영어 예문 1개**: 단어마다 초2 수준의 짧은 문장 하나를 한 줄로.
- **별표**: `localStorage`에 단어별(`vocab-star-lsc1-ch1-1` 형식)로 저장됩니다. `rely on`, `convince`는 기본 별표.

## 새 단원(챕터) 추가하는 법

1. 그림과 발음을 `assets/ch3/` 같은 폴더에 넣습니다.
   - 그림: `01.jpg`, `02.jpg` … (단어 번호 두 자리)
   - 발음: `v01.mp3`, `v02.mp3` …
2. `data/vocab-data.js`의 `chapters` 배열에 객체 하나를 추가합니다.

```js
{
  "id": "lsc1-ch3",
  "short": "Ch.3",
  "label": "Chapter 3",
  "dir": "assets/ch3",
  "words": [
    {
      "id": "lsc1-ch3-1",
      "n": 1,
      "en": "word",
      "pos": "명사(noun)",
      "ko": "뜻",
      "past": "",
      "hint": "그림 설명",
      "ex": ["One short example sentence."],
      "star": false
    }
  ]
}
```

3. 오프라인 캐시 목록을 다시 만듭니다: `python3 tools/gen_sw.py`
4. 커밋해서 올리면 앱 상단 단원 바에 새 챕터가 자동으로 나타납니다.

## 배포 위치

`kids-routine` 저장소의 `gh-pages` 브랜치 `juha-vocab/` 폴더에 올라가 있고, GitHub Pages가 그 폴더를 그대로 서빙합니다.
따로 저장소를 만들고 싶으면 이 폴더만 새 저장소 루트로 옮기면 상대경로라서 그대로 동작합니다.

## 구성

| 경로 | 설명 |
| --- | --- |
| `index.html` | 앱 화면과 동작 (외부 라이브러리 없음) |
| `data/vocab-data.js` | 단어 데이터 — 새 챕터는 여기에만 추가 |
| `assets/ch1`, `assets/ch2` | 그림(jpg)과 발음(mp3) |
| `manifest.webmanifest` | PWA 이름·아이콘·standalone 설정 |
| `sw.js` | 오프라인 캐시 서비스 워커 (`tools/gen_sw.py`로 생성) |
| `tools/` | 데이터·아이콘·서비스워커 생성 및 검증 스크립트 |
| `shots/` | 검증 스크린샷 |

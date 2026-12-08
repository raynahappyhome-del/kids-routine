# 주하단어 · LSC 1 영단어장

초등 영어 단어를 그림 카드와 플래시카드, 단어테스트로 익히는 PWA(설치형 웹 앱)입니다.
LSC 1 교재 두 권의 **본문 Vocabulary**(Lesson 1~4, Vocabulary 1~6)와 **Glossary**(Chapter별)를
한 앱에서 단원별로, 또는 체크해서 모아 볼 수 있습니다. — 모두 **329단어**.

- 주소: https://raynahappyhome-del.github.io/kids-routine/juha-vocab/
- 홈 화면에 추가하면 앱처럼 열리고, 한 번 열어 두면 인터넷 없이도 그림·발음이 나옵니다.

## 교재 구성

| 교재 | 본문 | Glossary | 합계 |
| --- | --- | --- | --- |
| 📘 Five Children and It | Lesson 1 (Voca 1~3) · Lesson 2 (Voca 4~6) = 72 | Chapter 1~8 = 98 | 170 |
| 👻 Joey and the Fire Hall Ghost | Lesson 3 (Voca 1~3) · Lesson 4 (Voca 4~6) = 72 | Chapter 1~6 + Epilogue = 87 | 159 |

## 기능

- **교재 탭**: 위쪽 `📘 Five Children and It` / `👻 Joey and the Fire Hall Ghost` 로 책을 바꿉니다.
- **단원 칩**: 책 안에서 `본문 · Lesson 1` / `Glossary` 구역 라벨과 함께 단원 칩이 나옵니다. 칩을 누르면 그 단원만 봅니다.
- **📑 모아보기 팝업**: 단원 칩 옆 `📑 모아보기` 를 누르면 팝업이 열려, 책별·구역별로 체크해서 여러 단원을 모아 봅니다.
  - `Lesson N 전체` ‑ 한 Lesson(Voca 3쪽)을 한 번에 체크
  - `Glossary 전체`, `책 전체` ‑ 구역/책 전체 체크
  - `적용하기 · N단어` 로 확정
- **🃏 전체 카드 / 🔎 한 장씩 / 📝 단어테스트**: 상단 툴바 한 줄에서 모드를 바꿉니다.
- **📝 단어테스트**: 지금 고른 범위(단원 하나 또는 모아보기)로 번호 시험지를 만듭니다.
  - 시험 유형: `한글 뜻 쓰기`(영단어 제시) / `영어 쓰기`(한글 뜻·품사 제시)
  - 영어 쓰기의 문제 제시: `한글 뜻` / `영영 뜻` / `한글+영영` (영영 뜻은 본문 Vocabulary 120단어에 있음, Glossary는 자동으로 한글)
  - `🔀 순서 섞기`(기본 켜짐) — 한쪽씩도, 모아보기도 바로 랜덤
  - `👀 정답 전체 보기` — 정답과 🔊 발음 버튼이 함께 보입니다
  - 인쇄(Ctrl+P)하면 툴바가 숨고 시험지처럼 출력됩니다
- **영영사전 뜻**: 본문 Vocabulary 단어는 카드(전체 보기)·플래시카드 뒷면에 `영영` 라벨과 함께 교재 사진의 영영사전 뜻이 한글 뜻 아래에 나옵니다. `뜻 가리기`를 켜면 함께 가려집니다. Glossary 단어는 영영 뜻이 없어 표시하지 않습니다.
- **품사 영문 병기**: `명사(noun)`, `동사(verb)`, `형용사(adjective)`, `부사(adverb)`, `표현(phrase)`.
- **그림 설명 + 영어 예문 1개**: 단어마다 초2 수준의 짧은 문장 하나를 한 줄로.
- **별표**: `localStorage`에 단어별(`vocab-star-lsc1-ch1-13` 형식)로 저장. `rely on`, `convince`, Voca 1의 `arrive`, `immediately`가 기본 별표.
- **발음**: `edge-tts`(en-US-JennyNeural, -10%) MP3. 과거형까지 이어 읽습니다(`smack, smacked`).

## 단어 추가하는 법

1. 원본 단어는 `tools/words/` 에 있습니다.
   - `five_voc.py`, `joey_voc.py` — 본문 Vocabulary (`(en, past, pos, ko, hint, ex, scene)` 튜플)
   - `five_gloss.py`, `joey_gloss.py` — Glossary
   - `base.json` — 기존 Chapter 1·2
   - `en_defs.py` — 본문 영영사전 뜻
2. 그림과 발음을 `assets/<단원id>/` 에 넣습니다. (`01.jpg`, `v01.mp3` …)
   - 그림은 900×900 JPEG, 발음은 MP3.
3. `python3 tools/build_data.py` → `data/vocab-data.js` 재생성
4. `python3 tools/gen_sw.py` → 오프라인 캐시 목록 재생성
5. 커밋해서 올리면 새 단원이 앱에 자동으로 나타납니다.

## 구성

| 경로 | 설명 |
| --- | --- |
| `index.html` | 앱 화면과 동작 (외부 라이브러리 없음) |
| `data/vocab-data.js` | 단어 데이터 — `tools/build_data.py` 로 생성 |
| `assets/*` | 단원별 그림(jpg)과 발음(mp3) |
| `manifest.webmanifest` | PWA 이름·아이콘·standalone 설정 |
| `sw.js` | 오프라인 캐시 서비스 워커 (`tools/gen_sw.py`로 생성) |
| `tools/` | 데이터·서비스워커 생성 스크립트와 원본 단어 |
| `shots/` | 검증 스크린샷 |

## 배포 위치

`kids-routine` 저장소의 `gh-pages` 브랜치 `juha-vocab/` 폴더에 올라가 있고, GitHub Pages가 그 폴더를 그대로 서빙합니다.
상대경로만 쓰므로 이 폴더만 새 저장소 루트로 옮겨도 그대로 동작합니다.

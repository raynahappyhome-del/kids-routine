/* =========================================================
   Firebase 설정 파일
   ---------------------------------------------------------
   · 아래 FIREBASE_CONFIG 가 비어 있으면 앱은 "기기 단독 모드"로
     동작합니다. (이 기기의 localStorage 에만 저장)
   · Firebase 콘솔에서 만든 웹 앱의 설정값을 넣고 저장하면
     앱을 다시 열 때부터 Firestore 실시간 동기화가 켜집니다.

   설정 방법
   1) https://console.firebase.google.com → 프로젝트 만들기
   2) 프로젝트 설정(⚙️) → 내 앱 → 웹 앱 추가(</>) → 앱 등록
   3) 표시되는 firebaseConfig 값을 아래에 그대로 붙여넣기
   4) Firestore Database → 데이터베이스 만들기(프로덕션 모드)
   5) 규칙(Rules)에서 아래 문서 경로만 열어 주기 (예시)
      rules_version = '2';
      service cloud.firestore {
        match /databases/{database}/documents {
          match /kidsRoutine/{docId} {
            allow read, write: if true;
          }
        }
      }
      ※ 위 규칙은 "누구나 읽고 쓰기"입니다. 아이들 이름이 담기므로
        프로젝트 ID와 FIREBASE_DOC_PATH(문서 이름)를 남에게 알리지 말고,
        가능하면 아래 처럼 추측하기 어려운 문서 이름을 쓰세요.
        예) window.FIREBASE_DOC_PATH = 'kidsRoutine/family-7f3k9q';
   ---------------------------------------------------------
   같은 Firebase 설정을 아이패드와 안드로이드폰에서 함께 쓰면
   한쪽에서 체크/별표/PIN/루틴을 바꿀 때 다른 쪽에 즉시 반영됩니다.
   ========================================================= */

window.FIREBASE_CONFIG = {
  apiKey: "",
  authDomain: "",
  projectId: "",
  storageBucket: "",
  messagingSenderId: "",
  appId: ""
};

/* 동기화 문서 위치: 컬렉션/문서 */
window.FIREBASE_DOC_PATH = "kidsRoutine/main";

/* Firebase JS SDK(compat) 버전 */
window.FIREBASE_SDK_VERSION = "10.12.5";

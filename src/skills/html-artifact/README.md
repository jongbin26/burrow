# html-artifact

발표 덱과 읽는 글을 같은 스타일의 HTML 파일 하나로 만드는 작업 스킬.
스타일은 사용자의 발표 덱 한 편에서 토큰과 범용 부품만 뽑았다. 원본 덱의 내용·이미지와 한 장에만 쓰던 연출(이벤트 전파 재생, 번역 카드 등)은 넣지 않았다.

## 파일

| 파일 | 책임 |
|---|---|
| `SKILL.md` | 덱·아티클 판정, 스타일·다이어그램 규칙, 넘기기 전 확인 |
| `assets/base.css` | 두 모드 공통 토큰(색·글꼴·ease)과 코드 하이라이트 색 |
| `assets/deck.css` · `assets/deck.js` | 1920×1080 캔버스, 슬라이드 전환, 단계 공개, 대본·발표자 창 |
| `assets/article.css` | 본문 폭 680px 한 단 레이아웃, 반응형, 스크롤 공개 |
| `templates/deck.html` · `templates/article.html` | 견본 블록이 든 골격. `/* @include 파일 */` 자리에 assets가 들어간다 |
| `scripts/new.py` | 템플릿을 펼쳐 파일 하나짜리 HTML을 만든다 |

## 스타일을 바꾸려면

결과물이 아니라 `assets/`를 고친다. 다음에 만드는 덱·아티클 모두에 반영된다.

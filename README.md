# 직구가이드 — 알리익스프레스 딜 허브

**공식 사이트: [jikguguide.com](https://jikguguide.com)**

알리익스프레스 가성비 테크·생활 제품 311종의 실측 가격·평점, 할인코드, 관부가세 계산기·화물 통관 조회·사이즈 변환표를 한곳에서 확인할 수 있는 **직구가이드** 공식 딜 허브입니다.

- 유튜브: [직구가이드](https://www.youtube.com/@직구가이드)
- 네이버 블로그: [blog.naver.com/rankingshortss](https://blog.naver.com/rankingshortss)
- 링크트리: [linktr.ee/jikguguide](https://linktr.ee/jikguguide)
- 바로가기: [관부가세 계산기](https://jikguguide.com/calculator/) · [통관 조회](https://jikguguide.com/tracking/) · [직구 초보 가이드](https://jikguguide.com/guide/)

`koreann.shop` 스타일을 참고한 **직구가이드** 전용 정적 사이트입니다. 빌드 도구·프레임워크 없이
HTML/CSS/JS + JSON 만으로 동작해서, 어떤 정적 호스팅에도 폴더째 올리면 바로 뜹니다.

```
site/
├─ index.html            화면 구조
├─ styles.css            디자인 (모바일 우선)
├─ app.js                검색·카테고리 필터·정렬·무한스크롤·코드 복사
├─ data/
│  ├─ products.json      제품 311개 (생성 파일 · 유일한 제품 원본)
│  └─ codes.json         할인코드 (직접 관리)
├─ assets/
│  ├─ logo.png           헤더·파비콘용 96px
│  ├─ logo-256.png       OG 이미지·애플터치 아이콘
│  └─ favicon.png
└─ tools/
   └─ build_products.py  제품 시트(xlsx) → data/products.json 생성기
```

## 1. 로컬에서 보기

```bash
cd site
python3 -m http.server 8000
# 브라우저에서 http://localhost:8000
```

> `index.html` 을 파일로 직접 열면(`file://`) 브라우저가 JSON 읽기를 막아 제품이 안 나옵니다.
> 로컬 확인은 위처럼 간단한 서버로 여는 걸 권장합니다.

## 2. 배포 (1분)

**GitHub Pages**
```bash
cd site
git init && git add . && git commit -m "직구가이드 딜 허브"
git branch -M main
git remote add origin https://github.com/<계정>/<저장소>.git
git push -u origin main
```
저장소 → Settings → Pages → Source: `Deploy from a branch` / Branch: `main` / 폴더: `/ (root)` → Save.
(저장소 루트에 올릴 경우 `site/` 안의 파일을 루트로 옮기거나, `/docs` 폴더로 옮겨 지정)

**Cloudflare Pages / Vercel**
- 새 프로젝트 → 저장소 연결 → Framework preset: `None`
- Build command: 비움 / Output directory: `site` (또는 파일을 루트에 올렸다면 `.`)

## 3. 제품 목록 갱신

```bash
# downloads/ali_tech_sheet_20261216.xlsx 를 새 사본으로 바꾼 뒤
python3 site/tools/build_products.py
```

`data/products.json` 이 다시 만들어집니다. 카테고리 분류는 스크립트의 `RULES`(키워드 규칙)와
`OVERRIDES`(개별 지정)에서 고치면 됩니다. 카테고리 칩 7종은 `CATEGORIES` 목록 그대로 화면에 나옵니다.

카드에 표시되는 값:

| 필드 | 의미 |
|---|---|
| `sale` | 시트의 `최대 할인가`(또는 `$가격`) |
| `regular` | 시트의 `상시가` |
| `krw` | 정렬·환산용 원화 참고값 (달러는 환율 1,340.71원 적용) |
| `feature` | `sns 워딩` 설명 줄 → 없으면 자막의 설명 문장 |
| `url` | `s.click.aliexpress.com` 어필리에이트 링크 우선 |

## 4. 할인코드 넣기

`data/codes.json` 만 고치면 사이트에 바로 반영됩니다.

```json
{
  "updated": "2026-12-20",
  "codes": [
    { "code": "KR12OFF", "label": "12월 12% 할인 (최소 $30)", "until": "2026-12-31" }
  ]
}
```

- `until` 이 지난 코드는 사이트에서 자동으로 빠집니다.
- `codes` 가 비어 있으면 "확인된 코드만 올립니다 / 새 코드는 영상·블로그에서 공개" 안내가 나옵니다.
- **확인되지 않은 코드나 만료된 코드는 넣지 마세요.** 그게 이 사이트의 신뢰도입니다.

## 5. 브랜드·문구 바꾸기

- 채널 링크(유튜브·블로그·링크트리): `index.html` 의 `youtube.com/@직구가이드`, `blog.naver.com/rankingshortss`, `linktr.ee/jikguguide`
- 제휴 고지 문구: `index.html` 의 `.disclosure`
- 브랜드 색: `styles.css` 의 `--red` (기본 `#E52528`)

## 6. 제품 사진 (`data/images.json` + `assets/products/`)

카드 썸네일은 `assets/products/{번호}.jpg`(900px, JPEG q84) 이고, 어떤 사진을 쓸지는
`data/images.json` 이 정합니다. `tools/build_products.py` 가 실행될 때 이 파일을 읽어
`products.json` 의 각 제품에 `img` 필드를 붙이므로, 시트를 새로 받아 재생성해도 사진 매핑이 유지됩니다.

```json
{ "images": { "001": { "file": "assets/products/001.jpg", "src": "aliexpress" } } }
```

- `src: "aliexpress"` — 알리익스프레스 상품 페이지(PDP) 대표 이미지
- `src: "web"` — PDP 접근이 막혀 제품 영문명으로 이미지 검색해 받은 상품 사진
- 사진이 없거나 로드가 실패하면(`onerror`) 카드는 기존 카테고리 아이콘 타일로 자동 대체됩니다.

**수집 메모 (2026-12-16)**: 서버 IP에서는 알리 상품 페이지가 봇 차단(CAPTCHA, `rgv587`)이라
311개 전부를 PDP에서 직접 받을 수 없었습니다(당시 261개). PDP로 받은 5개 외에는 제품 영문명 이미지 검색
결과 중 알리 CDN(`ae-pic`/`alicdn`) 이미지를 우선 사용했습니다. 사진을 더 정확히 하려면
사람이 보는 브라우저에서 `https://www.aliexpress.com/item/{itemId}.html` 의 `og:image` 를
받아 같은 경로로 덮어쓰면 됩니다(제품별 itemId는 `work/img/item_ids.json`).

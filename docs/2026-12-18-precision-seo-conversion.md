# 2026-12-18 — 정확성·검색 색인·구매 전환 측정 12종 개선

빌드·검증 명령은 전부 `site/` 기준이다.

```bash
python3 tools/build_pages.py            # 전체 재생성(제품·카테고리·Q&A·개인정보·RSS·llms·finalize·sitemap)
python3 tools/validate_structured_data.py   # /p/{n}/ 구조화 데이터·가격 확인일·배지·하단 CTA
python3 tools/validate_content_refs.py      # #번호 · /p/{n}/ 링크가 products.json 과 일치하는지
python3 tools/test_analytics.py             # GA4 8종 이벤트 payload (quickjs)
python3 tools/ping_indexnow.py [--dry-run]  # 바뀐 URL 만 IndexNow 전송
```

## 1. 단일 데이터 소스(SSOT)

`tools/site_data.py` 가 유일한 데이터 접근 계층이다. 모든 빌더는 여기서 상품 수(`COUNT`),
가격 확인일(`PRICE_CHECKED`), 상세(`detail_for`), 영상(`videos_for`), 비교 상품(`compare_for`)을 읽는다.
코드에 상품 수나 가격을 직접 쓰지 않는다.

| 파일 | 역할 |
|---|---|
| `data/products.json` | 제품 311개 — 유일한 제품 원본(빌드 시 `meta`·`verifiedInUse` 추가) |
| `data/site_meta.json` | 가격 확인일·제휴 고지·GA ID·IndexNow 키·문의 동의 문구 |
| `data/product_details.json` | /p/ 확장 영역(추천 대상·장단점·옵션·확인사항) + `verifiedInUse` 목록 |
| `data/videos.json` | 제품번호 → 공개된 유튜브 쇼츠(관련 영상 자동 연결) |
| `data/sitemap_state.json` | URL 별 콘텐츠 해시·lastmod |
| `data/indexnow_state.json` | IndexNow 전송에 성공한 URL 해시 |

`products.json` 재생성 시 `rating`·`orders`·`reviews`·`itemId`·`statsSource`(실측 평점·판매량)와
`ali_stats.json` 값은 `build_products.py` 가 병합해 보존한다.

## 2. '261개' → 311개 통일

`tools/finalize_output.py` 가 생성된 모든 HTML·llms·rss 에서 `제품 N개`·`전체 N개`·`N종` 류의
수치를 `len(products)` 로 다시 쓴다(메뉴·푸터·메타태그·본문·llms 포함). 원본 템플릿도 `COUNT` 를 쓴다.

## 3. Q&A #045 / #047 오류 수정

| 위치 | 수정 전 | 수정 후 |
|---|---|---|
| `qna.json` q1 본문 | `#045 파이어벳 T9 플러스(약 15만원대)` — 그런 제품이 없음 | `#046 GMKtec G3S(약 13만원대)` |
| `qna.json` q1 본문 | `#047 GMKtec G3 Ultra(약 18만원대)` — 실제는 280,000원 | `#048 GMKtec M8(약 18만원대)` |
| `qna.json` q1 링크 | `/p/45/` 에 `#045 파이어벳 T9 플러스` 이름표 | `/p/46/`·`/p/48/`·`/p/49/` 실제 제품명 |

`build_pages.py` 는 `/p/{n}/` 링크의 이름표를 **products.json 의 실제 제품명으로 자동 교정**하고,
`validate_content_refs.py` 가 전 문서의 `#번호`·링크·가격대 표기를 검사한다(오류 0·경고 0).

## 4. 가격 확인일 · '최저가' 표현

- 모든 가격 표기 옆에 `가격 확인일: 2026-12-17` (`data/site_meta.json` 의 `priceChecked`).
- `최저가` → `알리 현재 판매가 확인` 계열로 전면 교체(HTML·JS·llms). `finalize_output.py` 의 `WORDING` 참고.

## 5~6. /p/{n}/ 확장 영역과 검증 배지

- 영역: 추천 대상 / 추천 이유 / 장점 / 단점 / 옵션 차이 / 구매 전 확인사항 / 관련 영상 / 비교 상품.
- `product_details.json` 에 없는 제품은 products.json 특징 + 카테고리 공통 안내로 자동 구성된다.
  키를 채우면 다음 빌드에서 그대로 표시된다(`_schema` 참고).
- 배지: `직접 사용 확인`(초록) / `사양·영상 확인`(회색, 기본). `verifiedInUse` 목록에 번호를 넣으면 전환된다.
  현재 직접 사용 확인 목록은 비어 있다(직접 써 본 제품이 확인되지 않아 임의로 표시하지 않음).

## 7. 구조화 데이터 (제휴 사이트)

`Product` snippet 에서 **availability · shippingDetails · hasMerchantReturnPolicy 를 제거**했다
(실시간 확인이 안 되는 값). 유지: name · image · description · sku · brand · category(Google Product
Taxonomy) · offers(price·priceCurrency·url·itemCondition) · 실측 평점 aggregateRating.
`validate_structured_data.py` 가 금지 필드가 다시 들어오면 실패시킨다.

## 8. sitemap lastmod

`tools/build_sitemap.py` 가 사이트 폴더의 실제 파일에서 URL 목록을 만들고(파일이 곧 SSOT),
`data/sitemap_state.json` 의 해시와 비교해 **바뀐 URL 만** `lastmod` 를 오늘로 갱신한다.
같은 내용으로 두 번 빌드하면 변경 0건이다(검증 완료).

## 9. RSS · IndexNow

- `/rss.xml` (RSS 2.0, 84개 아이템: Q&A·매거진·가이드·비교표·브랜드관·최신 제품 60).
  `lastBuildDate` 는 가격 확인일 기준이라 내용이 그대로면 파일도 그대로다.
- 전 페이지 `<head>` 에 `<link rel="alternate" type="application/rss+xml" ...>`.
- `tools/ping_indexnow.py` 가 `sitemap_state.json` ↔ `indexnow_state.json` diff 로 바뀐 URL 만
  `https://api.indexnow.org/indexnow` 에 전송한다. 키 파일은 사이트 루트 `{key}.txt`(빌드 시 자동 생성).

## 10. GA4 8종 이벤트

`share.js` 의 `JGTrack` 이 공통 파라미터를 붙인다: `item_id` · `item_name` · `item_category` ·
`placement`/`item_list_name` · `traffic_source`(UTM 우선, 없으면 referrer 호스트, 세션 첫 진입값 유지).

| 이벤트 | 발생 지점 |
|---|---|
| `view_item` | /p/{n}/ 진입, 홈 카드 노출(IntersectionObserver, 카드당 1회·최대 32개) |
| `select_item` | 상품 카드·추천 카드·비교표·/p/ 링크 클릭 |
| `affiliate_click` | s.click.aliexpress.com 링크 클릭(카드·CTA·하단 고정 버튼 포함) |
| `coupon_copy` | 할인코드 복사(홈 코드 목록 · /p/ 쿠폰 칩) |
| `site_search` | 홈 검색 입력(800ms 디바운스)·엔터 |
| `filter_use` | 카테고리 칩 · 정렬 · 인기 키워드 · Q&A 칩 · 가이드 칩 |
| `share_click` | 공유하기 / 카톡 한 줄 복사(method: navigator_share·copy_link·copy_line) |
| `calculator_use` | 관부가세 계산기에서 금액을 넣고 결과가 나온 시점(4초 스로틀) |

`tools/test_analytics.py`(quickjs)가 가짜 DOM 에서 payload 를 검증한다 — 8종 모두 통과.

## 11. 문의 폼 동의 · /privacy/

- `/qna/` 폼에 수집 목적·항목·보유기간·거부 권리 안내와 **필수 동의 체크박스**(미체크 시 제출 차단).
- `/privacy/` 개인정보 처리방침(13개 조항) — 푸터·문의 폼·sitemap 연결.

## 12. 모바일 하단 고정 CTA

`/p/{n}/` 의 `≤768px` 에서 하단 고정 `알리 현재가 확인` 버튼 + 바로 위 제휴 수수료 안내.
`body { padding-bottom: 104px }` 로 푸터가 가려지지 않게 했다.

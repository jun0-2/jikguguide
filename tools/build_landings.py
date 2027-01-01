#!/usr/bin/env python3
"""고전환 비교 랜딩 5개 생성기 (2026-12-29 AI 팀 개편 ①).

    python3 tools/build_landings.py

만드는 페이지 (모두 데이터 단일 소스에서 실측값만 읽는다 — 가짜 수치·과장 없음)
  1. /guide/aliexpress-discount-code/      2027년 1월 할인코드·초이스 데이 총정리 (공식 발표 전 정직 표기)
  2. /guide/mini-pc-import-cost/           알리 미니PC 관세 포함 실구매가 ($150 면세·부가세 10%)
  3. /curations/tesla-model-y-accessories/ 테슬라 모델 Y 추천 용품 (12종 · 세대별 호환)
  4. /curations/gan-charger-65w-100w/      65W·100W GaN 충전기 비교 추천 (플러그·KC·스토어 쿠폰)
  5. /curations/aliexpress-vs-temu-price/  알리 vs 테무 가격·혜택 비교 (실측 60종)

데이터 원본
  - data/products.json · product_details.json · product_notes.json · price_history.json
  - data/codes.json · data/temu_matches.json · data/temu_deals.json
  - tools/sale_calendar_data.py (알리 세일 일정)

빌드 순서: build_guides_visual 다음, build_temu_deals 앞. (finalize_output 이 공통 정리를 이어서 한다)
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "content"))

import common  # noqa: E402
from common import (BY_N, SITE, article_jsonld, crumb, esc, faq_block, foot, head, nav, pick_grid,  # noqa: E402
                    price_line, table, write)
import related  # noqa: E402
import sale_calendar_data  # noqa: E402
from site_data import CODES, PRICE_CHECKED  # noqa: E402

common.TODAY = "2027-01-01"
TODAY = "2027-01-01"
TODAY_D = date(2027, 1, 1)
UP = "../../"

PRODUCTS_RAW = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))
RATE = float(PRODUCTS_RAW.get("usdKrw") or 1340.71)
RATE_NOTE = PRODUCTS_RAW.get("rateNote") or "참고 환율"
DETAILS = json.loads((ROOT / "data" / "product_details.json").read_text(encoding="utf-8")).get("items", {})
NOTES = json.loads((ROOT / "data" / "product_notes.json").read_text(encoding="utf-8")).get("items", {})
TEMU_RAW = json.loads((ROOT / "data" / "temu_matches.json").read_text(encoding="utf-8"))
TEMU_ITEMS = {int(x["id"]): x for x in TEMU_RAW.get("items", [])}
TEMU_CHECKED = TEMU_RAW.get("checkedAt", "")
TEMU_FREE = int(TEMU_RAW.get("freeShippingKrw") or 13000)
TEMU_DEALS = json.loads((ROOT / "data" / "temu_deals.json").read_text(encoding="utf-8"))
from price_level import UNAVAILABLE  # noqa: E402


# ------------------------------------------------------------------ 공통 도우미
def usd_of(p: dict) -> float | None:
    s = str(p.get("sale") or "")
    m = re.search(r"\$\s*([\d,]+(?:\.\d+)?)", s)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return None


def won(v: float | int) -> str:
    return f"{int(round(v)):,}원"


def usd_txt(v: float) -> str:
    return f"${v:,.2f}"


def model_link(n: int) -> str:
    p = BY_N[n]
    return f'<a href="{UP}p/{n}/"><b>#{esc(p["id"])} {esc(p["name"])}</b></a>'


def rating_sales(n: int) -> str:
    p = BY_N[n]
    r = ""
    try:
        rv = float(p.get("rating") or 0)
        if rv > 0:
            r = f"★{rv:.1f}"
    except (TypeError, ValueError):
        r = ""
    orders = p.get("orders") or ""
    return " · ".join(x for x in (r, f"{orders} 판매" if orders else "") if x) or "—"


def note_warn(n: int) -> str:
    """제품 실측 확인 메모 중 가장 중요한 주의 1줄(텍스트)."""
    items = sorted(NOTES.get(str(n), []) or [], key=lambda x: x.get("priority", 9))
    if not items:
        return "옵션·플러그 결제 화면에서 확인"
    n0 = items[0]
    label = n0.get("label") or ""
    detail = n0.get("detail") or ""
    short = detail.split(":", 1)[-1].strip() if ":" in detail else detail
    return f"{label} — {short}" if short else label


def link_grid(cards: list[tuple[str, str, str]]) -> str:
    """제목·설명이 있는 관련 링크 카드 그리드 (enrich_link_cards 가 썸네일을 채운다)."""
    items = []
    for href, title, sub in cards:
        items.append(
            f'    <a class="link-card" href="{esc(href)}">'
            f'<span class="link-txt"><b>{esc(title)}</b><small>{esc(sub)}</small></span>'
            f'<span class="link-go">보기</span></a>'
        )
    return '<div class="tool-grid" style="margin:12px 0;">\n' + "\n".join(items) + "\n  </div>"


def cta_row(buttons: list[tuple[str, str, str]]) -> str:
    btn = "".join(
        f'<a class="cta {cls}" href="{esc(href)}">{esc(label)}</a>' for href, label, cls in buttons
    )
    return f'<div class="cta-row">\n      {btn}\n    </div>'


def render_page(*, out_path: str, title: str, desc: str, canonical: str, active: str, topic: str,
                keywords: str, jsonld: dict, crumb_items: list[tuple[str, str]], eyebrow: str, h1: str,
                lead: str, body: str, faqs: list[tuple[str, str]], ctas: list[tuple[str, str, str]]) -> None:
    page = f"""{head(
        title=title, desc=desc, canonical=canonical, up=UP, keywords=keywords,
        extra_jsonld=jsonld, published=TODAY,
    )}{nav(UP, active, topic)}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb(crumb_items)}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>{eyebrow}</span>
    <h1 class="doc-title">{h1}</h1>
    <p class="doc-lead">{lead}</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
{body}
    </div>
    {cta_row(ctas)}
  </article>

{faq_block(faqs)}
{foot(UP)}
</main>
</body>
</html>
"""
    write(out_path + "/index.html", page)
    related.apply_visuals_to_file(ROOT / out_path / "index.html")


# ================================================================== 1. 2027년 1월 할인코드
def build_discount_code() -> None:
    url = f"{SITE}/guide/aliexpress-discount-code/"
    active_codes = [c for c in CODES if (not c.get("from") or c["from"] <= TODAY) and (not c.get("until") or c["until"] >= TODAY)]
    upcoming = [e for e in sale_calendar_data.events()
                if e["start"] > TODAY and (e.get("tag") != "초이스 데이" or e.get("id") == "choice-2027-01")][:8]

    if active_codes:
        code_rows = [
            [
                f'<code>{esc(c["code"])}</code>',
                esc(c.get("label") or c.get("benefit") or ""),
                esc(c.get("min") or "—"),
                esc(c.get("until") or "—"),
            ]
            for c in active_codes
        ]
        code_html = table(["코드", "혜택", "최소 주문금액", "만료"], code_rows)
    else:
        code_html = (
            '<div class="callout"><b>확인된 입력형 할인코드 0종</b> — 2026-12-29 기준 직구가이드가 직접 '
            '확인한 입력형 할인코드는 없습니다. 확인되지 않은 코드는 올리지 않습니다. 공식 코드가 공개되는 대로 '
            '이 표와 <a href="../../salecalendar/">세일 달력</a>에 갱신합니다.</div>'
        )

    status_rows = [
        ["2027 새해 세일", "2027.01.01~07 23:59 · 진행 중 (알리 코리아 홈·세일 Venue &lsquo;세일 종료: 1월 7일 23:59&rsquo; 표기)", "공식 확인 (1/1)"],
        ["입력형 할인코드", f"공식 코드 {len(active_codes)}종 KRNY40·23·16·09·04 (₩50,000↑ ~ ₩500,000↑) · 1/1 00:00부터 적용", "진행 중 (1/1 확인 · 홈 배너엔 KRNY40·23·16 표시)"],
        ["네이버페이 결제 할인", "2027.1.1 00:00~1.7 23:59 · 10만원 이상 결제 시 7,000원 즉시 할인 · 선착순 한정수량 · ID당 금액대별 1회", "진행 중 (1/1 확인)"],
        ["토스페이 Brand+ 결제 할인", "2026.12.15~31 23:59 · Brand+ 특정 상품 한정 · 6만원↑ 4,500원 / 16만원↑ 13,000원 즉시 할인 · 선착순", "종료 (12/31 23:59)"],
        ["베이스어스 공식 스토어 쿠폰", "코드형 4단계(₩1,390↑ ₩1,377 ~ ₩5,520↑ ₩5,506) · 대부분 2026/12/31 만료", "12/29 확인 · 재확인 필요"],
        ["알급날·페이데이", "2026.12.24~28 · 12월 월말결산", "종료 (12/28 23:59)"],
    ]

    sched_rows = []
    for e in upcoming:
        kind = "확정" if e.get("kind") == "confirmed" else "예상"
        sched_rows.append([esc(e.get("summary") or e.get("name")), esc(e.get("period")), kind, esc(e.get("basis") or "")])

    order_rows = [
        ["①", "스토어·팔로우 쿠폰", "상품·스토어 페이지의 쿠폰(&lsquo;받기&rsquo;·&lsquo;수집하기&rsquo;)", "그 판매자 상품에만 적용"],
        ["②", "플랫폼 쿠폰·할인코드", "쿠폰 센터(선택 쿠폰) · 세일 페이지 할인코드 → 결제창 &lsquo;코드 입력&rsquo;", "금액 구간별 1개 · 코드는 자동 입력 안 됨"],
        ["③", "코인 차감", "앱 출석·리뷰·이벤트 코인 → 결제 화면에서 사용", "쿠폰·코드와 함께"],
        ["④", "카드·페이 즉시할인", "카드사 프로모션 · 네이버페이 즉시 할인(1/1~1/7)", "조건 충족 시 최종 결제 금액에서 확인"],
    ]

    body = f"""      <div class="callout"><b>핵심 요약 (2027-01-01 기준)</b> — <b>2027 새해 세일</b>이 1월 1일 00:00에 시작해 <b>1월 7일 23:59</b>까지 진행 중입니다(알리 코리아 홈·세일 Venue 표기). <b>공식 할인코드 5종</b> KRNY40(₩500,000↑ ₩53,000)·KRNY23(₩300,000↑ ₩31,000)·KRNY16(₩200,000↑ ₩21,000)·KRNY09(₩100,000↑ ₩11,500)·KRNY04(₩50,000↑ ₩6,000)이 지금 적용되며 {len(active_codes)}종 모두 유효합니다. 결제 창에는 <b>네이버페이 10만원 이상 결제 7,000원 즉시 할인</b>(1/1 00:00~1/7 23:59, 선착순 한정수량)이 함께 있습니다. 토스페이 Brand+ 결제 할인은 12/31 23:59로 종료됐습니다.</div>

      <h2>1. 지금 상태 한눈에</h2>
      {table(["구분", "내용", "2027-01-01 상태"], status_rows)}

      <h2>2. 확인된 할인코드</h2>
      {code_html}
      <p class="table-note">할인코드는 결제창의 <b>코드 입력</b>에 직접 넣습니다. 최소 주문금액은 세금·배송비를 뺀 <b>상품 금액</b> 기준이고, 쿠폰을 먼저 적용해 금액이 깎이면 조건에서 탈락할 수 있습니다.</p>

      <h2>3. 결제 전 코드 확인 순서</h2>
      <ol>
        <li><b>세일 달력</b>에서 진행 중인 세일과 다음 세일 D-day를 확인합니다 → <a href="../../salecalendar/">알리 세일 달력</a></li>
        <li><b>스토어 쿠폰 받기</b> → <b>플랫폼 쿠폰·할인코드 코드 입력</b> → <b>코인</b> → <b>카드·페이 즉시할인</b> 순서로 겹칩니다.</li>
        <li>결제 통화가 <b>USD</b>인지 확인합니다(원화 표시 DCC는 이중환전 수수료 3~8%).</li>
        <li>$150 면세 한도 안인지 <a href="../../calculator/">관부가세 계산기</a>로 계산합니다.</li>
      </ol>
      {table(["순서", "할인 레이어", "어디서 받나", "적용 범위"], order_rows)}
      <p>쿠폰 중복 적용 방법, 코드가 안 먹는 6가지 이유, 8개 브랜드 스토어 쿠폰 실측은 <a href="../../guide/aliexpress-coupon-stack/">알리 최저가 구매법 — 쿠폰 중복 적용 순서</a>에서 자세히 다룹니다.</p>

      <h2>4. 2027년 알리 세일 일정 미리보기</h2>
      {table(["세일", "기간", "구분", "근거"], sched_rows)}
      <p class="table-note">공식 확인 일정은 &lsquo;확정&rsquo;, 전년·정기 패턴으로 계산한 일정은 &lsquo;예상&rsquo;입니다. 날짜는 해마다 달라질 수 있어 <a href="../../salecalendar/">세일 달력</a>에서 최신 상태를 확인하세요.</p>

      <h2>5. 세일 기간에 함께 챙길 것</h2>
      <ul>
        <li><b>네이버페이 결제 할인</b> — 1/1 00:00~1/7 23:59. 10만원 이상 결제 시 7,000원 즉시 할인(선착순 한정수량 · ID당 금액대별 1회).</li>
        <li><b>공식 할인코드 5종</b> — 1/1 알리 코리아 홈 배너에는 KRNY40·23·16이 표시되고, KRNY09·04는 12/30~31 세일 Venue 공지 기준입니다. 모두 선착순이라 소진되면 적용되지 않을 수 있으니 결제창에서 할인 금액을 확인하세요.</li>
        <li><b>실측 가격 기록으로 타이밍 보기</b> — <a href="../../drops/">가격 단계·하락 모음</a>에서 세일 전 실측가와 비교해 &lsquo;지금 사도 되는 가격대&rsquo;인지 확인합니다.</li>
        <li><b>관부가세 $150 기준</b> — 물품가격 $150 이하(미국발 특송 $200)는 면세. 세일로 $150을 넘기면 과세가격 전체에 세금이 붙습니다.</li>
        <li><b>2027 중국 춘절</b> — 공식 연휴 2/5~13(9일). 설 전에 받으려면 1월 초~중순에 주문을 마쳐야 합니다 → <a href="../../guide/chinese-new-year-2027/">2027 춘절 직구 가이드</a>.</li>
      </ul>

      {link_grid([
        ("../../guide/aliexpress-coupon-stack/", "알리 최저가 구매법 — 쿠폰 중복 적용 순서", "스토어 쿠폰 → 할인코드 → 코인 → 카드·페이"),
        ("../../salecalendar/", "알리 세일 달력", "연간 세일 일정·진행 중 코드·D-day"),
        ("../../drops/", "실측 가격 단계·하락 모음", "관측 최저·저렴한 단계·높은 단계"),
        ("../../calculator/", "관부가세·할인 최종가 계산기", "면세 한도와 예상 세액 1초 계산"),
        ("../../curations/aliexpress-vs-temu-price/", "알리 vs 테무 가격·혜택 비교", "실측 60종·추천 코드 acd847434"),
      ])}"""

    faqs = [
        ("2027년 1월 알리익스프레스 할인코드는 언제 나오나요?",
         "2026년 12월 30일 알리 코리아 공식 홈 배너에서 2027 새해 세일(1월 1일 00:00 시작) 공식 할인코드 5종이 공개됐고, 1월 1일부터 지금 적용 중입니다. KRNY40(₩500,000↑ ₩53,000)·KRNY23(₩300,000↑ ₩31,000)·KRNY16(₩200,000↑ ₩21,000)·KRNY09(₩100,000↑ ₩11,500)·KRNY04(₩50,000↑ ₩6,000)이며 세일은 1월 7일 23:59에 끝납니다(알리 코리아 홈 표기)."),
        ("지금 바로 쓸 수 있는 알리 할인은 무엇이 있나요?",
         "2027 새해 세일 공식 할인코드 5종(KRNY40·23·16·09·04)과 네이버페이 결제 할인(2027.1.1 00:00~1.7 23:59, 10만원 이상 결제 시 7,000원 즉시 할인, 선착순 한정수량)이 진행 중입니다. 토스페이 Brand+ 결제 할인은 2026.12.31 23:59로 종료됐습니다."),
        ("2027년 1월 초이스 데이는 언제인가요?",
         "알리 코리아 홈과 세일 Venue에서 2027 새해 세일이 1월 1일 00:00에 시작해 1월 7일 23:59에 끝난다고 표기돼 있습니다(2027-01-01 확인). 이 기간이 1월 초이스 데이 세일입니다."),
        ("할인코드는 어디에 입력하나요?",
         "결제 화면의 '코드 입력'에 직접 넣습니다. 최소 주문금액은 세금·배송비를 뺀 상품 금액 기준이고, 스토어 쿠폰을 먼저 받아야 결제창에 나타납니다. 쿠폰을 먼저 적용해 금액이 깎이면 코드 조건에서 탈락할 수 있으니 최종 금액을 두 번 비교해 보세요."),
        ("할인코드와 스토어 쿠폰을 함께 쓸 수 있나요?",
         "네. 스토어·팔로우 쿠폰 → 플랫폼 쿠폰·할인코드 → 코인 차감 → 카드·페이 즉시할인 순서로 레이어가 다릅니다. 쿠폰은 '받기·수집하기'를 눌러야 결제창에 뜨고, 할인코드는 자동 입력되지 않습니다."),
        ("코드를 넣었는데 적용이 안 돼요.",
         "만료·사용 여부, 최소 주문금액(세금·배송비 제외 상품 금액) 미달, 앱 전용·특정 상품 전용 조건, 다른 판매자 상품이 섞였는지, 대상 상품이 아닌 선택 쿠폰인지, 코드 수량 소진(선착순) 여부 순서대로 확인하세요."),
    ]

    render_page(
        out_path="guide/aliexpress-discount-code",
        title="2027년 1월 알리 할인코드·초이스 데이 총정리 — 공식 코드 5종 공개 | 직구가이드",
        desc="2027 새해 세일이 1월 1일 00:00 시작해 1월 7일 23:59까지 진행 중입니다(알리 코리아 홈 표기). 공식 할인코드 5종 KRNY40·23·16·09·04(최대 ₩53,000 할인)와 네이버페이 10만원↑ 7,000원 즉시 할인(1/1~1/7), 코드 적용 순서를 정리했습니다.",
        canonical=url,
        active="guide",
        topic="2027년 1월 알리익스프레스 할인코드·초이스 데이 총정리",
        keywords="2027 알리 할인코드, 알리익스프레스 1월 할인코드, 초이스 데이 2027, 알리 초이스 데이 할인코드, 네이버페이 결제 할인, 알리 세일 일정, 알리 코드 적용 순서",
        jsonld=article_jsonld(
            page_url=url,
            headline="알리익스프레스 2027년 1월 할인코드·초이스 데이 총정리",
            desc="2027 새해 세일 1/1~1/7 진행 중 · 공식 할인코드 5종 KRNY40·23·16·09·04 · 네이버페이 7,000원 즉시 할인·적용 순서 정리.",
            section="가이드",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("가이드", "/guide/"), ("2027년 1월 할인코드·초이스 데이", "")],
        ),
        crumb_items=[("홈", UP), ("가이드", UP + "guide/"), ("2027년 1월 할인코드·초이스 데이", "")],
        eyebrow="결제·할인 · 2027.01.01 기준",
        h1="알리익스프레스 2027년 1월 할인코드·초이스 데이 총정리",
        lead="2027 새해 세일이 <b>1월 1일 00:00에 시작해 1월 7일 23:59까지 진행 중</b>입니다(알리 코리아 홈·세일 Venue 표기). 공식 할인코드 5종(KRNY40·23·16·09·04)과 네이버페이 10만원 이상 결제 7,000원 즉시 할인(1/1~1/7), 코드 적용 순서를 한 장에 정리했습니다.",
        body=body,
        faqs=faqs,
        ctas=[
            ("../../salecalendar/", "세일 달력에서 진행 중 코드 보기", "cta-red"),
            ("../../guide/aliexpress-coupon-stack/", "쿠폰 중복 적용 순서 보기", "cta-line"),
        ],
    )


# ================================================================== 2. 미니PC 관세 포함 실구매가
MINIPC_SPECS = {
    262: "i3-4030U · 8GB · 128GB SSD",
    46: "N95 · DDR4 8GB · 128GB · 윈도우 11 프로",
    47: "펜티엄 골드 7505 · 16GB · 512GB",
    48: "라이젠 5 6600H · 24GB · SSD 없음(베어본)",
    49: "라이젠 7 H255 · Radeon 780M",
    50: "라이젠 7 H255 · 16GB · 512GB",
    263: "라이젠 5 7430U · 16GB · 512GB",
    264: "J4005 · 9인치 FHD 터치",
    265: "라이젠 5300U~5600H · 베어본 기본",
    266: "라이젠 6600H · 16GB · 512GB",
    267: "i9-10980HK/N150 옵션 · 16GB",
    350: "6코어 12스레드 · DDR5 · 2.5G 듀얼 LAN · USB4",
    351: "i3-10110U · 윈도우 11 프로 · WiFi 6",
    352: "8코어 16스레드 · DDR5 5600 · PCIe 4.0",
}
MINIPC_MODELS = [262, 46, 47, 48, 49, 50, 263, 264, 265, 266, 267, 350, 351, 352]  # 정상 판매 14종 (#268 제외)


def duty_of(p: dict) -> dict:
    """미니PC(전자기기 ITA, 관세 0%) 관부가세 추정 — 물품가격 기준, 국제운임 제외(보수적 안내)."""
    usd = usd_of(p)
    krw = int(p.get("krw") or 0)
    usd_est = usd if usd is not None else (krw / RATE if krw else None)
    taxable = usd_est is not None and usd_est > 150
    vat = int(round(krw * 0.10)) if taxable else 0
    return {
        "usd": usd,
        "usd_est": usd_est,
        "taxable": taxable,
        "vat": vat,
        "total": krw + vat,
        "krw": krw,
    }


def build_minipc_cost() -> None:
    url = f"{SITE}/guide/mini-pc-import-cost/"
    rows = []
    taxable_n = 0
    free_n = 0
    for n in sorted(MINIPC_MODELS, key=lambda x: (BY_N[x].get("krw") or 0)):
        p = BY_N[n]
        d = duty_of(p)
        if d["taxable"]:
            taxable_n += 1
            status = '<b style="color:#c2410c;">초과 → 부가세</b>'
        else:
            free_n += 1
            status = '<b style="color:#047857;">면세</b>'
        sale_txt = esc(p.get("sale") or "") if d["usd"] is not None else f'{esc(p.get("sale") or "—")} <span style="color:#6b7280;">(원화 표시)</span>'
        spec = MINIPC_SPECS.get(n, "")
        rows.append([
            f'<a href="{UP}p/{n}/"><b>#{esc(p["id"])} {esc(p["name"])}</b></a><span style="display:block;font-size:11.5px;color:#6b7280;">{esc(spec)}</span>',
            sale_txt,
            f'{won(d["krw"])}',
            status,
            f'{won(d["vat"])}' if d["taxable"] else "0원",
            f'<b>{won(d["total"])}</b>',
            esc(p.get("priceCheckedAt") or ""),
        ])

    examples = [46, 262, 50, 352]
    ex_rows = []
    for n in examples:
        p = BY_N[n]
        d = duty_of(p)
        ex_rows.append([
            model_link(n),
            usd_txt(d["usd"]) if d["usd"] is not None else esc(p.get("sale") or ""),
            won(d["krw"]),
            "면세" if not d["taxable"] else "과세",
            f'관세 0원 · 부가세 {won(d["vat"])}' if d["taxable"] else "0원",
            won(d["total"]),
        ])

    cheapest = BY_N[262]
    over_example = BY_N[46]

    body = f"""      <div class="callout"><b>한 줄 답</b> — 미니PC는 전자기기(ITA)라 <b>관세 0%</b>이지만, 물품가격이 <b>$150을 넘으면 부가세 10%</b>가 붙습니다. 정상 판매 미니PC {len(MINIPC_MODELS)}종 중 <b>$150 이하(면세)는 {free_n}종</b>(#262 MLLSE M2, $81.98), 나머지 <b>{taxable_n}종</b>은 부가세 대상입니다. 예를 들어 #046 GMKtec G3S($180.05·{won(over_example["krw"])})는 부가세 약 {won(duty_of(over_example)["vat"])}를 더해 약 <b>{won(duty_of(over_example)["total"])}</b>으로 계산됩니다(환율 {RATE:,.2f}원/USD 기준).</div>

      <h2>1. 관세·부가세 계산 공식</h2>
      {table(["구분", "공식", "적용"], [
        ["과세가격", "물품가격 + 국제운임 + 보험료", "우리나라까지 오는 국제운임·보험료 포함(면세 판정에는 국제운송비 제외 가능)"],
        ["관세", "과세가격 × 관세율", "미니PC·태블릿·노트북은 ITA 전자기기 <b>0%</b>"],
        ["부가세", "(과세가격 + 관세) × 10%", "$150 초과 시 과세가격 전체에 부과"],
        ["총 납부세액", "관세 + 부가세", "한도는 초과분이 아니라 금액 전체에 적용"],
      ])}
      <p class="table-note">면세 한도는 자가사용 목록통관 기준 물품가격 <b>$150 이하</b>(미국발 특송은 $200 이하)입니다. 알리는 중국발이라 일반적으로 $150 기준이 적용됩니다. 환율은 products.json 참고 환율 {RATE:,.2f}원/USD({esc(RATE_NOTE)})로 계산했고, 실제 세액은 통관 시점 고시환율·국제운임·간이세율에 따라 달라질 수 있습니다.</p>

      <h2>2. 모델별 실측가 + 관부가세 포함 추정가</h2>
      {table(["모델 · 구성", "표시가(USD)", "실측 참고가", "면세 기준($150)", "예상 부가세(10%)", "관부가세 포함 추정가", "확인일"], rows, num_cols=(5,))}
      <p class="table-note">실측 참고가는 알리 판매 페이지에서 확인한 판매가, 예상 부가세는 물품가격만으로 계산한 추정치입니다. 국제운임·보험료가 과세가격에 더해지면 세액이 조금 더 커질 수 있습니다. 옵션(램·SSD)을 올리면 물품가격과 부가세가 함께 올라갑니다. 판매가 끝났거나 한국 배송이 불가능한 상품(#268·#272 등)은 표에서 제외했습니다.</p>

      <h2>3. 계산 예시 4개</h2>
      {table(["모델", "표시가", "실측 참고가", "면세 판정", "예상 세액", "포함 추정가"], ex_rows, num_cols=(5,))}

      <h2>4. 미니PC 직구 전 꼭 확인할 것</h2>
      <ul>
        <li><b>표시가는 최저 옵션 기준</b> — 램·SSD 용량을 올리면 가격이 크게 달라지고, 부가세도 함께 올라갑니다(#048은 SSD 없는 베어본 기본).</li>
        <li><b>플러그·어댑터</b> — EU·US·UK 플러그 옵션이 많아 한국 콘센트에는 변환 어댑터가 필요할 수 있습니다(#046·#263·#266은 EU 플러그).</li>
        <li><b>KC 인증 표기</b> — 판매자가 KC 인증정보를 제공하지 않은 제품이 있습니다(#262·#266). 구매 전 판매자에게 확인하세요.</li>
        <li><b>윈도우 포함·정품 인증</b> — 옵션 설명에서 윈도우 11 포함 여부와 정품 인증 방식을 확인하세요.</li>
        <li><b>합산과세</b> — 같은 날 같은 셀러에서 두 대를 사면 합산되어 한도를 넘길 수 있습니다.</li>
      </ul>

      {pick_grid([262, 46, 263, 350, 352], UP, {262: "면세 범위 · $81.98", 46: "N95 · 8GB · 윈도우 11 프로", 350: "6코어 · DDR5 · USB4"})}

      {link_grid([
        ("../../calculator/", "관부가세 계산기", "품목·금액·환율로 예상 세액 1초 계산"),
        ("../../curations/minipc-cpu-compare/", "미니PC CPU별 비교", "인텔 N95·N150 vs 라이젠·i9 11종"),
        ("../../curations/under-200k-mini-pc/", "20만 원 이하 미니PC TOP 5", "10만 원대 서브 PC부터"),
        ("../../guide/mini-pc-tech-checklist/", "미니PC·태블릿 직구 체크리스트", "전파인증 1대 면제·220V·관세 0%"),
        ("../../guide/aliexpress-discount-code/", "2027년 1월 할인코드·초이스 데이", "코드가 붙으면 부가세도 줄어듭니다"),
      ])}"""

    faqs = [
        ("미니PC 관세는 정말 0%인가요?",
         "미니PC·태블릿·노트북처럼 세계무역기구 정보기술협정(ITA) 대상 품목은 관세율이 0%입니다. 다만 물품가격이 $150을 넘으면 관세는 0원이어도 부가세 10%가 부과됩니다."),
        ("$150을 넘으면 초과분에만 세금이 붙나요?",
         "아닙니다. 한도를 1달러라도 넘으면 초과분이 아니라 과세가격 전체에 부가세 10%가 붙습니다. 과세가격은 물품가격에 우리나라까지 오는 국제운임·보험료를 더한 금액입니다."),
        ("표시가와 실측 참고가가 다른 이유는 무엇인가요?",
         "표시가는 달러 표기 판매가(최저 옵션 기준)이고, 실측 참고가는 알리 판매 페이지에서 확인한 원화 판매가입니다. 옵션·세일·환율(참고 1,340.71원/USD)에 따라 달라지며, 결제 금액은 결제 화면이 기준입니다."),
        ("국제 배송비도 세금에 포함되나요?",
         "면세 한도 판정에서는 우리나라까지 오는 국제운송비·보험료를 제외할 수 있지만, 과세로 넘어가면 과세가격에 국제운임·보험료가 더해집니다. 이 표의 예상 부가세는 물품가격만으로 계산한 보수적 추정치입니다."),
        ("한국에서 바로 쓸 수 있나요? 플러그는요?",
         "대부분 100-240V 프리볼트이지만 EU·US·UK 플러그 옵션이 많아 변환 어댑터가 필요할 수 있습니다. 옵션에서 플러그 형태를 확인하고, KC 인증정보가 없는 제품은 판매자에게 인증번호를 문의하세요."),
    ]

    render_page(
        out_path="guide/mini-pc-import-cost",
        title="알리 미니PC 관세 포함 실구매가 총정리 — $150 면세·부가세 10% | 직구가이드",
        desc="알리익스프레스 미니PC 14종의 실측가와 관부가세 포함 추정가를 표로 정리했습니다. $150 면세 기준, 전자기기 관세 0%·부가세 10% 계산 공식, 모델별 예상 세액을 2026-12-29 기준으로 확인하세요.",
        canonical=url,
        active="guide",
        topic="알리 미니PC 관세 포함 실구매가 총정리",
        keywords="미니PC 관세, 알리 미니PC 부가세, 미니PC 실구매가, 해외직구 $150 면세, 전자기기 관세 0%, 미니PC 관부가세 계산, GMKtec G3S 가격",
        jsonld=article_jsonld(
            page_url=url,
            headline="알리 미니PC 관세 포함 실구매가 총정리",
            desc="미니PC 14종 실측가와 관부가세 포함 추정가. $150 면세 기준·전자기기 관세 0%·부가세 10% 계산 공식.",
            section="가이드",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("가이드", "/guide/"), ("미니PC 관세 포함 실구매가", "")],
        ),
        crumb_items=[("홈", UP), ("가이드", UP + "guide/"), ("미니PC 관세 포함 실구매가", "")],
        eyebrow="세금·통관 · 2026.12.29 기준",
        h1="알리 미니PC 관세 포함 실구매가 총정리",
        lead="미니PC는 전자기기(ITA)라 <b>관세 0%</b>이지만, 물품가격이 <b>$150을 넘으면 부가세 10%</b>가 붙습니다. 표시가만 보고 주문했다가 통관 단계에서 세금 고지서를 받지 않도록, <b>정상 판매 14종의 실측가 + 관부가세 포함 추정가</b>를 함께 계산했습니다.",
        body=body,
        faqs=faqs,
        ctas=[
            ("../../calculator/", "관부가세 계산기로 내 모델 계산", "cta-red"),
            ("../../curations/minipc-cpu-compare/", "미니PC CPU별 비교 보기", "cta-line"),
        ],
    )


# ================================================================== 3. 테슬라 모델 Y 추천 용품
TESLA_SPECS = {
    353: ("모델 Y 주니퍼 2025~2027", "기본 Floor mat 3PCS(₩56,100) · 9PCS 풀세트 옵션 가격 상이"),
    354: ("모델 Y 주니퍼 2025~2026 · 모델 3 하이랜드 2024~2027", "기본 옵션 MY 25-26 2PCS"),
    355: ("모델 Y 주니퍼 2026 · 모델 Y L 16인치", "기본 옵션 2PCS HD · 16인치 센터 디스플레이용"),
    356: ("모델 Y·YL 주니퍼 2021~2026 · 모델 3 하이랜드 2024~2027", "기본 옵션 M3Y-YL 2025-2026 3PC"),
    357: ("모델 Y 주니퍼 2025~2026 · 앞좌석 시트 하단", "1PCS · ₩10,000 이상 주문 시 무료배송(단독 주문 시 배송비 별도)"),
    358: ("모델 3/Y/YL 하이랜드·주니퍼", "기본 옵션 simple style"),
    359: ("모델 Y/YL 주니퍼 2025~2026 · 모델 3 하이랜드", "기본 옵션 MY Juniper · 리뷰·판매량 유사상품 집계 포함"),
    360: ("모델 3/Y/YL 하이랜드·주니퍼 에어벤트", "기본 옵션 Basic model · 판매량 유사상품 집계 포함"),
    361: ("모델 3/Y 주니퍼·하이랜드 도어 포켓", "기본 옵션 MY Juniper 2pcs"),
    362: ("모델 3/Y/주니퍼 스탠다드·YL 2025~2027 글로브박스(Type-C)", "기본 옵션 TYPE-1 ABS · Type-C 글로브박스 전용 · 유사상품 집계 포함"),
    363: ("모델 Y 주니퍼 2025 런치/리프레시", "기본 옵션 TYPE 2 · 판매량 유사상품 집계 포함"),
    364: ("모델 Y 주니퍼 2025", "기본 옵션 Front 2Pcs · 4Pcs 세트는 옵션 선택 · ₩10,000 이상 무료배송"),
}
TESLA_MODELS = [353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364]


def build_tesla_model_y() -> None:
    url = f"{SITE}/curations/tesla-model-y-accessories/"
    rows = []
    for n in TESLA_MODELS:
        p = BY_N[n]
        compat, opt = TESLA_SPECS[n]
        rows.append([
            f'<a href="{UP}p/{n}/"><b>#{esc(p["id"])} {esc(p["name"])}</b></a>',
            esc(compat),
            f'<b>{price_line(p)}</b>',
            rating_sales(n),
            esc(opt),
        ])

    gen_rows = [
        ["모델 Y 주니퍼", "2025~2027 · 부분변경", "#353 바닥 매트 · #354 선쉐이드 · #355 모니터 보호필름 · #357 시트 하단 수납 · #358 에어벤트 커버 · #359 언더 스크린 수납 · #361 도어 쓰레기통 · #363 트렁크 수납 · #364 머드플랩"],
        ["모델 Y 기존형", "2020~2024", "#354 선쉐이드 · #356 콘솔 수납(2021~2026) · #358 에어벤트 커버 · #360 에어벤트 거치대 · #361 도어 쓰레기통 · #362 글로브박스 허브 — 옵션에서 연식(2020~2024)을 확인하세요"],
        ["모델 Y L (6인승)", "2025+ · 16인치 센터 디스플레이", "#355 모니터 보호필름 · #356 콘솔 수납 · #359 언더 스크린 수납 · #360 거치대 · #362 글로브박스 허브 — 옵션에서 YL을 지정했는지 확인"],
    ]

    bundle = [353, 354, 355, 356, 360, 362]
    bundle_usd = sum(usd_of(BY_N[n]) or 0 for n in bundle)
    solo_small = [357, 364]
    bundle_txt = " + ".join(f"#{n}" for n in bundle)

    body = f"""      <div class="callout"><b>한 줄 답</b> — 테슬라 모델 Y는 같은 &lsquo;모델 Y&rsquo;라도 <b>주니퍼(2025+)·기존형(2020~2024)·YL(6인승)</b> 세대에 따라 맞는 용품이 다릅니다. 직구가이드 카탈로그에서 <b>모델 Y 호환이 확인된 12종</b>만 골라 실측가·평점·옵션 주의를 정리했습니다. 주니퍼 오너라면 <b>바닥 매트(#353) → 콘솔 수납(#356) → 모니터 보호필름(#355) → 에어벤트 거치대(#360)</b> 순서로 추가하는 편이 좋습니다.</div>

      <h2>1. 내 모델 Y 세대부터 확인</h2>
      {table(["세대", "연식", "맞는 제품(옵션 기준)"], gen_rows)}
      <p class="table-note">호환 연식은 알리 판매 페이지 옵션·상세 설명과 직구가이드 실측(2026-12-25) 기준입니다. 모델 3 전용으로만 안내된 제품은 이 큐레이션에서 제외했습니다. 세대를 잘못 고르면 매트·수납함·에어벤트 커버가 맞지 않습니다.</p>

      <h2>2. 모델 Y 추천 용품 12종 — 실측가·호환·옵션 주의</h2>
      {table(["제품", "호환(옵션 기준)", "실측가", "평점·판매", "기본 옵션·주의"], rows, num_cols=(2,))}
      <p class="table-note">가격은 제품별 확인일 알리 판매 페이지에서 실측한 참고가이며 옵션·세일·환율에 따라 달라집니다. &lsquo;리뷰·판매량 유사상품 집계&rsquo;가 붙은 값은 다른 셀러의 유사상품까지 집계된 값입니다.</p>

      <h2>3. 사는 순서 추천 — 실내 보호부터</h2>
      <ol>
        <li><b>1순위 실내 보호</b> — #353 TPE 바닥·트렁크 매트 세트(56,100원) · #354 그래핀 루프 선쉐이드(40,683원) · #355 모니터 강화유리 보호필름(17,500원)</li>
        <li><b>2순위 수납</b> — #356 콘솔 암레스트 수납함(16,800원) · #359 언더 스크린 히든 수납함(19,300원) · #363 트렁크 사이드 수납함(22,050원) · #357 시트 하단 서랍형 수납함(8,260원) · #358 뒷좌석 에어벤트 보호 커버(7,340원)</li>
        <li><b>3순위 편의</b> — #360 마그네틱 에어벤트 거치대(18,850원) · #361 사이드 도어 쓰레기통(24,741원) · #362 글로브박스 USB 허브(14,200원) · #364 머드플랩(4,480원)</li>
      </ol>

      <h2>4. 함께 사면 관부가세 — $150 기준</h2>
      <p>{bundle_txt} 6종을 함께 사면 달러 표시가 합계 약 <b>{usd_txt(bundle_usd)}</b>로 <b>$150 면세 한도 이내</b>입니다. 다만 옵션·세일·환율에 따라 달라질 수 있으니 결제 전 <a href="../../calculator/">관부가세 계산기</a>로 확인하세요. #357·#364는 <b>₩10,000 이상 주문 시 무료배송</b>이라 단독 주문하면 배송비가 붙을 수 있습니다.</p>

      <h2>5. 옵션·세대 주의사항</h2>
      <ul>
        <li><b>옵션명 확인</b> — &lsquo;MY Juniper&rsquo;인지 &lsquo;MY 2021-2026&rsquo;인지 &lsquo;M3Y-YL&rsquo;인지 결제 화면에서 확인하세요. 기본 옵션이 가장 싸지만 내 차 세대와 다를 수 있습니다.</li>
        <li><b>세트 구성</b> — #353은 Floor mat 3PCS vs 9PCS, #364는 Front 2Pcs vs 4Pcs처럼 구성에 따라 가격이 다릅니다.</li>
        <li><b>전용 포트</b> — #362 글로브박스 허브는 Type-C 글로브박스 전용이고, #355 모니터 보호필름은 16인치 센터 디스플레이용입니다.</li>
        <li><b>리뷰 유사상품 집계</b> — #359·#360·#362·#363은 리뷰·판매량이 유사상품 집계를 포함합니다.</li>
      </ul>

      {pick_grid([353, 354, 355, 356, 360, 362], UP, {353: "주니퍼 TPE 매트 · 기본 3PCS", 356: "콘솔 수납 · 기본 3PC", 360: "에어벤트 거치대 · 18,850원"})}

      {link_grid([
        ("../../guide/car-tesla/", "테슬라 모델 Y·3 차량용품 가이드", "주니퍼·하이랜드·기존형 호환 정리"),
        ("../../guide/car-accessories-by-model/", "차종별 자동차 용품 가이드", "국내 판매 TOP 10 차종"),
        ("../../c/car/", "자동차·드라이브 카테고리 전체 보기", "62종 차량용품 실측가"),
        ("../../calculator/", "관부가세 계산기", "장바구니 합계가 $150을 넘는지 확인"),
      ])}"""

    faqs = [
        ("테슬라 모델 Y 주니퍼와 기존형 용품이 서로 호환되나요?",
         "아니요. 2025년 이후 모델 Y 주니퍼는 실내 형상이 바뀌어 바닥 매트(#353)·트렁크 수납(#363)·머드플랩(#364) 등은 주니퍼 기준이고, 콘솔 수납(#356)·에어벤트 커버(#358)·거치대(#360)는 옵션에서 주니퍼와 기존형 연식을 나눠 고릅니다."),
        ("모델 Y L(6인승)은 어떤 제품이 맞나요?",
         "모니터 보호필름(#355, 16인치), 콘솔 수납(#356), 언더 스크린 수납(#359), 에어벤트 거치대(#360), 글로브박스 USB 허브(#362)가 YL 옵션을 지원합니다. 옵션에서 YL을 지정했는지 확인하세요."),
        ("모델 Y 용품도 관부가세가 붙나요?",
         "자동차 용품은 관세 8%가 적용될 수 있고, 물품가격이 $150을 넘으면 과세가격 전체에 관세와 부가세 10%가 붙습니다. 6종 합계가 $150 이내라면 목록통관 면세 한도 안에서 받을 수 있습니다."),
        ("어떤 순서로 사면 좋나요?",
         "매일 쓰는 실내 보호 용품부터 사는 편이 좋습니다. 바닥 매트(#353) → 콘솔 수납(#356) → 모니터 보호필름(#355) → 거치대(#360) → 허브(#362) 순서로 추가하고, 머드플랩(#364)·선쉐이드(#354)는 계절에 맞춰 더하면 됩니다."),
        ("표시된 리뷰·판매량을 그대로 믿어도 되나요?",
         "일부 제품(#359·#360·#362·#363)은 리뷰·판매량이 유사상품 집계를 포함합니다. 카드의 '리뷰 유사상품 집계' 배지를 확인하고, 옵션·실물 사진 후기를 함께 보는 편이 안전합니다."),
    ]

    render_page(
        out_path="curations/tesla-model-y-accessories",
        title="테슬라 모델 Y 추천 용품 총정리 — 주니퍼·기존형·YL 세대별 12종 | 직구가이드",
        desc="테슬라 모델 Y에 맞는 알리익스프레스 차량용품 12종을 주니퍼(2025+)·기존형(2020~2024)·YL 세대별로 정리했습니다. TPE 바닥 매트, 선쉐이드, 수납함, 거치대의 실측가·평점·옵션 주의를 2026-12-25 확인 기준으로 비교하세요.",
        canonical=url,
        active="curations",
        topic="테슬라 모델 Y 추천 용품 총정리",
        keywords="테슬라 모델 Y 용품, 모델 Y 주니퍼 액세서리, 테슬라 바닥 매트, 모델 Y 수납함, 모델 Y 거치대, 테슬라 모니터 보호필름, 모델 Y YL 용품",
        jsonld=article_jsonld(
            page_url=url,
            headline="테슬라 모델 Y 추천 용품 총정리 — 주니퍼·기존형·YL 세대별 12종",
            desc="모델 Y 호환이 확인된 알리 차량용품 12종의 세대별 호환·실측가·옵션 주의·구매 순서.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("테슬라 모델 Y 추천 용품", "")],
        ),
        crumb_items=[("홈", UP), ("비교표", UP + "curations/"), ("테슬라 모델 Y 추천 용품", "")],
        eyebrow="TESLA MODEL Y · 2026.12.25 실측",
        h1="테슬라 모델 Y 추천 용품 총정리",
        lead="모델 Y 주니퍼·기존형·YL 세대별로 <b>맞는 용품만 12종</b> 골랐습니다. 실측가·평점·기본 옵션 주의와 <b>먼저 사는 순서</b>까지 한 번에 정리했습니다.",
        body=body,
        faqs=faqs,
        ctas=[
            ("../../guide/car-tesla/", "테슬라 모델 Y·3 가이드 보기", "cta-red"),
            ("../../c/car/", "자동차·드라이브 전체 보기", "cta-line"),
        ],
    )


# ================================================================== 4. 65W·100W GaN 충전기
CHARGER_ROWS = [
    # n, 급, 출력·포트, 플러그(옵션), KC, 스토어 쿠폰
    (387, "65W", "67W GaN · 디지털 디스플레이 · PD·PPS", "KR 플러그", "확인(HU101170-24015)", "해당 없음"),
    (280, "65W", "65W GaN · 케이블 일체형", "EU 기본", "—", "해당 없음"),
    (281, "65W", "65W GaN · PPS·PD·QC", "US 기본", "—", "해당 없음"),
    (283, "65W", "65W GaN 울트라씬 · PD3.0·PPS·QC4.0", "US 기본", "—", "해당 없음"),
    (386, "65W", "67W GaN 3C1A · PD3.0·PPS", "KR 플러그(접지형)", "미표기", "해당 없음"),
    (284, "65W", "65W GaN 포터블 · PD·QC", "EU 기본", "—", "베이스어스 스토어 쿠폰"),
    (282, "65W", "65W GaN · PD·QC", "EU 기본", "—", "베이스어스 스토어 쿠폰"),
    (338, "65W", "65W GaN 여행용 멀티탭 · AC 2구+USB 2+C 2", "옵션 확인", "—", "미노출(오리코)"),
    (279, "65W", "65W GaN · PD·QC4.0", "옵션 확인", "—", "미노출(유그린)"),
    (388, "65W", "67W GaN 듀얼 케이블", "EU 전용(변환어댑터 필요)", "—", "베이스어스 스토어 쿠폰"),
    (66, "100W", "100W 미니 GaN", "EU 화이트 1m 케이블 기본", "—", "베이스어스 스토어 쿠폰"),
    (221, "100W", "100W 6포트(기본 옵션 65W US)", "기본 65W US · 100W KR 품절 상태로 보임", "—", "미노출(유그린)"),
    (224, "100W", "100W GaN", "EU 기본", "—", "베이스어스 스토어 쿠폰"),
    (321, "100W", "100W 3포트 GaN", "US 기본", "—", "미노출(유그린)"),
]


def build_gan_charger() -> None:
    url = f"{SITE}/curations/gan-charger-65w-100w/"
    rows = []
    for n, tier, spec, plug, kc, coupon in CHARGER_ROWS:
        p = BY_N[n]
        rows.append([
            esc(tier),
            f'<a href="{UP}p/{n}/"><b>#{esc(p["id"])} {esc(p["name"])}</b></a>',
            esc(spec),
            esc(plug),
            esc(kc),
            esc(coupon),
            f'<b>{price_line(p)}</b>',
            rating_sales(n),
        ])

    coupon_rows = [
        ["₩1,390 이상", "₩1,377", "12KR01·12GB01·12CC121·LX0121 (2026/12/31) · AM7001 (2027/02/28)"],
        ["₩2,767 이상", "₩2,753", "12GB02·12KR02·12CC122 (2026/12/31) · TA0002 (2027/02/28)"],
        ["₩4,144 이상", "₩4,130", "12CC03·KR12003·12KR03·12CC123 (2026/12/31) · LP0003 (2027/02/28)"],
        ["₩5,520 이상", "₩5,506", "KR12004·12KR04·12GB04 (2026/12/31) · BLA004·AR0004·AM4000 (2027/02/28)"],
    ]

    body = f"""      <div class="callout"><b>한 줄 답</b> — 폰·태블릿 위주면 <b>65W + KR 플러그</b>(#387 투키 67W 디스플레이 KR · 17,950원 · KC 인증 확인), 노트북 1대면 <b>100W</b>(#066 베이스어스 100W · 36,186원), 여러 대를 데스크에서 충전하려면 <b>#221 유그린 100W 6포트</b>(46,300원)를 보세요. 단, #221은 <b>기본 옵션이 65W US 플러그</b>이고 100W KR 옵션은 품절 상태로 보여 옵션 확인이 꼭 필요합니다.</div>

      <h2>1. 65W·100W GaN 충전기 실측 비교 (2026-12-29)</h2>
      {table(["급", "제품", "출력·포트", "플러그(옵션)", "KC 표기", "스토어 쿠폰(12/29)", "실측가", "평점·판매"], rows, num_cols=(6,))}
      <p class="table-note">플러그·KC·구성은 상품 페이지 표기와 실측 확인 메모(2026-12-25~29) 기준입니다. 스토어 쿠폰은 2026-12-29 8개 브랜드 공식 스토어 실측 결과로, 베이스어스 BASEUS Official Store에 코드형 쿠폰 4단계가 있었고 유그린·오리코 스토어에는 쿠폰 섹션이 보이지 않았습니다. 에사거·투키는 8개 브랜드 실측 대상이 아니어서 &lsquo;해당 없음&rsquo;으로 표기했습니다. 실측가·평점·판매는 알리 집계값이고 옵션·세일·환율에 따라 결제 금액이 달라집니다.</p>

      <h2>2. 플러그·KC 주의 — 실측 확인 메모</h2>
      <ul>
        <li><b>#387 투키 67W 디스플레이 KR</b> — KR 플러그, KC 인증번호 HU101170-24015 표기 확인. 리뷰·판매량은 유사상품 집계를 포함합니다.</li>
        <li><b>#386 투키 67W 3C1A KR</b> — KR 플러그(접지형)이지만 KC 인증정보가 표기되어 있지 않아 판매자에게 인증번호 확인을 권합니다.</li>
        <li><b>#388 베이스어스 67W 듀얼 케이블</b> — EU 플러그 옵션만 판매(변환 어댑터 필요), 재고 14개(12/25 기준), 2케이블 옵션은 가격이 다릅니다.</li>
        <li><b>#280·#281·#282·#283·#284</b> — 기본 플러그가 EU 또는 US입니다. EU(C·F형) 플러그는 한국 콘센트(C·F형)와 같은 규격이라 바로 꽂을 수 있고, US 플러그는 변환 어댑터가 필요하니 결제 화면에서 플러그 옵션을 확인하세요.</li>
        <li><b>#221 유그린 100W 6포트</b> — 실측가 46,300원은 기본 옵션 &lsquo;GaN 65W US&rsquo;(미국 플러그·65W) 기준입니다. 100W KR 옵션은 품절 상태로 보입니다.</li>
        <li><b>#066 베이스어스 100W</b> — 기본 구성이 EU 화이트 플러그(C·F형)·1m 케이블로, 한국 콘센트(C·F형)와 같은 규격이라 변환 어댑터 없이 바로 꽂을 수 있습니다. 단독 사용 시 100W, 다른 기기와 함께 쓰면 출력이 나뉩니다.</li>
        <li><b>#321 유그린 100W 3포트</b> — 기본 옵션이 US 플러그입니다. 어댑터가 필요합니다.</li>
      </ul>

      <h2>3. 베이스어스 공식 스토어 쿠폰 — 2026-12-29 확인</h2>
      {table(["최소 구매 금액", "할인", "대표 코드 · 만료"], coupon_rows)}
      <p class="table-note">배송비 제외 상품 금액 기준이며 카드마다 &lsquo;수집하기&rsquo;를 눌러야 내 쿠폰에 들어옵니다. 금액 구간이 소액(₩1,390~₩5,520)이라 케이블·소액 액세서리에 붙여 쓰는 용도이고, 대부분 2026/12/31 만료입니다. 베이스어스 제품(#066·#224·#282·#284·#388)이라도 <b>판매 스토어가 공식 스토어인지</b> 결제 전에 확인하세요.</p>

      <h2>4. 더 큰 출력이 필요하면</h2>
      <p>노트북이 140W(PD 3.1)까지 받거나 여러 대를 동시에 충전한다면 <a href="../../curations/gan-100w-chargers/">100W 이상 GaN 충전기 비교 TOP 5</a>에서 #146 140W·#389 베이스어스 140W·#391 아소메텍 240W·#109 550W·#182 380W를 이어서 보세요. 내 기기에 몇 W가 필요한지는 <a href="../../charger-match/">충전기·케이블 조합기</a>에서 기기 1~3개로 계산할 수 있습니다.</p>

      {pick_grid([387, 282, 66, 221, 321, 279], UP, {387: "KR 플러그 · KC 확인 · 17,950원", 66: "100W 미니 · EU 플러그", 221: "100W 6포트 · 기본 65W US 주의"})}

      {link_grid([
        ("../../charger-match/", "충전기·케이블 조합기", "기기 1~3개로 필요 W수·케이블 스펙 계산"),
        ("../../curations/gan-100w-chargers/", "100W 이상 GaN 충전기 TOP 5", "140W·380W·550W 충전 스테이션 비교"),
        ("../../magazine/gan-charger-pd31-guide/", "GaN 충전기·PD 3.1 가이드", "100W·140W·240W 고르는 법"),
        ("../../guide/aliexpress-discount-code/", "2027년 1월 할인코드·초이스 데이", "공식 코드 5종·네이버페이 할인 확인"),
      ])}"""

    faqs = [
        ("65W와 100W 충전기 중 어떤 걸 골라야 하나요?",
         "폰·태블릿이면 65W로 충분하고, 100W 충전을 받는 노트북이면 100W를 고릅니다. 여러 포트를 동시에 쓰면 출력이 나뉘므로 노트북+폰이면 100W 멀티포트나 140W 이상을 권합니다."),
        ("한국형(KR) 플러그는 어떤 제품에 있나요?",
         "실측 기준 #387 투키 67W 디스플레이 KR(17,950원·KC 확인)과 #386 투키 67W 3C1A KR(21,250원·KC 미표기)이 KR 플러그입니다. 나머지 65W·100W 충전기는 기본이 EU·US이고, EU(C·F형)는 한국 콘센트와 같은 규격이라 바로 꽂히며 US 플러그는 변환 어댑터가 필요합니다 — 옵션에서 플러그를 확인하세요."),
        ("#221 유그린 100W 6포트는 왜 주의가 필요한가요?",
         "실측가 46,300원이 기본 옵션인 65W US 플러그 기준으로 확인되었고, 100W KR 옵션은 품절 상태로 보입니다. 결제 화면에서 100W·KR 옵션의 가격과 재고를 꼭 확인하세요."),
        ("베이스어스 스토어 쿠폰은 어떻게 받나요?",
         "2026-12-29 확인 기준 BASEUS Official Store에 코드형 스토어 쿠폰 4단계(₩1,390 이상 ₩1,377 ~ ₩5,520 이상 ₩5,506 할인)가 걸려 있었습니다. 스토어 페이지에서 '수집하기'를 누르고 결제창 코드 입력에 넣으면 되며, 대부분 2026/12/31 만료입니다."),
        ("충전기 직구도 관부가세가 붙나요?",
         "충전기·전원 기기는 관세 8% 품목입니다. 물품가격이 $150 이하이면 면세 한도 안에서 통관되고, 넘으면 과세가격 전체에 관세 8%와 부가세 10%가 붙습니다."),
    ]

    render_page(
        out_path="curations/gan-charger-65w-100w",
        title="65W·100W GaN 충전기 비교 추천 — 플러그·KC·베이스어스 스토어 쿠폰 | 직구가이드",
        desc="65W·100W GaN 충전기 14종을 실측가·플러그(KR/EU/US)·KC 표기·베이스어스 공식 스토어 쿠폰 유무로 비교했습니다. 유그린·에사거·투키·베이스어스·오리코 실측가와 #221 옵션 주의를 2026-12-29 기준으로 정리.",
        canonical=url,
        active="curations",
        topic="65W·100W GaN 충전기 비교 추천",
        keywords="65W GaN 충전기, 100W 충전기, GaN 충전기 추천, 유그린 65W, 베이스어스 100W, 투키 67W KR, 베이스어스 스토어 쿠폰, PD 충전기",
        jsonld=article_jsonld(
            page_url=url,
            headline="65W·100W GaN 충전기 비교 추천",
            desc="65W·100W GaN 충전기 14종 실측가·플러그·KC·베이스어스 스토어 쿠폰 비교.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("65W·100W GaN 충전기", "")],
        ),
        crumb_items=[("홈", UP), ("비교표", UP + "curations/"), ("65W·100W GaN 충전기", "")],
        eyebrow="GAN CHARGER 65W·100W · 2026.12.29",
        h1="65W·100W GaN 충전기 비교 추천",
        lead="폰·태블릿이면 <b>65W</b>, 노트북이면 <b>100W</b>. 플러그(KR/EU/US)와 KC 표기, <b>베이스어스 공식 스토어 쿠폰 유무</b>까지 구분해 14종을 비교했습니다.",
        body=body,
        faqs=faqs,
        ctas=[
            ("../../charger-match/", "충전기·케이블 조합기로 내 기기 계산", "cta-red"),
            ("../../curations/gan-100w-chargers/", "100W 이상 충전기 TOP 5 보기", "cta-line"),
        ],
    )


# ================================================================== 5. 알리 vs 테무 가격·혜택
def build_aliexpress_vs_temu() -> None:
    url = f"{SITE}/curations/aliexpress-vs-temu-price/"
    pairs = []
    for n, x in TEMU_ITEMS.items():
        p = BY_N.get(n)
        if not p or not p.get("krw") or not x.get("temuPriceKrw"):
            continue
        pairs.append({
            "n": n, "p": p, "x": x,
            "ali": int(p["krw"]), "temu": int(x["temuPriceKrw"]),
            "diff": int(x["temuPriceKrw"]) - int(p["krw"]),
            "type": x.get("matchType") or "similar",
        })
    total = len(pairs)
    temu_cheaper = sum(1 for r in pairs if r["diff"] < 0)
    ali_cheaper = total - temu_cheaper
    exact = [r for r in pairs if r["type"] == "exact"]
    sim = total - len(exact)
    diffs = sorted(r["diff"] for r in pairs)
    mid = len(diffs) // 2
    median = diffs[mid] if len(diffs) % 2 else (diffs[mid - 1] + diffs[mid]) / 2

    def cmp_rows(rows: list[dict]) -> list[list[str]]:
        out = []
        for r in rows:
            p, x = r["p"], r["x"]
            d = r["diff"]
            sign = "▼" if d < 0 else ("▲" if d > 0 else "=")
            dcol = f'<b style="color:#047857;">{sign} {abs(d):,}원</b>' if d < 0 else (f'<b style="color:#b91c1c;">{sign} {d:,}원</b>' if d > 0 else "동일")
            t_link = (
                f'<a href="{esc(x["temuAffiliateUrl"])}" target="_blank" rel="nofollow sponsored noopener" '
                f'data-item-id="{esc(p["id"])}" data-item-name="{esc(p["name"])}" data-placement="compare_temu" '
                f'data-platform="temu">테무에서 보기</a>'
            )
            out.append([
                f'<a href="{UP}p/{r["n"]}/"><b>#{esc(p["id"])} {esc(p["name"])}</b></a>',
                f'{r["ali"]:,}원',
                f'{r["temu"]:,}원 {t_link}',
                dcol,
                "동일 모델" if r["type"] == "exact" else "유사품",
                esc(re.sub(r"#(\d{2,3})", r"№\1", (x.get("specSummary") or ""))[:70]),
            ])
        return out

    by_diff = sorted(pairs, key=lambda r: r["diff"])
    temu_top = by_diff[:8]
    ali_top = sorted(pairs, key=lambda r: -r["diff"])[:5]

    exact_rows = []
    for r in sorted(exact, key=lambda r: r["diff"]):
        exact_rows.append([
            f'<a href="{UP}p/{r["n"]}/"><b>#{esc(r["p"]["id"])} {esc(r["p"]["name"])}</b></a>',
            f'{r["ali"]:,}원',
            f'{r["temu"]:,}원',
            f'<b style="color:#047857;">▼ {abs(r["diff"]):,}원</b>',
            esc(re.sub(r"#(\d{2,3})", r"№\1", (r["x"].get("specSummary") or ""))[:80]),
        ])

    code = TEMU_DEALS.get("code", {})
    free_ship = TEMU_DEALS.get("freeShipping", {})
    compare_table = [
        ["가격이 낮은 곳 (실측 60종)", f"<b>{ali_cheaper}종</b>", f"<b>{temu_cheaper}종</b> (2026-12-27 표시가, 신규 앱 혜택 적용 전)"],
        ["같은 모델 / 유사품", "실측가 기준 비교", f"동일 모델 {len(exact)}종(#087·#225) · 유사 스펙 {sim}종"],
        ["가격 차이 중간값", "—", f"테무가 {abs(median):,.0f}원 낮음(중간값)"],
        ["신규·앱 혜택", "스토어 쿠폰(베이스어스 4단계) · 2027 새해 세일(1/1~7)", "추천 코드 <b>acd847434</b>: 첫 주문 30% 할인(25,000원↑·최대 30,000원) · 150,000원 쿠폰 묶음(45,000↑ 22,500 / 75,000↑ 37,500 / 150,000↑ 45,000×2) — 앱 설치 후 1시간 이내"],
        ["결제 할인", "네이버페이 결제 할인(1/1~1/7 23:59 · 10만원↑ 7,000원 즉시 할인) + 공식 할인코드 5종(1/1~1/7)", "앱 쿠폰함·결제 수단 이벤트 상시"],
        ["배송비", "상품·셀러별 조건(일부 ₩10,000 이상 무료배송 등)", f"무료배송 최소 주문 <b>{TEMU_FREE:,}원</b> 이상(판매자 배송 상품 제외) · 일반 배송 대부분 무료(6~11일), 특급 2,000원(2~7일)"],
        ["반품", "상품별 무료반품·Choice 조건 확인", "일반 상품 구매 후 90일(전자제품 45·60·90일) · 주문당 첫 반품 무료, 추가 반품 2,500원"],
        ["가격 변동 보호", "셀러·세일 조건 확인", "결제 후 30일 이내 동일 상품·옵션 가격 하락 시 &lsquo;가격 조정&rsquo; 차액 신청"],
        ["배송 지연 보상", "셀러 조건·분쟁 접수", "최종 배송일부터 약 48시간 이내 크레딧(주문당 1회)"],
        ["세일 일정", "초이스 데이 매월 1~7일(2027 새해 세일 1/1~7)·연간 세일 달력", "2027년 1월 단독 세일 페이지 미확인(2026-12-28) — 앱 번개특가·쿠폰함 상시"],
        ["관부가세", "$150 면세(미국발 특송 $200)", "$150 면세(동일 기준)"],
    ]

    body = f"""      <div class="callout"><b>한 줄 답</b> — 실측 60종 중 <b>테무 표시가가 더 낮은 상품이 {temu_cheaper}종, 알리가 낮은 상품이 {ali_cheaper}종</b>이었습니다(2026-12-27, 배송비·신규 앱 혜택 적용 전 표시가). 다만 <b>같은 모델로 확인된 것은 {len(exact)}종(#087·#225 AULA 키보드)뿐</b>이고 {sim}종은 유사 스펙의 다른 상품입니다. 테무는 추천 코드 <b>acd847434</b>(앱 설치 후 1시간 이내)와 무료배송 {TEMU_FREE:,}원 기준, 알리는 스토어 쿠폰(베이스어스 4단계)과 2027년 1월 초이스 데이(1/1~7 예상)를 함께 보고 결정하세요.</div>

      <h2>1. 한눈에 비교 — 알리익스프레스 vs 테무</h2>
      {table(["항목", "알리익스프레스", "테무"], compare_table)}

      <h2>2. 테무 표시가가 낮았던 상품 (상위 8종)</h2>
      {table(["알리 제품", "알리 실측가", "테무 표시가", "차이", "매칭", "테무 스펙 요약"], cmp_rows(temu_top), num_cols=(1, 2))}
      <p class="table-note">58종은 같은 모델이 아닌 <b>유사 스펙의 다른 상품</b>입니다. 브랜드·보증·구성·리뷰 수를 함께 비교하고, 테무 가격은 신규 앱 혜택(30% 할인·쿠폰) 적용 전 표시가입니다.</p>

      <h2>3. 알리 실측가가 낮았던 상품 (상위 5종)</h2>
      {table(["알리 제품", "알리 실측가", "테무 표시가", "차이", "매칭", "테무 스펙 요약"], cmp_rows(ali_top), num_cols=(1, 2))}

      <h2>4. 같은 모델로 확인된 2종 — AULA 키보드</h2>
      {table(["제품", "알리 실측가", "테무 표시가", "차이", "테무 스펙"], exact_rows, num_cols=(1, 2))}
      <p class="table-note">매칭 유형 &lsquo;동일 모델(exact)&rsquo;은 모델명이 같다고 확인된 2종입니다. 나머지는 유사품(similar)이므로 같은 제품으로 오해하지 않도록 주의하세요.</p>

      <h2>5. 테무 추천 코드 acd847434 사용법</h2>
      <ol>
        <li>테무 앱을 설치합니다(신규 앱·재설치 사용자 대상).</li>
        <li>설치 후 <b>1시간 이내</b> 앱 위쪽 검색창에 <code>acd847434</code>를 붙여넣고 검색합니다.</li>
        <li>첫 주문 30% 할인(25,000원 이상·최대 30,000원)과 150,000원 쿠폰 묶음이 안내됩니다. 조건·쿠폰 구성은 계정·시점에 따라 달라집니다.</li>
        <li>무료배송은 최소 주문 {TEMU_FREE:,}원 이상(판매자 배송 상품 제외)입니다.</li>
      </ol>
      <p>입력형 일반 할인코드는 2026-12-28 확인 기준 <b>0종</b>입니다. 자세한 혜택·정책은 <a href="../../temu-deals/">테무 할인·혜택 총정리</a>에서 확인하세요.</p>

      <h2>6. 어디서 사는 게 좋을까</h2>
      <ul>
        <li><b>같은 모델로 확인된 상품</b>은 표시가를 비교한 뒤 테무 추천 코드(30% 할인)를 적용해 결제 화면 금액을 비교합니다.</li>
        <li><b>브랜드 공식 스토어·스토어 쿠폰·A/S</b>가 중요하면 알리(베이스어스 공식 스토어 쿠폰 4단계, 유그린·오리코 공식 스토어)를 보세요.</li>
        <li><b>$150 면세 한도</b>는 두 플랫폼 모두 같습니다. 같은 날 같은 공급자에서 나눠 사면 합산과세될 수 있으니 주문일을 나누세요.</li>
        <li><b>반품·가격 보호</b>를 중시하면 테무(90일 반품·30일 가격 조정·배송 지연 크레딧), 알리는 상품별 무료반품·Choice 조건을 확인하세요.</li>
      </ul>

      {link_grid([
        ("../../temu-deals/", "테무 할인·혜택 총정리", "추천 코드 acd847434·무료배송·반품 90일"),
        ("../../guide/temu-first-buy/", "테무 첫구매 할인·신규회원 쿠폰코드", "앱 설치 후 1시간 이내 코드 입력"),
        ("../../guide/aliexpress-discount-code/", "2027년 1월 알리 할인코드·초이스 데이", "공식 코드 5종 공개 — 1/1 00:00 시작"),
        ("../../guide/coupon-refund-tips/", "무료반품·분쟁 환불 팁", "5일 무료반품 조건과 분쟁 절차"),
        ("../../calculator/", "관부가세 계산기", "$150 면세 한도·예상 세액 확인"),
      ])}"""

    faqs = [
        ("알리와 테무 중 어디가 더 싼가요?",
         f"직구가이드가 실측한 알리 60종과 테무 제휴 카탈로그의 같은 스펙·용도 상품을 비교한 결과, 테무 표시가가 낮은 상품이 {temu_cheaper}종, 알리가 낮은 상품이 {ali_cheaper}종이었습니다(2026-12-27, 신규 앱 혜택 적용 전 표시가). 단 같은 모델로 확인된 것은 2종(#087·#225)뿐이고 58종은 유사품이므로 스펙·구성을 함께 비교해야 합니다."),
        ("테무 신규 가입 추천 코드는 무엇인가요?",
         "직구가이드가 확인한 테무 추천 코드는 acd847434입니다. 테무 앱 설치 후 1시간 이내 앱 위쪽 검색창에 입력하면 첫 주문 30% 할인(25,000원 이상·최대 30,000원)과 150,000원 쿠폰 묶음이 안내됩니다. 신규 앱·재설치 사용자 대상이며 조건은 계정·시점에 따라 달라집니다."),
        ("테무 무료배송 기준은 얼마인가요?",
         f"테무 한국 사이트 기준 무료배송 최소 주문 금액은 {TEMU_FREE:,}원 이상이며 판매자 배송 상품은 제외됩니다(2026-12-27 확인). 일반 배송은 대부분 무료(6~11일), 특급 배송은 2,000원(2~7일)입니다."),
        ("테무 반품·환불은 며칠까지 되나요?",
         "일반 상품은 구매 후 90일 이내 반품할 수 있고, 대부분의 전자제품은 판매자별 45일·60일·90일이 적용됩니다. 주문당 첫 반품 배송비는 무료이고 같은 주문의 추가 반품은 2,500원이 환불액에서 공제됩니다(테무 반품 및 환불 정책, 2026-12-22 업데이트)."),
        ("두 플랫폼 모두 관부가세 $150 기준이 적용되나요?",
         "네. 해외직구 목록통관 면세 한도는 물품가격 $150 이하(미국발 특송 $200 이하)로 같습니다. 같은 날 같은 공급자에서 주문하면 합산과세될 수 있어 주문일을 나누는 편이 안전합니다."),
    ]

    render_page(
        out_path="curations/aliexpress-vs-temu-price",
        title="알리 vs 테무 가격·혜택 비교 — 실측 60종·추천 코드 acd847434 | 직구가이드",
        desc="알리익스프레스 실측 60종과 테무 가격을 비교했습니다. 테무 신규 앱 추천 코드 acd847434(30% 할인·150,000원 쿠폰 묶음), 무료배송 13,000원, 반품 90일·가격 조정 30일과 알리 스토어 쿠폰·초이스 데이를 2026-12-27~29 확인 기준으로 정리.",
        canonical=url,
        active="curations",
        topic="알리 vs 테무 가격·혜택 비교",
        keywords="알리 vs 테무, 테무 추천 코드 acd847434, 테무 할인코드, 알리 테무 가격 비교, 테무 무료배송 13000원, 테무 반품 90일, 알리 초이스 데이",
        jsonld=article_jsonld(
            page_url=url,
            headline="알리익스프레스 vs 테무 가격·혜택 비교 — 실측 60종",
            desc="알리 실측 60종 vs 테무 가격·혜택·배송·반품 비교. 추천 코드 acd847434 사용법.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("알리 vs 테무 가격 비교", "")],
        ),
        crumb_items=[("홈", UP), ("비교표", UP + "curations/"), ("알리 vs 테무 가격 비교", "")],
        eyebrow="ALIEXPRESS vs TEMU · 2026.12.27~29",
        h1="알리 vs 테무 가격·혜택 비교 총정리",
        lead="같은 스펙·용도로 매칭한 <b>60종</b>의 가격을 나란히 놓고, 신규 가입 추천 코드 <b>acd847434</b>와 배송·반품·가격 보호 차이까지 정리했습니다.",
        body=body,
        faqs=faqs,
        ctas=[
            ("../../temu-deals/", "테무 할인·혜택 총정리 보기", "cta-red"),
            ("../../guide/aliexpress-discount-code/", "알리 1월 할인코드·초이스 데이 보기", "cta-line"),
        ],
    )


def build() -> list[str]:
    build_discount_code()
    build_minipc_cost()
    build_tesla_model_y()
    build_gan_charger()
    build_aliexpress_vs_temu()
    return [
        "guide/aliexpress-discount-code/",
        "guide/mini-pc-import-cost/",
        "curations/tesla-model-y-accessories/",
        "curations/gan-charger-65w-100w/",
        "curations/aliexpress-vs-temu-price/",
    ]


if __name__ == "__main__":
    print("\n".join(build()))

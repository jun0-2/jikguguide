#!/usr/bin/env python3
"""핵심 키워드 가이드 5편 생성기 (2027-01-01 신규).

    python3 tools/build_keyword_guides.py

만드는 페이지 (모두 data/products.json · product_overrides.json · product_notes.json · price_history.json
의 실측값만 읽는다 — 지어낸 수치·인증 없음)
  1. /guide/power-bank-guide/                알리 보조배터리 추천 9종 — 2027 기내 반입 100Wh 규정·Wh 계산
  2. /guide/vacuum-cleaner-guide/            알리 무선청소기·로봇청소기 실측 비교 — 흡입력·KC·$150 관부가세
  3. /guide/anc-earphone-headphone-guide/    알리 ANC 무선이어폰·헤드폰 추천 5종 — 5~10만 원대 실측 비교
  4. /guide/desk-setup-keyboard-hub/         2027 데스크셋업 — 기계식 키보드·C타입 허브·휴대용 모니터
  5. /guide/gan-charger-buying-guide/        알리 GaN 멀티충전기 고르는 법 — 65W·100W·140W·240W 체크리스트

빌드 순서: build_guides_visual 다음, build_landings 앞(또는 뒤). build_feed → finalize_output → build_sitemap 뒤에
sitemap_state 해시가 맞도록 finalize_output 다음에 build_sitemap 을 다시 돌린다.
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
from common import (BY_N, CODES, SITE, article_jsonld, crumb, esc, faq_block, foot, head, nav,  # noqa: E402
                    pick_grid, price_line, table, write)
import related  # noqa: E402

TODAY = "2027-01-02"
TODAY_D = date(2027, 1, 2)
TODAY_DOT = "2027.01.02"
UP = "../../"
common.TODAY = TODAY

PRODUCTS_RAW = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))
RATE = float(PRODUCTS_RAW.get("usdKrw") or 1340.71)
OV = json.loads((ROOT / "data" / "product_overrides.json").read_text(encoding="utf-8")).get("items", {})
NT = json.loads((ROOT / "data" / "product_notes.json").read_text(encoding="utf-8")).get("items", {})
PH = json.loads((ROOT / "data" / "price_history.json").read_text(encoding="utf-8")).get("history", {})


# --------------------------------------------------------------------------- 표기 도우미
def P(n: int) -> dict:
    return BY_N[n]


def wn(v: float | int) -> str:
    return f"{int(round(v)):,}원"


def w(n: int) -> str:
    return wn(P(n).get("krw") or 0)


def usd_of(n: int) -> float | None:
    m = re.search(r"\$\s*([\d,]+(?:\.\d+)?)", str(P(n).get("sale") or ""))
    return float(m.group(1).replace(",", "")) if m else None


def usd_txt(n: int) -> str:
    v = usd_of(n)
    return f"${v:,.2f}" if v is not None else ""


def rate_txt(n: int) -> str:
    try:
        rv = float(P(n).get("rating") or 0)
    except (TypeError, ValueError):
        rv = 0.0
    return f"★{rv:.1f}" if rv > 0 else "평점 없음"


def social(n: int) -> str:
    x = P(n)
    parts = [rate_txt(n)]
    if x.get("reviews"):
        parts.append(f"리뷰 {int(x['reviews']):,}")
    if x.get("orders"):
        parts.append(f"{x['orders']} 판매")
    return " · ".join(parts)


def chk(n: int) -> str:
    return str(P(n).get("priceCheckedAt") or "")


def date_span(ids) -> str:
    """제품군의 실측 확인일 범위 — 'YYYY-MM-DD ~ YYYY-MM-DD'(같은 날이면 하루만)."""
    ds = sorted({chk(n) for n in ids if chk(n)})
    if not ds:
        return TODAY
    return ds[0] if ds[0] == ds[-1] else f"{ds[0]} ~ {ds[-1]}"


def plink(n: int, bold: bool = True) -> str:
    x = P(n)
    t = f"#{esc(x['id'])} {esc(x['name'])}"
    return f'<a href="{UP}p/{n}/"><b>{t}</b></a>' if bold else f'<a href="{UP}p/{n}/">{t}</a>'


def josa(word: str, kind: str) -> str:
    """받침 유무에 맞는 조사 — '은/는', '이/가', '을/를', '과/와', '으로/로'."""
    w = (word or "").strip()
    last = w[-1] if w else ""
    if "가" <= last <= "힣":
        has = (ord(last) - 0xAC00) % 28 != 0
    elif last.isdigit():
        has = last in "013678"
    elif last.isalpha() and last.isascii():
        has = last.lower() in "lnm"
    else:
        has = False
    table = {"은": ("은", "는"), "는": ("은", "는"), "이": ("이", "가"), "가": ("이", "가"),
             "을": ("을", "를"), "을": ("을", "를"), "과": ("과", "와"), "와": ("과", "와"),
             "으로": ("으로", "로"), "로": ("으로", "로")}
    a, b = table.get(kind, (kind, kind))
    return a if has else b


def plj(n: int, j: str, bold: bool = True) -> str:
    """제품 링크 + 받침에 맞는 조사."""
    return plink(n, bold) + josa(P(n)["name"], j)


def note(n: int) -> str:
    return str((OV.get(P(n)["id"]) or {}).get("note") or "")


def notes_of(n: int) -> list[dict]:
    return NT.get(P(n)["id"], []) or []


def ntype(n: int, t: str) -> list[dict]:
    return [x for x in notes_of(n) if x.get("type") == t]


def orig_price(n: int) -> int | None:
    m = re.search(r"원가\s*₩([\d,]+)", note(n))
    return int(m.group(1).replace(",", "")) if m else None


def change_pct(n: int) -> str | None:
    m = re.search(r"\(([+\-]?[\d.]+)%", note(n))
    return m.group(1) if m else None


def kc_txt(n: int) -> str:
    """실측 메모·확인 노트에서 KC 인증번호를 뽑는다. 없으면 '미표기'(판매자 미제공) / '실측 기록 없음'."""
    m = re.search(r"KC[^.]*?([A-Z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)+)", note(n))
    if m:
        return f"{m.group(1)} 확인"
    for x in ntype(n, "cert"):
        lab = str(x.get("label") or "")
        if "미제공" in lab or "미표기" in lab:
            return "미표기"
        mm = re.search(r"([A-Z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)+)", str(x.get("detail") or ""))
        if mm:
            return f"{mm.group(1)} 확인"
    return "실측 기록 없음"


def kc_ok(n: int) -> bool:
    return kc_txt(n).endswith("확인")


def _ship(n: int) -> str | None:
    """실측 메모에서 배송 예정일을 뽑는다. 이미 지난 날짜(2027-01-01 이전 종료)면 None."""
    raw = note(n)
    md = chk(n) or TODAY
    m = re.search(r"(?:배송|무료)\s*(\d{1,2})월\s*(\d{1,2})일\s*[-~]\s*(\d{1,2})일", raw)
    if m:
        a = (int(m.group(1)), int(m.group(2)))
        b = (int(m.group(1)), int(m.group(3)))
    else:
        m = re.search(r"(?:배송|무료)\s*(\d{1,2})/(\d{1,2})\s*[-~]\s*(?:(\d{1,2})/)?(\d{1,2})", raw)
        if not m:
            return None
        a = (int(m.group(1)), int(m.group(2)))
        b = (int(m.group(3)) if m.group(3) else int(m.group(1)), int(m.group(4)))
    try:
        base = date(int(md[:4]), int(md[5:7]), int(md[8:10]))
    except ValueError:
        base = TODAY_D
    y = base.year
    try:
        s = date(y, a[0], a[1])
    except ValueError:
        return None
    # 실측일보다 7일 넘게 앞선 날짜면 다음 해(예: 12월 실측에 '1월 4일')로 본다.
    if (base - s).days > 7:
        y += 1
        try:
            s = date(y, a[0], a[1])
        except ValueError:
            return None
    try:
        e = date(y, b[0], b[1])
        if e < s:
            e = date(y + 1, b[0], b[1])
    except ValueError:
        return None
    if e < TODAY_D:
        return None
    return f"{s.month}/{s.day}~{e.month}/{e.day}"


def ship(n: int, default: str = "결제 화면 확인") -> str:
    return _ship(n) or default


def opt_label(n: int) -> str:
    for x in ntype(n, "option"):
        return str(x.get("label") or "")
    return ""


def stock_txt(n: int) -> str:
    for x in ntype(n, "stock"):
        lab = str(x.get("label") or "")
        mm = re.search(r"(\d+)\s*개", lab)
        if "임박" in lab and mm:
            return f"재고 {mm.group(1)}개"
    m = re.search(r"재고수량\s*(\d+)", note(n))
    if m:
        return f"재고 {int(m.group(1)):,}개"
    return ""


def stock_note(n: int) -> str:
    return stock_txt(n) or "결제 화면 확인"


def history_range(n: int) -> tuple[int, int, int, int] | None:
    """(관측 횟수, 최저, 최고, 최근) — 2회 이상 관측된 제품만."""
    h = PH.get(P(n)["id"]) or []
    vals = [int(x.get("krw") or 0) for x in h if x.get("krw")]
    if len(vals) < 2:
        return None
    return len(vals), min(vals), max(vals), vals[-1]


def mah_of(n: int) -> int | None:
    for txt in (P(n).get("name") or "", opt_label(n), note(n)):
        m = re.search(r"(\d{4,6})\s*mAh", txt)
        if m:
            v = int(m.group(1))
            if 1000 <= v <= 100000:
                return v
    return None


def wh_txt(mah: int) -> str:
    return f"{mah * 3.7 / 1000:.1f}Wh".replace(".0Wh", "Wh") if (mah * 37) % 100 == 0 else f"{mah * 3.7 / 1000:.1f}Wh"


# --------------------------------------------------------------------------- 관부가세(참고 계산)
def duty(n: int, tariff: float = 0.08) -> dict:
    """$150 초과 시 관세·부가세 추정 — 과세가격은 물품가격(krw)만 사용(국제운임 제외 보수 계산)."""
    k = int(P(n).get("krw") or 0)
    uv = usd_of(n)
    if uv is None or uv <= 150:
        return {"taxed": False, "usd": uv, "krw": k, "tax": 0, "total": k}
    d = round(k * tariff)
    v = round((k + d) * 0.10)
    return {"taxed": True, "usd": uv, "krw": k, "duty": d, "vat": v, "tax": d + v, "total": k + d + v}


# --------------------------------------------------------------------------- 공통 블록
def sale_codes() -> list[dict]:
    out = []
    for c in CODES:
        if c.get("from") and c["from"] > TODAY:
            continue
        if c.get("until") and c["until"] < TODAY:
            continue
        out.append(c)
    return out


def sale_codes_table() -> str:
    rows = [[f'<code>{esc(c["code"])}</code>', esc(c.get("label") or ""), esc(c.get("until") or "—")] for c in sale_codes()]
    return table(["코드", "혜택 (최소 주문금액)", "만료"], rows)


SALE_INTRO = (
    "<b>2027 새해 세일</b>이 1월 1일 00:00에 시작해 <b>1월 7일 23:59까지</b> 진행 중입니다(알리 코리아 홈·세일 Venue 표기). "
    "공식 할인코드 5종(KRNY40·23·16·09·04)이 지금 적용되고, 결제 창에는 "
    "<b>네이버페이 10만원 이상 결제 7,000원 즉시 할인</b>(1/1 00:00~1/7 23:59, 선착순 한정수량·ID당 금액대별 1회)이 함께 있습니다. "
    "할인코드는 결제 화면의 <b>코드 입력</b>에 직접 넣으며, 최소 주문금액은 세금·배송비를 뺀 <b>상품 금액</b> 기준입니다."
)


def sale_section(num: int, tips_html: str) -> str:
    return f"""      <h2>{num}. 2027 새해 세일(1/1~1/7) 할인코드·네이버페이로 더 내는 법</h2>
      <p>{SALE_INTRO}</p>
      {sale_codes_table()}
      {tips_html}
      <p class="table-note">코드는 선착순·한정 수량이라 소진되면 결제창에서 적용되지 않을 수 있습니다. 웹사이트 배너에는 KRNY40·23·16이 표시되고, KRNY09·04는 세일 페이지 공지 기준입니다. 쿠폰·코드·코인·카드 할인을 겹치는 순서는 <a href="{UP}guide/aliexpress-coupon-stack/">알리 최저가 구매법 — 쿠폰 중복 적용 순서</a>에서 확인하세요.</p>"""


def link_grid(cards: list[tuple[str, str, str]]) -> str:
    items = []
    for href, title, sub in cards:
        items.append(
            f'    <a class="link-card" href="{esc(href)}">'
            f'<span class="link-txt"><b>{esc(title)}</b></span>'
            f'<span class="link-go">보기</span></a>'
        )
    return '<div class="tool-grid" style="margin:12px 0;">\n' + "\n".join(items) + "\n  </div>"


def cta_row(buttons: list[tuple[str, str, str]]) -> str:
    btn = "".join(f'<a class="cta {cls}" href="{esc(href)}">{esc(label)}</a>' for href, label, cls in buttons)
    return f'<div class="cta-row">\n      {btn}\n    </div>'


DISCLOSURE = "이 글의 링크를 통해 구매하시면 제휴 수수료를 받습니다."


def disclosure_html() -> str:
    return (f'      <p class="doc-sub" style="margin:-4px 0 16px;">{esc(DISCLOSURE)} '
            "가격은 직구가이드가 알리익스프레스 판매 페이지에서 확인한 날짜와 함께 표기했고, 옵션·세일·환율에 따라 결제 금액은 달라질 수 있습니다.</p>")


def render_guide(*, slug: str, title: str, desc: str, keywords: str, headline: str, section: str,
                 crumb_label: str, eyebrow: str, h1: str, lead: str, body: str,
                 faqs: list[tuple[str, str]], ctas: list[tuple[str, str, str]]) -> None:
    url = f"{SITE}/guide/{slug}/"
    ld = article_jsonld(
        page_url=url, headline=headline, desc=desc, section=section, faqs=faqs,
        breadcrumbs=[("직구가이드", "/"), ("직구 초보 가이드", "/guide/"), (crumb_label, "")],
    )
    entry = related.PAGES.get(f"/guide/{slug}/") or {}
    if entry.get("stem"):
        ld["@graph"][0]["image"] = f"{SITE}/assets/editorial/{entry['stem']}.webp"
    page = f"""{head(
        title=title, desc=desc, canonical=url, up=UP, keywords=keywords, extra_jsonld=ld, published=TODAY,
    )}{nav(UP, "guide", crumb_label)}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", UP), ("가이드", UP + "guide/"), (crumb_label, "")])}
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
    write(f"guide/{slug}/index.html", page)
    related.apply_visuals_to_file(ROOT / "guide" / slug / "index.html")


# =========================================================================== 1. 보조배터리
PB_IDS = [79, 165, 325, 320, 399, 400, 86, 94, 166]
PB_MAH = {79: 20000, 165: 10000, 325: 10000, 320: 20000, 399: 25000, 400: 25000, 94: 60000, 166: 10000}
PB_WH = {
    79: ("20000mAh", "74Wh"),
    165: ("10000mAh", "37Wh"),
    325: ("10000mAh", "37Wh"),
    320: ("20000mAh (기본)", "74Wh"),
    399: ("25000mAh", "92.5Wh"),
    400: ("25000mAh", "92.5Wh"),
    86: ("25001~29999mAh", "92.5~111Wh"),
    94: ("60000mAh", "222Wh"),
    166: ("10000mAh", "37Wh"),
}
PB_SPEC = {
    79: "45W · 내장 USB-C 케이블",
    165: "55W · 충전 정보 표시 화면",
    325: "45W · 케이블 내장",
    320: "140W PD (25000mAh 옵션은 별도 선택)",
    399: "140W PD 3.1 · 내장 케이블 · 디스플레이",
    400: "총출력 165W · 단일 포트 최대 140W(PD 3.1 EPR)",
    86: "총출력 300W · 단일 포트 출력은 옵션 확인",
    94: "대용량 · 캠핑·차박용",
    166: "충전기 일체형(3in1) · US 플러그 기본",
}
PB_WARN = {
    79: "옵션 'Gray 3C Version(중국 3C 인증 표기 버전)' · KC 미제공",
    165: "옵션 'CCC Version / 10000mAh' · KC 실측 기록 없음",
    325: "원가 86,711원 → 18,511원 할인",
    320: "기본 옵션 20000mAh — 25000mAh는 별도 옵션",
    399: "배송 1/5~14(늦음) · KC 미제공",
    400: "재고 2개 · KC 미표기 · 배송 1/3~11",
    86: "한국 발송 · KC YU10803-25001 · $150 초과",
    94: "222Wh — 기내 반입 불가",
    166: "기본 옵션 '3in1 Power Bank US' — US 플러그",
}


def build_power_bank() -> None:
    slug = "power-bank-guide"
    rows = []
    for n in PB_IDS:
        mah, wh = PB_WH[n]
        u = usd_txt(n)
        rows.append([
            plink(n),
            f"{esc(mah)}<br><b>{esc(wh)}</b>",
            esc(PB_SPEC[n]),
            esc(kc_txt(n)),
            f"<b>{w(n)}</b><br><span style=\"font-size:12px;color:var(--muted);\">{u} · 확인 {esc(chk(n))}</span>",
            social(n),
            esc(PB_WARN[n]),
        ])

    wh_rows = [
        ["5,000mAh", "18.5Wh", "가능 — 1인당 2개까지"],
        ["10,000mAh", "37Wh", "가능 — 1인당 2개까지"],
        ["20,000mAh", "74Wh", "가능 — 1인당 2개까지 (여행용 표준)"],
        ["25,000mAh", "92.5Wh", "가능 — 1인당 2개까지"],
        ["27,000mAh", "99.9Wh", "경계선 — 100Wh 이하로 인정되는 마지막 구간"],
        ["30,000mAh", "111Wh", "<b>불가</b> — 100Wh 초과"],
        ["43,000mAh", "159.1Wh", "<b>불가</b> — 100Wh 초과"],
        ["50,000mAh", "185Wh", "<b>불가</b> — 160Wh 초과"],
        ["60,000mAh", "222Wh", "<b>불가</b> — 160Wh 초과"],
    ]

    rule_rows = [
        ["<b>2027-01-01 ~ 지금</b>", "100Wh 이하 1인당 최대 2개 · <b>100Wh 초과는 기내 반입 금지</b>(항공사 승인 예외 폐지)",
         "IATA 위험물 운송 규정(DGR) 제68판 1/1 발효 — 대한항공·제주항공·트리니티항공·에어프레미아 등 국내 항공사 1/1 적용"],
        ["2026-04-20 ~ 2026-12-31", "1인당 2개 · 개당 160Wh 이하(100~160Wh는 항공사 승인 시 2개) · 160Wh 초과 불가 · 기내 사용·충전 금지",
         "국토교통부 — ICAO 국제기준 반영(2026-04-08 발표)"],
        ["2025-03-01 ~ 2026-04-19", "100Wh 이하 최대 5개 · 100~160Wh 승인 2개 · 160Wh 초과 불가 · 선반 보관 금지",
         "국토교통부 표준안(2025-02-13 발표, 2025-09-01 보완)"],
        ["<b>기간 공통</b>", "위탁수하물 반입 금지 · 기내 선반 보관 금지 · 기내 충전·사용 금지 · 단자 절연테이프·보호캡·보호 파우치·지퍼백으로 단락 방지 조치",
         "국토교통부·국적 항공사 안내"],
    ]

    d86 = duty(86)
    hi = orig_price(86)
    h86 = history_range(86)

    body = f"""      <div class="callout"><b>한 줄 답 (30초 결론)</b> — 폰을 두세 번 충전하고 가격이 중요하면 <b>{plink(79)}</b>({w(79)}, 20000mAh 74Wh → 기내 반입 가능), 노트북까지 140W면 <b>{plink(320)}</b>({w(320)}, KC {esc(kc_txt(320).replace(' 확인', ''))}), 가볍게 쓰려면 <b>{plink(325)}</b>({w(325)}, 10000mAh 37Wh), 최고 출력이 필요하면 <b>{plink(86)}</b>({w(86)}, KC {esc(kc_txt(86).replace(' 확인', ''))})입니다.</div>
{disclosure_html()}
      <p><b>핵심 요약</b> — 2027년 1월 1일부터 <b>100Wh를 넘는 보조배터리는 기내에 반입할 수 없습니다</b>. 그동안 항공사 승인을 받으면 100~160Wh(3.7V 기준 약 3만~4만3,000mAh) 제품을 2개까지 들고 탈 수 있었지만, 올해부터 IATA 위험물 운송 규정(DGR) 제68판이 시행되며 그 예외가 폐지됐습니다. 기내 반입이 확실한 기준은 <b>100Wh 이하 · 1인당 2개</b>(3.7V 기준 약 27,000mAh)입니다. 직구가이드가 알리 판매 페이지에서 확인한 보조배터리 <b>9종</b>({date_span(PB_IDS)} 실측, <b>{w(94)}~{w(86)}</b>)을 용량·Wh·KC을 용량·Wh·KC 인증·실측가로 비교했습니다.</p>

      <h2>1. 30초 결론 — 상황별로 뭘 사야 하나</h2>
      <ul>
        <li><b>휴대폰 2~3번, 가격 우선</b> — {plink(79)} {w(79)} · 20000mAh(74Wh) · 옵션 Gray 3C Version · 무료배송 · {social(79)}. 100Wh의 4분의 3 수준이라 기내 반입에 여유가 있습니다.</li>
        <li><b>노트북까지 140W로 채우기</b> — {plink(320)} {w(320)} · KC {esc(kc_txt(320).replace(' 확인', ''))} · {social(320)}. 단 <b>기본 선택 옵션이 20000mAh</b>라, 상품명의 25000mAh(92.5Wh)를 받으려면 옵션을 25000mAh로 바꿔야 합니다.</li>
        <li><b>한 손 크기 10000mAh</b> — {plink(325)} {w(325)} · 45W · 케이블 내장 · {social(325)}.</li>
        <li><b>충전 정보를 화면으로 보고 싶다</b> — {plink(165)} {w(165)} · 55W · 10000mAh(37Wh) · 옵션 CCC Version · {social(165)}.</li>
        <li><b>여행 없이 캠핑·차박 대용량</b> — {plink(94)} {w(94)} · 60000mAh(222Wh)는 <b>기내 반입 불가</b>, 집·차량·캠핑용입니다.</li>
      </ul>

      <h2>2. 2027년 보조배터리 기내 반입 규정 — 1월 1일부터 달라진 것</h2>
      {table(["시기", "기준", "근거"], rule_rows)}
      <p>정리하면 지금 비행기에 들고 탈 수 있는 건 <b>100Wh 이하 보조배터리 1인당 2개</b>까지입니다. 개수와 상관없이 <b>위탁수하물에는 넣을 수 없고</b>, <b>머리 위 선반 보관과 기내에서의 충전·사용도 금지</b>됩니다. 단자에 절연테이프를 붙이거나 단자 보호캡·보호용 파우치·지퍼백(1개씩 분리)으로 단락을 막아야 하고, 몸에 지니거나 좌석 앞 주머니에 두어야 합니다. 국내 항공사는 1월 1일부터 100Wh 초과 제품을 승인 여부와 관계없이 받지 않으므로, <b>연말에 승인을 받아 대용량 제품을 들고 나갔더라도 귀국편에서 막힐 수 있습니다</b>.</p>

      <h2>3. mAh → Wh 계산표 — 내 보조배터리가 반입 가능한지 3초에 확인</h2>
      <div class="num-box">
        <b>Wh = mAh × 전압(V) ÷ 1000</b><br>
        예) 20,000mAh × 3.7V ÷ 1000 = <b>74Wh</b> (100Wh 이하 → 기내 반입 가능)<br>
        예) 30,000mAh × 3.7V ÷ 1000 = <b>111Wh</b> (100Wh 초과 → 기내 반입 불가)
      </div>
      {table(["표기 용량", "Wh (3.7V 기준)", "2027년 1월 1일 이후"], wh_rows, num_cols=(1,))}
      <p class="table-note">보조배터리 셀의 표준 전압은 3.7V입니다. 5V로 계산해 20,000mAh를 100Wh라고 착각하기 쉬운데, <b>본체에 인쇄된 Wh 값을 우선</b>하고 없을 때만 mAh × 3.7 ÷ 1000으로 계산하세요. 공항 카운터에서는 mAh가 아니라 Wh를 봅니다.</p>

      <h2>4. 알리 보조배터리 9종 실측 비교 ({date_span(PB_IDS)})</h2>
      {table(["제품", "용량 · Wh(3.7V)", "출력 · 구성", "KC 인증 표기", "실측가 · 확인일", "평점 · 리뷰 · 판매", "확인 포인트"], rows)}
      <p class="table-note">실측가는 알리익스프레스 판매 페이지에서 확인한 표시가(원화 환산, 환율 {RATE:,.2f}원/USD)이고, 제품별 확인일은 각 행에 적었습니다. KC 인증 표기는 판매 페이지에 인쇄된 인증번호를 그대로 옮겼으며, &lsquo;미표기&rsquo;는 판매자가 인증정보를 제공하지 않은 경우, &lsquo;실측 기록 없음&rsquo;은 확인 시점에 인증정보를 확인하지 못한 경우입니다. 평점·리뷰·판매는 알리 집계값으로 유사상품이 합산될 수 있습니다.</p>

      <h2>5. 사기 전 꼭 거를 함정 5가지</h2>
      <ol>
        <li><b>100Wh 경계 — 표기 mAh만 믿지 마세요</b> — {plj(86,'은')} 옵션 표기가 &lsquo;25001mAh~29999mAh&rsquo;입니다. 3.7V로 계산하면 <b>92.5~111Wh</b>로 100Wh를 넘을 수도 있어, 본체에 인쇄된 Wh를 확인해야 합니다. {plink(320)}도 상품명은 25000mAh지만 <b>기본 선택 옵션은 20000mAh(74Wh)</b>이고 25000mAh(92.5Wh)는 별도 옵션입니다.</li>
        <li><b>60000mAh는 비행기에 못 탑니다</b> — {plink(94)} {w(94)}은 3.7V 기준 <b>222Wh</b>로 160Wh를 한참 넘습니다. 캠핑·차박·정전 대비용으로만 보고, 여행용으로는 20000mAh 이하를 고르세요.</li>
        <li><b>KC 인증은 제품마다 다릅니다</b> — 9종 중 KC 인증번호가 확인된 제품은 {plink(86)}(전기용품 안전확인 {esc(kc_txt(86).replace(' 확인', ''))}, 한국 발송)·{plink(320)}({esc(kc_txt(320).replace(' 확인', ''))}) 두 종입니다. {plj(79,'은')} 판매자 KC 인증정보 <b>미제공</b>으로 표기돼 있습니다. 리튬이온 배터리를 내장한 제품이라 인증번호·A/S·반품 조건을 먼저 확인하고, 표기가 없으면 판매자에게 문의하세요.</li>
        <li><b>충전기 일체형은 플러그를 봅니다</b> — {plink(166)} {w(166)}은 기본 옵션이 &lsquo;3in1 Power Bank US&rsquo;로 <b>US 플러그</b>입니다. 한국 콘센트에 꽂으려면 변환 어댑터가 필요하니 KR·EU 옵션이 있는지 결제 화면에서 확인하세요.</li>
        <li><b>$150을 넘으면 관세 8% + 부가세 10%</b> — 9종 중 $150을 넘는 것은 {plink(86)}({usd_txt(86)})뿐입니다. 일반 가전 8% 기준으로 계산하면 관세 약 {wn(d86['duty'])} + 부가세 약 {wn(d86['vat'])} = <b>약 {wn(d86['tax'])}</b>이 더해져 실구매가 <b>약 {wn(d86['total'])}</b> 수준입니다(환율 {RATE:,.2f}원, 국제운임 제외 보수 계산 — 품목분류·통관 환율·운임에 따라 달라지므로 <a href="{UP}calculator/">관부가세 계산기</a>로 확인). 나머지 8종은 $150 이하로 면세 범위입니다.</li>
      </ol>
      <p>가격 변동도 함께 보세요. {plj(86,'은')} 12월 18일·21일 실측 <b>{wn(h86[1]) if h86 else '—'}</b>에서 1월 1일 <b>{w(86)}</b>으로 올라({esc(change_pct(86) or '')}%) 지금이 관측 구간의 위쪽입니다. 세일 종료·정가 복귀인지 확인하고 급하지 않으면 가격을 지켜보세요. {plj(79,'은')} 12월 18일·21일 57,800원 → 1월 1일 {w(79)}으로 내려왔습니다.</p>

{sale_section(6, f'''      <ul>
        <li><b>₩50,000 이상 KRNY04(₩6,000 할인)</b> — {plink(79)} {w(79)}, {plink(165)} {w(165)}처럼 5만 원을 조금 넘는 제품에 바로 붙습니다.</li>
        <li><b>₩100,000 이상 KRNY09(₩11,500 할인)</b> — {plink(79)} + {plink(320)} 합계 {wn((P(79).get('krw') or 0) + (P(320).get('krw') or 0))}처럼 두 개를 함께 담을 때 유리합니다(코드는 1개만 적용).</li>
        <li><b>네이버페이 10만 원 이상 결제 7,000원 즉시 할인</b> — 코드 할인 뒤 결제 금액이 10만 원 이상이면 결제 수단을 네이버페이로 고를 때 한 번 더 할인됩니다(선착순).</li>
      </ul>''')}

      <h2>7. 구매 전 체크리스트 6</h2>
      <ol>
        <li><b>본체 표기 Wh</b> — mAh × 3.7 ÷ 1000이 100Wh 이하인지. 27,000mAh를 넘으면 2027년부터 기내 반입이 안 됩니다.</li>
        <li><b>비행기에서 쓸 거면</b> — 1인당 2개, 위탁 불가, 선반 보관·기내 충전 금지, 단자 절연테이프 등 단락 방지 조치.</li>
        <li><b>노트북 충전이면 출력</b> — 45W·65W·140W·300W 중 내 기기가 받는 W를 확인하고, 100W 이상은 5A E-Marker 케이블이 필요합니다 → <a href="{UP}charger-match/">충전기·케이블 조합기</a>.</li>
        <li><b>기본 옵션</b> — 용량({plj(320,'은')} 기본 20000mAh), 색상, 플러그({plj(166,'은')} US)를 결제 화면에서 확인.</li>
        <li><b>KC 인증번호·재고</b> — {plj(400,'은')} 재고 2개, {plj(86,'은')} 재고 84개로 확인됐습니다. 표기가 없으면 판매자 문의.</li>
        <li><b>$150 초과 시 세금</b> — <a href="{UP}calculator/">관부가세 계산기</a>로 예상 세액을 먼저 확인.</li>
      </ol>

      <h2>8. 이 가이드에서 비교한 보조배터리</h2>
      {pick_grid([79, 165, 320, 86], UP, {79: "20000mAh 74Wh · 기내 반입 가능", 165: "10000mAh 37Wh · 55W", 320: "140W · 기본 옵션 20000mAh 주의", 86: "KC YU10803-25001 · $150 초과"})}

      {link_grid([
        (f"{UP}calculator/", "관부가세 계산기", ""),
        (f"{UP}guide/aliexpress-discount-code/", "2027년 1월 알리 할인코드·초이스 데이 총정리", ""),
        (f"{UP}guide/gan-charger-buying-guide/", "알리 GaN 충전기 고르는 법 — 65W·100W·140W·240W", ""),
        (f"{UP}charger-match/", "충전기·케이블 W수 조합기", ""),
        (f"{UP}guide/electronics-import/", "전자기기 직구 전 필수 확인 (전파인증 1대 면제)", ""),
      ])}"""

    faqs = [
        ("20000mAh 보조배터리는 기내에 반입할 수 있나요?",
         "네. 20,000mAh × 3.7V ÷ 1000 = 74Wh로 100Wh 이하입니다. 2027년 1월 1일부터 100Wh 이하 보조배터리는 1인당 최대 2개까지 기내 반입이 허용됩니다. 위탁수하물 반입, 기내 선반 보관, 기내에서의 충전·사용은 금지되고, 단자 절연테이프·보호캡·보호 파우치나 지퍼백으로 단락 방지 조치를 해야 합니다."),
        ("3만 mAh 보조배터리는 기내 반입이 되나요?",
         "안 됩니다. 30,000mAh는 3.7V 기준 111Wh로 100Wh를 넘습니다. 2026년까지는 100~160Wh 제품을 항공사 승인을 받아 2개까지 들고 탈 수 있었지만, 2027년 1월 1일부터 IATA 위험물 운송 규정(DGR) 제68판이 시행되며 승인 예외가 폐지돼 국내 항공사들은 100Wh 초과 보조배터리를 받지 않습니다. 출국 때 승인을 받아 갔더라도 귀국편에서 막힐 수 있습니다."),
        ("알리 보조배터리 KC 인증은 믿을 수 있나요?",
         "실측 9종 중 KC 인증번호가 확인된 제품은 #086 앤커 프라임 300W(전기용품 안전확인 YU10803-25001)와 #320 유그린 140W 보조배터리(XU103227-24002) 두 종입니다. #079 벤션 45W 보조배터리는 판매자 KC 인증정보 미제공으로 표기돼 있었습니다. KC 인증번호가 보이지 않으면 A/S·반품 조건과 리뷰 수를 확인하고 판매자에게 인증번호를 문의하세요."),
        ("알리 보조배터리도 관부가세가 붙나요?",
         "물품가격이 $150 이하(미국발 특송 $200 이하)면 면세입니다. 실측 9종 중 $150을 넘는 제품은 #086 앤커 프라임 300W($222.93)로, 일반 가전 8% 기준 관세 약 23,911원과 부가세 10% 약 32,280원을 더한 약 56,191원이 붙어 실구매가 약 355,081원 수준이 됩니다. 한도를 1달러라도 넘으면 초과분이 아니라 과세가격 전체에 세금이 붙습니다."),
        ("알리 보조배터리를 살 때 가장 먼저 볼 것은 무엇인가요?",
         "비행기에 들고 탈 계획이 있다면 본체에 인쇄된 Wh(또는 mAh × 3.7 ÷ 1000)가 100Wh 이하인지부터 확인하세요. 그다음 충전할 기기의 최대 입력(W), 기본 선택 옵션(용량·색상·플러그), KC 인증번호, $150 면세 한도 순서로 보면 됩니다."),
    ]

    render_guide(
        slug=slug,
        title="알리 보조배터리 추천 9종 (2027) — 20000mAh 기내 반입 Wh 계산·45W~300W 실측가 비교 | 직구가이드",
        desc=f"2027년 1월 1일부터 100Wh를 넘는 보조배터리는 기내 반입이 금지됩니다. 알리 보조배터리 9종을 {date_span(PB_IDS).replace(' ~ ', '~')} 실측가로 비교하고, mAh×3.7V÷1000 Wh 계산표(20000mAh=74Wh·30000mAh=111Wh), 100Wh 이하 2개·위탁 불가·기내 충전 금지·단락 방지 조치, KC 인증번호와 $150 관부가세까지 정리했습니다.",
        keywords="알리 보조배터리 추천, 20000mAh 보조배터리 기내 반입, 보조배터리 100Wh 계산, 보조배터리 기내 반입 2개, 보조배터리 기내 반입 금지 2027, 벤션 45W 보조배터리, 앤커 프라임 300W, 유그린 보조배터리, 보조배터리 KC 인증",
        headline="2027 알리 보조배터리 추천 9종 — 20000mAh 기내 반입 Wh 계산·45W~300W 실측가 비교",
        section="가이드",
        crumb_label="알리 보조배터리 추천·기내 반입 규정",
        eyebrow=f"보조배터리 직구 · {TODAY_DOT} 기준",
        h1="2027 알리 보조배터리 추천 — 20000mAh 기내 반입 계산과 45W~300W 실측 비교",
        lead="2027년 1월 1일부터 <b>100Wh를 넘는 보조배터리는 기내 반입이 금지</b>됩니다(항공사 승인 예외 폐지). 알리 보조배터리 <b>9종</b>을 실측가로 비교하고 <b>mAh→Wh 계산</b>, <b>KC 인증·$150 관부가세</b> 함정을 정리했습니다.",
        body=body,
        faqs=faqs,
        ctas=[
            (f"{UP}calculator/", "관부가세 계산하기", "cta-red"),
            (f"{UP}guide/aliexpress-discount-code/", "2027 새해 세일 코드 5종 보기", "cta-line"),
        ],
    )


# =========================================================================== 2. 무선청소기·로봇청소기
VC_IDS = [56, 57, 58, 183, 204, 380, 193]
VC_SPEC = {
    56: "31,000Pa · 2.5L 자동 먼지비움 스테이션 · 110° 그린라이트 헤드",
    57: "벤딩 파이프(중간이 꺾이는 구조)",
    58: "6,500Pa · 자동 먼지비움 스테이션 · 듀얼 라이다 SLAM · 물걸레 3단계 · 다층 지도",
    183: "침구 청소기(이불·매트리스용)",
    204: "가정용 고압 스팀청소기",
    380: "4-in-1 차량용(흡입·송풍·에어펌프·공기주입)",
    193: "차량용 무선 청소기",
}
VC_PLUG = {
    56: "EU 플러그 기본",
    57: "EU 플러그 기본",
    58: "220V-240V 옵션",
    183: "—",
    204: "EU 플러그",
    380: "—",
    193: "—",
}
VC_KIND = {
    56: "무선 스틱",
    57: "무선 스틱",
    58: "로봇청소기",
    183: "침구 청소기",
    204: "스팀 청소기",
    380: "차량용 핸디",
    193: "차량용 핸디",
}
VC_WARN = {
    56: "상품 소개에 KC 인증 문구가 있으나 실측 메모에 인증번호 없음",
    57: "상품 이미지에 타사 로고가 있어 이 가이드에서는 사진을 싣지 않음",
    58: "KC 미표기",
    183: "—",
    204: "KC 미표기",
    380: "KC 미표기 · 배터리 내장",
    193: "재고 10개 · 판매 42건",
}


def _duty_cell(n: int) -> str:
    d = duty(n)
    if not d["taxed"]:
        return f'<b style="color:#047857;">면세</b><br><span style="font-size:12px;color:var(--muted);">{usd_txt(n)} (≤ $150)</span>'
    return (f'<b>과세</b> · 세금 약 {wn(d["tax"])}<br>'
            f'<span style="font-size:12px;color:var(--muted);">{usd_txt(n)} · 관세 {wn(d["duty"])} + 부가세 {wn(d["vat"])}</span>')


def build_vacuum() -> None:
    slug = "vacuum-cleaner-guide"
    rows = []
    for n in VC_IDS:
        rows.append([
            f'{plink(n)}<br><span style="font-size:12px;color:var(--muted);">{esc(VC_KIND[n])}</span>',
            esc(VC_SPEC[n]),
            f'{esc(VC_PLUG[n])}<br><span style="font-size:12px;color:var(--muted);">KC {esc(kc_txt(n))}</span>',
            f'<b>{w(n)}</b><br><span style="font-size:12px;color:var(--muted);">{usd_txt(n)} · 확인 {esc(chk(n))}</span>',
            social(n),
            _duty_cell(n),
            esc(VC_WARN[n]),
        ])

    d_rows = []
    for n in VC_IDS:
        d = duty(n)
        d_rows.append([
            plink(n), usd_txt(n), f'{w(n)}',
            "면세" if not d["taxed"] else "과세",
            "—" if not d["taxed"] else wn(d["duty"]),
            "—" if not d["taxed"] else wn(d["vat"]),
            "0원" if not d["taxed"] else f'<b>{wn(d["tax"])}</b>',
            f'<b>{wn(d["total"])}</b>',
        ])

    d56, d58, d57 = duty(56), duty(58), duty(57)

    body = f"""      <div class="callout"><b>한 줄 답 (30초 결론)</b> — 가성비 무선 스틱은 <b>{plink(57)}</b>({w(57)}, {usd_txt(57)}로 <b>$150 이하 면세</b>), 넓은 집에서 자동 먼지비움이 필요하면 <b>{plink(56)}</b>({w(56)}, 31,000Pa·2.5L 스테이션, 관부가세 약 {wn(d56['tax'])} 별도), 로봇청소기는 <b>{plink(58)}</b>({w(58)}, 6,500Pa·자동 먼지비움, 관부가세 약 {wn(d58['tax'])} 별도), 침구는 <b>{plink(183)}</b>({w(183)}), 차량용은 <b>{plink(380)}</b>({w(380)})입니다.</div>
{disclosure_html()}
      <p><b>핵심 요약</b> — 알리에서 살 수 있는 청소기는 <b>무선 스틱 · 로봇청소기 · 침구 청소기 · 스팀 청소기 · 차량용 핸디</b>로 나뉩니다. 직구가이드가 2026-12-22~12-31에 실측한 <b>7종</b>(<b>{w(204)}~{w(56)}</b>)을 비교해 보면, <b>$150 면세 한도</b>를 넘는 제품은 <b>2종</b>(#056 유원트 V600 {usd_txt(56)}·#058 ABIR K30 {usd_txt(58)})뿐이고, 이 둘은 청소기 <b>관세 8%</b>와 부가세 10%가 함께 붙습니다. 나머지 5종은 $150 이하로 면세 범위입니다. KC 인증번호가 확인된 제품은 이번 실측 7종에 없었고, 배터리를 내장한 제품이 대부분이라 <b>KC 표기·A/S·소모품</b>을 먼저 확인해야 합니다.</p>

      <h2>1. 30초 결론 — 집 구조와 예산에 따른 선택</h2>
      <ul>
        <li><b>원룸·오피스텔, 예산 우선</b> — {plink(57)} {w(57)}({usd_txt(57)}). $150 이하라 <b>관부가세 0원</b>이고 <b>EU 플러그</b>는 한국 콘센트(C·F형)와 같은 규격이라 변환 어댑터 없이 꽂을 수 있습니다. {social(57)}.</li>
        <li><b>넓은 집 + 자동 먼지비움 스테이션</b> — {plink(56)} {w(56)}({usd_txt(56)}). 31,000Pa(상품 표기)와 2.5L 자동 먼지비움 스테이션, 110° 그린라이트 헤드. {social(56)}. $150을 넘어 <b>관부가세 약 {wn(d56['tax'])}</b>이 따로 붙습니다.</li>
        <li><b>로봇청소기</b> — {plink(58)} {w(58)}({usd_txt(58)}). 6,500Pa·자동 먼지비움 스테이션·듀얼 라이다 SLAM·물걸레 3단계·다층 지도(상품 표기). {social(58)}. 관부가세 약 {wn(d58['tax'])} 별도.</li>
        <li><b>이불·침구·소파</b> — {plink(183)} {w(183)}. Uwant 공식 라인의 침구 청소기, {social(183)}, 면세.</li>
        <li><b>차량용</b> — {plink(380)} {w(380)}(4-in-1, {social(380)} · KC 미표기) 또는 {plink(193)} {w(193)}(재고 10개 · 판매 42건). 둘 다 $150 이하 면세.</li>
        <li><b>물청소·찌든 때</b> — {plink(204)} {w(204)}. 고압 스팀청소기, {social(204)}, KC 미표기.</li>
      </ul>

      <h2>2. $150 면세 한도 — 청소기는 관세 8% 품목입니다</h2>
      <p>관부가세 계산은 <b>과세가격 × 관세율</b>로 관세를 먼저 구하고, <b>(과세가격 + 관세) × 10%</b>로 부가세를 더합니다. 과세가격은 물품가격에 국제운임·보험료를 더한 금액인데, 아래 표는 <b>물품가격(원화 환산)만</b>으로 계산한 보수적인 추정입니다. 청소기는 직구가이드 <a href="{UP}guide/customs-duty/">관부가세 가이드</a>의 품목별 세율표에서 <b>일반 가전(8%)</b>에 들어가는 품목입니다.</p>
      <div class="num-box">
        과세가격 = 물품가격 + 국제운임 + 보험료<br>
        관세 = 과세가격 × 8% (청소기·일반 가전)<br>
        부가세 = (과세가격 + 관세) × 10%<br>
        <b>총 세액 = 관세 + 부가세</b> · 물품가격이 $150을 넘으면 <b>전체 금액</b>에 붙습니다
      </div>
      {table(["제품", "표시가(USD)", "물품가격(원)", "면세/과세", "관세 8%", "부가세 10%", "총 세액", "관부가세 포함 추정가"], d_rows, num_cols=(2, 4, 5, 6, 7))}
      <p class="table-note">환율 {RATE:,.2f}원/USD(2026-12-16 기준 고정 환율)로 환산한 참고 금액입니다. 실제 세액은 통관 시점 관세청 고시환율, HS코드 품목분류, 국제운임·보험료 가산, 간이세율 적용 여부에 따라 달라집니다. 정확한 예상 세액은 <a href="{UP}calculator/">관부가세 계산기</a>에서 확인하세요.</p>

      <h2>3. 알리 청소기 7종 실측 비교 (2026-12-22 ~ 12-31)</h2>
      {table(["제품 · 종류", "흡입력 · 구성 (상품 표기)", "플러그 · KC", "실측가 · 확인일", "평점 · 리뷰 · 판매", "$150 · 관부가세", "확인 포인트"], rows)}
      <p class="table-note">흡입력(Pa)·먼지비움 스테이션 용량 같은 구성 수치는 판매자 상품 표기이며, 실측가는 알리 판매 페이지에서 확인한 표시가입니다. 평점·리뷰·판매는 알리 집계값으로 유사상품이 합산될 수 있습니다.</p>

      <h2>4. 사기 전 꼭 거를 함정 5가지</h2>
      <ol>
        <li><b>$150 경계선에서 세금이 확 붙습니다</b> — {plink(57)}({usd_txt(57)})는 <b>면세</b>지만, {plink(58)}({usd_txt(58)})는 면세 한도를 조금 넘어 <b>관부가세 약 {wn(d58['tax'])}</b>이 붙습니다. {plink(56)}({usd_txt(56)})는 약 {wn(d56['tax'])}입니다. $150을 조금 넘는 제품은 할인코드·쿠폰 적용 후 <b>실제 결제 금액</b>과 통관 환율에 따라 과세 여부가 달라질 수 있어, 결제 화면 금액을 <a href="{UP}calculator/">계산기</a>에 넣어 다시 확인하세요.</li>
        <li><b>KC 인증 — 배터리 내장 제품은 표기가 거의 없습니다</b> — 실측 7종 중 KC 인증번호가 확인된 제품은 <b>없었습니다</b>. {plink(58)}·{plink(204)}·{plj(380,'은')} 판매자가 KC 인증정보를 제공하지 않았고(&lsquo;미표기&rsquo;), {plj(56,'은')} 상품 소개 문구에 KC 인증 언급이 있으나 12-31 실측 메모에서 인증번호가 확인되지 않았습니다. 무선청소기·로봇청소기·차량용 청소기는 모두 리튬이온 배터리를 내장하므로, 구매 전 판매자에게 인증번호·A/S 기간·배터리 교체 방법을 문의하세요.</li>
        <li><b>플러그 — EU(C·F형)는 돼지코가 필요 없습니다</b> — {plink(56)}·{plj(57,'은')} 기본 옵션이 <b>220V-240V EU 플러그</b>, {plink(204)}도 EU 플러그입니다. EU(C·F형) 플러그는 한국 콘센트(C·F형)와 같은 규격이라 <b>변환 어댑터 없이 바로 꽂힙니다</b>. 다만 스팀청소기처럼 접지가 필요한 제품은 구성품의 접지 여부를 확인하고, {plj(58,'은')} 옵션이 &lsquo;220V-240V&rsquo;로 표기돼 있어 110V 전용 부품이 없는지 확인하세요.</li>
        <li><b>소모품·배터리·A/S</b> — 자동 먼지비움 스테이션({plink(56)} 2.5L, {plink(58)})는 <b>먼지봉투·필터 같은 소모품</b>이 들어가는 모델이 있습니다. 구성품에 먼지봉투·여분 필터·물걸레 패드가 포함인지, 별도 판매 옵션이 있는지 결제 화면에서 확인하세요. 배터리 일체형은 수명이 다하면 교체가 어렵기 때문에 A/S와 반품 조건이 중요합니다.</li>
        <li><b>배송일·재고·상품 이미지</b> — 실측 기준 {plink(56)}·{plj(57,'는')} {ship(56)} 배송, {plj(58,'은')} {ship(58)} 배송으로 확인됐습니다(확인일 {chk(56)}). 배송일은 세일·물량에 따라 밀릴 수 있어 결제 화면의 예정일을 보세요. 또 {plj(57,'은')} 상품 이미지에 <b>타사 로고</b>가 찍혀 있어 이 가이드에는 사진을 싣지 않았습니다 — 받는 제품과 이미지가 다를 수 있으니 도착 후 구성·로고를 확인하세요.</li>
      </ol>

{sale_section(5, f'''      <ul>
        <li><b>₩200,000 이상 KRNY16(₩21,000 할인)</b> — {plink(56)} {w(56)}, {plink(58)} {w(58)}이 각각 해당합니다.</li>
        <li><b>₩100,000 이상 KRNY09(₩11,500 할인)</b> — {plink(57)} {w(57)}이 단독으로 해당합니다.</li>
        <li><b>네이버페이 10만 원 이상 결제 7,000원 즉시 할인</b> — 코드 할인 뒤 결제 금액이 10만 원 이상이면 네이버페이로 결제할 때 한 번 더 할인됩니다(선착순).</li>
      </ul>''')}

      <h2>6. 구매 전 체크리스트 6</h2>
      <ol>
        <li><b>$150 확인</b> — 표시가(USD)가 $150을 넘으면 관세 8%·부가세 10%가 전체 금액에 붙습니다. <a href="{UP}calculator/">계산기</a>로 예상 세액 확인.</li>
        <li><b>KC 인증번호</b> — 판매 페이지에 인증번호가 없으면 판매자에게 문의. 없으면 A/S·반품 조건을 우선 확인.</li>
        <li><b>플러그·전압</b> — EU(C·F형)는 한국 콘센트 호환, US·UK는 변환 어댑터 필요. 스팀·물걸레 제품은 접지 확인.</li>
        <li><b>소모품 구성</b> — 먼지봉투·필터·물걸레 패드 포함 여부와 별도 판매 가격.</li>
        <li><b>무게·배터리 사용시간</b> — 상품 표기의 사용시간은 모드에 따라 달라지므로 최대/표준 모드 조건을 확인.</li>
        <li><b>배송일·재고</b> — 해외 배송은 1~2주가 걸립니다. 2027 중국 춘절(2/5~13) 전에는 주문 마감이 있습니다 → <a href="{UP}guide/chinese-new-year-2027/">춘절 직구 가이드</a>.</li>
      </ol>

      <h2>7. 이 가이드에서 비교한 청소기</h2>
      {pick_grid([56, 58, 183, 380], UP, {56: "31,000Pa · 2.5L 자동 먼지비움 · EU 플러그", 58: "6,500Pa · 자동 먼지비움 · $150 초과", 183: "침구 청소기 · 55,266원", 380: "차량용 4-in-1 · 27,000원"})}

      {link_grid([
        (f"{UP}calculator/", "관부가세 계산기", ""),
        (f"{UP}guide/customs-duty/", "해외직구 관부가세 완벽 정리 — 품목별 관세율", ""),
        (f"{UP}guide/electronics-import/", "전자기기 직구 전 필수 확인 (전파인증·전압·AS)", ""),
        (f"{UP}guide/aliexpress-discount-code/", "2027년 1월 알리 할인코드·초이스 데이 총정리", ""),
        (f"{UP}guide/chinese-new-year-2027/", "2027 중국 춘절 직구 구매 가이드", ""),
        (f"{UP}guide/car-accessories-by-model/", "차종별 자동차 용품 가이드", ""),
      ])}"""

    faqs = [
        ("알리 무선청소기·로봇청소기를 직구하면 관부가세가 얼마인가요?",
         f"물품가격이 $150 이하(미국발 특송 $200 이하)면 면세입니다. 실측 7종 중 {plink(57, False)}({usd_txt(57)})와 침구·스팀·차량용 청소기는 면세이고, $150을 넘는 {plink(58, False)}({usd_txt(58)})는 관세 약 {wn(d58['duty'])} + 부가세 약 {wn(d58['vat'])} = 약 {wn(d58['tax'])}, {plink(56, False)}({usd_txt(56)})는 관세 약 {wn(d56['duty'])} + 부가세 약 {wn(d56['vat'])} = 약 {wn(d56['tax'])}이 붙습니다(청소기 관세 8%, 환율 {RATE:,.2f}원, 물품가격 기준 보수 계산)."),
        ("알리 로봇청소기와 무선청소기 중 무엇이 나은가요?",
         f"바닥 전체를 매일 자동으로 돌리길 원하면 로봇청소기({plink(58, False)}, 6,500Pa·자동 먼지비움 스테이션·듀얼 라이다 SLAM), 계단·틈새·차량까지 직접 쓸 스틱형이 필요하면 {plink(57, False)}({w(57)}·$150 이하 면세) 또는 {plink(56, False)}(31,000Pa·2.5L 자동 먼지비움)입니다. 침구는 {plink(183, False)}({w(183)})가 별도로 있습니다."),
        ("알리 청소기의 KC 인증은 확인되나요?",
         f"2026-12-22~12-31 실측 7종에서는 KC 인증번호가 확인된 제품이 없었습니다. {plink(58, False)}·{plink(204, False)}·{plj(380,'은',False)} 판매자 KC 인증정보 미제공(미표기)으로 표시됐고, {plj(56,'은',False)} 상품 소개에 KC 인증 문구가 있으나 실측 메모에서 인증번호는 확인되지 않았습니다. 배터리 내장 제품은 구매 전 판매자에게 인증번호·A/S·배터리 교체 방법을 문의하세요."),
        ("알리 청소기의 EU 플러그는 한국 콘센트에 그대로 꽂히나요?",
         f"네. EU(C·F형) 플러그는 한국 콘센트(C·F형)와 같은 규격이라 변환 어댑터(돼지코) 없이 바로 꽂힙니다. 실측에서 {plink(56, False)}·{plj(57,'은',False)} 기본 옵션이 220V-240V EU 플러그, {plink(204, False)}도 EU 플러그로 확인됐습니다. US·UK 플러그는 변환 어댑터가 필요하고, 스팀청소기처럼 접지가 필요한 제품은 접지 여부를 확인하세요."),
        ("알리 청소기를 살 때 소모품은 무엇을 확인해야 하나요?",
         f"자동 먼지비움 스테이션이 붙은 {plink(56, False)}(2.5L)·{plink(58, False)} 모델은 먼지봉투·필터 같은 소모품이 들어가는 경우가 있어, 구성품에 먼지봉투·여분 필터·물걸레 패드가 포함인지와 별도 판매 옵션 가격을 결제 화면에서 확인해야 합니다."),
    ]

    render_guide(
        slug=slug,
        title="알리 무선청소기·로봇청소기 비교 추천 (2027) — 흡입력·KC·$150 관부가세 실측 7종 | 직구가이드",
        desc="알리 무선청소기 7종(유원트 V600·V500 Ultra, ABIR K30 로봇청소기, 유원트 M50 침구 청소기, 고압 스팀청소기, 차량용 청소기)을 2026-12-22~12-31 실측가로 비교했습니다. $150 면세 한도와 청소기 관세 8% 계산 예시, EU 플러그·KC 미표기·소모품·배터리 A/S 확인까지.",
        keywords="알리 무선청소기 추천, 알리 로봇청소기 비교, 가성비 청소기 직구, 로봇청소기 관부가세, 유원트 V600, 유원트 V500 Ultra, ABIR K30, 알리 청소기 KC 인증",
        headline="알리 무선청소기·로봇청소기 비교 추천 — 흡입력·KC·관부가세 계산",
        section="가이드",
        crumb_label="알리 무선청소기·로봇청소기 비교 추천",
        eyebrow=f"청소기 직구 · {TODAY_DOT} 기준",
        h1="알리 무선청소기·로봇청소기 비교 추천 — 흡입력·KC·관부가세 계산",
        lead="알리 청소기 <b>7종</b>을 실측가로 비교했습니다. <b>$150 면세 한도</b>를 넘는 2종에는 청소기 <b>관세 8%+부가세 10%</b>가 붙고, 나머지 5종은 면세입니다. EU 플러그·KC 미표기·소모품까지 확인하세요.",
        body=body,
        faqs=faqs,
        ctas=[
            (f"{UP}calculator/", "관부가세 계산하기", "cta-red"),
            (f"{UP}guide/aliexpress-discount-code/", "2027 새해 세일 코드 5종 보기", "cta-line"),
        ],
    )


# =========================================================================== 3. ANC 이어폰·헤드폰
ANC_IDS = [153, 341, 342, 343, 326]
ANC_KIND = {153: "무선 이어폰(TWS)", 341: "오버이어 헤드폰", 342: "오버이어 헤드폰", 343: "오버이어 헤드폰", 326: "무선 이어버드(TWS)"}
ANC_ANC = {153: "적응형 ANC (dB 표기 없음)", 342: "-45dB (상품 표기)", 341: "-49dB (상품 표기)", 343: "ANC (dB 표기 없음)", 326: "ANC (dB 표기 없음)"}
ANC_SPEC = {
    153: "블루투스 6.0 · LDAC · 6마이크 · 50시간 · 무선 충전",
    341: "블루투스 6.1 · LDAC · 88시간 · 247g",
    342: "블루투스 5.4 · LDAC · 94시간 · 267g",
    343: "블루투스 5.3 · LDAC · 92시간 · 265g · 캐리백",
    326: "블루투스 6.0 · 4마이크 ENC · NC·ANC",
}
ANC_WARN = {
    153: "색상 BLACK · 원가 61,273원",
    341: "옵션 Smoky Pink · 원가 175,293원",
    342: "옵션 Grey · 원가 196,331원",
    343: "옵션 Black · 캐리백 포함",
    326: "KC R-R-B6s-A00107 · 리뷰·판매 유사상품 집계 포함",
}


def build_anc() -> None:
    slug = "anc-earphone-headphone-guide"
    rows = []
    for n in ANC_IDS:
        rows.append([
            f'{plink(n)}<br><span style="font-size:12px;color:var(--muted);">{esc(ANC_KIND[n])}</span>',
            f'<b>{esc(ANC_ANC[n])}</b>',
            esc(ANC_SPEC[n]),
            esc(kc_txt(n)),
            f'<b>{w(n)}</b><br><span style="font-size:12px;color:var(--muted);">{usd_txt(n)} · 확인 {esc(chk(n))}</span>',
            social(n),
            esc(ANC_WARN[n]),
        ])

    non_anc = [92, 344, 71, 257]
    non_rows = []
    for n in non_anc:
        non_rows.append([plink(n), esc(P(n).get("feature") or ""), f'{w(n)} · {chk(n)}'])

    body = f"""      <div class="callout"><b>한 줄 답 (30초 결론)</b> — 출퇴근 지하철·버스에서 가볍게 쓸 <b>이어폰</b>은 <b>{plink(153)}</b>({w(153)}, 적응형 ANC·LDAC·50시간), 집중·재택에서 오래 쓸 <b>헤드폰</b>은 <b>{plink(341)}</b>({w(341)}, -49dB·88시간·247g), ANC 수치와 94시간 재생을 함께 보려면 <b>{plink(342)}</b>({w(342)}, -45dB·267g), 10만 원대 음질·구성은 <b>{plink(343)}</b>({w(343)}, LDAC·92시간·캐리백), 1만 원대 ANC 입문은 <b>{plink(326)}</b>({w(326)}, KC R-R-B6s-A00107)입니다.</div>
{disclosure_html()}
      <p><b>핵심 요약</b> — 알리에서 살 수 있는 ANC(노이즈캔슬링) 제품은 <b>5~11만 원대</b>가 현실적인 구간입니다. 직구가이드가 2026-12-24~12-29에 실측한 ANC 이어폰·헤드폰 <b>5종</b>(<b>{w(326)}~{w(343)}</b>)을 비교했습니다. ANC 감소량(dB)을 숫자로 표기한 제품은 <b>{plink(341)}(-49dB)</b>과 <b>{plink(342)}(-45dB)</b> 두 종뿐이고, 나머지는 &lsquo;적응형 ANC&rsquo;·&lsquo;ANC&rsquo;라고만 적혀 있습니다. 다섯 종 모두 $150 이하로 <b>관부가세는 면세</b>이며, KC 인증번호가 확인된 제품은 <b>{plink(326)}</b> 하나입니다.</p>

      <h2>1. 30초 결론 — 이어폰 vs 헤드폰, 상황별 선택</h2>
      <ul>
        <li><b>출퇴근·가방에 쏙, 이어폰</b> — {plink(153)} {w(153)}({usd_txt(153)}). 블루투스 6.0·적응형 ANC·LDAC·6마이크·50시간 재생·무선 충전. {social(153)}. QCY Official Store.</li>
        <li><b>재택·도서관에서 오래, 가벼운 헤드폰</b> — {plink(341)} {w(341)}({usd_txt(341)}). -49dB ANC·블루투스 6.1·LDAC·88시간·<b>247g</b>. {social(341)}. 에디파이어 공식 스토어.</li>
        <li><b>재생시간 최우선 헤드폰</b> — {plink(342)} {w(342)}({usd_txt(342)}). -45dB ANC·LDAC·<b>94시간</b>·267g. {social(342)}.</li>
        <li><b>10만 원대 음질·캐리백</b> — {plink(343)} {w(343)}({usd_txt(343)}). LDAC·ANC·92시간·265g·캐리백 포함. {social(343)}.</li>
        <li><b>1만 원대 ANC 입문</b> — {plink(326)} {w(326)}({usd_txt(326)}). ANC·4마이크 ENC·블루투스 6.0. <b>KC {esc(kc_txt(326).replace(' 확인', ''))}</b> 표기. {social(326)}.</li>
      </ul>

      <h2>2. 알리 ANC 이어폰·헤드폰 5종 실측 비교 (2026-12-24 ~ 12-29)</h2>
      {table(["제품 · 형태", "ANC 표기", "블루투스 · 코덱 · 재생 · 무게", "KC 인증 표기", "실측가 · 확인일", "평점 · 리뷰 · 판매", "확인 포인트"], rows)}
      <p class="table-note">ANC dB·블루투스 버전·코덱·재생시간·무게는 알리 판매 페이지 표기(실측 메모 2026-12-24~12-29)이고, 실측가는 알리 판매 페이지에서 확인한 표시가입니다. 평점·리뷰·판매는 알리 집계값으로 유사상품이 합산될 수 있습니다.</p>

      <h2>3. 표기의 함정 — dB·재생시간·ENC를 구분해서 보세요</h2>
      <ol>
        <li><b>-49dB·-45dB는 &lsquo;판매 페이지 표기&rsquo;입니다</b> — {plj(341,'과')} {plink(342)}의 ANC 수치는 2026-12-25 실측 시점의 알리 상품 페이지에 적힌 값입니다. 측정 주파수 대역·조건은 상품 페이지에 없으므로 <b>제조사·판매자 표기</b>로만 받아들이고, 같은 dB라도 체감은 이어패드 밀착·착용 방식에 따라 달라집니다. {plj(153,'은')} &lsquo;적응형 ANC&rsquo;, {plj(343,'과')} {plj(326,'은')} &lsquo;ANC&rsquo;로만 표기돼 <b>dB 수치가 없습니다</b>.</li>
        <li><b>재생시간은 ANC를 켠 시간인지 꺼진 시간인지 구분이 없습니다</b> — 50시간({plink(153)})·88시간({plink(341)})·94시간({plink(342)})·92시간({plink(343)})은 상품 페이지의 최대 재생시간 표기입니다. ANC를 켜면 줄어드는 경우가 많으니, 구매 전 상세 페이지에서 <b>ANC 켬/끔 조건</b>을 확인하세요.</li>
        <li><b>멀티포인트(두 기기 동시 연결)는 실측 기록에 없습니다</b> — 다섯 종 모두 멀티포인트 지원 여부를 확인하지 못했습니다. 노트북과 폰을 함께 쓰려면 상품 페이지의 지원 표기를 확인하세요.</li>
        <li><b>ENC ≠ ANC</b> — {plink(92)}({w(92)})의 &lsquo;4마이크 AI 통화 노이즈 캔슬링&rsquo;은 <b>통화용 ENC</b>이고, {plink(344)}(에디파이어 X2 Plus, {w(344)})는 ANC 표기가 없습니다. 오픈형({plink(92)}·{plink(71)})·번역 이어폰({plink(257)})은 듣는 소음을 상쇄하는 ANC와 다른 제품입니다.</li>
        <li><b>KC 인증 — 무선 제품은 전파인증 대상</b> — 5종 중 KC 인증번호가 확인된 제품은 {plink(326)}(방송통신 적합성 평가 {esc(kc_txt(326).replace(' 확인', ''))})뿐이고, 나머지 4종은 실측 기록에 KC 인증정보가 없습니다. 블루투스 기기는 모델별 1대까지 전파인증이 면제되고 1년 안에 재판매하면 안 됩니다 → <a href="{UP}guide/electronics-import/">전자기기 직구 전 필수 확인</a>.</li>
      </ol>

      <h2>4. 유튜브 &lsquo;초근접 원리&rsquo; 04호와 함께 보는 ANC 원리</h2>
      <p>ANC는 마이크로 들어온 소음의 파형을 반대로 뒤집어(위상 180°) 스피커로 다시 내보내 상쇄하는 방식입니다. 유튜브 직구가이드 <b>초근접 원리 04호</b>에서 이 원리를 다뤘고, 제품 카드에 이 글의 3종({plink(153)}, {plink(341)}, {plink(342)})가 들어갔습니다. 원리를 먼저 보고 오면 &lsquo;왜 이어폰보다 헤드폰이 유리한지(패드 밀착으로 고주파를 물리 차단)&rsquo;가 이해됩니다. 영상에서 다룬 dB 수치는 판매 페이지 표기라는 점을 그대로 유지했습니다.</p>

      <h2>5. 사기 전 꼭 거를 함정 4가지</h2>
      <ol>
        <li><b>ANC가 아닌 제품이 섞여 있습니다</b> — 상품명에 &lsquo;NC&rsquo;·&lsquo;노이즈 캔슬링&rsquo;이 있어도 통화용 ENC인 경우가 있습니다. ANC를 찾는다면 상품명과 규격란에 <b>ANC</b>가 있는지 확인하세요({plj(326,'은')} &lsquo;EP10 NC ANC&rsquo;).</li>
        <li><b>가격은 실측일 기준입니다</b> — 다섯 종 모두 12-24~12-29 실측가이고, 세일·쿠폰에 따라 달라집니다. 지금 결제 화면 금액을 기준으로 비교하세요.</li>
        <li><b>배송일이 길어지고 있습니다</b> — 실측 기준 {plink(153)} {ship(153)}, {plink(341)}·{plink(342)}·{plink(343)} {ship(341)}, {plink(326)} {ship(326)} 배송으로 확인됐습니다(확인일 {chk(153)}~{chk(326)}).</li>
        <li><b>관부가세·반품</b> — 다섯 종 모두 $150 이하로 면세 범위지만, 같은 날 같은 판매자에서 여러 개를 사면 합산과세될 수 있습니다. 이어폰은 귀에 넣는 제품이라 <b>무료반품 여부</b>를 결제 전에 확인하세요 → <a href="{UP}guide/coupon-refund-tips/">무료반품·분쟁 환불 팁</a>.</li>
      </ol>

{sale_section(6, f'''      <ul>
        <li><b>₩50,000 이상 KRNY04(₩6,000 할인)</b> — {plink(153)}({w(153)}), {plink(341)}({w(341)}), {plink(342)}({w(342)})이 해당합니다.</li>
        <li><b>₩100,000 이상 KRNY09(₩11,500 할인)</b> — {plink(343)}({w(343)})가 단독으로 해당합니다.</li>
        <li><b>네이버페이 10만 원 이상 결제 7,000원 즉시 할인</b> — 코드 할인 뒤 결제 금액이 10만 원 이상이면 네이버페이 결제로 한 번 더 할인됩니다(선착순).</li>
      </ul>''')}

      <h2>7. 구매 전 체크리스트 5</h2>
      <ol>
        <li><b>ANC인지 ENC인지</b> — 규격란에 ANC가 있는지, dB 수치가 있는지 확인.</li>
        <li><b>재생시간 조건</b> — ANC 켬/끔 기준인지 상세 페이지에서 확인.</li>
        <li><b>블루투스 버전·코덱</b> — LDAC(고음질) 지원 여부, 아이폰은 AAC만 지원.</li>
        <li><b>무게·밀착</b> — 헤드폰은 247~267g, 이어폰은 이어팁 밀착이 ANC 체감을 좌우합니다.</li>
        <li><b>KC·전파인증·반품</b> — KC 인증번호 표기와 무료반품 조건 확인 → <a href="{UP}guide/electronics-import/">전자기기 직구 체크</a>.</li>
      </ol>

      <h2>8. 이 가이드에서 비교한 ANC 제품</h2>
      {pick_grid([153, 341, 342, 326], UP, {153: "적응형 ANC · LDAC · 50시간", 341: "-49dB · 88시간 · 247g", 342: "-45dB · 94시간 · 267g", 326: "1만 원대 ANC · KC 확인"})}

      <h2>9. ANC가 아닌 알리 오디오 제품 (참고)</h2>
      {table(["제품", "상품 소개", "실측가 · 확인일"], non_rows)}

      {link_grid([
        (f"{UP}calculator/", "관부가세 계산기", ""),
        (f"{UP}guide/electronics-import/", "전자기기 직구 전 필수 확인 (전파인증 1대 면제)", ""),
        (f"{UP}guide/aliexpress-discount-code/", "2027년 1월 알리 할인코드·초이스 데이 총정리", ""),
        (f"{UP}guide/coupon-refund-tips/", "무료반품·분쟁 환불 팁", ""),
        (f"{UP}c/av/", "카메라·오디오 카테고리 허브", ""),
        (f"{UP}guide/gan-charger-buying-guide/", "알리 GaN 충전기 고르는 법 — 65W·100W·140W·240W", ""),
      ])}"""

    faqs = [
        ("알리 ANC 무선이어폰 중 5만 원대로 가장 괜찮은 제품은 무엇인가요?",
         f"실측 기준으로는 {plink(153, False)}({w(153)}, 적응형 ANC·LDAC·블루투스 6.0·50시간·무선 충전, {social(153)})가 5만 원대 ANC 이어폰입니다. 헤드폰까지 보면 {plink(341, False)}({w(341)}, -49dB·88시간·247g)과 {plink(342, False)}({w(342)}, -45dB·94시간)가 6만 원대로 ANC 수치를 표기한 제품입니다."),
        ("알리 ANC 헤드폰의 -49dB·-45dB는 실제 성능인가요?",
         f"그 수치는 알리 판매 페이지(2026-12-25 확인)에 적힌 <b>판매자 표기</b>입니다. 측정 주파수 대역이나 조건이 함께 적혀 있지 않으므로 참고 지표로만 보고, 같은 값이라도 이어패드 밀착과 착용감에 따라 체감이 달라집니다. {plj(153,'은',False)} ‘적응형 ANC’, {plink(343, False)}·{plj(326,'은',False)} dB 표기가 없습니다."),
        ("알리 무선이어폰의 노이즈 캔슬링(ENC)과 ANC는 어떻게 다른가요?",
         "ENC는 통화할 때 상대방에게 내 목소리만 전달되도록 마이크로 주변 소음을 줄이는 기술이고, ANC는 내가 듣는 소음 자체를 상쇄하는 기술입니다. QCY Crossky C50(#092)의 ‘4마이크 AI 통화 노이즈 캔슬링’은 ENC이고, ANC 제품이 아닙니다."),
        ("알리 ANC 이어폰·헤드폰도 관부가세가 붙나요?",
         f"실측 5종({w(326)}~{w(343)})은 모두 $150 이하라 관세·부가세가 면세 범위입니다. 다만 같은 날 같은 판매자에서 여러 개를 주문하면 합산과세될 수 있으니 주문일을 나누고, 블루투스 기기는 모델별 1대까지 전파인증이 면제되고 1년 안에 재판매하면 안 됩니다."),
        ("알리 ANC 제품의 KC 인증은 확인되나요?",
         f"실측 5종 중 KC 인증번호가 확인된 제품은 {plink(326, False)}(방송통신 적합성 평가 R-R-B6s-A00107) 하나이고, {plink(153, False)}·{plink(341, False)}·{plink(342, False)}·{plj(343,'은',False)} 실측 기록에 KC 인증정보가 없습니다. 판매자에게 인증번호를 문의하고, 없으면 A/S·무료반품 조건을 먼저 확인하세요."),
    ]

    render_guide(
        slug=slug,
        title="알리 ANC 무선이어폰·헤드폰 추천 5종 (2027) — 5~10만 원대 QCY N70·에디파이어 실측 비교 | 직구가이드",
        desc="알리 ANC 무선이어폰·헤드폰 5종(QCY MeloBuds N70·에디파이어 W820NB Plus·W830NB·ES850NB·베이스어스 EP10)을 2026-12-24~12-29 실측가·리뷰·무게로 비교했습니다. -49dB·-45dB 표기의 출처, 블루투스·코덱·멀티포인트·ANC 켬/끔 재생시간 확인법, ENC와 ANC 차이, KC·관부가세까지.",
        keywords="알리 무선이어폰 추천, 알리 노이즈캔슬링 헤드폰, QCY MeloBuds N70, 에디파이어 W820NB Plus, 에디파이어 W830NB, 에디파이어 ES850NB, ANC 이어폰 추천, 알리 헤드폰 추천",
        headline="알리 노이즈캔슬링(ANC) 무선이어폰·헤드폰 추천 — 5~10만 원대 실측 비교",
        section="가이드",
        crumb_label="알리 ANC 무선이어폰·헤드폰 추천",
        eyebrow=f"ANC 이어폰·헤드폰 · {TODAY_DOT} 기준",
        h1="알리 노이즈캔슬링(ANC) 무선이어폰·헤드폰 추천 — 5~10만 원대 실측 비교",
        lead="알리 ANC 이어폰·헤드폰 <b>5종</b>을 실측가로 비교했습니다. <b>-49dB·-45dB</b> 표기의 출처와 <b>ANC 켬/끔 재생시간·멀티포인트</b> 확인법, <b>ENC와 ANC 차이</b>까지 정리했습니다.",
        body=body,
        faqs=faqs,
        ctas=[
            (f"{UP}guide/electronics-import/", "전자기기 직구 전 필수 확인", "cta-red"),
            (f"{UP}guide/aliexpress-discount-code/", "2027 새해 세일 코드 5종 보기", "cta-line"),
        ],
    )


# =========================================================================== 4. 데스크셋업(키보드·허브·모니터)
DS_KB = {113: "접이식 무선(터치패드)", 87: "풀 배열 · 화면·노브", 225: "기계식 · 회전 노브", 83: "알루미늄 로우프로파일"}
DS_HUB = [278, 274, 273, 275, 189, 276, 11]
DS_MON = [218, 81, 111]
DS_SMALL = [110, 329]
DS_ALL = list(DS_KB) + DS_HUB + DS_MON + DS_SMALL
DS_KB_SPEC = {
    113: "59키 접이식 · 터치패드 · 무선 (상품 표기)",
    87: "풀 배열 · 화면·노브 조작 · 스위치 옵션(Caramel Latte switch)",
    225: "회전 노브로 볼륨 조절 · 기계식(스위치 옵션 표기)",
    83: "알루미늄 바디 · 로우프로파일 · AKKO 공식 스토어",
}
DS_KB_PLUG = {
    113: "옵션 Black / Korean layout",
    87: "옵션 Gradient Dust · Choice 한정 특가 ~1/7",
    225: "옵션 Orange And Black · 재고 4개",
    83: "옵션 Island Pink W · 재고 45개",
}
DS_HUB_SPEC = {
    278: "8-in-1 · 4K HDMI · RJ45 · VGA · PD (상품 표기)",
    274: "10-in-1(Dual HDMI 8K·4K) · RJ45 · SD · PD100W",
    273: "12-in-1 · HDMI 2 · DP · RJ45 · SD/TF · PD100W · 4K120Hz",
    275: "7-in-1 · 4K60Hz HDMI · SD/TF · PD100W",
    189: "5-in-1 5Gbps 디스플레이 허브",
    276: "스팀덱 도킹 · 4K HDMI · DP · RJ45 · PD100W · 접이식 스탠드",
    11: "도킹 스테이션 · 무선 충전 패드 · 전력 표시 화면",
}
DS_HUB_WARN = {
    278: "기본 옵션 회색 · KC 미표기 · 셀러 긍정 92.8% · 배송비 ₩10,000 이상 무료배송",
    274: "<b>기본 옵션 7-in-1</b> — 10-in-1(2HDMI 8K)은 별도 옵션 · KC 미표기",
    273: "<b>기본 옵션 6-in-1 HDMI</b> — 12-in-1은 별도 옵션 · KC R-R-ugL-55767",
    275: "기본 옵션 7-in-1 · KC 미표기",
    189: "옵션 5-in-1 5Gbps · KC 실측 기록 없음",
    276: "옵션 HDMI 6-in-1 5Gbps · KC 미표기",
    11: "<b>기본 옵션 11-in-1 for Win</b> — 15-in-1은 별도 옵션 · KC 미표기",
}
DS_MON_SPEC = {
    218: "18.5인치 120Hz 터치 · 100% sRGB · 거치대 포함 (상품 표기)",
    81: "16인치 2560×1600 144Hz 터치 · 500니트 · 100% sRGB · USB-C/미니 HDMI",
    111: "13.3인치 OLED · 연결 방식·전원 조건 확인 필요 (상품 표기)",
}
DS_MON_WARN = {
    218: "<b>기본 옵션 Non-Touch Version</b> — 터치 옵션 별도 선택 · EU 플러그 · 재고 8개",
    81: "옵션 검정색 · 재고 236개 · KC 실측 기록 없음",
    111: "재고 18개 · 평점 4.6 · 판매 30건 · 원가 515,000원",
}


def build_desk_setup() -> None:
    slug = "desk-setup-keyboard-hub"
    kb_rows = [[
        f'{plink(n)}<br><span style="font-size:12px;color:var(--muted);">{esc(DS_KB[n])}</span>',
        esc(DS_KB_SPEC[n]),
        f'{esc(DS_KB_PLUG[n])}<br><span style="font-size:12px;color:var(--muted);">KC {esc(kc_txt(n))}</span>',
        f'<b>{w(n)}</b><br><span style="font-size:12px;color:var(--muted);">{usd_txt(n)} · 확인 {esc(chk(n))}</span>',
        social(n),
    ] for n in DS_KB]
    hub_rows = [[
        plink(n),
        esc(DS_HUB_SPEC[n]),
        esc(kc_txt(n)),
        f'<b>{w(n)}</b><br><span style="font-size:12px;color:var(--muted);">{usd_txt(n)} · 확인 {esc(chk(n))}</span>',
        social(n),
        DS_HUB_WARN[n],
    ] for n in DS_HUB]
    mon_rows = []
    for n in DS_MON:
        d = duty(n)
        tax = (f'<b style="color:#b91c1c;">과세</b> · 약 {wn(d["tax"])}<br>'
               f'<span style="font-size:12px;color:var(--muted);">{usd_txt(n)} · 포함 추정 {wn(d["total"])}</span>') if d["taxed"] else (
               f'<b style="color:#047857;">면세</b><br><span style="font-size:12px;color:var(--muted);">{usd_txt(n)} (≤ $150)</span>')
        mon_rows.append([
            plink(n),
            esc(DS_MON_SPEC[n]),
            DS_MON_WARN[n],
            f'<b>{w(n)}</b><br><span style="font-size:12px;color:var(--muted);">확인 {esc(chk(n))}</span>',
            social(n),
            tax,
        ])
    small_rows = [[plink(n), esc(P(n).get("feature") or ""), f'<b>{w(n)}</b> · 확인 {esc(chk(n))}', social(n)] for n in DS_SMALL]

    budget_rows = [
        ["3만 원대",
         f'{plink(113)} {w(113)}',
         f'{plink(278)} {w(278)} · {plink(274)} {w(274)} · {plink(273)} {w(273)} · {plink(275)} {w(275)} · {plink(189)} {w(189)}',
         "—"],
        ["5~6만 원대",
         f'{plink(87)} {w(87)}<br>{plink(225)} {w(225)}',
         f'{plink(276)} {w(276)} (스팀덱 도킹)',
         "—"],
        ["10~15만 원대",
         f'{plink(83)} {w(83)}',
         f'{plink(11)} {w(11)}',
         f'{plink(218)} {w(218)}'],
        ["20만 원대",
         "—", "—",
         f'{plink(81)} {w(81)}<br>{plink(111)} {w(111)}'],
    ]

    d81, d111 = duty(81), duty(111)

    body = f"""      <div class="callout"><b>한 줄 답 (30초 결론)</b> — 3만 원대로 입력·확장을 끝내려면 <b>{plink(113)}</b>({w(113)}) + <b>{plink(273)}</b>({w(273)}) 또는 <b>{plink(275)}</b>({w(275)}), 기계식 키보드는 <b>{plink(87)}</b>({w(87)}, 1/1 기준 -15.2% Choice 특가), 화면까지 한 번에 가려면 <b>{plink(81)}</b>({w(81)}, 16인치 2.5K 144Hz· 관부가세 약 {wn(d81['tax'])} 별도)입니다.</div>
{disclosure_html()}
      <p><b>핵심 요약</b> — 2027 신학기·재택근무용 알리 데스크셋업은 <b>키보드 4종 · USB-C 허브 7종 · 휴대용 모니터 3종 · 소품 2종</b>으로 나눠 봤습니다(실측 확인일 {date_span(DS_ALL)}). 3만 원 이하 허브({w(278)}~{w(275)})와 6만 원대 기계식 키보드({w(87)}·{w(225)}), 20만 원대 휴대용 모니터({w(81)}·{w(111)})까지 <b>3만~25만 원</b> 구간에 선택지가 촘촘합니다. 다만 상품명과 <b>기본 선택 옵션이 다른 제품</b>이 많아({plj(273,'은')} 6-in-1, {plj(274,'은')} 7-in-1, {plj(218,'은')} Non-Touch, {plj(11,'은')} 11-in-1) 결제 화면에서 옵션을 반드시 확인해야 하고, $150을 넘는 모니터 2종({plink(81)} {usd_txt(81)}·{plink(111)} {usd_txt(111)})은 <b>모니터 관세 8%·부가세 10%</b>가 붙습니다.</p>

      <h2>1. 30초 결론 — 예산별 데스크셋업 조합</h2>
      {table(["예산대", "키보드", "USB-C 허브·도킹", "휴대용 모니터"], budget_rows)}
      <p class="table-note">가격은 표시가를 원화로 옮긴 실측가이고, 제품별 확인일은 아래 표에 적었습니다. 한 주문에 여러 개를 담아도 $150 면세 한도는 <b>주문이 아니라 물품가격(개별)</b> 기준으로 보는 것이 일반적이나, 같은 날 같은 판매자에서 고액 상품을 함께 사면 합산과세될 수 있어 주문일을 나누는 편이 안전합니다 → <a href="{UP}guide/hapsan-tax/">합산과세 기준</a>.</p>

      <h2>2. 기계식·무선 키보드 4종 실측 비교</h2>
      {table(["제품 · 종류", "특징 (상품 표기)", "기본 옵션 · KC", "실측가 · 확인일", "평점 · 리뷰 · 판매"], kb_rows)}
      <p class="table-note">{plj(87,'은')} 2026-12-18·12-21 실측 75,600원 → 2027-01-01 {w(87)}으로 내려왔고, 1/7 23:59까지 <b>Choice 상품 한정 특가</b>로 표시돼 있습니다. {plj(225,'는')} 재고 4개로 확인됐습니다.</p>

      <h2>3. USB-C 허브·도킹 스테이션 7종 실측 비교</h2>
      {table(["제품", "포트 · 특징 (상품 표기)", "KC 인증 표기", "실측가 · 확인일", "평점 · 리뷰 · 판매", "주의"], hub_rows)}
      <p class="table-note">허브는 <b>기본 옵션이 상품명보다 낮은 단수</b>인 경우가 많습니다. {plj(273,'은')} 옵션 &lsquo;6-in-1 HDMI&rsquo; 기준 가격이고 12-in-1(2HDMI·DP)은 별도 옵션, {plj(274,'은')} 7-in-1이 기본이고 10-in-1(2HDMI 8K)은 별도 옵션, {plj(11,'은')} 11-in-1 for Win이 기본이고 15-in-1 for Win·12-in-1 for Mac은 별도 옵션입니다. 실측가는 <b>기본 옵션 기준</b> 가격입니다.</p>

      <h2>4. 휴대용 모니터 3종 — 판매가와 관부가세까지</h2>
      {table(["제품", "화면 (상품 표기)", "옵션 · 주의", "실측가 · 확인일", "평점 · 리뷰 · 판매", "$150 · 관부가세"], mon_rows)}
      <p class="table-note">모니터는 직구가이드 <a href="{UP}guide/customs-duty/">관부가세 가이드</a>의 품목별 세율표에서 <b>일반 가전(8%)</b>에 들어갑니다. {plj(81,'은')} {usd_txt(81)}로 과세 — 관세 약 {wn(d81['duty'])} + 부가세 약 {wn(d81['vat'])} = 약 {wn(d81['tax'])}, {plj(111,'은')} {usd_txt(111)}로 과세 — 관세 약 {wn(d111['duty'])} + 부가세 약 {wn(d111['vat'])} = 약 {wn(d111['tax'])}입니다(환율 {RATE:,.2f}원, 물품가격 기준 보수 계산). {plj(218,'은')} {usd_txt(218)}로 <b>면세</b>입니다.</p>

      <h2>5. 사기 전 꼭 거를 함정 5가지</h2>
      <ol>
        <li><b>기본 옵션이 상품명과 다릅니다</b> — {plink(273)}(옵션 6-in-1 HDMI), {plink(274)}(7-in-1), {plink(11)}(11-in-1 for Win), {plink(218)}(<b>Non-Touch Version</b> — 터치 모니터를 원하면 터치 옵션을 따로 골라야 함). 결제 화면에서 옵션 이름·가격을 두 번 확인하세요.</li>
        <li><b>플러그</b> — {plj(218,'은')} EU 플러그로 확인돼 <b>한국 콘센트(C·F형)에 그대로 꽂힙니다</b>(돼지코 불필요). US·UK 플러그 옵션을 고르면 변환 어댑터가 필요합니다.</li>
        <li><b>KC 인증</b> — 허브 7종 중 인증번호가 확인된 제품은 {plink(273)}(방통 적합성 평가 {esc(kc_txt(273).replace(' 확인', ''))})뿐이고 나머지는 <b>미표기·실측 기록 없음</b>입니다. 키보드 4종도 KC 인증번호가 확인된 제품이 없었습니다({plink(87)}·{plj(83,'은')} 판매자 KC 인증정보 미제공). 무선 키보드·허브는 전파인증 대상이므로 1대 면제 규정을 확인하세요 → <a href="{UP}guide/electronics-import/">전자기기 직구 체크</a>.</li>
        <li><b>$150을 넘는 모니터</b> — {plink(81)}({usd_txt(81)})과 {plink(111)}({usd_txt(111)})는 관세 8%+부가세 10%로 각각 약 {wn(d81['tax'])}, 약 {wn(d111['tax'])}이 붙습니다. {plink(218)}({usd_txt(218)})는 $150 이하로 면세입니다. <a href="{UP}calculator/">계산기</a>에서 확인.</li>
        <li><b>재고·배송일·셀러</b> — {plink(225)} 재고 4개, {plink(218)} 재고 8개, {plink(278)} 재고 20개처럼 재고가 적은 제품이 있고, {plj(278,'은')} 셀러 긍정 92.8%로 다른 판매자보다 낮습니다. 실측 배송일은 {plink(87)} {ship(87)}, {plink(273)} {ship(273)}, {plink(275)} {ship(275)}로 확인됐습니다.</li>
      </ol>

{sale_section(6, f'''      <ul>
        <li><b>₩50,000 이상 KRNY04(₩6,000 할인)</b> — {plink(87)}({w(87)}), {plink(225)}({w(225)}), {plink(83)}({w(83)}), {plink(276)}({w(276)}), {plink(11)}({w(11)})가 해당합니다.</li>
        <li><b>₩100,000 이상 KRNY09(₩11,500 할인)</b> — {plink(83)}({w(83)}), {plink(11)}({w(11)}), {plink(218)}({w(218)})가 단독으로 해당합니다.</li>
        <li><b>₩200,000 이상 KRNY16(₩21,000 할인)</b> — {plink(81)}({w(81)}), {plink(111)}({w(111)})가 해당합니다. 모니터는 관부가세도 함께 계산하세요.</li>
        <li><b>네이버페이 10만 원 이상 결제 7,000원 즉시 할인</b> — 코드 할인 뒤 결제 금액이 10만 원 이상이면 한 번 더 할인됩니다(선착순).</li>
      </ul>''')}

      <h2>7. 구매 전 체크리스트 6</h2>
      <ol>
        <li><b>노트북 USB-C가 영상 출력(DP Alt Mode)을 지원하는지</b> — 허브·모니터를 쓰려면 노트북 포트 규격부터 확인.</li>
        <li><b>옵션 이름 확인</b> — 6-in-1/7-in-1/Non-Touch처럼 상품명과 기본 옵션이 다른 제품이 많습니다.</li>
        <li><b>전원</b> — PD 100W 지원 허브는 노트북 어댑터를 함께 꽂아야 충전이 유지됩니다. 모니터는 USB-C 전원·플러그를 확인.</li>
        <li><b>KC·전파인증</b> — 무선 키보드·허브는 모델별 1대까지 전파인증 면제.</li>
        <li><b>관부가세</b> — $150 초과 모니터는 8%+10% → <a href="{UP}calculator/">계산기</a>.</li>
        <li><b>배송일·재고</b> — 2027 중국 춘절(2/5~13) 전에는 주문 마감이 있습니다 → <a href="{UP}guide/chinese-new-year-2027/">춘절 직구 가이드</a>.</li>
      </ol>

      <h2>8. 이 가이드의 추천 제품</h2>
      {pick_grid([87, 273, 275, 81], UP, {87: "풀 배열 · 1/1 -15.2% Choice 특가", 273: "유그린 12-in-1 · 기본 6-in-1 주의", 275: "유그린 7-in-1 · 4K60Hz", 81: "제우스랩 16인치 2.5K 144Hz"})}

      <h2>9. 1만 원 이하 소품</h2>
      {table(["제품", "상품 소개", "실측가 · 확인일", "평점 · 리뷰 · 판매"], small_rows)}

      {link_grid([
        (f"{UP}calculator/", "관부가세 계산기", ""),
        (f"{UP}curations/desk-setup-gadgets/", "직장인 데스크셋업·충전 가젯 비교표", ""),
        (f"{UP}guide/gan-charger-buying-guide/", "알리 GaN 충전기 고르는 법 — 65W·100W·140W·240W", ""),
        (f"{UP}magazine/gan-charger-pd31-guide/", "GaN 충전기·PD 3.1 가이드", ""),
        (f"{UP}guide/electronics-import/", "전자기기 직구 전 필수 확인", ""),
        (f"{UP}guide/aliexpress-discount-code/", "2027년 1월 알리 할인코드·초이스 데이 총정리", ""),
      ])}"""

    faqs = [
        ("2027 신학기·재택 데스크셋업을 알리에서 3만 원대로 맞출 수 있나요?",
         f"네. {plink(113, False)}({w(113)}, 59키 접이식 무선 키보드)와 {plink(278, False)}({w(278)}, 8-in-1 도킹 허브)를 고르면 3만 9천 원 선이고, 허브를 {plink(275, False)}({w(275)}, 7-in-1 4K60Hz)로 올려도 3만 원대 후반입니다. 다만 {plj(278,'은',False)} KC 미표기·셀러 긍정 92.8%·배송비 조건(₩10,000 이상 무료배송)을 확인하세요."),
        ("알리 기계식 키보드 추천은 무엇인가요?",
         f"실측 기준으로 6만 원대 {plink(87, False)} AULA F108 PRO({w(87)}, 1/1 기준 -15.2%, 1/7 23:59까지 Choice 한정 특가)와 {plink(225, False)} AULA F99 Pro({w(225)}, 재고 4개)입니다. 두 제품 모두 KC 인증번호가 확인되지 않아 판매자에게 인증번호를 문의하고, 스위치 종류·연결 방식(유선/무선)은 옵션·상세 페이지에서 확인하세요."),
        ("알리 C타입 허브 살 때 무엇을 확인해야 하나요?",
         f"첫째, 상품명과 기본 옵션이 다릅니다. {plj(273,'은',False)} 12-in-1이지만 기본 옵션은 6-in-1 HDMI, {plj(274,'은',False)} 10-in-1이지만 기본은 7-in-1, {plj(11,'은',False)} 15-in-1이지만 기본은 11-in-1 for Win입니다. 둘째, 노트북 USB-C가 DP Alt Mode(영상 출력)를 지원해야 합니다. 셋째, KC 인증번호 표기는 {plink(273, False)}(R-R-ugL-55767)만 확인됐습니다."),
        ("알리 휴대용 모니터 관부가세는 얼마인가요?",
         f"$150 이하면 면세입니다. {plink(218, False)}({usd_txt(218)})는 면세이고, {plink(81, False)}({usd_txt(81)})는 관세 약 {wn(d81['duty'])} + 부가세 약 {wn(d81['vat'])} = 약 {wn(d81['tax'])}, {plink(111, False)}({usd_txt(111)})는 약 {wn(d111['tax'])}이 붙습니다(모니터 관세 8%, 환율 {RATE:,.2f}원, 물품가격 기준)."),
        ("알리 허브·키보드의 KC 인증은 확인되나요?",
         f"허브 7종 중 KC 인증번호가 확인된 제품은 {plink(273, False)}(방통 적합성 평가 R-R-ugL-55767)뿐이고 나머지는 미표기이거나 실측 기록이 없습니다. 키보드 4종도 KC 인증번호가 확인되지 않았습니다. 무선 제품은 모델별 1대까지 전파인증이 면제되고 1년 안에 재판매하면 안 됩니다."),
    ]

    render_guide(
        slug=slug,
        title="알리 기계식 키보드·C타입 허브·휴대용 모니터 추천 — 3만~20만 원 데스크셋업 실측표 (2027) | 직구가이드",
        desc="2027 신학기·재택 데스크셋업 14종+소품 2종(AULA F108 PRO·F99 Pro 키보드, 유그린·베이스어스 USB-C 허브, 제우스랩 16인치 2.5K 휴대용 모니터 등)을 3만~20만 원대 실측가로 비교했습니다. 기본 옵션 함정(6-in-1·7-in-1·Non-Touch), KC 표기, 모니터 관세 8%, 2027 새해 세일 코드까지.",
        keywords="알리 기계식 키보드 추천, 알리 C타입 허브, 알리 휴대용 모니터, 신학기 데스크셋업 직구, AULA F108 PRO, AULA F99 Pro, 유그린 USB-C 허브, 모니터받침대, 제우스랩 휴대용 모니터",
        headline="2027 신학기·재택 데스크셋업 — 알리 기계식 키보드·C타입 허브·휴대용 모니터 실측 비교",
        section="가이드",
        crumb_label="데스크셋업 — 키보드·허브·휴대용 모니터",
        eyebrow=f"데스크셋업 직구 · {TODAY_DOT} 기준",
        h1="2027 신학기·재택 데스크셋업 — 알리 기계식 키보드·C타입 허브·휴대용 모니터 실측 비교",
        lead="키보드 <b>4종</b>·USB-C 허브 <b>7종</b>·휴대용 모니터 <b>3종</b>을 <b>3만~25만 원</b> 예산대별로 비교했습니다. <b>기본 옵션 함정</b>(6-in-1·7-in-1·Non-Touch)과 모니터 <b>관세 8%</b>까지 확인하세요.",
        body=body,
        faqs=faqs,
        ctas=[
            (f"{UP}calculator/", "관부가세 계산하기", "cta-red"),
            (f"{UP}guide/aliexpress-discount-code/", "2027 새해 세일 코드 5종 보기", "cta-line"),
        ],
    )


# =========================================================================== 5. GaN 충전기 고르는 법
GN_65 = [280, 281, 387, 384, 385, 386, 284, 282, 279]
GN_100 = [66, 64, 221, 224, 321, 146, 390, 389]
GN_BIG = [391, 182, 109]
GN_CABLE = [392, 396, 393, 394, 395, 179]
GN_ALL = GN_65 + GN_100 + GN_BIG + GN_CABLE
GN_SPEC = {
    280: "65W · 케이블 일체형(리트랙터블)",
    281: "65W · PPS·PD·QC",
    387: "67W · 디지털 디스플레이 · PD·PPS",
    384: "45W · PD 3.0·QC 4.0",
    385: "45W · X524 (케이블 미포함)",
    386: "67W · 3C1A 접지형",
    284: "65W · 포터블",
    282: "65W · GaN5 Pro",
    279: "65W · 3포트 GaN",
    66: "100W · 1m 케이블 포함 옵션",
    64: "100W · 릴 케이블 4개 내장 스테이션",
    221: "100W · 6포트",
    224: "100W",
    321: "100W · 3포트 GaN",
    146: "140W · 디지털 디스플레이",
    390: "140W · 5in1 데스크톱 · LED 디스플레이",
    389: "140W · PD 3.1",
    391: "240W · 6in1 (C1·C2 140W PD3.1, C3·C4 65W, A1·A2 60W)",
    182: "380W · 충전 스테이션 · PD 3.1",
    109: "550W · 멀티 충전 스테이션 · 내장 케이블",
}
GN_PLUG = {
    280: "EU (기본)", 281: "US (기본)", 387: "KR (KR/EU/US 옵션)", 384: "EU 전용", 385: "EU/US/UK (KR 없음)",
    386: "KR (접지형)", 284: "EU (기본)", 282: "EU (기본)", 279: "KR",
    66: "EU (기본·1m 케이블)", 64: "EU (기본·100W 케이블 포함)", 221: "US (기본)", 224: "EU (기본)",
    321: "US (기본·KR/EU 옵션 있음)", 146: "EU (기본·US/UK 옵션)", 390: "KR 옵션 있음", 389: "EU/US (KR 없음)",
    391: "한국형 플러그 옵션 있음", 182: "EU (Black-EU plug)", 109: "US",
}
GN_WARN = {
    280: "재고 15개 · KC 실측 기록 없음 · ₩10,000 이상 무료배송",
    281: "재고 9개 · US 플러그",
    387: "KC HU101170-24015 확인 · 리뷰에 &lsquo;A타입은 고속충전까지만&rsquo; 언급",
    384: "EU 플러그만 판매 · KC 미표기",
    385: "KR 플러그 없음 · 케이블 미포함 · KC 미표기",
    386: "KR 접지형 · KC 미표기",
    284: "원가 70,109원 → 42,893원 할인 · KC 실측 기록 없음",
    282: "원가 70,192원 → 41,108원 할인 · KC 실측 기록 없음",
    279: "배송 1/5~8 · KC 실측 기록 없음",
    66: "재고 260개 · KC 미표기",
    64: "Choice 한정 특가 ~1/7 23:59 · KC 미표기",
    221: "<b>기본 옵션 65W US</b> · 100W KR 옵션은 품절로 보임",
    224: "EU Plug Black · 원가 68,747원 → 8,181원 할인",
    321: "KC R-R-ugL-X757 · 재고 812개 · US 플러그 기본",
    146: "재고 3개 · EU 플러그 기본 · KC 실측 기록 없음",
    390: "<b>제목 140W · 기본 SKU 100W 표기</b> · 재고 8개 · KC 미표기",
    389: "KR 플러그 없음 · KC 미표기",
    391: "KC 미표기 · ASOMETECH 공식 스토어 · 무료배송",
    182: "EU 플러그 · KC 실측 기록 없음",
    109: "US 플러그 · KC 실측 기록 없음",
}
GN_CABLE_SPEC = {
    392: "100W · 5A · E-Marker · 0.5~3m · 앵글 옵션",
    396: "100W · 5A · 90° 앵글 · 1m·2m",
    393: "240W · 6A EPR · PD 3.1 · 디스플레이 · 1m·2m",
    394: "240W · PD 3.1 · 실리콘 · LED 디스플레이 · 1.2m·1.8m",
    395: "240W · 마그네틱 팁 · 180도 회전",
    179: "240W · 원프레스 수납형 · C→C 1m",
}
GN_CABLE_WARN = {
    392: "SKU별(길이·재질·앵글·240W) 가격 상이 · ₩10,000 이상 무료배송 · KC 미표기",
    396: "재고 17개 · ₩10,000 이상 무료배송 · KC 미표기",
    393: "리뷰 유사상품 집계 포함 · ₩10,000 이상 무료배송",
    394: "리뷰 유사상품 집계 포함 · 소형 셀러(Droma Store)",
    395: "PDP에 표시된 가장 낮은 가격 ₩2,860은 마그네틱 팁 단품가 — 케이블 세트 가격 확인 · ₩10,000 이상 무료배송",
    179: "BASEUS 공식 스토어 · 상세 옵션 Midnight 1m C→C 기준",
}


def _chg_table(ids: list[int]) -> str:
    rows = []
    for n in ids:
        rows.append([
            f'{plink(n)}<br><span style="font-size:12px;color:var(--muted);">{esc(GN_SPEC[n])}</span>',
            f'<b>{esc(GN_PLUG[n])}</b>',
            esc(kc_txt(n)),
            f'<b>{w(n)}</b><br><span style="font-size:12px;color:var(--muted);">{usd_txt(n)} · 확인 {esc(chk(n))}</span>',
            social(n),
            GN_WARN[n],
        ])
    return table(["제품 · 출력·구성 (상품 표기)", "기본 플러그", "KC 인증 표기", "실측가 · 확인일", "평점 · 리뷰 · 판매", "주의"], rows)


def build_gan_charger() -> None:
    slug = "gan-charger-buying-guide"
    cable_rows = []
    for n in GN_CABLE:
        cable_rows.append([
            f'{plink(n)}<br><span style="font-size:12px;color:var(--muted);">{esc(GN_CABLE_SPEC[n])}</span>',
            f'<b>{w(n)}</b><br><span style="font-size:12px;color:var(--muted);">{usd_txt(n)} · 확인 {esc(chk(n))}</span>',
            social(n),
            GN_CABLE_WARN[n],
        ])

    plug_rows = [
        ["<b>EU (C·F형)</b>", "그대로 꽂힘 — 같은 규격", "없음 (돼지코 불필요)", f"{plink(280)} · {plink(282)} · {plink(284)} · {plink(66)} · {plink(146)} · {plink(389)}"],
        ["<b>KR (한국형)</b>", "그대로 꽂힘", "없음", f"{plink(387)} · {plink(386)} · {plink(279)} · {plink(391)}(옵션)"],
        ["<b>US (A형)</b>", "안 맞음", "변환 어댑터 필요", f"{plink(281)} · {plink(321)} · {plink(221)} · {plink(109)}"],
        ["<b>UK (G형)</b>", "안 맞음", "변환 어댑터 필요", f"{plink(385)}(옵션) · {plink(389)}(옵션)"],
    ]

    body = f"""      <div class="callout"><b>한 줄 답 (30초 결론)</b> — 폰·태블릿 위주면 <b>{plink(387)}</b>({w(387)}, 67W·KR 플러그·<b>KC {esc(kc_txt(387).replace(' 확인', ''))} 확인</b>), 노트북 1대를 100W로 채우려면 <b>{plink(66)}</b>({w(66)}, <b>EU 플러그로 돼지코 불필요</b>), 책상에서 여러 대를 한 번에 채우려면 <b>{plink(391)}</b>({w(391)}, 한국형 플러그 옵션·단일 포트 최대 140W), 140W 노트북 두 대면 <b>{plink(182)}</b>({w(182)})입니다.</div>
{disclosure_html()}
      <p><b>핵심 요약</b> — 알리 GaN 충전기는 <b>45W~550W</b>까지 20종을 확인했고, 실측가(확인일 {date_span(GN_ALL)})는 <b>{w(280)}~{w(182)}</b>입니다. 20종 모두 $150 이하로 <b>관부가세는 면세</b>입니다. 고를 때는 ① 내 기기가 받는 W ② <b>단일 포트 최대 출력 vs 총출력</b> ③ 포트 구성 ④ <b>플러그(KR·EU는 돼지코 불필요, US는 어댑터)</b> ⑤ <b>KC 인증번호</b> ⑥ <b>E-Marker 5A 케이블</b> 순서로 보면 됩니다. 실측 20종 중 KC 인증번호가 확인된 제품은 <b>{plink(387)}(HU101170-24015)</b>과 <b>{plink(321)}(R-R-ugL-X757)</b> 두 종뿐이고, 나머지는 미표기이거나 실측 기록이 없습니다.</p>

      <h2>1. 알리 GaN 충전기 고르는 순서 6단계</h2>
      <ol>
        <li><b>내 기기가 받는 W를 먼저 정합니다</b> — 폰은 대개 15~25W, 태블릿은 30~45W, 노트북은 45~140W입니다. 노트북 종류를 모르면 <a href="{UP}charger-match/">충전기·케이블 W수 조합기</a>에서 기기 1~3개를 골라 필요한 총출력과 케이블 규격을 계산하세요.</li>
        <li><b>총출력과 단일 포트 최대 출력은 다릅니다</b> — {plj(391,'은')} <b>총출력 240W</b>지만 <b>단일 포트 최대 140W</b>(C1·C2 140W, C3·C4 65W, A1·A2 60W)이고, {plink(400)}도 총출력 165W·단일 포트 140W입니다. &lsquo;240W&rsquo;·&lsquo;300W&rsquo; 문구만 보고 240W 노트북을 붙이면 안 됩니다.</li>
        <li><b>포트 구성으로 고릅니다</b> — 노트북 1대만이면 1C~2C, 노트북+폰이면 2C1A 이상, 책상에서 여러 대(노트북·태블릿·폰·워치)면 4C2A 데스크톱형을 봅니다.</li>
        <li><b>플러그 — EU(C·F형)는 돼지코 없이 꽂힙니다</b> — EU(C·F형) 플러그는 한국 콘센트(C·F형)와 같은 규격이라 변환 어댑터 없이 바로 꽂힙니다. US(A형) 플러그는 변환 어댑터가 필요합니다. 상품명이 아니라 <b>기본 선택 옵션의 플러그</b>를 확인하세요.</li>
        <li><b>KC 인증번호를 봅니다</b> — 국내에서 안전확인을 받은 제품은 상품 페이지에 인증번호가 표기됩니다. 실측 20종 중 인증번호가 확인된 건 {plink(387)}({esc(kc_txt(387).replace(' 확인', ''))})과 {plink(321)}({esc(kc_txt(321).replace(' 확인', ''))})뿐입니다.</li>
        <li><b>케이블 — 100W는 5A E-Marker, 240W는 6A EPR</b> — 충전기만 바꾸고 60W(3A) 케이블을 그대로 쓰면 노트북은 100W를 받지 못합니다. 60W·100W·240W는 케이블의 전류량과 E-Marker 칩으로 갈립니다.</li>
      </ol>

      <h2>2. 45~67W 충전기 9종 실측 비교 — 폰·태블릿·소형 노트북</h2>
      {_chg_table(GN_65)}
      <p class="table-note">KR 플러그는 {plink(387)}·{plink(386)}·{plink(279)}, EU 플러그는 {plink(280)}·{plink(282)}·{plink(284)}·{plink(384)}로 확인됐습니다. {plj(385,'는')} EU/US/UK 옵션만 있어 KR 플러그가 없고 케이블도 포함되지 않습니다. {plink(281)}·{plj(283,'은')} US 플러그가 기본이라 변환 어댑터가 필요합니다.</p>

      <h2>3. 100~140W 충전기 8종 실측 비교 — 노트북 1대</h2>
      {_chg_table(GN_100)}
      <p class="table-note">{plj(221,'은')} 실측가 {w(221)}이 <b>기본 옵션 &lsquo;GaN 65W US&rsquo;(65W·미국 플러그)</b> 기준이고 100W KR 옵션은 품절로 보입니다. {plj(390,'은')} 제목이 140W지만 PDP 기본 SKU는 최대출력 100W로 표기돼 있어 옵션 확인이 필요합니다. {plj(146,'은')} 재고 3개로 확인됐습니다.</p>

      <h2>4. 240~550W 충전 스테이션 3종 — 책상에서 여러 대</h2>
      {_chg_table(GN_BIG)}
      <p class="table-note">무선 충전을 겸한 <b>{plink(69)}</b>({w(69)}, 105W·무선 15W·EU 플러그 기본·재고 6개·KC 미확인)도 있습니다. 380W·550W는 총출력 표기이므로 포트별 출력은 상세 페이지에서 확인하세요.</p>

      <h2>5. 플러그 정리 — EU는 왜 돼지코가 필요 없나요?</h2>
      {table(["플러그", "한국 콘센트", "필요한 것", "실측 제품 예"], plug_rows)}
      <p class="table-note">EU(C·F형)는 한국에서 쓰는 C·F형 콘센트와 같은 규격이라 변환 어댑터 없이 바로 꽂힙니다. 다만 접지가 필요한 노트북용 충전기는 구성품의 접지 핀 여부를 확인하세요. US(A형)·UK(G형) 플러그는 변환 어댑터가 필수입니다.</p>

      <h2>6. E-Marker 케이블 — 100W·240W는 케이블에서 갈립니다</h2>
      <p>USB-C PD는 전압(V)×전류(A)로 W가 정해집니다. <b>20V × 5A = 100W</b>가 되려면 케이블이 <b>5A</b>를 견뎌야 하고, 그 정보를 담은 <b>E-Marker 칩</b>이 케이블에 들어 있어야 합니다. 일반 3A 케이블은 60W(20V×3A)까지입니다. <b>240W(PD 3.1 EPR)</b>는 <b>6A EPR</b> 케이블이 필요합니다. 유튜브 직구가이드 <b>초근접 원리 1호</b>에서 이 E-Marker 칩·20V×5A=100W·실리콘 vs GaN 발열 원리를 다뤘고, 영상 제품 카드의 2종({plink(387)}·{plink(321)})이 이 글의 비교표에도 들어 있습니다.</p>
      {table(["케이블", "실측가 · 확인일", "평점 · 리뷰 · 판매", "주의"], cable_rows)}
      <p class="table-note">케이블은 ₩10,000 이상 주문 시 무료배송인 상품이 많아 단독 주문하면 배송비가 붙을 수 있습니다. {plj(395,'는')} PDP에 표시된 가장 낮은 가격 ₩2,860이 <b>마그네틱 팁 단품</b> 가격이라 케이블 세트 가격을 확인해야 합니다.</p>

      <h2>7. 사기 전 꼭 거를 함정 5가지</h2>
      <ol>
        <li><b>기본 옵션이 US 플러그·낮은 출력</b> — {plink(221)}(기본 65W US·100W KR 품절), {plink(390)}(기본 SKU 100W 표기), {plink(281)}(US), {plink(321)}(US 기본·KR/EU 옵션 있음). 상품명과 실측가가 말하는 조건이 다를 수 있습니다.</li>
        <li><b>KR 옵션이 없는 제품</b> — {plink(385)}·{plink(389)}·{plink(388)} 등은 KR 플러그 옵션이 없습니다. EU 옵션을 고르면 돼지코 없이 꽂히지만, US·UK 옵션은 어댑터가 필요합니다.</li>
        <li><b>KC 인증번호가 없는 제품이 다수</b> — 20종 중 확인된 것은 {plink(387)}·{plink(321)} 두 종뿐이고, {plink(384)}·{plink(385)}·{plink(386)}·{plink(388)}·{plink(389)}·{plink(390)}·{plink(391)} 등은 판매자가 KC 인증번호를 표기하지 않았습니다. 고출력 충전기는 발열·화재 위험이 있어 인증번호가 보이는 제품을 우선하세요.</li>
        <li><b>옵션·케이블 별도 가격</b> — {plj(388,'는')} 1케이블·2케이블 옵션 가격이 다르고, {plink(146)}(재고 3개)·{plink(390)}(재고 8개)·{plj(391,'은')} 재고가 적습니다. 케이블이 포함인지도 옵션명에서 확인하세요.</li>
        <li><b>관부가세와 배송일</b> — 실측 20종은 모두 $150 이하로 면세지만, 충전기·전원 기기는 관세 8% 품목이므로 $150을 넘는 조합(대용량 스테이션 2대 등)은 <a href="{UP}calculator/">관부가세 계산기</a>로 확인하세요. 배송일은 {plink(279)} {ship(279)}, {plink(282)} {ship(282)}, {plink(284)} {ship(284)} 등으로 확인됐고, 세일 기간에는 밀릴 수 있습니다.</li>
      </ol>

{sale_section(8, f'''      <ul>
        <li><b>65W 충전기 단품은 ₩50,000 미만</b> — {plink(387)}({w(387)})+{plink(392)}({w(392)}) = {wn((P(387).get('krw') or 0) + (P(392).get('krw') or 0))}으로 아직 KRNY04(₩50,000 이상) 조건에 닿지 않습니다. 충전기를 2개 담거나 100W 이상으로 올리세요.</li>
        <li><b>₩50,000 이상 KRNY04(₩6,000 할인)</b> — {plink(64)}({w(64)}), {plink(224)}({w(224)}), {plink(389)}({w(389)}), {plink(69)}({w(69)}), {plink(109)}({w(109)}), {plink(321)}({w(321)}), {plink(182)}({w(182)})이 단독으로 해당합니다.</li>
        <li><b>₩100,000 이상 KRNY09(₩11,500 할인)</b> — {plink(321)}+{plink(182)} 합계 {wn((P(321).get('krw') or 0) + (P(182).get('krw') or 0))}처럼 100W와 고출력 스테이션을 함께 담을 때 유리합니다(코드는 1개만 적용).</li>
        <li><b>네이버페이 10만 원 이상 결제 7,000원 즉시 할인</b> — 코드 할인 뒤 결제 금액이 10만 원 이상이면 네이버페이로 결제할 때 한 번 더 할인됩니다(선착순).</li>
      </ul>''')}

      <h2>9. 이 가이드의 대표 추천</h2>
      {pick_grid([387, 66, 391, 392], UP, {387: "67W KR 플러그 · KC HU101170-24015", 66: "100W · EU 플러그 · 37,900원", 391: "240W 총출력 · 단일 포트 140W", 392: "가성비 100W 케이블 · 6,900원"})}

      {link_grid([
        (f"{UP}charger-match/", "충전기·케이블 W수 조합기 — 내 기기 필요 W 계산", ""),
        (f"{UP}curations/gan-charger-65w-100w/", "65W·100W GaN 충전기 비교 추천 (14종)", ""),
        (f"{UP}curations/gan-100w-chargers/", "100W 이상 GaN 충전기 TOP 5", ""),
        (f"{UP}magazine/gan-charger-pd31-guide/", "GaN 충전기·PD 3.1 가이드", ""),
        (f"{UP}guide/aliexpress-discount-code/", "2027년 1월 알리 할인코드·초이스 데이 총정리", ""),
        (f"{UP}calculator/", "관부가세 계산기", ""),
      ])}"""

    faqs = [
        ("알리 GaN 충전기 추천 1순위는 무엇인가요?",
         f"폰·태블릿 위주라면 {plink(387, False)}({w(387)}, 67W·KR 플러그·KC {kc_txt(387).replace(' 확인', '')} 확인)입니다. 노트북 1대를 100W로 충전하려면 {plink(66, False)}({w(66)}, EU 플러그로 돼지코 불필요), 책상에서 여러 대를 한 번에 충전하려면 {plink(391, False)}({w(391)}, 단일 포트 최대 140W·한국형 플러그 옵션)을 권합니다."),
        ("알리 충전기 EU 플러그는 변환 어댑터(돼지코)가 필요 없나요?",
         f"네. EU(C·F형) 플러그는 한국 콘센트(C·F형)와 같은 규격이라 변환 어댑터 없이 바로 꽂힙니다. 실측에서 #280·#282·#284·#066·#146·{plink(389, False)} 등이 EU 플러그 기본 또는 옵션입니다. 반면 US(A형)·UK(G형) 플러그는 변환 어댑터가 필요하니 결제 화면의 플러그 옵션을 확인하세요."),
        ("100W 충전기에는 어떤 케이블을 써야 하나요?",
         "100W(20V×5A)는 5A를 견디고 E-Marker 칩이 들어 있는 USB-C 케이블이 필요합니다. 3A 케이블은 60W(20V×3A)까지입니다. 240W PD 3.1은 6A EPR 케이블이 필요하며, 실측 케이블로는 #392 유그린 100W 5A E-Marker(6,900원), #393 투키 240W PD3.1(4,400원), #396 에사거 ㄱ자형 100W(5,858원) 등이 있습니다."),
        ("알리 GaN 충전기의 KC 인증은 믿을 수 있나요?",
         f"실측 20종 중 KC 인증번호가 확인된 제품은 #387 투키 67W(HU101170-24015)와 #321 유그린 100W(R-R-ugL-X757) 두 종입니다. #384·#385·#386·#388·#389·#390·{plink(391, False)} 등은 판매자가 KC 인증번호를 표기하지 않았습니다. 고출력 충전기는 발열·화재 위험이 있으니 인증번호가 보이는 제품을 우선하고, 없으면 판매자에게 문의하세요."),
        ("알리 GaN 충전기도 관부가세가 붙나요?",
         "실측 20종은 모두 $150 이하라 면세 범위입니다. 충전기·전원 기기는 관세 8% 품목이므로 $150을 넘는 주문(대용량 스테이션 2대 등)은 관세 8%와 부가세 10%가 함께 붙습니다. 같은 날 같은 판매자 주문은 합산과세될 수 있어 주문일을 나누세요."),
    ]

    render_guide(
        slug=slug,
        title="알리 GaN 충전기 고르는 법 (2027) — 65W·100W·140W·240W 체크리스트와 실측 20종 비교표 | 직구가이드",
        desc=f"알리 GaN 충전기 20종과 E-Marker 케이블 6종을 {date_span(GN_ALL).replace(' ~ ', '~')} 실측가로 비교했습니다. 단일 포트 최대 출력과 총출력 차이, E-Marker 5A 케이블, EU(C·F형)·KR 플러그는 돼지코 없이 바로 꽂힌다는 점, KC 인증번호가 표기된 2종, 기본 옵션 US 플러그 함정까지 구매 전 체크리스트로 정리.",
        keywords="알리 GaN 충전기 추천, 100W 멀티충전기, 알리 충전기 EU 플러그, PD 3.1 충전기, E-Marker 케이블, 240W 충전기, 투키 67W KR, 베이스어스 100W, 충전기 KC 인증",
        headline="알리 GaN 멀티충전기 고르는 법 — 65W·100W·140W·240W 체크리스트와 실측 20종 비교",
        section="가이드",
        crumb_label="알리 GaN 충전기 고르는 법",
        eyebrow=f"GaN 충전기 직구 · {TODAY_DOT} 기준",
        h1="알리 GaN 멀티충전기 고르는 법 — 65W·100W·140W·240W 체크리스트",
        lead="알리 GaN 충전기 <b>20종</b>과 E-Marker 케이블 <b>6종</b>을 실측가로 비교했습니다. <b>단일 포트 최대 출력 vs 총출력</b>, <b>EU(C·F형)는 돼지코 불필요</b>, <b>100W=5A E-Marker·240W=6A EPR</b>, <b>KC 인증번호</b>를 기준으로 고르세요.",
        body=body,
        faqs=faqs,
        ctas=[
            (f"{UP}charger-match/", "내 기기 필요 W 계산하기", "cta-red"),
            (f"{UP}guide/aliexpress-discount-code/", "2027 새해 세일 코드 5종 보기", "cta-line"),
        ],
    )


def build() -> list[str]:
    build_power_bank()
    build_vacuum()
    build_anc()
    build_desk_setup()
    build_gan_charger()
    return [
        "guide/power-bank-guide/",
        "guide/vacuum-cleaner-guide/",
        "guide/anc-earphone-headphone-guide/",
        "guide/desk-setup-keyboard-hub/",
        "guide/gan-charger-buying-guide/",
    ]


if __name__ == "__main__":
    print("\n".join(build()))


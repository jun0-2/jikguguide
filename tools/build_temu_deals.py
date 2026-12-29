#!/usr/bin/env python3
"""테무 할인·혜택 허브 페이지 생성기: /temu-deals/

    python3 tools/build_temu_deals.py

- 데이터(단일 소스)
  * data/temu_deals.json : 페이지 문구·추천 코드·혜택 구조·공식 보장 제도·FAQ·비교 하이라이트 설정
  * data/temu_matches.json : 알리 vs 테무 매칭 60종 (테무 가격·링크·평점 / checkedAt)
  * data/products.json : 알리 실측가·제품명·카테고리·이미지
- 결과: temu-deals/index.html (멱등 — 매번 통째로 다시 쓴다)
- 사실 원칙: 확인되지 않은 할인코드·할인율을 지어내지 않는다. 입력형 일반 할인코드는
  generalCodes.count(0종)를 그대로 표기하고, 공식 정책은 출처 URL·확인일과 함께만 적는다.
- GA4: 테무 제휴 링크는 share.js 가 href(temu.to/)로 자동 감지해 affiliate_click
  platform="temu" 로 보낸다. 복사 버튼은 data-copy + data-platform="temu".
- 링크: 60종 모두 /p/{id}/ 상세 페이지로 내부 연결하고, 각 카드에 '테무에서 보기' 제휴 버튼을 둔다.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

import alt_text
import thumbs
from site_data import CATS, COUNT, GA_ID, SITE, PRICE_CHECKED, TEMU_FREE_SHIPPING

ROOT = Path(__file__).resolve().parent.parent
DEALS_PATH = ROOT / "data" / "temu_deals.json"
MATCHES_PATH = ROOT / "data" / "temu_matches.json"
PRODUCTS_PATH = ROOT / "data" / "products.json"
OUT = ROOT / "temu-deals" / "index.html"

URL = f"{SITE}/temu-deals/"
COVER = "assets/editorial/cover-temu-deals.webp"
INLINE = "assets/editorial/inline-temu-deals-structure.webp"
UP = "../"

NAV_ITEMS = [
    ("calculator", "관부가세 계산기"),
    ("tracking", "통관·배송조회"),
    ("sizechart", "사이즈표"),
    ("salecalendar", "세일 달력"),
    ("drops", "가격 단계"),
    ("temu-deals", "테무 혜택"),
    ("charger-match", "충전기 조합"),
    ("guide", "가이드"),
    ("qna", "Q&amp;A"),
    ("brands", "브랜드관"),
    ("curations", "비교표"),
    ("magazine", "매거진"),
]


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def num(v: int | float) -> str:
    return f"{int(v):,}"


def ga_snippet() -> str:
    return f"""<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA_ID}');
</script>"""


def doc_nav(active: str) -> str:
    links = []
    for slug, label in NAV_ITEMS:
        if slug == active:
            links.append(f'      <a class="doc-link is-active" href="{UP}{slug}/" aria-current="page">{label}</a>')
        else:
            links.append(f'      <a class="doc-link" href="{UP}{slug}/">{label}</a>')
    links.append(f'      <a class="doc-link" href="{UP}">제품 {COUNT}개</a>')
    return (
        '<header class="doc-nav">\n  <div class="wrap doc-nav-in">\n'
        f'    <a class="doc-brand" href="{UP}"><img src="{UP}assets/logo.png" alt="{esc(alt_text.logo_alt("테무 할인·혜택"))}" width="28" height="28">직구가이드</a>\n'
        '    <nav class="doc-links" aria-label="직구 도구">\n'
        + "\n".join(links)
        + "\n    </nav>\n  </div>\n</header>"
    )


def share_band(foot: bool = False) -> str:
    cls = "share-band share-band--foot" if foot else "share-band"
    head_txt = "이 페이지, 친구에게 공유" if foot else "직구 친구에게 보내기"
    sub_txt = "테무 추천 코드·무료배송·공식 보장을 한눈에" if not foot else "테무에서 사기 전에 다시 꺼내 쓰는 페이지예요"
    title = "테무 할인·혜택 총정리 — 추천 코드 acd847434·알리 vs 테무 60종 비교 | 직구가이드"
    text = "테무 신규 앱 추천 코드 acd847434, 무료배송 13,000원 기준, 반품 90일·가격 조정 30일 같은 공식 보장과 알리 vs 테무 60종 비교를 한 페이지에 정리했어요."
    line = "[직구가이드] 테무 할인·혜택 총정리 — 추천 코드 acd847434·무료배송 13,000원·알리 vs 테무 60종 비교 👉 https://jikguguide.com/temu-deals/"
    return f"""  <div class="{cls}">
    <span class="share-band-txt">{head_txt}<small>{sub_txt}</small></span>
    <div class="share-bar">
      <button type="button" class="share-btn share-btn--primary" data-share data-share-type="tool" data-share-id="temu-deals"
        data-share-title="{esc(title)}" data-share-text="{esc(text)}" data-share-url="{URL}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 10.6 6.8-3.9M8.6 13.4l6.8 3.9"/></svg>
        공유하기
      </button>
      <button type="button" class="share-btn" data-share-line="{esc(line)}"
        data-share-title="{esc(title)}" data-share-type="tool" data-share-id="temu-deals" data-share-url="{URL}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>
        한 줄 복사
      </button>
    </div>
  </div>"""


def save_note() -> str:
    return """  <div class="tool-save" role="note">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3.5h12a1 1 0 0 1 1 1v16l-7-4.2-7 4.2v-16a1 1 0 0 1 1-1z"/></svg>
    <span><b>테무에서 결제하기 전에 꺼내 쓰는 페이지</b> — 즐겨찾기(북마크)해 두세요. <kbd>Ctrl</kbd>+<kbd>D</kbd> (Mac <kbd>⌘</kbd>+<kbd>D</kbd>)</span>
  </div>"""


def foot_block() -> str:
    return """  <footer class="article-foot">
    ※ 이 페이지의 일부 링크(알리익스프레스·테무(Temu))를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다. 가격·옵션·배송비는 결제 시점의 각 플랫폼 화면에서 확인해 주세요.<br>
    <a href="../">직구가이드 홈</a> · <a href="../calculator/">관부가세 계산기</a> · <a href="../tracking/">통관·배송 조회</a> · <a href="../sizechart/">사이즈표</a> · <a href="../salecalendar/">알리 세일 달력</a> · <a href="../charger-match/">충전기 조합</a> · <a href="../guide/temu-first-buy/">테무 첫구매 가이드</a> · <a href="../guide/">직구 가이드</a> · <a href="../qna/">문의 · Q&amp;A</a>
    <p class="foot-links"><a href="../privacy/">개인정보 처리방침</a></p>
  </footer>
</main>

<div class="toast doc-toast" id="toast" role="status" aria-live="polite"></div>
<script src="../share.js" defer></script>"""


# ---------------------------------------------------------------------------
# 알리 vs 테무 비교
# ---------------------------------------------------------------------------

def diff_of(ali: int, temu: int) -> tuple[str, str]:
    diff = abs(ali - temu)
    if diff <= 100:
        return "same", f"사실상 같은 가격 (차이 {num(diff)}원)"
    loser = max(ali, temu)
    pct = round(diff / loser * 100)
    if temu < ali:
        return "temu", f"테무가 {num(diff)}원 저렴 (-{pct}%)"
    return "ali", f"알리가 {num(diff)}원 저렴 (-{pct}%)"


def is_exact(item: dict) -> bool:
    return str(item.get("matchType") or "").lower() == "exact"


def temu_meta(item: dict) -> str:
    parts: list[str] = []
    if item.get("temuRating") is not None:
        try:
            parts.append(f"★ {float(item['temuRating']):.1f}")
        except (TypeError, ValueError):
            pass
    if item.get("temuReviews"):
        try:
            parts.append(f"리뷰 {int(item['temuReviews']):,}")
        except (TypeError, ValueError):
            pass
    if item.get("temuSold"):
        parts.append(f"{item['temuSold']} 판매")
    return " · ".join(parts) if parts else "평점 미집계"


def ali_meta(p: dict) -> str:
    parts: list[str] = []
    try:
        rating = float(p.get("rating") or 0)
    except (TypeError, ValueError):
        rating = 0.0
    if rating > 0:
        parts.append(f"★ {rating:.1f}")
    try:
        reviews = int(p.get("reviews") or 0)
    except (TypeError, ValueError):
        reviews = 0
    if reviews:
        parts.append(f"리뷰 {reviews:,}")
    return " · ".join(parts) if parts else "리뷰 집계 없음"


def cmp_card(item: dict, p: dict, big: bool = False) -> str:
    n = item["id"]
    pid = str(p["id"])
    name = p["name"]
    cat = CATS.get(p.get("cat", ""), p.get("cat", ""))
    cat_label = p.get("catLabel") or cat
    img = thumbs.thumb_path(p.get("img") or "assets/logo.png", UP)
    alt = alt_text.product_card_alt(p)
    exact = is_exact(item)
    flag = "동일품" if exact else "유사품"
    flag_cls = "td-flag td-flag--exact" if exact else "td-flag"
    cls, txt = diff_of(int(p["krw"]), int(item["temuPriceKrw"]))
    # 스펙 요약 뒤에 붙은 '알리 #NNN ...' 는 비교 문구가 이미 설명하므로 잘라낸다
    spec = re.split(r"\s*[·(]?\s*알리\s*#", (item.get("specSummary") or "").strip())[0].strip(" ·(")
    title_txt = (item.get("temuTitle") or "").strip()
    short_title = title_txt if len(title_txt) <= 70 else title_txt[:69].rstrip() + "…"
    card_cls = "td-cmp-card td-cmp-card--exact" if exact else "td-cmp-card"
    big_cls = " td-cmp-card--big" if big else ""
    return f"""      <article class="{card_cls}{big_cls}" data-item-id="{esc(pid)}" data-item-name="{esc(name)}" data-item-category="{esc(cat_label)}" data-placement="temu_deals_compare" data-jg-view>
        <a class="td-cmp-img" href="{UP}p/{n}/" tabindex="-1" aria-label="{esc(name)} 직구가이드 상세 보기">
          <img src="{esc(img)}" alt="{esc(alt)}" width="400" height="400" loading="lazy" decoding="async">
        </a>
        <div class="td-cmp-body">
          <div class="td-cmp-top"><span class="{flag_cls}">{flag}</span><span class="td-cmp-cat">{esc(cat_label)}</span></div>
          <a class="td-cmp-name" href="{UP}p/{n}/" data-jg-select data-item-id="{esc(pid)}" data-item-name="{esc(name)}" data-item-category="{esc(cat_label)}" data-placement="temu_deals_compare_detail">#{esc(pid)} {esc(name)}</a>
          <p class="td-cmp-spec"><span>테무 상품</span>{esc(short_title)}</p>
          <div class="td-cmp-prices">
            <span class="td-price td-price--ali"><small>AliExpress</small><b>{num(p['krw'])}원</b></span>
            <span class="td-parrow" aria-hidden="true">→</span>
            <span class="td-price td-price--temu"><small>TEMU · {flag}</small><b>{num(item['temuPriceKrw'])}원</b></span>
          </div>
          <p class="td-diff td-diff--{cls}">{esc(txt)}</p>
          <p class="td-cmp-meta"><span>알리 {esc(ali_meta(p))}</span><span>테무 {esc(temu_meta(item))}</span></p>
          {f'<p class="td-cmp-feat">테무 스펙: {esc(spec)}</p>' if spec else ''}
          <div class="td-cmp-actions">
            <a class="td-btn td-btn--line" href="{UP}p/{n}/" data-jg-select data-item-id="{esc(pid)}" data-item-name="{esc(name)}" data-item-category="{esc(cat_label)}" data-placement="temu_deals_compare_detail">직구가이드 비교 상세 →</a>
            <a class="td-btn td-btn--temu" href="{esc(item['temuAffiliateUrl'])}" target="_blank" rel="sponsored noopener noreferrer" data-item-id="{esc(pid)}" data-item-name="{esc(name)}" data-item-category="{esc(cat_label)}" data-placement="temu_deals_compare_temu" aria-label="테무에서 {esc(flag)} {esc(name)} 현재가 확인 (새 창)">테무에서 보기 →</a>
          </div>
        </div>
      </article>"""


def all_row(item: dict, p: dict) -> str:
    n = item["id"]
    pid = str(p["id"])
    name = p["name"]
    cat_label = p.get("catLabel") or CATS.get(p.get("cat", ""), p.get("cat", ""))
    exact = is_exact(item)
    flag = "동일품" if exact else "유사품"
    cls, txt = diff_of(int(p["krw"]), int(item["temuPriceKrw"]))
    img = thumbs.thumb_path(p.get("img") or "assets/logo.png", UP)
    alt = alt_text.product_card_alt(p)
    return (
        f'          <li class="td-allrow">'
        f'<a class="td-allrow-main" href="{UP}p/{n}/" data-jg-select data-item-id="{esc(pid)}" data-item-name="{esc(name)}" data-item-category="{esc(cat_label)}" data-placement="temu_deals_all">'
        f'<img src="{esc(img)}" alt="{esc(alt)}" width="44" height="44" loading="lazy" decoding="async">'
        f'<span class="td-allrow-txt"><b>#{esc(pid)} {esc(name)}</b>'
        f'<small>알리 {num(p["krw"])}원 → 테무 {num(item["temuPriceKrw"])}원 · <em class="td-allrow-diff td-diff--{cls}">{esc(txt)}</em></small></span>'
        f'<span class="{("td-flag td-flag--exact" if exact else "td-flag")}">{flag}</span>'
        f'</a>'
        f'<a class="td-allrow-temu" href="{esc(item["temuAffiliateUrl"])}" target="_blank" rel="sponsored noopener noreferrer" data-item-id="{esc(pid)}" data-item-name="{esc(name)}" data-item-category="{esc(cat_label)}" data-placement="temu_deals_all_temu" aria-label="테무에서 {esc(name)} 현재가 확인 (새 창)">테무</a>'
        f'</li>'
    )


# ---------------------------------------------------------------------------
# JSON-LD
# ---------------------------------------------------------------------------

def build_jsonld(deals: dict, items: list[dict], pby: dict[int, dict], exact_ids: list[int], featured_ids: list[int]) -> dict:
    faqs = deals.get("faq", [])
    ordered = exact_ids + featured_ids + [it["id"] for it in items if it["id"] not in exact_ids and it["id"] not in featured_ids]
    list_items = []
    for i, n in enumerate(ordered, 1):
        p = pby.get(n)
        if not p:
            continue
        list_items.append({
            "@type": "ListItem",
            "position": i,
            "name": f"#{p['id']} {p['name']}",
            "url": f"{SITE}/p/{n}/",
        })
    checked = deals.get("checkedAt") or "2026-12-28"
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": f"{URL}#page",
                "url": URL,
                "name": "테무 할인·혜택 총정리 — 추천 코드 acd847434·무료배송 13,000원·알리 vs 테무 60종 비교",
                "description": deals["page"]["desc"],
                "inLanguage": "ko-KR",
                "dateModified": checked,
                "isPartOf": {"@id": f"{SITE}/#website"},
                "publisher": {"@id": f"{SITE}/#organization"},
                "mainEntity": {
                    "@type": "ItemList",
                    "name": "알리 vs 테무 실측 비교 60종",
                    "numberOfItems": len(ordered),
                    "itemListElement": list_items,
                },
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "직구가이드", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": "테무 할인·혜택", "item": URL},
                ],
            },
            {
                "@type": "FAQPage",
                "@id": f"{URL}#faq",
                "mainEntity": [
                    {"@type": "Question", "name": re.sub(r"<[^>]+>", "", q),
                     "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}}
                    for q, a in faqs
                ],
            },
        ],
    }


# ---------------------------------------------------------------------------
# 페이지 조립
# ---------------------------------------------------------------------------

def build() -> str:
    deals = json.loads(DEALS_PATH.read_text(encoding="utf-8"))
    matches = json.loads(MATCHES_PATH.read_text(encoding="utf-8"))
    products = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))["products"]
    pby = {int(p["n"]): p for p in products}
    items = [it for it in matches.get("items", []) if it.get("temuAffiliateUrl") and it.get("temuPriceKrw") and int(it["id"]) in pby]
    by_id = {int(it["id"]): it for it in items}
    total = len(items)
    tempered_checked = matches.get("checkedAt") or deals.get("checkedAt") or ""
    free_krw = int(matches.get("freeShippingKrw") or TEMU_FREE_SHIPPING or 13000)

    cfg = deals.get("compare", {})
    exact_ids = [int(n) for n in cfg.get("exactIds", []) if int(n) in by_id and is_exact(by_id[int(n)])]
    if not exact_ids:
        exact_ids = [it["id"] for it in items if is_exact(it)]
    limit = int(cfg.get("featuredLimit") or 12)
    featured_ids: list[int] = []
    for raw in cfg.get("featuredIds", []):
        n = int(raw)
        if n in by_id and n not in exact_ids and n not in featured_ids:
            featured_ids.append(n)
        if len(featured_ids) >= limit:
            break
    if len(featured_ids) < limit:
        for it in sorted(items, key=lambda x: -abs(int(x["temuPriceKrw"]) - int(pby[int(x["id"])]["krw"]))):
            n = int(it["id"])
            if n in exact_ids or n in featured_ids:
                continue
            featured_ids.append(n)
            if len(featured_ids) >= limit:
                break
    rest_ids = [int(it["id"]) for it in items if int(it["id"]) not in exact_ids and int(it["id"]) not in featured_ids]
    similar_n = total - len(exact_ids)

    code = deals["code"]
    checked_at = deals.get("checkedAt", "2026-12-28")
    page = deals["page"]
    title = page["title"]
    desc = page["desc"]
    keywords = page["keywords"]
    jsonld = build_jsonld(deals, items, pby, exact_ids, featured_ids)

    # ---- 혜택 카드 ----
    badges_html = "\n".join(
        f'          <div class="td-benefit"><b>{esc(b["v"])}</b><span>{esc(b["t"])}</span><small>{esc(b["s"])}</small></div>'
        for b in code.get("badges", [])
    )
    deals_rows = "\n".join(
        f'          <tr><td><b>{esc(d["name"])}</b></td><td>{esc(d["value"])}</td><td>{esc(d["cond"])}<br><small class="td-src">{esc(d.get("src", ""))}</small></td>'
        f'<td><span class="td-badge td-badge--{esc(d.get("tone") or "app")}">{esc(d["status"])}</span></td></tr>'
        for d in deals.get("deals", [])
    )
    policy_rows = "\n".join(
        (lambda src: f'          <tr><td><b>{esc(pl["name"])}</b></td><td><b class="td-hl">{esc(pl["headline"])}</b></td><td>{esc(pl["detail"])}<br><small class="td-src">출처: {src} · {esc(pl.get("sourceNote", ""))} · {esc(pl.get("checked", ""))}</small></td></tr>')(
            (f'<a href="{esc(pl["sourceUrl"])}" target="_blank" rel="noopener noreferrer">{esc(pl["source"])}</a>' if pl.get("sourceUrl") else esc(pl["source"]))
        )
        for pl in deals.get("policies", [])
    )

    exact_cards = "\n".join(cmp_card(by_id[n], pby[n], big=True) for n in exact_ids)
    feat_cards = "\n".join(cmp_card(by_id[n], pby[n]) for n in featured_ids)
    rest_rows = "\n".join(all_row(by_id[n], pby[n]) for n in rest_ids)
    exact_names = " · ".join(f'<a href="{UP}p/{n}/">#{esc(pby[n]["id"])} {esc(pby[n]["name"])}</a>' for n in exact_ids)

    faqs = deals.get("faq", [])
    faq_html = "\n".join(
        f'      <details{" open" if i == 0 else ""}>\n        <summary>{esc(q)}</summary>\n        <p class="faq-a">{esc(a)}</p>\n      </details>'
        for i, (q, a) in enumerate(faqs)
    )

    gc = deals["generalCodes"]

    page_css = """<style>
  .td-eyebrow{color:#c2410c;}
  .td-eyebrow i{background:#f97316;}
  .td-orange{color:#c2410c;}
  .td-top-stats{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 0;}
  .td-stat{flex:1 1 150px;padding:12px 14px;border-radius:14px;background:#fff7ed;border:1px solid #fed7aa;}
  .td-stat b{display:block;font-size:20px;font-weight:900;letter-spacing:-.03em;color:#c2410c;font-variant-numeric:tabular-nums;line-height:1.2;}
  .td-stat span{display:block;margin-top:2px;font-size:12px;font-weight:700;color:#7c2d12;}
  .td-stat small{display:block;margin-top:2px;font-size:11.5px;line-height:1.5;color:#9a5b2c;}
  .td-code-card{margin-top:10px;padding:18px;border-radius:18px;background:linear-gradient(160deg,#fff7ed 0%,#ffffff 70%);border:1px solid #fed7aa;}
  .td-code-top{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;}
  .td-pill{display:inline-flex;align-items:center;padding:4px 11px;border-radius:999px;background:#f97316;color:#fff;font-size:12px;font-weight:800;letter-spacing:-.01em;}
  .td-checked{font-size:12px;font-weight:700;color:#9a3412;}
  .td-code-h{margin:10px 0 12px;font-size:17px;font-weight:800;letter-spacing:-.025em;color:#111827;line-height:1.4;}
  .td-code-row{display:flex;align-items:stretch;gap:8px;}
  .td-code-box{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;gap:2px;padding:10px 14px;border-radius:14px;background:#fff;border:1px solid #fed7aa;}
  .td-code-box small{font-size:11.5px;font-weight:700;color:#9a3412;}
  .td-code-box code{font-family:inherit;font-size:26px;font-weight:900;letter-spacing:.01em;color:#111827;line-height:1.25;word-break:break-all;}
  .td-copy{flex:none;min-width:72px;padding:0 16px;border-radius:14px;border:0;background:#f97316;color:#fff;font-family:inherit;font-size:14px;font-weight:800;cursor:pointer;transition:background-color .15s ease,transform .15s ease;}
  .td-copy:hover{background:#ea580c;transform:translateY(-1px);}
  .td-cta{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:12px;padding:15px 18px;border-radius:14px;background:#f97316;color:#fff;font-size:15.5px;font-weight:800;letter-spacing:-.02em;text-decoration:none;box-shadow:0 12px 24px -14px rgba(249,115,22,.8);transition:background-color .15s ease,transform .15s ease;}
  .td-cta:hover{background:#ea580c;transform:translateY(-1px);}
  .td-note{margin:10px 0 0;font-size:12px;line-height:1.65;color:#7c2d12;}
  .td-benefits{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:14px;}
  @media(min-width:680px){.td-benefits{grid-template-columns:repeat(4,minmax(0,1fr));}}
  .td-benefit{display:flex;flex-direction:column;gap:2px;min-width:0;padding:12px 13px;border-radius:14px;background:#fff;border:1px solid #e5e7eb;}
  .td-benefit b{font-size:21px;font-weight:900;letter-spacing:-.03em;color:#c2410c;line-height:1.2;font-variant-numeric:tabular-nums;}
  .td-benefit span{font-size:12.5px;font-weight:800;color:#111827;}
  .td-benefit small{font-size:11.5px;line-height:1.5;color:#6b7280;}
  .td-timing{margin:12px 0 0;font-size:13px;line-height:1.7;color:var(--ink-2);}
  .td-flag{display:inline-flex;align-items:center;padding:3px 8px;border-radius:999px;background:#f3f4f6;color:#4b5563;font-size:11px;font-weight:800;white-space:nowrap;}
  .td-flag--exact{background:#ffedd5;color:#c2410c;}
  .td-badge{display:inline-block;padding:3px 8px;border-radius:999px;font-size:11.5px;font-weight:800;line-height:1.35;text-align:center;white-space:normal;word-break:keep-all;}
  .td-badge--ok{background:#ecfdf5;color:#047857;}
  .td-badge--off{background:#f3f4f6;color:#4b5563;}
  .td-badge--app{background:#fff7ed;color:#c2410c;}
  .td-src{display:inline-block;margin-top:2px;font-size:11.5px;line-height:1.5;color:#6b7280;}
  .td-src a{color:#c2410c;font-weight:700;}
  .td-hl{color:#c2410c;}
  .td-cmp-tools{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:2px 0 12px;}
  .td-cmp-tools p{margin:0;font-size:12.5px;line-height:1.6;color:var(--muted);}
  .td-cmp-tools b{color:#111827;}
  .td-exact-grid{display:grid;grid-template-columns:1fr;gap:12px;}
  @media(min-width:760px){.td-exact-grid{grid-template-columns:repeat(2,minmax(0,1fr));}}
  .td-cmp-grid{display:grid;grid-template-columns:1fr;gap:12px;margin-top:14px;}
  @media(min-width:680px){.td-cmp-grid{grid-template-columns:repeat(2,minmax(0,1fr));}}
  @media(min-width:1020px){.td-cmp-grid{grid-template-columns:repeat(3,minmax(0,1fr));}}
  .td-cmp-card{display:flex;flex-direction:column;min-width:0;background:#fff;border:1px solid #e5e7eb;border-radius:16px;overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,.04);}
  .td-cmp-card--exact{border-color:#fdba74;box-shadow:0 10px 26px -18px rgba(249,115,22,.55);}
  .td-cmp-img{display:block;background:#f3f4f6;}
  .td-cmp-img img{display:block;width:100%;height:auto;aspect-ratio:1/1;object-fit:cover;background:#f3f4f6;}
  .td-cmp-body{display:flex;flex-direction:column;gap:8px;padding:12px 13px 14px;min-width:0;flex:1 1 auto;}
  .td-cmp-top{display:flex;align-items:center;justify-content:space-between;gap:6px;}
  .td-cmp-cat{font-size:11px;font-weight:700;color:#6b7280;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
  .td-cmp-name{font-size:14.5px;font-weight:800;line-height:1.35;letter-spacing:-.02em;color:#111827;text-decoration:none;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;}
  .td-cmp-name:hover{color:#c2410c;}
  .td-cmp-card--big .td-cmp-name{font-size:17px;}
  .td-cmp-spec{margin:0;font-size:12px;line-height:1.55;color:#4b5563;}
  .td-cmp-spec span{display:inline-block;margin-right:5px;padding:1px 6px;border-radius:6px;background:#f3f4f6;font-size:10.5px;font-weight:800;color:#6b7280;vertical-align:1px;}
  .td-cmp-prices{display:flex;align-items:stretch;gap:6px;}
  .td-price{flex:1 1 0;min-width:0;display:flex;flex-direction:column;gap:1px;padding:8px 9px;border-radius:10px;background:#f9fafb;}
  .td-price small{font-size:10.5px;font-weight:800;color:#6b7280;white-space:nowrap;}
  .td-price b{font-size:15px;font-weight:900;letter-spacing:-.02em;color:#111827;font-variant-numeric:tabular-nums;}
  .td-price--temu{background:#fff7ed;}
  .td-price--temu small{color:#c2410c;}
  .td-price--temu b{color:#c2410c;}
  .td-parrow{align-self:center;font-size:14px;font-weight:800;color:#9ca3af;}
  .td-diff{margin:0;font-size:12.5px;font-weight:800;}
  .td-diff--temu{color:#c2410c;}
  .td-diff--ali{color:#1d4ed8;}
  .td-diff--same{color:#6b7280;}
  .td-cmp-meta{display:flex;flex-wrap:wrap;gap:4px 10px;margin:0;font-size:11.5px;color:#6b7280;line-height:1.5;}
  .td-cmp-feat{margin:0;font-size:11.5px;line-height:1.55;color:#6b7280;}
  .td-cmp-actions{display:flex;gap:6px;margin-top:auto;padding-top:4px;}
  .td-btn{flex:1 1 0;min-width:0;display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:8px 8px;border-radius:10px;font-size:12.5px;font-weight:800;letter-spacing:-.02em;text-decoration:none;text-align:center;line-height:1.3;}
  .td-btn--line{background:#f9fafb;border:1px solid #e5e7eb;color:#111827;}
  .td-btn--line:hover{border-color:#d1d5db;background:#fff;}
  .td-btn--temu{background:#f97316;color:#fff;}
  .td-btn--temu:hover{background:#ea580c;}
  .td-all{margin-top:16px;border:1px solid #e5e7eb;border-radius:14px;background:#fff;overflow:hidden;}
  .td-all>summary{cursor:pointer;padding:13px 15px;font-size:13.5px;font-weight:800;color:#111827;list-style:none;}
  .td-all>summary::-webkit-details-marker{display:none;}
  .td-all>summary::after{content:"＋";float:right;color:#c2410c;font-weight:900;}
  .td-all[open]>summary::after{content:"－";}
  .td-allrow{display:flex;align-items:center;gap:8px;padding:9px 12px;border-top:1px solid #f1f5f9;}
  .td-allrow-main{flex:1 1 auto;min-width:0;display:flex;align-items:center;gap:9px;text-decoration:none;color:inherit;}
  .td-allrow-main img{flex:none;width:44px;height:44px;border-radius:8px;object-fit:cover;background:#f3f4f6;}
  .td-allrow-txt{min-width:0;display:flex;flex-direction:column;gap:1px;}
  .td-allrow-txt b{font-size:12.5px;font-weight:800;color:#111827;line-height:1.35;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
  .td-allrow-txt small{font-size:11.5px;color:#6b7280;line-height:1.45;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
  .td-allrow-diff{font-style:normal;font-weight:800;}
  .td-allrow-temu{flex:none;display:inline-flex;align-items:center;min-height:32px;padding:0 10px;border-radius:8px;background:#fff7ed;border:1px solid #fed7aa;color:#c2410c;font-size:11.5px;font-weight:800;text-decoration:none;white-space:nowrap;}
  .td-tip-list{margin:10px 0 0;padding-left:20px;font-size:13px;line-height:1.85;color:var(--ink-2);}
  .td-tip-list a{color:var(--red);font-weight:700;}
  .td-link-inline{color:var(--red);font-weight:700;}
  #offers .doc-table{table-layout:fixed;}
  #offers .doc-table th:nth-child(1),#offers .doc-table td:nth-child(1){width:17%;}
  #offers .doc-table th:nth-child(2),#offers .doc-table td:nth-child(2){width:29%;}
  #offers .doc-table th:nth-child(3),#offers .doc-table td:nth-child(3){width:37%;}
  #offers .doc-table th:nth-child(4),#offers .doc-table td:nth-child(4){width:17%;}
  #policy .doc-table{table-layout:fixed;}
  #policy .doc-table th:nth-child(1),#policy .doc-table td:nth-child(1){width:13%;}
  #policy .doc-table th:nth-child(2),#policy .doc-table td:nth-child(2){width:24%;}
  #policy .doc-table th:nth-child(3),#policy .doc-table td:nth-child(3){width:63%;}
  @media(max-width:759px){#offers .doc-table{min-width:720px;}#policy .doc-table{min-width:680px;}}
  #compare .doc-figure{margin:14px 0 0;}
  @media(max-width:599px){.td-code-box code{font-size:22px;}.td-cmp-card--big .td-cmp-name{font-size:15.5px;}}
</style>"""

    head_ld = json.dumps(jsonld, ensure_ascii=False, indent=1)
    head = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="google-adsense-account" content="ca-pub-3271996001342132">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#f97316">
<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<meta name="keywords" content="{esc(keywords)}">
{ga_snippet()}
<link rel="canonical" href="{URL}">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="{SITE}/rss.xml">
<meta property="og:type" content="website">
<meta property="og:url" content="{URL}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/{COVER}">
<meta property="og:image:type" content="image/webp">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="675">
<meta property="og:image:alt" content="테무 할인·혜택 요약 — 추천 코드 acd847434와 30% 할인·150,000원 쿠폰 묶음, 반품 90일·가격 조정 30일·배송 지연 크레딧">
<meta property="og:site_name" content="직구가이드">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}/{COVER}">
<meta name="twitter:image:alt" content="테무 할인·혜택 요약 — 추천 코드 acd847434와 30% 할인·150,000원 쿠폰 묶음">
<link rel="shortcut icon" href="/favicon.ico">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="stylesheet" href="{UP}styles.css">
<script type="application/ld+json">
{head_ld}
</script>
{page_css}
</head>"""

    body = head + f"""
<body>
<a class="skip" href="#now">지금 쓸 수 있는 테무 혜택으로 바로가기</a>

{doc_nav("temu-deals")}

<main class="wrap doc-wrap" id="top">
  <nav class="doc-crumb" aria-label="경로">
    <a href="{UP}">홈</a> › <a href="{UP}guide/">직구 도구</a> › <span>테무 할인·혜택</span>
  </nav>

  <div class="doc-head">
    <span class="doc-eyebrow td-eyebrow"><i></i>TEMU DEALS</span>
    <h1 class="doc-title">테무 할인·혜택 총정리</h1>
    <p class="doc-lead">테무(Temu) 할인은 앱을 설치한 직후 <b>1시간 이내</b> 신규 추천 코드 <b>acd847434</b>를 입력하면 <b>30% 할인</b>과 <b>150,000원 쿠폰 묶음</b>이 열리는 구조입니다. <b>무료배송 기준은 13,000원 이상</b>(판매자 배송 상품 제외)이고, 입력형 일반 할인코드는 {esc(checked_at)} 확인 기준 <b>{gc["count"]}종</b>입니다. <b>반품 90일·가격 조정 30일·배송 지연 크레딧</b> 같은 테무 공식 보장 제도와 <b>알리 vs 테무 60종 실측 비교</b>를 확인된 내용만으로 한 페이지에 정리했습니다.</p>
    <div class="td-top-stats" role="list" aria-label="테무 할인 핵심 요약">
      <div class="td-stat" role="listitem"><b>30%</b><span>신규 앱 첫 주문 할인</span><small>25,000원 이상 · 최대 30,000원</small></div>
      <div class="td-stat" role="listitem"><b>150,000원</b><span>쿠폰 묶음</span><small>4장 합산 구성 · 계정별 변동</small></div>
      <div class="td-stat" role="listitem"><b>13,000원</b><span>무료배송 최소 주문</span><small>판매자 배송 상품 제외</small></div>
      <div class="td-stat" role="listitem"><b>{total}종</b><span>알리 vs 테무 비교</span><small>동일품 {len(exact_ids)}종 · 유사품 {similar_n}종</small></div>
    </div>
  </div>

  <figure class="doc-hero"><img src="{UP}{COVER}" alt="테무 할인·혜택 요약 — 추천 코드 acd847434와 30% 할인·150,000원 쿠폰 묶음, 반품 90일·가격 조정 30일·배송 지연 크레딧" width="1200" height="675" decoding="async" fetchpriority="high"></figure>

{share_band()}

{save_note()}

  <section class="doc-card" id="now" aria-labelledby="now-title">
    <div class="res-head">
      <span class="td-badge td-badge--ok">확인일 {esc(checked_at)} · 확인된 혜택만</span>
      <span class="badge badge-info">기준 <time datetime="{esc(checked_at)}">{esc(checked_at)}</time> (KST)</span>
    </div>
    <h2 class="doc-h2" id="now-title" style="margin-top:8px;">지금 쓸 수 있는 테무 추천 코드</h2>
    <div class="td-code-card">
      <div class="td-code-top">
        <span class="td-pill">{esc(code["label"])}</span>
        <span class="td-checked">확인일 {esc(code.get("checkedAt", ""))}</span>
      </div>
      <h3 class="td-code-h">테무 앱을 처음 쓰는 분께 열리는 신규 앱 혜택</h3>
      <div class="td-code-row">
        <div class="td-code-box">
          <small>추천 코드</small>
          <code id="td-code">{esc(code["code"])}</code>
        </div>
        <button type="button" class="td-copy" data-copy="{esc(code["code"])}" data-placement="temu_deals_code" data-platform="temu" data-item-id="temu-code" data-item-name="테무 추천 코드 {esc(code["code"])}" data-item-category="테무" aria-label="추천 코드 {esc(code["code"])} 복사"><span>복사</span></button>
      </div>
      <a class="td-cta" href="{esc(code["url"])}" target="_blank" rel="sponsored noopener noreferrer" data-item-id="temu-deals" data-item-name="테무 앱 혜택 받고 시작하기" data-item-category="테무" data-placement="temu_deals_cta">테무 앱 혜택 받고 시작하기 →</a>
      <p class="td-note">※ {esc(code["note"])} 이 링크는 테무 제휴 링크로, 링크를 통해 가입·구매하면 직구가이드가 일정액의 수수료를 제공받을 수 있습니다(이용자 추가 비용 없음).</p>
    </div>

    <div class="td-benefits">
{badges_html}
    </div>
    <p class="td-timing"><b>입력 방법</b> — {esc(code["timing"])} 쿠폰 구성·적용 조건은 계정과 시점에 따라 달라지니 결제 전 앱 화면에서 최종 금액을 확인하세요.</p>

    <div class="note note--warn" style="margin-top:12px;">
      <b>{esc(gc["text"])}</b><br>{esc(gc["note"])}
    </div>

    <figure class="doc-figure" style="margin:14px 0 0;">
      <img src="{UP}{INLINE}" alt="테무 할인·혜택 받는 순서 4단계 도해 — 앱 설치 후 1시간 이내 추천 코드 acd847434 입력, 무료배송 최소 주문 13,000원, 앱 쿠폰함, 번개 특가" width="1200" height="675" loading="lazy" decoding="async">
      <figcaption>신규 앱이라면 ① 추천 코드 → ② 무료배송 기준 → ③ 앱 쿠폰함 → ④ 번개 특가 순서로 확인하세요. 조건·혜택은 계정·시점별로 달라질 수 있습니다.</figcaption>
    </figure>

    <div class="res-actions">
      <button type="button" class="share-btn share-btn--primary" id="btn-copy-now">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>
        테무 혜택 요약 복사
      </button>
      <button type="button" class="share-btn" id="btn-copy-url">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>
        이 페이지 링크 복사
      </button>
    </div>
    <p class="res-foot">※ 세일·쿠폰·할인율은 테무 사정과 계정 상태에 따라 바뀔 수 있습니다. 결제 화면에서 최종 금액을 확인하세요. 알리익스프레스 할인코드·세일 일정은 <a href="{UP}salecalendar/" style="color:var(--red);font-weight:700;">알리 세일 달력</a>에서 볼 수 있습니다.</p>
  </section>

  <section class="doc-card" id="offers" aria-labelledby="offers-title">
    <h2 class="doc-h2" id="offers-title">테무 할인 구조 — 지금 확인되는 혜택</h2>
    <p class="doc-sub">테무는 알리처럼 입력형 할인코드를 여러 개 뿌리는 방식이 아니라, <b>신규 앱 추천 코드 + 앱 쿠폰함 + 번개 특가 + 결제 수단 이벤트</b>가 앱 안에서 계정별로 표시되는 구조입니다. 아래 표는 직구가이드가 직접 확인했거나 테무 공식 안내에서 확인한 내용만 적었습니다. 확인일: <time datetime="{esc(checked_at)}">{esc(checked_at)}</time>.</p>
    <div class="table-wrap">
      <table class="doc-table">
        <thead><tr><th>혜택</th><th>내용</th><th>조건 · 확인 메모</th><th>확인 상태</th></tr></thead>
        <tbody>
{deals_rows}
        </tbody>
      </table>
    </div>
    <div class="note" style="margin-top:12px;">
      <b>2026년 12월~2027년 1월 세일</b> — 2026-12-28 확인 기준으로 테무 코리아의 연말·신년 단독 세일 페이지는 공개 확인되지 않았습니다. 테무는 날짜가 고정된 대형 세일보다 앱 안의 <b>번개 특가·앱 쿠폰함·신규 앱 혜택</b>이 상시 운영되는 구조이므로, 앱 홈과 쿠폰함에 표시되는 혜택을 기준으로 확인하세요. 확인되지 않은 할인율·코드는 이 페이지에 적지 않습니다.
    </div>
  </section>

  <section class="doc-card" id="policy" aria-labelledby="policy-title">
    <h2 class="doc-h2" id="policy-title">테무 공식 보장 제도 — 확인된 것만</h2>
    <p class="doc-sub">테무 코리아 공식 정책 페이지(반품 및 환불 정책 2026-12-22 업데이트 · 배송 지연 보상 정책 · 배송 정보)와 고객센터 안내에서 확인한 내용입니다. 확인일: <time datetime="{esc(checked_at)}">{esc(checked_at)}</time>.</p>
    <div class="table-wrap">
      <table class="doc-table">
        <thead><tr><th>제도</th><th>핵심 기준</th><th>세부 조건 · 출처</th></tr></thead>
        <tbody>
{policy_rows}
        </tbody>
      </table>
    </div>
    <p class="table-note">{esc(deals.get("policyNote", ""))}</p>
  </section>

  <section class="doc-card" id="compare" aria-labelledby="compare-title">
    <h2 class="doc-h2" id="compare-title">알리 vs 테무 실측 비교 {total}종</h2>
    <div class="td-cmp-tools">
      <p><b>동일품 {len(exact_ids)}종</b> · <b>유사품 {similar_n}종</b> · 가격 확인일 <time datetime="{esc(tempered_checked)}">{esc(tempered_checked)}</time> (테무 표시가) · 알리 실측가 제품별 12-18~12-26 · 테무 {num(free_krw)}원↑ 무료배송</p>
      <span class="td-badge td-badge--app">가격 차 큰 순 대표 {len(featured_ids)}종 + 동일품</span>
    </div>
    <p class="doc-sub">직구가이드에서 실측한 알리 상품 {total}종을 테무 제휴 카탈로그에서 같은 스펙·용도로 찾아 가격을 나란히 정리했습니다. <b>동일품</b>은 테무에서도 같은 모델로 확인된 상품이고, <b>유사품</b>은 같은 모델이 아닌 유사 스펙 상품입니다. 카드를 누르면 직구가이드 <b>/p/{{번호}}/</b> 상세 페이지에서 알리·테무 가격을 함께 볼 수 있습니다.</p>

    <h3 style="margin:4px 0 10px;font-size:15px;font-weight:800;color:#111827;">동일품 {len(exact_ids)}종 — 같은 모델 가격 비교</h3>
    <div class="td-exact-grid">
{exact_cards}
    </div>

    <h3 style="margin:22px 0 0;font-size:15px;font-weight:800;color:#111827;">가격 차가 큰 대표 유사품 {len(featured_ids)}종</h3>
    <div class="td-cmp-grid">
{feat_cards}
    </div>

    <details class="td-all">
      <summary>나머지 유사품 {len(rest_ids)}종 전체 보기 — {total}종 전체 목록</summary>
      <ul style="list-style:none;margin:0;padding:0;">
{rest_rows}
      </ul>
    </details>

    <div class="note note--warn" style="margin-top:12px;">
      <b>꼭 확인하세요</b> — 테무 가격은 {esc(tempered_checked)} 기준 테무 제휴 카탈로그·검색 결과의 <b>표시가</b>이며 신규 앱 혜택·쿠폰 적용 전 금액입니다. 알리 가격은 직구가이드 실측가(제품별 확인일 12-18~12-26) 기준입니다. 세일·쿠폰·옵션·배송비(테무 {num(free_krw)}원↑ 무료)에 따라 달라질 수 있습니다. 유사품 {similar_n}종은 같은 모델이 아닌 유사 스펙 상품이므로 브랜드·구성품을 꼭 확인하세요. 이 페이지는 '최저가'를 보장하지 않으며, 결제 화면의 최종 금액이 기준입니다.
    </div>
    <p class="table-note">동일품: {exact_names} · 전체 {total}종 데이터는 <a href="{UP}guide/temu-first-buy/#body" style="color:var(--red);font-weight:700;">테무 첫구매 가이드</a>의 추천템 목록에서도 볼 수 있습니다.</p>
  </section>

  <section class="doc-card" id="tips" aria-labelledby="tips-title">
    <h2 class="doc-h2" id="tips-title">테무에서 손해 안 보는 5단계</h2>
    <ol class="td-tip-list">
      <li><b>앱부터 설치하고 1시간 안에 코드를 넣습니다</b> — 신규 앱·재설치 사용자라면 앱 설치 후 1시간 이내 앱 위쪽 검색창에 <code>acd847434</code>를 입력하세요. 1시간이 지나면 신규 쿠폰이 보이지 않을 수 있습니다.</li>
      <li><b>장바구니를 먼저 채우고 무료배송 기준을 맞춥니다</b> — 무료배송 최소 주문은 <b>13,000원 이상</b>(판매자 배송 상품 제외)입니다. 기준을 맞추려고 필요 없는 상품을 더 담지 말고, 꼭 살 물건으로 합계를 맞추세요.</li>
      <li><b>한 주문에는 쿠폰 1장</b> — 앱 쿠폰함에 조건에 맞는 쿠폰 중 가장 유리한 1장이 자동 적용됩니다. 주문을 나누면 쿠폰을 한 장씩 쓸 수 있지만 배송비·최소 주문 조건을 함께 계산하세요.</li>
      <li><b>결제 전 최종 금액을 확인합니다</b> — 상품 금액·쿠폰 할인·배송비·결제 수단 할인이 모두 반영된 최종 결제액을 확인하세요. <a href="{UP}calculator/" style="color:var(--red);font-weight:700;">관부가세 계산기</a>로 $150 면세·합산과세 여부도 미리 계산해 볼 수 있습니다.</li>
      <li><b>받은 뒤에는 가격 조정·반품 기한을 기억합니다</b> — 결제 후 30일 이내 가격이 내려가면 차액을 신청하고, 반품은 구매 후 90일 이내(전자제품은 판매자별 45~90일)입니다. 자세한 절차는 <a href="{UP}guide/temu-first-buy/" style="color:var(--red);font-weight:700;">테무 첫구매 가이드</a>와 <a href="{UP}guide/coupon-refund-tips/" style="color:var(--red);font-weight:700;">할인코드·환불 가이드</a>에서 확인하세요.</li>
    </ol>
    <div class="tool-grid" style="margin-top:14px;">
      <a class="link-card" href="{UP}salecalendar/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="2.5"/><path d="M3 10h18M8 3v4M16 3v4"/></svg></span>
        <span class="link-txt"><b>알리 세일 달력</b><small>알리 할인코드·다음 세일 D-day</small></span>
        <span class="link-go">보기</span>
      </a>
      <a class="link-card" href="{UP}guide/temu-first-buy/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2.8h9L19 7v14.2H6z"/><path d="M9 11h7M9 15h5"/></svg></span>
        <span class="link-txt"><b>테무 첫구매 가이드</b><small>코드 입력 3단계·알리 비교</small></span>
        <span class="link-go">읽기</span>
      </a>
      <a class="link-card" href="{UP}calculator/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2.5" width="16" height="19" rx="2.5"/><path d="M8 7h8M8 12h3M13 12h3M8 16.5h3M13 16.5h3"/></svg></span>
        <span class="link-txt"><b>관부가세 계산기</b><small>결제 전 관세·부가세 확인</small></span>
        <span class="link-go">계산</span>
      </a>
      <a class="link-card" href="{UP}">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16M4 12h16M4 17h10"/></svg></span>
        <span class="link-txt"><b>제품 {COUNT}개 전체 보기</b><small>실측 가격·평점 확인</small></span>
        <span class="link-go">보기</span>
      </a>
    </div>
  </section>

  <section class="doc-card" id="faq" aria-labelledby="faq-title">
    <h2 class="doc-h2" id="faq-title">자주 묻는 질문</h2>
    <div class="faq">
{faq_html}
    </div>
  </section>

{share_band(foot=True)}

{foot_block()}

<script>
(function () {{
  'use strict';
  var URL = {json.dumps(URL)};
  var CODE = {json.dumps(code["code"])};
  var SUMMARY = {json.dumps("[직구가이드 테무 할인·혜택] " + "추천 코드 " + code["code"] + " (앱 설치 후 1시간 이내 입력) · 30% 할인 + 150,000원 쿠폰 묶음 · 무료배송 13,000원↑ · 반품 90일 · 가격 조정 30일", ensure_ascii=False)};
  var $ = function (s) {{ return document.querySelector(s); }};
  function showToast(msg) {{
    if (window.JGShare && JGShare.toast) return JGShare.toast(msg);
  }}
  function copyText(text) {{
    if (window.JGShare && JGShare.copyText) return JGShare.copyText(text);
    if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(text);
    return Promise.resolve(false);
  }}
  function trackShare(method) {{
    var d = {{ type: 'tool', id: 'temu-deals', title: '테무 할인·혜택 총정리', url: URL }};
    var ex = {{ placement: 'temu_deals_result', result_type: 'temu_deals' }};
    if (window.JGShare && JGShare.track) return JGShare.track(method, d, ex);
    if (typeof gtag === 'function') gtag('event', 'share_click', {{ method: method, content_type: 'tool', item_id: 'temu-deals', item_name: d.title, placement: 'temu_deals_result', link_url: URL }});
  }}
  var btnNow = document.getElementById('btn-copy-now');
  if (btnNow) btnNow.addEventListener('click', function () {{
    copyText(SUMMARY).then(function (ok) {{
      if (!ok) {{ showToast('자동 복사가 막혔어요. 화면의 내용을 길게 눌러 복사해 주세요'); return; }}
      showToast('테무 혜택 요약이 복사됐어요! 카톡·단톡방에 붙여넣기 하세요');
      trackShare('copy_result');
    }});
  }});
  var btnUrl = document.getElementById('btn-copy-url');
  if (btnUrl) btnUrl.addEventListener('click', function () {{
    copyText(URL).then(function (ok) {{
      if (!ok) {{ showToast('주소창의 링크를 직접 복사해 주세요'); return; }}
      showToast('테무 할인·혜택 페이지 링크가 복사됐어요! 즐겨찾기에 저장해 두세요');
      trackShare('copy_link');
    }});
  }});
}})();
</script>
</body>
</html>
"""
    return body


def main() -> int:
    out = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(out, encoding="utf-8")
    print(f"Generated {OUT.relative_to(ROOT)} ({len(out):,} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

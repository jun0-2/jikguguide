#!/usr/bin/env python3
"""브랜드관 · 비교표 · 매거진 페이지가 공유하는 렌더링 도우미.

- 제품 정보는 전부 site/data/products.json 에서 읽는다(새 제품을 지어내지 않는다).
- 머리/내비/푸터/JSON-LD/제품 카드/표 마크업을 한 곳에서 만든다.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from site_data import (AFFILIATE_DISCLOSURE, COUNT, PRICE_CHECKED, PRICE_NOTE,  # noqa: E402
                       price_note_html, verification_badge)
import alt_text  # noqa: E402
import thumbs  # noqa: E402
PRODUCTS_PATH = ROOT / "data" / "products.json"
CODES_PATH = ROOT / "data" / "codes.json"
GA_ID = "G-YHLMG7GFSZ"
SITE = "https://jikguguide.com"
TODAY = "2026-12-17"

_data = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))
PRODUCTS = _data["products"]
CATS = {c["id"]: c["label"] for c in _data["categories"] if c["id"] != "all"}
CODES = json.loads(CODES_PATH.read_text(encoding="utf-8")).get("codes", [])
BY_N = {p["n"]: p for p in PRODUCTS}


def esc(s: object) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def krw_str(p: dict) -> str:
    if p.get("krw"):
        return f"{p['krw']:,}원"
    return p.get("sale") or "가격 확인"


def price_line(p: dict) -> str:
    """카드에 쓰는 가격 표기: 원화 참고가 + (달러 표기가 있으면) 병기."""
    krw = f"약 {p['krw']:,}원" if p.get("krw") else ""
    sale = p.get("sale") or ""
    if krw and sale.startswith("$"):
        return f"{krw} <span class=\"pick-usd\">{esc(sale)}</span>"
    if krw:
        return krw
    return esc(sale or "가격 확인")


def ga_snippet() -> str:
    return f"""<meta name="google-adsense-account" content="ca-pub-3271996001342132">
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA_ID}');
</script>"""


NAV = [
    ("brands", "브랜드관"),
    ("curations", "비교표"),
    ("magazine", "매거진"),
    ("guide", "가이드"),
    ("calculator", "관부가세"),
    ("tracking", "통관조회"),
    ("sizechart", "사이즈표"),
    ("salecalendar", "세일달력"),
    ("drops", "가격단계"),
    ("charger-match", "충전기조합"),
    ("qna", "Q&amp;A"),
]


def head(*, title: str, desc: str, canonical: str, up: str, extra_jsonld: dict, og_type: str = "article",
         keywords: str = "", published: str = TODAY) -> str:
    ld = json.dumps(extra_jsonld, ensure_ascii=False, indent=None)
    kw = f'<meta name="keywords" content="{esc(keywords)}">\n' if keywords else ""
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#E52528">
<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<script>document.documentElement.classList.add('js');</script>
{kw}<!-- Google tag (gtag.js) -->
{ga_snippet()}
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="{SITE}/rss.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/assets/og-home.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기">
<meta property="og:site_name" content="직구가이드">
<meta property="og:locale" content="ko_KR">
<meta property="article:published_time" content="{published}T09:00:00+09:00">
<meta property="article:modified_time" content="{published}T09:00:00+09:00">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}/assets/og-home.jpg">
<meta name="twitter:image:alt" content="직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기">
<link rel="shortcut icon" href="/favicon.ico">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="stylesheet" href="{up}styles.css?v=20261217">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<a class="skip" href="#body">본문으로 바로가기</a>
"""


def nav(up: str, active: str = "", topic: str = "") -> str:
    """상단 내비게이션. topic 은 이 페이지의 핵심 주제로, 로고 alt 에 결합한다."""
    logo_alt = alt_text.logo_alt(topic or alt_text.hub_topic(active) or alt_text.hub_topic("home"))
    links = []
    for slug, label in NAV:
        cls = "doc-link is-active" if slug == active else "doc-link"
        cur = ' aria-current="page"' if slug == active else ""
        links.append(f'      <a class="{cls}" href="{up}{slug}/"{cur}>{label}</a>')
    links.append(f'      <a class="doc-link" href="{up}">제품 {COUNT}개</a>')
    return f"""
<header class="doc-nav">
  <div class="wrap doc-nav-in">
    <a class="doc-brand" href="{up}"><img src="{up}assets/logo.png" alt="{esc(logo_alt)}" width="28" height="28">직구가이드</a>
    <nav class="doc-links" aria-label="콘텐츠 바로가기">
{chr(10).join(links)}
    </nav>
  </div>
</header>
"""


def crumb(items: list[tuple[str, str]]) -> str:
    """[(label, href|'')] — 마지막 항목은 현재 페이지."""
    parts = []
    for label, href in items:
        if href:
            parts.append(f'<a href="{href}">{label}</a>')
        else:
            parts.append(f"<span>{label}</span>")
    return f'  <nav class="doc-crumb" aria-label="경로">\n    {" › ".join(parts)}\n  </nav>\n'


def foot(up: str) -> str:
    return f"""
  <footer class="article-foot">
    ※ 이 페이지의 알리익스프레스·테무(Temu) 제휴 링크를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다. 가격·옵션·배송비는 결제 시점의 각 플랫폼 화면에서 확인해 주세요. 내용은 2026년 12월 기준 참고 자료이며, 통관·세무 판단은 관세청 안내를 따릅니다.<br>
    <a href="{up}">직구가이드 홈</a> ·
    <a href="{up}brands/">브랜드관</a> ·
    <a href="{up}curations/">예산·용도별 비교표</a> ·
    <a href="{up}magazine/">테크 매거진</a> ·
    <a href="{up}guide/">직구 초보 가이드</a> ·
    <a href="{up}calculator/">관부가세 계산기</a> ·
    <a href="{up}tracking/">통관·배송 조회</a> ·
    <a href="{up}salecalendar/">알리 세일 달력</a> ·
    <a href="{up}charger-match/">충전기·케이블 조합기</a> ·
    <a href="{up}qna/">문의 · Q&amp;A</a> ·
    <a href="{up}privacy/">개인정보 처리방침</a>
    {price_note_html()}
  </footer>
  <script src="{up}share.js" defer></script>
  <script>
  (function () {{
    var els = document.querySelectorAll('.reveal');
    if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) {{
      els.forEach(function (e) {{ e.classList.add('is-visible'); }});
      return;
    }}
    var io = new IntersectionObserver(function (entries) {{
      entries.forEach(function (en) {{
        if (!en.isIntersecting) return;
        en.target.classList.add('is-visible');
        io.unobserve(en.target);
      }});
    }}, {{ rootMargin: '0px 0px -6% 0px', threshold: 0 }});
    els.forEach(function (e) {{ io.observe(e); }});
  }})();
  </script>
"""


def pick_card(p: dict, up: str, note: str = "", delay: int = 0, brand_slug: str = "") -> str:
    """제품 카드 — 사진, 번호, 이름, 참고가, 상세(/p/n/) + 알리 구매(s.click) 두 링크."""
    img = thumbs.thumb_path(p['img'], up) if p.get("img") else f"{up}assets/logo.png"
    note_html = f'<p class="pick-note">{note}</p>' if note else ""
    img_alt = alt_text.brand_card_alt(p, brand_slug) if brand_slug else alt_text.product_card_alt(p)
    return (
        f'<article class="pick-card reveal" style="--d:{delay}ms" data-item-id="{esc(p["id"])}" '
        f'data-item-name="{esc(p["name"])}" data-item-category="{esc(CATS.get(p["cat"], ""))}" '
        f'data-item-list-name="content_grid" data-placement="content_grid">\n'
        f'  <a class="pick-img" href="{up}p/{p["n"]}/"><img src="{esc(img)}" alt="{esc(img_alt)}" width="400" height="400" loading="lazy" decoding="async"></a>\n'
        f'  <div class="pick-body">\n'
        f'    <span class="pick-no">#{esc(p["id"])} · {esc(CATS.get(p["cat"], ""))}</span>\n'
        f'    <a class="pick-name" href="{up}p/{p["n"]}/">{esc(p["name"])}</a>\n'
        f'    {note_html}\n'
        f'    <p class="pick-price">{price_line(p)}'
        f'<span class="pick-date">가격 확인일 {esc(p.get("priceCheckedAt") or PRICE_CHECKED)}</span></p>\n'
        f'    <div class="pick-vb">{verification_badge(p)}</div>\n'
        f'    <div class="pick-cta">\n'
        f'      <a class="buy" href="{esc(p["url"])}" target="_blank" rel="nofollow sponsored noopener" '
        f'data-placement="content_card_cta">알리 현재가 확인</a>\n'
        f'      <a href="{up}p/{p["n"]}/">상세</a>\n'
        f'    </div>\n'
        f'  </div>\n'
        f'</article>'
    )


def pick_grid(nums: list[int], up: str, notes: dict[int, str] | None = None, brand_slug: str = "") -> str:
    notes = notes or {}
    cards = []
    for i, n in enumerate(nums):
        p = BY_N[n]
        cards.append(pick_card(p, up, notes.get(n, ""), delay=min(i, 8) * 45, brand_slug=brand_slug))
    return '<div class="pick-grid">\n' + "\n".join(cards) + "\n</div>"


def table(headers: list[str], rows: list[list[str]], num_cols: tuple[int, ...] = ()) -> str:
    """doc-table + table-wrap. 셀 값은 이미 HTML 로 넘긴다(링크·<b> 허용)."""
    th = "".join(
        f'<th class="num">{h}</th>' if i in num_cols else f"<th>{h}</th>" for i, h in enumerate(headers)
    )
    trs = []
    for row in rows:
        tds = "".join(
            f'<td class="num">{c}</td>' if i in num_cols else f"<td>{c}</td>" for i, c in enumerate(row)
        )
        trs.append(f"<tr>{tds}</tr>")
    return (
        '<div class="table-wrap">\n  <table class="doc-table">\n'
        f"    <thead><tr>{th}</tr></thead>\n    <tbody>\n      " + "\n      ".join(trs) + "\n    </tbody>\n  </table>\n</div>"
    )


def faq_block(faqs: list[tuple[str, str]]) -> str:
    items = []
    for i, (q, a) in enumerate(faqs):
        open_attr = " open" if i == 0 else ""
        items.append(f"      <details{open_attr}>\n        <summary>{q}</summary>\n        <p class=\"faq-a\">{a}</p>\n      </details>")
    return (
        '  <section class="doc-card" id="faq" style="margin-top:14px;">\n'
        '    <h2 class="doc-h2">자주 묻는 질문</h2>\n    <div class="faq">\n'
        + "\n".join(items)
        + "\n    </div>\n  </section>\n"
    )


def faq_jsonld(page_url: str, faqs: list[tuple[str, str]], anchor: str = "#faq") -> dict:
    # FAQ 의 답변은 HTML 이 아닌 평문이어야 하므로 태그를 제거해 넣는다.
    import re

    return {
        "@type": "FAQPage",
        "@id": f"{page_url}{anchor}",
        "mainEntity": [
            {
                "@type": "Question",
                "name": re.sub(r"<[^>]+>", "", q),
                "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)},
            }
            for q, a in faqs
        ],
    }


def article_jsonld(*, page_url: str, headline: str, desc: str, section: str, faqs: list[tuple[str, str]],
                   breadcrumbs: list[tuple[str, str]]) -> dict:
    graph = [
        {
            "@type": "Article",
            "@id": f"{page_url}#article",
            "headline": headline,
            "description": desc,
            "inLanguage": "ko-KR",
            "datePublished": TODAY,
            "dateModified": TODAY,
            "image": f"{SITE}/assets/logo.png",
            "author": {"@type": "Organization", "name": "직구가이드", "url": f"{SITE}/"},
            "publisher": {"@id": f"{SITE}/#organization"},
            "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
            "articleSection": section,
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": label, "item": SITE + href if href else page_url}
                for i, (label, href) in enumerate(breadcrumbs)
            ],
        },
        faq_jsonld(page_url, faqs),
    ]
    return {"@context": "https://schema.org", "@graph": graph}


def collection_jsonld(*, page_url: str, name: str, desc: str, parts: list[tuple[str, str]],
                      faqs: list[tuple[str, str]], breadcrumbs: list[tuple[str, str]]) -> dict:
    graph = [
        {
            "@type": "CollectionPage",
            "@id": f"{page_url}#collection",
            "url": page_url,
            "name": name,
            "inLanguage": "ko-KR",
            "description": desc,
            "isPartOf": {"@id": f"{SITE}/#website"},
            "publisher": {"@id": f"{SITE}/#organization"},
            "hasPart": [{"@type": "Article", "name": t, "url": SITE + h} for t, h in parts],
        },
        {
            "@type": "ItemList",
            "@id": f"{page_url}#items",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": t, "url": SITE + h}
                for i, (t, h) in enumerate(parts)
            ],
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": label, "item": SITE + href if href else page_url}
                for i, (label, href) in enumerate(breadcrumbs)
            ],
        },
        faq_jsonld(page_url, faqs),
    ]
    return {"@context": "https://schema.org", "@graph": graph}


def write(path: str, text: str) -> None:
    out = ROOT / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")

#!/usr/bin/env python3
"""실측 가격 단계·하락 코너 생성기: /drops/

    python3 tools/build_drops.py

- 데이터(단일 소스)
  * data/price_history.json : 직구가이드가 알리 판매 페이지에서 직접 확인한 실측 판매가 기록
  * data/products.json      : 제품명·이미지·카테고리 (site_data)
  * tools/price_level.py    : 가격 단계 판정 로직(단일 계산) + 게이지 마크업/CSS
- 결과: drops/index.html (멱등 — 매번 통째로 다시 쓴다)
- 사실 원칙: 판매자 표시 정가·할인율은 쓰지 않는다. 모든 숫자는 실측 기록으로만 집계한다.
  '최저가' 단정 금지 — '관측 최저 · 저렴한 단계 · 보통 단계 · 높은 단계 · 가격 변동 없음 · 관측 시작'만 쓴다.
- 홈 슬림 배너: index.html 의 <!-- DROPS-BANNER:START --> ~ <!-- DROPS-BANNER:END --> 사이를
  최신 집계 숫자로 다시 쓴다(매일 루틴에서 자동 갱신).
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

import alt_text
import price_level as pl
import thumbs
from site_data import CATS, COUNT, GA_ID, PRICE_HISTORY_UPDATED, SITE

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "drops" / "index.html"
HOME = ROOT / "index.html"
UP = "../"
URL = f"{SITE}/drops/"

BANNER_START = "<!-- DROPS-BANNER:START -->"
BANNER_END = "<!-- DROPS-BANNER:END -->"

NAV_ITEMS = [
    ("calculator", "관부가세 계산기"),
    ("tracking", "통관·배송조회"),
    ("sizechart", "사이즈표"),
    ("salecalendar", "세일 달력"),
    ("drops", "가격 단계"),
    ("charger-match", "충전기 조합"),
    ("guide", "가이드"),
    ("qna", "Q&amp;A"),
    ("brands", "브랜드관"),
    ("curations", "비교표"),
    ("magazine", "매거진"),
]


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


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
        f'    <a class="doc-brand" href="{UP}"><img src="{UP}assets/logo.png" alt="{esc(alt_text.logo_alt("알리익스프레스 실측 가격 단계"))}" width="28" height="28">직구가이드</a>\n'
        '    <nav class="doc-links" aria-label="직구 도구">\n'
        + "\n".join(links)
        + "\n    </nav>\n  </div>\n</header>"
    )


def share_band(foot: bool = False) -> str:
    cls = "share-band share-band--foot" if foot else "share-band"
    head_txt = "이 페이지, 친구에게 공유" if foot else "직구 친구에게 보내기"
    sub_txt = "실측 가격만으로 판정한 가격 단계·관측 최저" if not foot else "직구할 때 다시 꺼내 쓰는 가격 참고 페이지예요"
    title = "알리익스프레스 실측 가격 단계 — 저렴한 단계·관측 최저 모음 | 직구가이드"
    text = "직구가이드가 직접 확인한 실측 가격 기록만으로 저렴한 단계·높은 단계·가격 변동 없음·관측 시작을 판정한 가격 단계 페이지입니다."
    line = "[직구가이드] 알리익스프레스 실측 가격 단계 — 지금 저렴한 단계·관측 최저 모음 👉 https://jikguguide.com/drops/"
    return f"""  <div class="{cls}">
    <span class="share-band-txt">{head_txt}<small>{sub_txt}</small></span>
    <div class="share-bar">
      <button type="button" class="share-btn share-btn--primary" data-share data-share-type="tool" data-share-id="drops"
        data-share-title="{esc(title)}" data-share-text="{esc(text)}" data-share-url="{URL}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 10.6 6.8-3.9M8.6 13.4l6.8 3.9"/></svg>
        공유하기
      </button>
      <button type="button" class="share-btn" data-share-line="{esc(line)}"
        data-share-title="{esc(title)}" data-share-type="tool" data-share-id="drops" data-share-url="{URL}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>
        한 줄 복사
      </button>
    </div>
  </div>"""


def save_note() -> str:
    return """  <div class="tool-save" role="note">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3.5h12a1 1 0 0 1 1 1v16l-7-4.2-7 4.2v-16a1 1 0 0 1 1-1z"/></svg>
    <span><b>가격이 싼지 애매할 때 꺼내 쓰는 페이지</b> — 즐겨찾기(북마크)해 두세요. 실측 기록이 쌓일수록 판정이 정확해집니다. <kbd>Ctrl</kbd>+<kbd>D</kbd> (Mac <kbd>⌘</kbd>+<kbd>D</kbd>)</span>
  </div>"""


def foot_block() -> str:
    return """  <footer class="article-foot">
    ※ 이 페이지의 일부 링크(알리익스프레스·테무(Temu))를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다. 가격·옵션·배송비는 결제 시점의 각 플랫폼 화면에서 확인해 주세요.<br>
    <a href="../">직구가이드 홈</a> · <a href="../calculator/">관부가세 계산기</a> · <a href="../tracking/">통관·배송 조회</a> · <a href="../sizechart/">사이즈표</a> · <a href="../salecalendar/">알리 세일 달력</a> · <a href="../charger-match/">충전기 조합</a> · <a href="../guide/">직구 가이드</a> · <a href="../temu-deals/">테무 할인·혜택</a> · <a href="../qna/">문의 · Q&amp;A</a>
    <p class="foot-links"><a href="../privacy/">개인정보 처리방침</a></p>
  </footer>
</main>

<div class="toast doc-toast" id="toast" role="status" aria-live="polite"></div>
<script src="../share.js" defer></script>"""


PAGE_CSS = "<style>\n" + pl.GAUGE_CSS + """
  /* --- /drops/ 페이지 전용 --- */
  .dp-summary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:14px 0 0;}
  @media(min-width:760px){.dp-summary{grid-template-columns:repeat(6,minmax(0,1fr));}}
  .dp-sum{display:flex;flex-direction:column;gap:2px;min-width:0;padding:12px 11px;border-radius:14px;background:#fff;border:1px solid #e5e7eb;box-shadow:0 2px 10px rgba(0,0,0,.03);text-decoration:none;color:inherit;}
  .dp-sum span{font-size:12px;font-weight:800;color:#4b5563;line-height:1.35;word-break:keep-all;}
  .dp-sum b{font-size:21px;font-weight:900;letter-spacing:-.04em;color:#111827;font-variant-numeric:tabular-nums;line-height:1.2;}
  .dp-sum small{font-size:11.5px;font-weight:600;color:#5C6776;line-height:1.4;word-break:keep-all;}
  .dp-sum--low b{color:#047857;}
  .dp-sum--high b{color:#b45309;}
  .dp-sum-foot{margin:8px 2px 0;font-size:12px;font-weight:600;line-height:1.55;color:#5C6776;word-break:keep-all;}
  .dp-eyebrow{color:#047857;}
  .dp-eyebrow i{background:#059669;}
  .dp-grid{display:grid;grid-template-columns:1fr;gap:12px;margin-top:12px;}
  @media(min-width:680px){.dp-grid{grid-template-columns:repeat(2,minmax(0,1fr));}}
  .dp-card{display:flex;gap:12px;min-width:0;padding:12px;background:#fff;border:1px solid #e5e7eb;border-radius:16px;box-shadow:0 2px 10px rgba(0,0,0,.04);}
  .dp-thumb{flex:none;width:92px;height:92px;border-radius:12px;overflow:hidden;background:#f3f4f6;display:block;}
  .dp-thumb img{display:block;width:100%;height:100%;object-fit:cover;background:#f3f4f6;}
  .dp-body{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;gap:5px;}
  .dp-top{display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px;}
  .dp-drop{margin-left:auto;font-size:12px;font-weight:800;line-height:1.35;color:#047857;font-variant-numeric:tabular-nums;white-space:nowrap;}
  .dp-name{font-size:14px;font-weight:800;line-height:1.35;letter-spacing:-.02em;color:#111827;text-decoration:none;word-break:keep-all;overflow-wrap:anywhere;}
  .dp-name:hover{color:#B81C1F;}
  .dp-price{display:flex;align-items:baseline;flex-wrap:wrap;gap:2px 6px;}
  .dp-price b{font-size:16px;font-weight:900;letter-spacing:-.02em;color:#E52528;font-variant-numeric:tabular-nums;}
  .dp-price span{font-size:11.5px;font-weight:600;color:#5C6776;}
  .dp-meta{margin:0;font-size:11.5px;line-height:1.5;color:#5C6776;font-variant-numeric:tabular-nums;word-break:keep-all;}
  .dp-cta{align-self:flex-start;margin-top:2px;font-size:12px;font-weight:800;color:#B81C1F;text-decoration:none;}
  .dp-more{margin-top:10px;border:1px solid #e5e7eb;border-radius:12px;background:#fff;overflow:hidden;}
  .dp-more>summary{cursor:pointer;padding:12px 14px;font-size:13px;font-weight:800;color:#111827;list-style:none;}
  .dp-more>summary::-webkit-details-marker{display:none;}
  .dp-more>summary::after{content:"＋";float:right;color:#b45309;font-weight:900;}
  .dp-more[open]>summary::after{content:"－";}
  .dp-hlist{padding:2px 0;border-top:1px solid #f1f5f9;}
  .dp-hrow{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 14px;font-size:12.5px;color:inherit;text-decoration:none;border-bottom:1px solid #f5f6f8;}
  .dp-hrow:last-child{border-bottom:0;}
  .dp-hrow:hover{background:#fffbf2;}
  .dp-hname{min-width:0;font-weight:700;color:#111827;line-height:1.4;word-break:keep-all;overflow-wrap:anywhere;}
  .dp-hname i{font-style:normal;color:#6b7280;font-weight:700;margin-right:2px;}
  .dp-hprice{flex:none;font-size:12px;font-weight:800;color:#b45309;font-variant-numeric:tabular-nums;white-space:nowrap;}
  .dp-rule{margin:10px 0 0;padding:0;list-style:none;display:grid;gap:7px;font-size:12.5px;line-height:1.65;color:#374151;}
  .dp-rule li{display:block;}
  .dp-rule b{font-weight:800;}
  .dp-rule .plv-badge,.dp-rule .plv-chip{margin-right:4px;vertical-align:1px;}
  .dp-foot-note{margin:10px 0 0;font-size:12px;line-height:1.6;color:#5C6776;word-break:keep-all;overflow-wrap:anywhere;}
  .dp-link{color:var(--red);font-weight:700;}
  @media(max-width:400px){
    .dp-sum{padding:10px 8px;}.dp-sum b{font-size:19px;}
    .dp-card{gap:10px;padding:10px;}.dp-thumb{width:80px;height:80px;}
    .dp-drop{flex:1 1 100%;margin-left:0;}
  }
</style>"""


def low_card_html(a: dict) -> str:
    p = a["product"]
    pid = esc(a["pid"])
    num = p["n"]
    cat_label = CATS.get(p.get("cat", ""), "")
    img = thumbs.thumb_path(p.get("img") or "assets/logo.png", UP)
    alt = esc(alt_text.product_card_alt(p))
    name = esc(p["name"])
    drop_html = (
        f'<span class="dp-drop">관측 최고 대비 ▼ {a["drop_abs"]:,}원 · {a["drop_pct"]:.1f}%</span>'
        if a["drop_abs"] > 0
        else ""
    )
    return f'''<article class="dp-card" data-jg-view data-item-id="{pid}" data-item-name="{name}" data-item-category="{esc(cat_label)}" data-item-list-name="drops_low" data-placement="drops_low">
  <a class="dp-thumb" href="{UP}p/{num}/" tabindex="-1" aria-label="{name} 제품 상세 보기"><img src="{esc(img)}" alt="{alt}" width="400" height="400" loading="lazy" decoding="async"></a>
  <div class="dp-body">
    <div class="dp-top">{pl.badge_html(a)}{drop_html}</div>
    <a class="dp-name" href="{UP}p/{num}/" data-jg-select data-item-id="{pid}" data-item-name="{name}" data-item-category="{esc(cat_label)}" data-item-list-name="drops_low" data-placement="drops_low_detail">#{pid} {name}</a>
    <div class="dp-price"><b>{pl.won(a["cur"])}</b><span>최근 실측 {esc(a["cur_date"])} · 기록 {a["count"]}회</span></div>
    {pl.gauge_html(a, mini=True)}
    <p class="dp-meta">관측 최저 {pl.won(a["low"])} · 평균 {pl.won(a["avg"])} · 관측 최고 {pl.won(a["high"])}</p>
    <a class="dp-cta" href="{UP}p/{num}/">가격 기록·상세 보기 →</a>
  </div>
</article>'''


def high_row_html(a: dict) -> str:
    p = a["product"]
    pid = esc(a["pid"])
    num = p["n"]
    cat_label = CATS.get(p.get("cat", ""), "")
    name = esc(p["name"])
    return (
        f'<a class="dp-hrow" href="{UP}p/{num}/" data-jg-select data-item-id="{pid}" data-item-name="{name}" '
        f'data-item-category="{esc(cat_label)}" data-item-list-name="drops_high" data-placement="drops_high_row">'
        f'<span class="dp-hname"><i>#{pid}</i> {name}</span>'
        f'<span class="dp-hprice">최근 {pl.won(a["cur"])} · 최저 대비 ▲{a["rise_pct"]:.1f}%</span></a>'
    )


def build_jsonld(desc: str, faqs: list[tuple[str, str]], low_items: list[dict], high_items: list[dict]) -> dict:
    item_list = [
        {
            "@type": "ListItem",
            "position": i,
            "url": f"{SITE}/p/{a['num']}/",
            "name": f"#{a['pid']} {a['name']}",
        }
        for i, a in enumerate(low_items, 1)
    ]
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": f"{URL}#page",
                "name": "알리익스프레스 실측 가격 단계 — 저렴한 단계·관측 최저 모음 | 직구가이드",
                "url": URL,
                "description": desc,
                "inLanguage": "ko-KR",
                "isPartOf": {"@id": f"{SITE}/#website"},
                "publisher": {"@id": f"{SITE}/#organization"},
                "mainEntity": {
                    "@type": "ItemList",
                    "name": "지금 저렴한 단계인 알리익스프레스 제품",
                    "numberOfItems": len(low_items),
                    "itemListElement": item_list,
                },
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{URL}#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "직구가이드", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": "직구 도구", "item": f"{SITE}/guide/"},
                    {"@type": "ListItem", "position": 3, "name": "실측 가격 단계", "item": URL},
                ],
            },
            {
                "@type": "FAQPage",
                "@id": f"{URL}#faq",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": re.sub(r"<[^>]+>", "", q),
                        "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)},
                    }
                    for q, a in faqs
                ],
            },
        ],
    }


def build() -> str:
    rows = pl.analyze_all()
    s = pl.summarize(rows)
    latest = s["latest"] or PRICE_HISTORY_UPDATED

    low_all = [r for r in rows if r["level"] == "low"]
    low_items = sorted(
        [r for r in low_all if r["num"] not in pl.EXCLUDED_FROM_DROPS],
        key=lambda r: (-r["drop_pct"], -r["drop_abs"], r["num"]),
    )
    excluded_in_low = [r for r in low_all if r["num"] in pl.EXCLUDED_FROM_DROPS]
    high_items = sorted(
        [r for r in rows if r["level"] == "high"],
        key=lambda r: (-r["rise_pct"], -r["rise_abs"], r["num"]),
    )

    desc = (
        f"알리익스프레스 {s['total']}개 제품의 실측 판매가 기록 {s['points']}회만으로 판정한 가격 단계. "
        f"2회 이상 관측 {s['observed']}개 중 지금 저렴한 단계 {s['low']}개·높은 단계 {s['high']}개·"
        f"가격 변동 없음 {s['flat']}개·관측 시작 {s['start']}개. 판매자 표시 정가가 아닌 직구가이드 실측 기록 기준입니다. (최근 실측 {latest})"
    )

    faqs = [
        (
            "가격 단계는 무엇을 기준으로 판정하나요?",
            f"판매자가 표시하는 정가나 할인율이 아니라, 직구가이드가 알리익스프레스 판매 페이지에서 직접 확인한 실측 판매가 기록(price_history.json)만으로 판정합니다. "
            f"관측한 가격의 최저·최고·평균을 구한 뒤 최근 실측 가격이 그 범위에서 어디에 있는지 비율로 계산해, 아래 25% 이내면 '저렴한 단계', 25~75% 구간이면 '보통 단계', 위 25% 이상이면 '높은 단계'로 표시합니다. "
            f"기준일 {latest} 현재 {s['total']}개 제품·{s['points']}회 기록이고, 2회 이상 관측된 {s['observed']}개 제품에 단계가 붙습니다.",
        ),
        (
            "'관측 최저'는 앞으로도 이 가격이 가장 싸다는 뜻인가요?",
            "아닙니다. '관측 최저'는 직구가이드가 지금까지 실측한 기록 중 가장 낮은 가격이라는 뜻일 뿐, 앞으로 더 내려가지 않는다는 보장이 아닙니다. "
            "세일·쿠폰·환율·옵션에 따라 결제 금액이 달라질 수 있으니 결제 화면의 최종 금액을 확인하고, 세일 일정은 알리 세일 달력에서 확인하세요.",
        ),
        (
            "왜 어떤 제품은 '관측 시작'으로 표시되나요?",
            f"실측 기록이 1회뿐인 제품입니다. 가격 위치를 판정하려면 최소 2회 이상의 기록이 필요해 억지로 단계를 매기지 않습니다. "
            f"매일 오전 운영 루틴에서 30개씩 순환하며 알리 판매 페이지를 직접 확인해 기록을 쌓고, 2회 이상이 되면 '가격 단계'가 표시됩니다. "
            f"현재 {s['start']}개가 관측 시작 상태입니다.",
        ),
        (
            "가격 단계는 얼마나 자주 갱신되나요?",
            f"매일 오전 운영 루틴에서 실측 30개를 순환 점검해 price_history.json에 기록하고, 그 기록으로 이 페이지와 개별 제품 페이지(/p/번호/)의 게이지를 다시 계산합니다. "
            f"최근 실측 기준일은 {latest}이고, 기록이 쌓일수록 판정이 더 정확해집니다.",
        ),
        (
            "높은 단계면 사지 말아야 하나요?",
            "아닙니다. '높은 단계'는 지금까지 관측한 범위에서 최근 실측 가격이 위쪽에 있다는 뜻으로, 구매 여부를 판단하는 지표가 아닙니다. "
            "급하지 않다면 다음 세일이나 할인코드를 기다려 보고, 필요하면 관부가세 계산기로 관세·부가세를 포함한 총비용을 확인하세요.",
        ),
    ]

    jsonld = build_jsonld(desc, faqs, low_items, high_items)
    page_css = PAGE_CSS

    title = "알리익스프레스 실측 가격 단계 — 저렴한 단계·관측 최저 모음 | 직구가이드"
    keywords = (
        "알리익스프레스 가격, 알리 가격 변동, 알리 가격 히스토리, 관측 최저, 저렴한 단계, 실측 가격, 알리 세일 언제, "
        "알리 가격 비교, 직구 가격 확인"
    )

    head_ld = json.dumps(jsonld, ensure_ascii=False, indent=1)
    head = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="google-adsense-account" content="ca-pub-3271996001342132">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#059669">
<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<meta name="keywords" content="{esc(keywords)}">
{ga_snippet()}
<link rel="canonical" href="{URL}">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="{SITE}/rss.xml">
<meta property="og:type" content="website">
<meta property="og:url" content="{URL}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/assets/og-home.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="직구가이드 — 알리익스프레스 실측 가격 단계와 저렴한 단계 목록">
<meta property="og:site_name" content="직구가이드">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}/assets/og-home.jpg">
<meta name="twitter:image:alt" content="직구가이드 — 알리익스프레스 실측 가격 단계와 저렴한 단계 목록">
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

    low_cards = "\n".join(low_card_html(a) for a in low_items)
    high_rows = "\n".join(high_row_html(a) for a in high_items)
    faq_html = "\n".join(
        f'      <details{" open" if i == 0 else ""}>\n        <summary>{esc(q)}</summary>\n        <p class="faq-a">{esc(a)}</p>\n      </details>'
        for i, (q, a) in enumerate(faqs)
    )
    excluded_txt = "·".join(f"#{n}" for n in sorted(pl.EXCLUDED_FROM_DROPS))
    excluded_note = (
        f"이상 급락·판매 종료·교체 검토로 분류한 {len(pl.EXCLUDED_FROM_DROPS)}개({excluded_txt})는 이 목록에서 제외했습니다."
        if excluded_in_low == []
        else f"이상 급락·판매 종료·교체 검토로 분류한 {len(pl.EXCLUDED_FROM_DROPS)}개({excluded_txt})는 이 목록에서 제외했습니다."
    )

    body = head + f"""
<body>
<a class="skip" href="#low">지금 저렴한 단계 제품으로 바로가기</a>

{doc_nav("drops")}

<main class="wrap doc-wrap doc-wrap--wide" id="top">
  <nav class="doc-crumb" aria-label="경로">
    <a href="{UP}">홈</a> › <a href="{UP}guide/">직구 도구</a> › <span>실측 가격 단계</span>
  </nav>

  <div class="doc-head">
    <span class="doc-eyebrow dp-eyebrow"><i></i>PRICE LEVEL · DROPS</span>
    <h1 class="doc-title">알리익스프레스 실측 가격 단계</h1>
    <p class="doc-lead">직구가이드가 알리 판매 페이지에서 직접 확인한 <b>실측 판매가 기록 {s['points']}회</b>만으로 각 제품의 가격 위치를 판정했습니다. 판매자 표시 정가·할인율은 쓰지 않습니다. 전체 {s['total']}개 중 <b>2회 이상 관측된 {s['observed']}개</b>에 단계가 표시되며, 지금 <b>저렴한 단계 {s['low']}개</b>·<b>높은 단계 {s['high']}개</b>·<b>가격 변동 없음 {s['flat']}개</b>·<b>관측 시작 {s['start']}개</b>입니다. 최근 실측 기준일은 <b>{esc(latest)}</b>입니다.</p>
  </div>

  <section class="dp-summary" id="summary" aria-label="실측 가격 단계 요약">
    <div class="dp-sum"><span>전체 제품</span><b>{s['total']}개</b><small>실측 기록 보유</small></div>
    <div class="dp-sum"><span>2회 이상 관측</span><b>{s['observed']}개</b><small>가격 단계 판정 대상</small></div>
    <a class="dp-sum dp-sum--low" href="#low"><span>저렴한 단계</span><b>{s['low']}개</b><small>관측 최저 {s['lowest_now']}개 포함</small></a>
    <a class="dp-sum dp-sum--high" href="#high"><span>높은 단계</span><b>{s['high']}개</b><small>잠시 대기 권장</small></a>
    <div class="dp-sum"><span>가격 변동 없음</span><b>{s['flat']}개</b><small>관측 기간 내 동일 가격</small></div>
    <div class="dp-sum"><span>관측 시작</span><b>{s['start']}개</b><small>기록 1회</small></div>
  </section>
  <p class="dp-sum-foot">보통 단계 {s['mid']}개 · 실측 기록 {s['points']}회 · 최근 실측 기준일 <time datetime="{esc(latest)}">{esc(latest)}</time> · 모든 숫자는 price_history.json 실측 기록만으로 집계했습니다.</p>

{share_band()}

{save_note()}

  <section class="doc-card" id="rule" aria-labelledby="rule-title">
    <h2 class="doc-h2" id="rule-title">가격 단계는 이렇게 판정해요</h2>
    <p class="doc-sub">판매자가 표시하는 정가·할인율이 아니라, 직구가이드가 알리 판매 페이지에서 직접 확인한 <b>실측 판매가 기록</b>만으로 계산합니다. 기록이 2회 이상인 제품의 관측 최저~관측 최고 범위에서 최근 실측 가격의 위치를 비율로 봅니다.</p>
    <ul class="dp-rule">
      <li><span class="plv-badge plv-badge--start">관측 시작</span> — 실측 기록이 1회뿐이에요. 2회 이상 쌓이면 단계를 표시합니다. (현재 {s['start']}개)</li>
      <li><span class="plv-badge plv-badge--flat">가격 변동 없음</span> — 관측 기간 내 모든 실측 기록이 같은 가격이에요. (현재 {s['flat']}개)</li>
      <li><span class="plv-badge plv-badge--low">저렴한 단계</span> — 관측 범위의 아래 25% 이내예요. 최근 실측이 관측 최저와 같으면 <span class="plv-chip">관측 최저</span>를 함께 표시합니다. (현재 {s['low']}개)</li>
      <li><span class="plv-badge plv-badge--mid">보통 단계</span> — 관측 범위의 25~75% 구간이에요. (현재 {s['mid']}개 — 관측 2회 제품은 두 값 중 하나라 최저 또는 최고에 놓이고, 3회 이상 기록이 쌓이면 중간 구간이 나타납니다)</li>
      <li><span class="plv-badge plv-badge--high">높은 단계</span> — 관측 범위의 위 25% 이상이에요. 급하지 않다면 <a class="dp-link" href="{UP}salecalendar/">세일 달력</a>에서 다음 세일·할인코드를 확인하고 잠시 기다려 보세요. (현재 {s['high']}개)</li>
    </ul>
    <p class="dp-foot-note">※ '관측 최저'는 지금까지의 실측 기록 중 가장 낮았다는 뜻이며, 앞으로 더 내려가지 않는다는 보장이 아닙니다. 세일·쿠폰·환율·옵션에 따라 결제 금액은 달라질 수 있으니 결제 화면의 최종 금액을 확인하세요.</p>
  </section>

  <section class="doc-card" id="low" aria-labelledby="low-title">
    <div class="res-head">
      <h2 class="doc-h2" id="low-title" style="margin:0;">실측 하락 · 지금 저렴한 단계</h2>
      <span class="plv-badge plv-badge--low">{len(low_items)}개</span>
      <span class="badge badge-info">최근 실측 {esc(latest)}</span>
    </div>
    <p class="doc-sub">관측 최저~관측 최고 범위의 아래 25% 이내(또는 관측 최저)에 있는 제품입니다. <b>관측 최고 대비 하락률이 큰 순</b>으로 정렬했고, 카드의 게이지 바는 관측 범위 안에서 최근 실측 가격의 위치를 보여줍니다. 제품명을 누르면 개별 제품 페이지에서 실측 가격 히스토리와 상세 정보를 볼 수 있습니다.</p>
    <p class="dp-foot-note" style="margin-top:0;">{esc(excluded_note)}</p>
    <div class="dp-grid">
{low_cards}
    </div>
    <p class="res-foot">※ 이 목록은 실측 기록의 위치를 정리한 참고 자료이며, 구매를 권유하거나 가격을 보장하지 않습니다. 최종 결제 금액은 알리익스프레스 결제 화면에서 확인하세요.</p>
  </section>

  <section class="doc-card" id="high" aria-labelledby="high-title">
    <div class="res-head">
      <h2 class="doc-h2" id="high-title" style="margin:0;">높은 단계 · 잠시 대기 참고</h2>
      <span class="plv-badge plv-badge--high">{len(high_items)}개</span>
    </div>
    <p class="doc-sub">최근 실측 가격이 관측 범위의 <b>위 25% 이상</b>에 있는 제품입니다. 급하지 않다면 <a class="dp-link" href="{UP}salecalendar/">알리 세일 달력</a>과 <a class="dp-link" href="{UP}guide/aliexpress-coupon-stack/">할인코드 중복 적용 가이드</a>를 확인하고 조금 기다려 보세요. 관측 최저 대비 상승폭이 큰 순으로 정렬했습니다.</p>
    <details class="dp-more">
      <summary>높은 단계 {len(high_items)}개 전체 보기 — 관측 최저 대비 상승폭 순</summary>
      <div class="dp-hlist">
{high_rows}
      </div>
    </details>
    <p class="res-foot">※ '높은 단계'는 지금까지 관측한 범위에서 최근 실측 가격이 위쪽에 있다는 뜻입니다. 구매 여부를 판단하는 지표가 아닙니다.</p>
  </section>

  <section class="doc-card" id="faq" aria-labelledby="faq-title">
    <h2 class="doc-h2" id="faq-title">자주 묻는 질문</h2>
    <div class="faq">
{faq_html}
    </div>
  </section>

  <section class="doc-card" aria-labelledby="more-title">
    <h2 class="doc-h2" id="more-title">함께 보면 좋은 페이지</h2>
    <div class="tool-grid">
      <a class="link-card" href="{UP}salecalendar/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="2.5"/><path d="M3 10h18M8 3v4M16 3v4"/></svg></span>
        <span class="link-txt"><b>알리 세일 달력</b><small>진행 중인 세일·다음 세일 D-day·할인코드</small></span>
        <span class="link-go">보기</span>
      </a>
      <a class="link-card" href="{UP}guide/aliexpress-coupon-stack/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2.8h9L19 7v14.2H6z"/><path d="M9 11h7M9 15h5"/></svg></span>
        <span class="link-txt"><b>알리 할인코드 중복 적용</b><small>스토어 쿠폰부터 결제 즉시할인 순서</small></span>
        <span class="link-go">읽기</span>
      </a>
      <a class="link-card" href="{UP}calculator/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2.5" width="16" height="19" rx="2.5"/><path d="M8 7h8M8 12h3M13 12h3M8 16.5h3M13 16.5h3"/></svg></span>
        <span class="link-txt"><b>관부가세 계산기</b><small>면세 한도 $150 초과 여부·예상 세액</small></span>
        <span class="link-go">계산</span>
      </a>
      <a class="link-card" href="{UP}">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16M4 12h16M4 17h10"/></svg></span>
        <span class="link-txt"><b>제품 {COUNT}개 전체 보기</b><small>실측 가격·평점·가격 단계 확인</small></span>
        <span class="link-go">보기</span>
      </a>
    </div>
  </section>

{share_band(foot=True)}

{foot_block()}
</body>
</html>
"""
    return body


def sync_home_banner() -> bool:
    """홈(index.html)의 DROPS-BANNER 마커 사이를 최신 집계 숫자로 다시 쓴다."""
    if not HOME.exists():
        return False
    rows = pl.analyze_all()
    s = pl.summarize(rows)
    text = HOME.read_text(encoding="utf-8")
    if BANNER_START not in text or BANNER_END not in text:
        print("home drops banner markers not found — skipped")
        return False
    latest = s["latest"]
    block = f"""{BANNER_START}
  <section class="wrap hv-drops" aria-labelledby="hv-drops-title">
    <a class="hv-drops-link" href="drops/">
      <span class="hv-drops-tag">NEW</span>
      <span class="hv-drops-txt">
        <strong id="hv-drops-title">실측 가격 단계 — 지금 저렴한 단계 {s['low']}개 · 높은 단계 {s['high']}개</strong>
        <small>실측 가격 기록 {s['points']}회만으로 판정 · 관측 최저와 하락폭 순 목록 (최근 실측 {latest})</small>
      </span>
      <span class="hv-drops-go">가격 단계 보기 →</span>
    </a>
  </section>
  {BANNER_END}"""
    new = re.sub(re.escape(BANNER_START) + r".*?" + re.escape(BANNER_END), lambda m: block, text, count=1, flags=re.S)
    if new != text:
        HOME.write_text(new, encoding="utf-8")
    return True


def main() -> int:
    out = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(out, encoding="utf-8")
    sync_home_banner()
    print(f"Generated {OUT.relative_to(ROOT)} ({len(out):,} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

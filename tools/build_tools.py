#!/usr/bin/env python3
"""검색형 도구 2종 생성기: /salecalendar/ · /charger-match/

    python3 tools/build_tools.py

- /salecalendar/  : 알리익스프레스 연간 세일 달력 & 현재 진행 중 세일 확인기
    * data/codes.json 을 빌드 시점에 읽어 진행 중인 할인코드를 서버 렌더링하고,
      페이지에서 다시 ../data/codes.json 을 fetch 해 최신 상태로 갱신한다.
    * 공식 확인 완료 일정(2026-12-20~23 브랜드 데이 · 2026-12-24~28 알급날·페이데이)과 통상 일정(변동 가능)을 구분한다.
- /charger-match/ : 충전기·케이블·무선충전·보조배터리·차량용 W수 조합기
    * 기기 1~3개(스마트폰·태블릿·스위치·노트북 등)를 고르면 필요한 총 출력, 권장 단일 포트
      출력, 케이블 스펙(60W 3A / 100W 5A E-Marker / 240W 5A EPR)을 계산한다.
    * POOL_KIND 로 5개 카테고리(charger/cable/wireless/powerbank/carcharger) 풀을 번호로 못 박는다
      (2026-12-25 확장: 49개 — 멀티탭 #338 은 풀에서 제외).
    * 추천 카드는 data/products.json 의 실측가·제휴 링크·/p/{n}/ 링크를 그대로 표시하고,
      추가 장비(무선충전·보조배터리·차량용)와 전체 충전 카탈로그(탭·KR 플러그·100W↑ 필터)를
      빌드 시점 HTML 로 렌더링한다. 페이지에서는 products.json 을 다시 fetch 하지 않는다
      (정적 POOL 이 정본 — classify() 문자열 추론으로 풀이 덮이지 않게).

기존 도구(/calculator/ · /tracking/ · /sizechart/)와 같은 doc-nav·doc-wrap·share-band·
tool-save·doc-card·FAQ·footer 구조와, share.js 의 share_click · coupon_copy · select_item ·
affiliate_click 이벤트를 그대로 쓴다.
"""
from __future__ import annotations

import html
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import alt_text
import thumbs
from site_data import (AFFILIATE_DISCLOSURE, BY_N, CATS, COUNT, CODES, GA_ID, PRICE_CHECKED, PRODUCTS, SITE,
                       verification_badge)

ROOT = Path(__file__).resolve().parent.parent
CODES_PATH = ROOT / "data" / "codes.json"
SALECAL_URL = f"{SITE}/salecalendar/"
CHARGER_URL = f"{SITE}/charger-match/"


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


def doc_nav(active: str) -> str:
    links = []
    for slug, label in NAV_ITEMS:
        if slug == active:
            links.append(f'      <a class="doc-link is-active" href="../{slug}/" aria-current="page">{label}</a>')
        else:
            links.append(f'      <a class="doc-link" href="../{slug}/">{label}</a>')
    links.append(f'      <a class="doc-link" href="../">제품 {COUNT}개</a>')
    return (
        '<header class="doc-nav">\n  <div class="wrap doc-nav-in">\n'
        '    <a class="doc-brand" href="../"><img src="../assets/logo.png" alt="%LOGO_ALT%" width="28" height="28">직구가이드</a>\n'
        '    <nav class="doc-links" aria-label="직구 도구">\n'
        + "\n".join(links)
        + "\n    </nav>\n  </div>\n</header>"
    )


def share_band(type_id: str, title: str, text: str, line: str, url: str, foot: bool = False) -> str:
    cls = "share-band share-band--foot" if foot else "share-band"
    head_txt = "이 도구, 친구에게 공유" if foot else "직구 친구에게 보내기"
    sub_txt = "세일 일정과 할인코드를 한눈에" if not foot else "세일 기간에 다시 꺼내 쓰는 도구예요"
    return f"""  <div class="{cls}">
    <span class="share-band-txt">{head_txt}<small>{sub_txt}</small></span>
    <div class="share-bar">
      <button type="button" class="share-btn share-btn--primary" data-share data-share-type="tool" data-share-id="{type_id}"
        data-share-title="{esc(title)}" data-share-text="{esc(text)}" data-share-url="{url}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 10.6 6.8-3.9M8.6 13.4l6.8 3.9"/></svg>
        공유하기
      </button>
      <button type="button" class="share-btn" data-share-line="{esc(line)}"
        data-share-title="{esc(title)}" data-share-type="tool" data-share-id="{type_id}" data-share-url="{url}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>
        한 줄 복사
      </button>
    </div>
  </div>"""


def save_note() -> str:
    return """  <div class="tool-save" role="note">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3.5h12a1 1 0 0 1 1 1v16l-7-4.2-7 4.2v-16a1 1 0 0 1 1-1z"/></svg>
    <span><b>직구할 때마다 쓰는 도구함</b> — 즐겨찾기(북마크)해 두세요. 결제 전에 바로 꺼내 씁니다. <kbd>Ctrl</kbd>+<kbd>D</kbd> (Mac <kbd>⌘</kbd>+<kbd>D</kbd>)</span>
  </div>"""


def head_block(*, title: str, desc: str, canonical: str, keywords: str, jsonld: dict) -> str:
    ld = json.dumps(jsonld, ensure_ascii=False, indent=1)
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="google-adsense-account" content="ca-pub-3271996001342132">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#E52528">
<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<meta name="keywords" content="{esc(keywords)}">
{ga_snippet()}
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="{SITE}/rss.xml">
<meta property="og:type" content="website">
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
<link rel="stylesheet" href="../styles.css">
<script type="application/ld+json">
{ld}
</script>
%%PAGE_CSS%%
</head>"""


def foot_block(type_id: str) -> str:
    return f"""  <footer class="article-foot">
    ※ 이 페이지의 일부 링크(알리익스프레스·테무(Temu))를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다. 가격·옵션·배송비는 결제 시점의 각 플랫폼 화면에서 확인해 주세요.<br>
    <a href="../">직구가이드 홈</a> · <a href="../calculator/">관부가세 계산기</a> · <a href="../tracking/">통관·배송 조회</a> · <a href="../sizechart/">사이즈표</a> · <a href="../salecalendar/">세일 달력</a> · <a href="../drops/">실측 가격 단계</a> · <a href="../temu-deals/">테무 할인·혜택</a> · <a href="../charger-match/">충전기 조합</a> · <a href="../guide/">직구 가이드</a> · <a href="../qna/">문의 · Q&amp;A</a>
    <p class="foot-links"><a href="../privacy/">개인정보 처리방침</a></p>
  </footer>
</main>

<div class="toast doc-toast" id="toast" role="status" aria-live="polite"></div>
<script src="../share.js" defer></script>"""


# ============================================================================
# 1. /salecalendar/ — 연간 세일 달력 & 진행 중인 세일 확인기
#    2026-12-28: 확정/예상 배지 · 상단 3칸 현황 요약 · .ics 캘린더 구독 · 최근 확정·변경 로그
#    데이터: tools/sale_calendar_data.py(일정 단일 소스) · data/sale_changelog.json · data/codes.json
# ============================================================================

import sale_calendar_data as sd

SALE_CHANGELOG_PATH = ROOT / "data" / "sale_changelog.json"
LOG_KIND_LABEL = {"confirmed": "확정", "expected": "예상", "new": "신규", "change": "변경", "fix": "수정"}


def _sd_badge(kind: str) -> str:
    if kind == "confirmed":
        return '<span class="sd-badge sd-badge--confirmed">확정</span>'
    return '<span class="sd-badge sd-badge--expected">예상</span>'


def _sd_dday(ev: dict, today_d: date) -> str:
    days = (date.fromisoformat(ev["start"]) - today_d).days
    return "D-day" if days <= 0 else f"D-{days}"


def _load_sale_changelog() -> dict:
    if SALE_CHANGELOG_PATH.exists():
        try:
            data = json.loads(SALE_CHANGELOG_PATH.read_text(encoding="utf-8"))
            if isinstance(data.get("entries"), list):
                return data
        except json.JSONDecodeError:
            pass
    return {"updated": "", "entries": []}


def _sale_calendar_jsonld(faqs: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebApplication",
                "@id": f"{SALECAL_URL}#app",
                "name": "알리익스프레스 세일 달력 · 진행 중인 세일 확인기",
                "url": SALECAL_URL,
                "applicationCategory": "UtilitiesApplication",
                "operatingSystem": "Web",
                "inLanguage": "ko-KR",
                "description": "알리익스프레스 연간 세일 일정을 확정·예상 배지로 구분해 보여주고, 지금 진행 중인 세일·할인코드와 다음 세일까지 남은 기간(D-day), 캘린더 구독(.ics), 최근 확정·변경 로그를 확인하는 참고용 도구입니다.",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
                "publisher": {"@id": f"{SITE}/#organization"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "직구가이드", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": "알리 세일 달력", "item": SALECAL_URL},
                ],
            },
            {
                "@type": "FAQPage",
                "@id": f"{SALECAL_URL}#faq",
                "mainEntity": [
                    {"@type": "Question", "name": re.sub(r"<[^>]+>", "", q),
                     "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}}
                    for q, a in faqs
                ],
            },
        ],
    }


SALE_CAL_PAGE_CSS = """<style>
  /* --- 확정/예상 배지 (2026-12-28) --- */
  .sd-badge{display:inline-flex;align-items:center;justify-content:center;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:800;line-height:1.5;white-space:nowrap;letter-spacing:-.01em;}
  .sd-badge--confirmed{background:#ecfdf5;color:#047857;border:1px solid #a7f3d0;}
  .sd-badge--expected{background:#fffbeb;color:#b45309;border:1px solid #fde68a;}

  /* --- 상단 3칸 현황 요약 --- */
  .sd-summary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:0 0 8px;}
  .sd-sum-card{display:flex;flex-direction:column;gap:2px;min-width:0;padding:12px 11px;border-radius:14px;background:#fff;border:1px solid var(--line);box-shadow:var(--shadow-sm);text-decoration:none;color:inherit;transition:border-color .15s,transform .15s;}
  .sd-sum-card:hover{border-color:#d5d8de;transform:translateY(-1px);}
  .sd-sum-label{font-size:12px;font-weight:800;color:#4b5563;line-height:1.35;}
  .sd-sum-label em{font-style:normal;font-weight:700;color:#5C6776;}
  .sd-sum-num{font-size:21px;font-weight:900;letter-spacing:-.04em;color:#111827;font-variant-numeric:tabular-nums;line-height:1.2;}
  .sd-sum-sub{font-size:12px;font-weight:700;color:#374151;line-height:1.4;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;word-break:keep-all;overflow-wrap:anywhere;}
  .sd-summary-foot{margin:0 2px 14px;font-size:12px;font-weight:600;color:#5C6776;display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;}
  @media(max-width:400px){.sd-sum-card{padding:10px 8px;}.sd-sum-num{font-size:19px;}}

  /* --- 진행 중 카드 --- */
  .sd-flag{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:800;background:#fee2e2;color:#b91c1c;}
  .sd-flag--ok{background:#ecfdf5;color:#047857;}
  .sd-flag--off{background:#f3f4f6;color:#4b5563;}
  .sd-active{display:flex;flex-direction:column;gap:10px;margin:8px 0 14px;}
  .sd-active-item{padding:13px 14px;border-radius:14px;background:linear-gradient(135deg,#f6fef9,#fff);border:1px solid #a7f3d0;}
  .sd-active-item.is-expected{background:linear-gradient(135deg,#fffdf5,#fff);border-color:#fde68a;}
  .sd-active-head{display:flex;align-items:center;flex-wrap:wrap;gap:8px;}
  .sd-now-name{margin:0;font-size:19px;font-weight:900;letter-spacing:-.03em;color:#111827;}
  .sd-now-period{margin:5px 0 0;font-size:13px;font-weight:700;color:#047857;}
  .sd-active-item.is-expected .sd-now-period{color:#b45309;}
  .sd-left{margin-top:6px;font-size:13px;font-weight:800;color:#111827;}
  .sd-left b{font-variant-numeric:tabular-nums;color:#E52528;}
  .sd-basis{margin:6px 0 0;font-size:12px;line-height:1.55;font-weight:600;color:#5C6776;}
  .sd-basis b{color:#374151;font-weight:800;margin-right:2px;}
  .sd-empty{margin:8px 0 14px;padding:13px 14px;border-radius:12px;background:#f9fafb;border:1px dashed #d1d5db;font-size:13px;color:#4b5563;}
  .sd-updated{margin:-4px 0 10px;font-size:12px;font-weight:600;color:#5C6776;}
  .sd-codes-empty{margin:0;font-size:13px;color:#4b5563;}
  .coupon-grid{display:flex;flex-wrap:wrap;gap:8px;}
  .coupon-chip{border:1px solid #fecaca;background:#fff;border-radius:8px;padding:7px 11px;font-size:12px;cursor:pointer;display:inline-flex;align-items:center;gap:6px;color:#111827;font-family:inherit;transition:transform .2s ease,border-color .2s ease;}
  .coupon-chip:hover{transform:translateY(-1px);border-color:#E52528;}
  .coupon-chip code{font-weight:800;color:#E52528;}
  .coupon-chip span{margin-left:4px;font-weight:800;color:#E52528;}

  /* --- D-day + 다가오는 일정 --- */
  .sd-dday{display:flex;flex-wrap:wrap;align-items:center;gap:8px 20px;padding:14px 16px;border-radius:14px;background:#f9fafb;border:1px solid #e5e7eb;}
  .sd-dday-main{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;}
  .sd-dday-label{font-size:13.5px;font-weight:800;color:#111827;}
  .sd-dday-num{font-size:34px;font-weight:900;letter-spacing:-.04em;color:#E52528;font-variant-numeric:tabular-nums;line-height:1;}
  .sd-dday-sub-wrap{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;}
  .sd-dday-sub{margin:0;font-size:12.5px;font-weight:600;color:#4b5563;}
  .sd-dday-basis{margin:8px 0 0;}
  .sd-up{margin:14px 0 0;padding:0;list-style:none;display:flex;flex-direction:column;gap:8px;}
  .sd-up-item{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;border:1px solid var(--line);border-radius:12px;background:#fff;}
  .sd-up-item.is-next{border-color:#fecaca;background:#fffafa;}
  .sd-dday-chip{flex:none;min-width:46px;text-align:center;padding:4px 6px;border-radius:8px;background:#f3f4f6;color:#374151;font-size:12px;font-weight:900;font-variant-numeric:tabular-nums;}
  .sd-up-item.is-next .sd-dday-chip{background:#fee2e2;color:#b91c1c;}
  .sd-up-body{min-width:0;flex:1;}
  .sd-up-head{display:flex;flex-wrap:wrap;align-items:center;gap:6px;}
  .sd-up-head b{font-size:13.5px;font-weight:800;color:#111827;letter-spacing:-.02em;}
  .sd-up-when{margin-top:2px;font-size:12px;font-weight:700;color:#374151;font-variant-numeric:tabular-nums;}
  .sd-up-basis{margin:3px 0 0;font-size:12px;color:#5C6776;font-weight:600;line-height:1.45;}
  .sd-up-empty{margin:0;padding:10px 12px;border-radius:10px;background:#f9fafb;font-size:12.5px;color:#4b5563;}

  /* --- 캘린더 구독(.ics) --- */
  .sd-sub-actions{display:flex;flex-wrap:wrap;gap:8px;}
  .sd-sub-actions .btn{height:auto;min-height:44px;padding:10px 15px;font-size:13.5px;white-space:normal;line-height:1.25;text-align:center;}
  .sd-sub-actions .btn-red{flex:1 1 100%;}
  @media(min-width:560px){.sd-sub-actions .btn-red{flex:1 1 auto;}}
  .sd-sub-guide{display:grid;gap:8px;margin:14px 0 0;}
  .sd-sub-guide > div{padding:10px 12px;border-radius:12px;background:#f9fafb;border:1px solid #e5e7eb;}
  .sd-sub-guide dt{font-size:12.5px;font-weight:800;color:#111827;}
  .sd-sub-guide dd{margin:3px 0 0;font-size:12px;line-height:1.6;color:#374151;font-weight:600;word-break:break-all;}
  .sd-sub-guide a{color:var(--red);font-weight:800;}
  .sd-sub-url{margin:12px 0 0;font-size:12px;font-weight:600;color:#5C6776;word-break:break-all;}
  .sd-sub-url code{font-weight:800;color:#111827;background:#f3f4f6;padding:2px 5px;border-radius:5px;}

  /* --- 연간 달력 --- */
  .sd-months{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:10px;}
  @media(min-width:680px){.sd-months{grid-template-columns:repeat(4,minmax(0,1fr));}}
  .sd-month{border:1px solid #e5e7eb;border-radius:12px;padding:10px 12px;background:#fff;}
  .sd-month b{display:block;font-size:13px;font-weight:800;color:#111827;margin-bottom:6px;}
  .sd-month.is-now{border-color:#E52528;background:#fff5f5;box-shadow:0 0 0 2px rgba(229,37,40,.08);}
  .sd-tags{display:flex;flex-wrap:wrap;gap:4px;}
  .sd-tags span{display:inline-block;padding:3px 7px;border-radius:999px;background:#fffbeb;font-size:12px;font-weight:700;color:#b45309;}
  .sd-tags span.is-ok{background:#ecfdf5;color:#047857;}
  .sd-ev + .sd-ev{margin-top:9px;padding-top:9px;border-top:1px dashed var(--line-soft);}
  .sd-ev-head{display:flex;flex-wrap:wrap;align-items:center;gap:6px;}
  .sd-ev-head b{font-size:13px;font-weight:800;color:#111827;}
  .sd-ev-when{margin-top:2px;font-size:12.5px;font-weight:800;color:#374151;font-variant-numeric:tabular-nums;}
  .sd-ev-basis{margin-top:2px;font-size:12px;font-weight:600;color:#5C6776;line-height:1.45;}
  #calendar .doc-table th{white-space:normal;}
  #calendar .doc-table td:first-child{white-space:nowrap;width:44px;}

  /* --- 최근 확정·변경 로그 --- */
  .sd-log{list-style:none;margin:6px 0 0;padding:0;}
  .sd-log-item{display:grid;grid-template-columns:44px 44px minmax(0,1fr);gap:4px 8px;align-items:start;padding:11px 0;border-top:1px solid var(--line-soft);}
  .sd-log-item:first-child{border-top:0;padding-top:4px;}
  .sd-log-date{font-size:12.5px;font-weight:900;color:#111827;font-variant-numeric:tabular-nums;padding-top:2px;}
  .sd-log-kind{display:inline-flex;justify-content:center;align-items:center;padding:2px 0;border-radius:999px;font-size:12px;font-weight:800;line-height:1.5;}
  .sd-log-kind--confirmed{background:#ecfdf5;color:#047857;}
  .sd-log-kind--expected{background:#fffbeb;color:#b45309;}
  .sd-log-kind--new{background:#fff1f1;color:#b91c1c;}
  .sd-log-kind--change{background:#eef2ff;color:#4338ca;}
  .sd-log-kind--fix{background:#f3f4f6;color:#4b5563;}
  .sd-log-body{min-width:0;}
  .sd-log-body b{display:block;font-size:13px;font-weight:800;color:#111827;line-height:1.45;letter-spacing:-.01em;}
  .sd-log-body p{margin:3px 0 0;font-size:12px;line-height:1.55;color:#5C6776;font-weight:600;}
  .sd-log-link{display:inline-block;margin-top:3px;font-size:12px;font-weight:800;color:var(--red);}
  @media(max-width:400px){.sd-log-item{grid-template-columns:40px 40px minmax(0,1fr);gap:4px 6px;}}
  @media(max-width:480px){.doc-links{max-width:100%;}}
</style>"""


def build_salecalendar() -> None:
    today_d = datetime.now(sd.KST).date()
    today = today_d.isoformat()
    codes_raw = json.loads(CODES_PATH.read_text(encoding="utf-8")) if CODES_PATH.exists() else {"codes": []}
    codes = codes_raw.get("codes", [])
    codes_updated = codes_raw.get("updated", today)
    active_codes = [c for c in codes if (not c.get("from") or c["from"] <= today) and (not c.get("until") or c["until"] >= today)]

    all_events = sd.events()
    active = sd.active_events(today_d, all_events)
    soon = sd.soon_events(today_d, all_events)
    closing = sd.closing_events(today_d, all_events)
    upcoming = sd.upcoming_events(today_d, all_events)
    next_ev = upcoming[0] if upcoming else None

    def chip_html(c: dict) -> str:
        return (
            f'<button type="button" class="coupon-chip" data-copy="{esc(c["code"])}" data-placement="salecalendar_coupon">'
            f'<code>{esc(c["code"])}</code> · {esc(c.get("label") or c.get("benefit") or "")} <span>복사</span></button>'
        )

    codes_html = "".join(chip_html(c) for c in active_codes)

    # --- 상단 3칸 요약 (빌드 기준 날짜로 계산, JS가 KST 날짜로 1초마다 재계산) ---
    if active:
        active_sub = " · ".join(e.get("tag") or e["name"] for e in active)
    else:
        active_sub = "진행 중인 세일 없음"
    if soon:
        soon_sub = f"{soon[0]['name']} {_sd_dday(soon[0], today_d)}" + (f" 외 {len(soon) - 1}건" if len(soon) > 1 else "")
    else:
        soon_sub = "30일 내 시작 일정 없음"
    if closing:
        e0 = closing[0]
        left_days = (date.fromisoformat(e0["end"]) - today_d).days
        closing_sub = f"{e0['name']} " + ("오늘 마감" if left_days == 0 else f"D-{left_days}") + (f" 외 {len(closing) - 1}건" if len(closing) > 1 else "")
    else:
        closing_sub = "이번 주 마감 일정 없음"

    # --- 지금 진행 중인 세일 ---
    if active:
        active_items = "".join(
            f'<div class="sd-active-item{" is-expected" if e["kind"] != "confirmed" else ""}" data-sd-item="{esc(e["id"])}">'
            f'<div class="sd-active-head">{_sd_badge(e["kind"])}<h3 class="sd-now-name">{esc(e["name"])}</h3></div>'
            f'<p class="sd-now-period">{esc(e["period"])}</p>'
            f'<p class="sd-left" data-sd-left="{esc(e["id"])}">마감까지 남은 시간 계산 중…</p>'
            f'<p class="sd-basis"><b>근거</b> {esc(e["basis"])}'
            + (f' · {esc(e["detail"])}' if e.get("detail") else "")
            + "</p></div>"
            for e in active
        )
        has_conf = any(e["kind"] == "confirmed" for e in active)
        now_flag = "확정 · 진행 중" if has_conf else "예상 · 진행 중"
        now_flag_cls = "sd-flag sd-flag--ok" if has_conf else "sd-flag"
    else:
        active_items = ""
        now_flag = "진행 중인 세일 없음"
        now_flag_cls = "sd-flag sd-flag--off"

    # --- 다음 세일 D-day ---
    if next_ev:
        dday_txt = _sd_dday(next_ev, today_d)
        next_label = f"다음 세일 · {next_ev['name']}"
        next_badge = _sd_badge(next_ev["kind"])
        next_sub = next_ev["period"]
        next_basis = f"근거 · {next_ev['basis']}"
    else:
        dday_txt = "—"
        next_label = "다음 세일 일정 준비 중"
        next_badge = ""
        next_sub = "새 세일 일정은 유튜브·블로그에서 가장 먼저 공개됩니다."
        next_basis = ""

    # --- 다가오는 일정 목록 (다음 8건) ---
    up_list = upcoming[:8]
    if up_list:
        upcoming_html = "\n        ".join(
            f'<li class="sd-up-item{" is-next" if i == 0 else ""}" data-sd-id="{esc(e["id"])}">'
            f'<span class="sd-dday-chip">{esc(_sd_dday(e, today_d))}</span>'
            f'<div class="sd-up-body"><div class="sd-up-head"><b>{esc(e["name"])}</b>{_sd_badge(e["kind"])}</div>'
            f'<div class="sd-up-when"><time datetime="{esc(e["start"])}">{esc(e["period"])}</time></div>'
            f'<p class="sd-up-basis">근거 · {esc(e["basis"])}</p></div></li>'
            for i, e in enumerate(up_list)
        )
    else:
        upcoming_html = '<li class="sd-up-empty">예정된 세일 일정이 없습니다.</li>'

    # --- 월별 그룹 (1~11월은 2027년 예상, 12월은 2026년 확정 + 2027년 예상) ---
    by_month: dict[int, list[dict]] = {m: [] for m in range(1, 13)}
    for e in all_events:
        y, m = int(e["start"][:4]), int(e["start"][5:7])
        if y == 2027:
            by_month[m].append(e)
        elif y == 2026 and m == 12 and e["kind"] == "confirmed":
            by_month[12].append(e)

    active_months = {int(e["start"][5:7]) for e in active}
    if not active_months and next_ev:
        active_months = {int(next_ev["start"][5:7])}

    month_cards = []
    cal_rows = []
    for mo in range(1, 13):
        evs = by_month[mo]
        seen: dict[str, str] = {}
        for e in evs:
            t = e.get("tag") or e["name"]
            if t not in seen or e["kind"] == "confirmed":
                seen[t] = e["kind"]
        tags = []
        for t, k in seen.items():
            cls = ' class="is-ok"' if k == "confirmed" else ""
            tags.append(f"<span{cls}>{esc(t)}</span>")
        cls = "sd-month is-now" if mo in active_months else "sd-month"
        month_cards.append(f'<div class="{cls}"><b>{mo}월</b><div class="sd-tags">{"".join(tags)}</div></div>')
        ev_html = "".join(
            f'<div class="sd-ev"><div class="sd-ev-head"><b>{esc(e["name"])}</b>{_sd_badge(e["kind"])}</div>'
            f'<div class="sd-ev-when">{esc(e["period"])}</div>'
            f'<div class="sd-ev-basis">근거 · {esc(e["basis"])}</div></div>'
            for e in evs
        )
        cal_rows.append(f"<tr><td><b>{mo}월</b></td><td>{ev_html}</td></tr>")
    cal_table = (
        '<div class="table-wrap">\n  <table class="doc-table">\n'
        '    <thead><tr><th>월</th><th>세일 일정 · 상태 · 근거</th></tr></thead>\n'
        '    <tbody>\n      ' + "\n      ".join(cal_rows) + '\n    </tbody>\n  </table>\n</div>'
    )

    # --- 최근 확정·변경 로그 ---
    changelog = _load_sale_changelog()
    log_entries = changelog.get("entries") or []
    log_updated = str(changelog.get("updated") or "")
    log_items = []
    for ent in log_entries:
        date_s = str(ent.get("date", ""))
        dd = f"{date_s[5:7]}.{date_s[8:10]}" if len(date_s) >= 10 else date_s
        kind = str(ent.get("kind") or "change")
        klabel = LOG_KIND_LABEL.get(kind, "변경")
        href = str(ent.get("href") or "")
        link_html = f' <a class="sd-log-link" href="{esc(href)}">보기 →</a>' if href else ""
        detail_html = f'<p>{esc(ent.get("detail"))}</p>' if ent.get("detail") else ""
        log_items.append(
            f'<li class="sd-log-item sd-log-item--{esc(kind)}">'
            f'<time class="sd-log-date" datetime="{esc(date_s)}">{esc(dd)}</time>'
            f'<span class="sd-log-kind sd-log-kind--{esc(kind)}">{esc(klabel)}</span>'
            f'<div class="sd-log-body"><b>{esc(ent.get("title", ""))}</b>{detail_html}{link_html}</div>'
            f"</li>"
        )
    log_html = "\n        ".join(log_items) if log_items else '<li class="sd-log-item"><div class="sd-log-body"><b>최근 변경 내역이 없습니다.</b></div></li>'

    faqs = [
        ("알리익스프레스 세일은 언제 하나요?",
         "매월 1~7일 초이스 데이를 비롯해 3월 애니버서리, 6월 썸머, 8월 백투스쿨, 11월 광군제·블랙프라이데이, 12월 메리 윈터·브랜드 데이·페이데이 세일이 통상 열립니다. 이 페이지에서 초록색 '확정' 배지는 알리 공식 페이지에서 직접 확인한 날짜이고, '예상' 배지는 전년·정기 패턴으로 계산한 통상 일정이라 해마다 날짜가 달라질 수 있습니다. 2027-01-01 현재 공식 확인된 일정은 2027 새해 세일(1월 1~7일 · 진행 중), 알급날·페이데이(2026.12.24~28 · 종료), 브랜드 데이(2026.12.20~23 · 종료), 토스페이 Brand+ 결제 할인(2026.12.15~31 · 종료)입니다."),
        ("지금 진행 중인 세일은 무엇인가요?",
         "이 페이지 맨 위에서 할인코드 데이터(codes.json)와 세일 일정 데이터를 기준으로 지금 쓸 수 있는 세일과 할인코드를 보여 줍니다. 2027 새해 세일이 1월 1일 00:00에 시작해 1월 7일 23:59까지 진행 중이며(알리 코리아 홈·세일 Venue 표기), 공식 할인코드 5종(KRNY40·23·16·09·04)이 지금 적용됩니다. 결제 창에는 네이버페이 결제 할인(1월 1~7일 23:59, 10만원 이상 결제 7,000원 즉시 할인, 선착순 한정수량)이 함께 있습니다. 토스페이 Brand+ 결제 할인은 12월 31일 23:59로 종료됐습니다."),
        ("세일 일정을 내 캘린더에 구독할 수 있나요?",
         "네. '캘린더 구독 (.ics) 다운로드' 버튼으로 jikguguide-sales.ics 파일을 받아 아이폰·안드로이드 캘린더에 추가하거나, 'Google 캘린더에 추가' 버튼을 누르거나, 구글 캘린더 설정의 'URL로 추가'에 https://jikguguide.com/salecalendar/jikguguide-sales.ics 주소를 넣으면 구독됩니다. 아이폰·아이패드는 webcal://jikguguide.com/salecalendar/jikguguide-sales.ics 주소를 Safari 주소창에 열어도 기본 캘린더에 구독됩니다. 일정 제목 앞의 [확정]·[예상]으로 구분되어 있고, 매일 갱신되는 정적 파일이라 서버 비용 없이 동작합니다."),
        ("할인코드는 어떻게 쓰나요?",
         "알리 결제 화면의 '프로모션 코드' 칸에 붙여넣으면 됩니다. 보통 한 주문에는 코드 하나만 붙기 때문에, 장바구니 합계가 조건 금액을 넘는 코드 가운데 할인 금액이 가장 큰 것을 고르세요. 예를 들어 37만원짜리 상품에는 '37만원 이상 40,000원 할인' 코드가 '18만원 이상 19,000원 할인' 코드보다 유리합니다. 코드가 붙지 않으면 최소 금액·대상 카테고리·다른 할인과의 중복 여부를 확인하세요."),
        ("세일 때가 평소보다 정말 싼가요?",
         "세일 전 가격을 기록해 두지 않으면 판단하기 어렵습니다. '정가 대비 할인율'이 아니라 쿠폰까지 적용한 최종 결제 금액으로 비교하고, 같은 상품의 다른 셀러 가격과 옵션(램·SSD·케이블 포함 여부)을 함께 확인하세요. 세일 기간에는 배송이 2주 이상 걸릴 수 있어 마감일도 역산해야 합니다."),
        ("다음 세일 일정은 어디서 가장 먼저 알 수 있나요?",
         "새 할인코드와 세일 일정은 유튜브 @직구가이드와 이 사이트 홈의 할인코드 영역에서 가장 먼저 공개됩니다. 이 페이지에서는 상단 요약과 '다가오는 일정', 하단 '최근 확정·변경 로그'에서 바뀐 내용을 확인할 수 있고, 캘린더 구독(.ics)을 해 두면 일정이 확정될 때 내 캘린더에 자동으로 반영됩니다. codes.json이 바뀌면 진행 중인 코드도 자동으로 갱신됩니다."),
        ("할인코드가 없을 때 카드·간편결제 할인은 어떻게 확인하나요?",
         "알리 코리아 공식 행사 페이지의 '결제혜택' 배너에서 확인되는 혜택만 이 페이지에 확인일과 함께 적습니다. 2027-01-01 확인 기준으로 네이버페이 결제 할인(10만원 이상 결제 시 7,000원 즉시 할인, 1월 1일 00:00~1월 7일 23:59, 선착순 한정수량·ID당 금액대별 1회)이 진행 중입니다. 토스페이 Brand+ 결제 할인(12월 15~31일)은 종료됐습니다. 카드사 할인과 카카오페이 등 다른 간편결제 혜택은 행사마다 달라지므로 결제창에서 최종 할인 줄을 확인하세요."),
        ("원화로 결제할까요, 달러로 결제할까요?",
         "일반 카드 결제는 달러(USD)로 결제하는 편이 보통 유리합니다. 달러 결제에는 카드사 해외결제 수수료(통상 약 1~2.5%)만 붙지만, 원화(KRW) 결제로 두면 이중환전(DCC) 수수료가 약 3~8% 더 붙을 수 있습니다. 카드사 앱에서 해외 결제 DCC 차단을 켜 두면 실수로 원화 결제되는 일을 막을 수 있습니다. 간편결제(토스페이·네이버페이·카카오페이)는 원화 결제로 진행됩니다. 계산기(/calculator/)의 할인 최종가 계산기에서 두 방식을 비교해 볼 수 있습니다."),
    ]

    title = "알리익스프레스 세일 달력 2027 — 세일 일정·할인코드·D-day 확인 | 직구가이드"
    desc = "알리익스프레스 연간 세일 일정을 확정·예상 배지로 구분해 보여주고, 진행 중인 세일·할인코드와 다음 세일 D-day, 캘린더 구독(.ics), 최근 확정·변경 로그를 한눈에 확인합니다."
    keywords = "알리익스프레스 세일 달력, 알리 세일 일정, 알리 세일 캘린더 구독, 알리 세일 ics, 알리 브랜드 데이, 알리 페이데이, 알리 초이스 데이, 알리 광군제, 알리 할인코드, 다음 세일 D-day"
    head = head_block(title=title, desc=desc, canonical=SALECAL_URL, keywords=keywords,
                      jsonld=_sale_calendar_jsonld(faqs))
    nav = doc_nav("salecalendar").replace("%LOGO_ALT%", esc(alt_text.logo_alt("알리익스프레스 세일 달력")))
    share_top = share_band(
        "salecalendar",
        "알리익스프레스 세일 달력 — 진행 중 세일·할인코드 확인 | 직구가이드",
        "알리 연간 세일 일정(확정·예상)과 지금 진행 중인 세일·할인코드, 다음 세일 D-day와 캘린더 구독을 한 페이지에서 확인하세요.",
        "[직구가이드] 알리익스프레스 세일 달력 — 확정·예상 일정·진행 중 세일·할인코드·캘린더 구독 👉 https://jikguguide.com/salecalendar/",
        SALECAL_URL,
    )
    share_foot = share_band(
        "salecalendar",
        "알리익스프레스 세일 달력 — 진행 중 세일·할인코드 확인 | 직구가이드",
        "알리 연간 세일 일정(확정·예상)과 지금 진행 중인 세일·할인코드, 다음 세일 D-day와 캘린더 구독을 한 페이지에서 확인하세요.",
        "[직구가이드] 알리익스프레스 세일 달력 — 확정·예상 일정·진행 중 세일·할인코드·캘린더 구독 👉 https://jikguguide.com/salecalendar/",
        SALECAL_URL,
        foot=True,
    )

    faq_html = "\n".join(
        f'      <details{" open" if i == 0 else ""}>\n        <summary>{esc(q)}</summary>\n        <p class="faq-a">{esc(a)}</p>\n      </details>'
        for i, (q, a) in enumerate(faqs)
    )

    body = head.replace("%%PAGE_CSS%%", SALE_CAL_PAGE_CSS)
    body += f"""
<body>
<a class="skip" href="#now">진행 중인 세일로 바로가기</a>

{nav}

<main class="wrap doc-wrap" id="top">
  <nav class="doc-crumb" aria-label="경로">
    <a href="../">홈</a> › <a href="../guide/">직구 도구</a> › <span>알리 세일 달력</span>
  </nav>

  <div class="doc-head">
    <span class="doc-eyebrow"><i></i>SALE CALENDAR</span>
    <h1 class="doc-title">알리익스프레스 세일 달력</h1>
    <p class="doc-lead">지금 진행 중인 세일과 쓸 수 있는 <b>할인코드</b>, <b>연간 세일 일정</b>과 <b>다음 세일까지 D-day</b>를 한 페이지에서 확인합니다. <b>확정</b>은 알리 공식 페이지에서 확인한 날짜, <b>예상</b>은 전년·정기 패턴으로 계산한 통상 일정입니다.</p>
  </div>

  <section class="sd-summary" id="summary" aria-label="세일 현황 요약">
    <a class="sd-sum-card" href="#now">
      <span class="sd-sum-label">진행 중</span>
      <strong class="sd-sum-num" data-sd-sum-active>{len(active)}건</strong>
      <span class="sd-sum-sub" data-sd-sum-active-sub>{esc(active_sub)}</span>
    </a>
    <a class="sd-sum-card" href="#upcoming">
      <span class="sd-sum-label">곧 시작 <em>30일 내</em></span>
      <strong class="sd-sum-num" data-sd-sum-soon>{len(soon)}건</strong>
      <span class="sd-sum-sub" data-sd-sum-soon-sub>{esc(soon_sub)}</span>
    </a>
    <a class="sd-sum-card" href="#upcoming">
      <span class="sd-sum-label">오늘·이번 주 마감</span>
      <strong class="sd-sum-num" data-sd-sum-closing>{len(closing)}건</strong>
      <span class="sd-sum-sub" data-sd-sum-closing-sub>{esc(closing_sub)}</span>
    </a>
  </section>
  <p class="sd-summary-foot">기준 <time data-sd-today datetime="{today}">{today}</time> (KST) · {_sd_badge("confirmed")} 공식 발표 확인 · {_sd_badge("expected")} 전년 패턴 추정</p>

{share_top}

{save_note()}

  <section class="doc-card" id="now" aria-labelledby="now-title">
    <div class="res-head">
      <span class="{now_flag_cls}" data-sd-flag>{esc(now_flag)}</span>
      <span class="badge badge-info">기준 <time data-sd-today datetime="{today}">{today}</time> (KST)</span>
    </div>
    <h2 class="doc-h2" id="now-title" style="margin-top:8px;">지금 진행 중인 세일</h2>
    <div class="sd-active" data-sd-active>
      {active_items}
    </div>
    <p class="sd-empty" data-sd-active-empty{' hidden' if active else ''}>지금 진행 중인 세일이 없습니다. 아래 D-day와 다가오는 일정에서 다음 세일을 확인하세요.</p>

    <h3 style="margin:0 0 4px;font-size:14.5px;font-weight:800;color:#111827;">지금 쓸 수 있는 할인코드 <span data-sd-code-count>({len(active_codes)}종)</span></h3>
    <p class="sd-updated">코드 기준일: <time datetime="{esc(codes_updated)}" data-sd-codes-updated>{esc(codes_updated)}</time> · codes.json 자동 갱신 · 코드는 조기 소진될 수 있습니다</p>
    <div class="coupon-grid" data-sd-codes>{codes_html}</div>
    <p class="sd-codes-empty" data-sd-codes-empty{'' if not active_codes else ' hidden'}>지금 쓸 수 있는 코드가 없습니다. 2027 새해 세일 공식 코드 5종(KRNY40·23·16·09·04)은 2027-01-01 00:00부터 이 영역에 표시됩니다.</p>

    <div class="res-actions">
      <button type="button" class="share-btn share-btn--primary" id="btn-copy-now">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>
        진행 중인 세일·코드 복사
      </button>
      <button type="button" class="share-btn" id="btn-copy-url">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>
        이 페이지 링크 복사
      </button>
    </div>
    <p class="res-foot">※ 세일 기간·할인율·코드 조건은 알리익스프레스 사정에 따라 바뀔 수 있습니다. 결제 화면에서 최종 금액을 확인하세요. 지금 쓸 수 있는 특가 제품은 <a href="../#promo" style="color:var(--red);font-weight:700;">홈 할인코드 영역</a>과 <a href="../#products" style="color:var(--red);font-weight:700;">전체 제품 검색</a>에서 볼 수 있습니다.</p>
  </section>

  <section class="doc-card" id="subscribe" aria-labelledby="sub-title">
    <h2 class="doc-h2" id="sub-title">세일 일정을 내 캘린더에 구독</h2>
    <p class="doc-sub">알리익스프레스 세일 <b>확정·예상 일정</b>을 아이폰·구글 캘린더에 <b>구독</b>해 두면 일정이 바뀔 때마다 자동 반영됩니다. 일정 제목 앞 <b>[확정]</b>·<b>[예상]</b>으로 구분되어 있어요.</p>
    <div class="sd-sub-actions">
      <a class="btn btn-red" href="{sd.ICS_FILENAME}" download="{sd.ICS_FILENAME}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 3v4M16 3v4M3 10h18"/></svg>
        캘린더 구독 (.ics) 다운로드
      </a>
      <a class="btn btn-line" href="{esc(sd.GOOGLE_ADD_URL)}" target="_blank" rel="noopener noreferrer">Google 캘린더에 추가</a>
      <button type="button" class="btn btn-line" id="btn-copy-ics" data-ics-url="{esc(sd.ICS_URL)}">구독 URL 복사</button>
    </div>
    <dl class="sd-sub-guide">
      <div>
        <dt>아이폰·아이패드 (기본 캘린더)</dt>
        <dd><code>{sd.ICS_FILENAME}</code> 파일을 내려받아 열거나, <a href="{sd.WEB_SUBSCRIBE_URL}">webcal:// 구독 주소</a>를 Safari 주소창에 열면 기본 캘린더에 구독됩니다.</dd>
      </div>
      <div>
        <dt>Android·Google 캘린더</dt>
        <dd>위 <b>Google 캘린더에 추가</b> 버튼을 누르거나, Google 캘린더 <b>설정 → URL로 추가</b>에 <code>{sd.ICS_URL}</code> 주소를 붙여넣습니다.</dd>
      </div>
    </dl>
    <p class="sd-sub-url">구독 주소 <code data-sd-ics-url>{sd.ICS_URL}</code></p>
    <p class="table-note">정적 파일 하나로 동작하며 하루 1회 갱신을 요청합니다(REFRESH-INTERVAL 1일). <b>[예상]</b> 일정은 전년·정기 패턴으로 계산한 추정이라 공식 발표 후 날짜가 바뀔 수 있습니다.</p>
  </section>

  <section class="doc-card" id="dday" aria-labelledby="dday-title">
    <h2 class="doc-h2" id="dday-title">다음 세일까지 D-day</h2>
    <div class="sd-dday" data-sd-dday>
      <div class="sd-dday-main">
        <span class="sd-dday-label" data-sd-next-label>{esc(next_label)}</span>
        <span class="sd-dday-num" data-sd-dday-num>{esc(dday_txt)}</span>
      </div>
      <div class="sd-dday-sub-wrap">
        <span class="sd-badge {"sd-badge--confirmed" if next_ev and next_ev["kind"] == "confirmed" else "sd-badge--expected"}" data-sd-next-badge>{esc("확정" if next_ev and next_ev["kind"] == "confirmed" else ("예상" if next_ev else ""))}</span>
        <p class="sd-dday-sub" data-sd-next-sub>{esc(next_sub)}</p>
      </div>
    </div>
    <p class="sd-basis sd-dday-basis" data-sd-next-basis>{esc(next_basis)}</p>
    <p class="table-note">D-day는 빌드 기준일과 접속 시각의 KST 날짜로 계산합니다. <b>확정</b>은 공식 확인 날짜, <b>예상</b>은 전년·정기 패턴을 기준으로 한 추정입니다. 실제 세일 시작일·종료 시각은 알리익스프레스 공지에서 확인하세요.</p>

    <h3 id="upcoming" style="margin:18px 0 0;font-size:14.5px;font-weight:800;color:#111827;scroll-margin-top:80px;">다가오는 세일 일정 <span class="badge badge-info" style="margin-left:4px;">다음 8건</span></h3>
    <ol class="sd-up" data-sd-upcoming>
        {upcoming_html}
    </ol>
    <p class="table-note" style="margin-top:10px;">일정을 눌러 확인할 필요 없이 위 <b>캘린더 구독</b>을 해 두면 확정·변경이 캘린더에 자동으로 반영됩니다. 아래 연간 달력에서 12개월 전체 일정과 근거를 볼 수 있습니다.</p>
  </section>

  <section class="doc-card" id="payment" aria-labelledby="pay-title">
    <h2 class="doc-h2" id="pay-title">추가 결제 혜택 — 카드·간편결제 할인과 유의사항</h2>
    <p class="doc-sub">알리익스프레스 코리아 공식 페이지에서 <b>실제로 확인한 혜택만</b> 적었습니다. 확인일: <time datetime="2027-01-01">2027-01-01</time>. 행사마다 조건이 달라지고 선착순으로 조기 종료될 수 있으니 결제창의 최종 할인 줄을 꼭 확인하세요.</p>
    <div class="table-wrap">
      <table class="doc-table">
        <thead><tr><th>결제 수단</th><th>혜택</th><th>조건 · 기간</th><th>확인</th></tr></thead>
        <tbody>
          <tr>
            <td><b>토스페이</b></td>
            <td>6만원 이상 결제 시 <b>4,500원</b> 할인<br>16만원 이상 결제 시 <b>13,000원</b> 할인</td>
            <td>Brand+ 특정 상품 한정 · 2026.12.15 00:00 ~ 12.31 23:59 · 선착순 한정수량</td>
            <td><span class="sd-kind">종료 (12/31 23:59)</span></td>
          </tr>
          <tr>
            <td><b>네이버페이</b></td>
            <td>10만원 이상 결제 시 <b>7,000원</b> 즉시 할인</td>
            <td>해외직구 상품 결제 · 2027.1.1 00:00 ~ 1.7 23:59(한국시간) · 선착순 한정수량 · ID당 금액대별 1회</td>
            <td><span class="sd-badge sd-badge--confirmed">확정</span></td>
          </tr>
          <tr>
            <td><b>카카오페이 등 기타 간편결제</b></td>
            <td>이번 확인 시점 공식 페이지 배너에 별도 할인 미표시</td>
            <td>결제창에서 즉시할인 여부를 확인하세요</td>
            <td><span class="sd-kind">공식 배너 미확인</span></td>
          </tr>
        </tbody>
      </table>
    </div>
    <p class="table-note">출처: 알리익스프레스 2027 새해 세일 Venue(kr-mainvenue-fl8jnu)의 '결제 혜택' 배너·공식 유의사항 — 네이버페이 '10만원 이상 결제 시 7천원 할인, 1월 1일 00:00~1월 7일 23:59, 선착순·한정수량' (2026-12-31 확인 · 2027-01-01 배너 진행 중 재확인) · 토스페이 Brand+ 결제 할인은 2026-12-25 확인(12.31 23:59 마감·종료). 직구가이드는 알리익스프레스 공식 사이트가 아니며, 확인되지 않은 혜택은 적지 않습니다.</p>
    <h3 style="margin:18px 0 6px;font-size:14.5px;font-weight:800;color:#111827;">결제 전 체크 — 원화(DCC) vs 달러 결제</h3>
    <ul style="margin:8px 0 0;padding-left:20px;font-size:13px;line-height:1.8;color:var(--ink-2);">
      <li><b>일반 카드 결제는 USD(달러)로</b> — 달러 결제에는 카드사·국제브랜드 해외결제 수수료(통상 약 1~2.5%)만 붙습니다. 원화(KRW) 결제(DCC)로 두면 알리 환율과 이중환전 수수료 약 3~8%가 더 붙을 수 있습니다.</li>
      <li><b>DCC 차단 설정</b> — 카드사 앱에서 해외 결제 DCC 차단을 켜 두면 실수로 원화 결제되는 일을 막을 수 있습니다.</li>
      <li><b>간편결제는 원화 결제</b> — 토스페이·네이버페이·카카오페이는 원화(KRW)로 진행됩니다. 결제수단별 즉시할인·적립은 결제창에서 확인하세요.</li>
      <li><b>직접 계산해 보기</b> — <a href="../calculator/?tab=deal" style="color:var(--red);font-weight:700;">할인 최종가 계산기</a>에서 상품 금액·코드·원/달러 결제 예상 차이를 한 번에 비교할 수 있습니다.</li>
    </ul>
  </section>

  <section class="doc-card" id="calendar" aria-labelledby="cal-title">
    <h2 class="doc-h2" id="cal-title">2026~2027 연간 세일 달력</h2>
    <p class="doc-sub">월별 카드와 표에서 각 세일의 <b>확정·예상</b> 상태와 근거를 함께 보여줍니다. 1~11월은 2027년 예상 일정, 12월은 2026년 공식 확인 일정과 2027년 예상 일정을 함께 적었습니다.</p>
    <div class="sd-months" aria-hidden="true">
{chr(10).join(month_cards)}
    </div>
    <h3 style="margin:20px 0 6px;font-size:14.5px;font-weight:800;color:#111827;">월별 세일 일정표</h3>
    {cal_table}
    <div class="note note--warn" style="margin-top:12px;">
      <b>꼭 확인하세요</b> — <span class="sd-badge sd-badge--confirmed">확정</span>은 알리 공식 페이지에서 확인한 날짜(2027 새해 세일 2027.01.01~07 · 알급날·페이데이 2026.12.24~28 · 브랜드 데이 2026.12.20~23 · 토스페이 Brand+ 결제 할인 2026.12.15~31)이고, <span class="sd-badge sd-badge--expected">예상</span>은 초이스 데이·애니버서리·썸머·백투스쿨·광군제·블랙프라이데이·메리 윈터·페이데이처럼 매년 비슷한 시기에 열려 온 통상 일정을 전년·정기 패턴으로 계산한 추정입니다. 해마다 날짜가 달라질 수 있고, 공식 발표가 나오면 이 페이지와 캘린더(.ics)에 확정으로 반영합니다.
    </div>
  </section>

  <section class="doc-card" aria-labelledby="tip-title">
    <h2 class="doc-h2" id="tip-title">세일에서 손해 안 보는 5단계</h2>
    <ol style="margin:10px 0 0;padding-left:20px;font-size:13px;line-height:1.85;color:var(--ink-2);">
      <li><b>세일 전 가격을 캡처해 둡니다</b> — '정가 대비 할인율'이 아니라 내가 낼 최종 결제 금액으로 비교하세요.</li>
      <li><b>쿠폰은 셀러 쿠폰 → 플랫폼 할인코드 순서로</b> — 상품 페이지의 셀러 쿠폰을 먼저 받고, 결제 화면에서 할인코드를 입력합니다.</li>
      <li><b>한 주문에는 코드 하나</b> — 합계가 조건을 넘는 코드 중 할인 금액이 가장 큰 코드를 고르세요. 위 <a href="#now" style="color:var(--red);font-weight:700;">진행 중인 세일</a>의 코드를 복사해 붙여넣으면 됩니다.</li>
      <li><b>$150 합산과세를 피합니다</b> — 같은 날 같은 셀러에서 여러 건을 사면 합산될 수 있습니다. <a href="../calculator/" style="color:var(--red);font-weight:700;">관부가세 계산기</a>로 결제 전에 확인하세요.</li>
      <li><b>배송 마감을 역산합니다</b> — 세일 기간에는 배송이 2주 이상 걸릴 수 있습니다. 선물이나 급한 제품은 미리 주문하세요. 설 전에 받으려면 언제 주문해야 하는지는 <a href="../guide/chinese-new-year-2027/" style="color:var(--red);font-weight:700;">2027 중국 춘절 직구 가이드</a>에서 확인하세요.</li>
    </ol>
    <div class="tool-grid" style="margin-top:14px;">
      <a class="link-card" href="../guide/chinese-new-year-2027/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v3M12 18v3M3 12h3M18 12h3"/><circle cx="12" cy="12" r="5"/></svg></span>
        <span class="link-txt"><b>2027 중국 춘절 직구 가이드</b><small>공식 연휴 2/5~13·주문 마감·배송 지연 대처</small></span>
        <span class="link-go">읽기</span>
      </a>
      <a class="link-card" href="../charger-match/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3v4M15 3v4"/><rect x="5" y="7" width="14" height="9" rx="2.5"/><path d="M12 16v5"/></svg></span>
        <span class="link-txt"><b>충전기·케이블 W 조합기</b><small>세일 때 충전기 뭘 사야 할지</small></span>
        <span class="link-go">계산</span>
      </a>
      <a class="link-card" href="../magazine/december-aliexpress-sale-strategy/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2.8h9L19 7v14.2H6z"/><path d="M9 11h7M9 15h5"/></svg></span>
        <span class="link-txt"><b>12월 알리 세일 전략</b><small>메리 윈터·브랜드 데이·페이데이</small></span>
        <span class="link-go">읽기</span>
      </a>
      <a class="link-card" href="../guide/coupon-refund-tips/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8.5V6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v2.5a2.5 2.5 0 0 0 0 5V17a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-3.5a2.5 2.5 0 0 0 0-5Z"/><path d="M12 6v12"/></svg></span>
        <span class="link-txt"><b>할인코드 중복·환불 가이드</b><small>코드가 안 붙을 때 확인법</small></span>
        <span class="link-go">읽기</span>
      </a>
      <a class="link-card" href="../temu-deals/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8.5V6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v2.5a2.5 2.5 0 0 0 0 5V17a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-3.5a2.5 2.5 0 0 0 0-5Z"/><path d="M12 6v12"/></svg></span>
        <span class="link-txt"><b>테무 할인·혜택 총정리</b><small>추천 코드 acd847434·무료배송 13,000원·알리 vs 테무 60종</small></span>
        <span class="link-go">보기</span>
      </a>
      <a class="link-card" href="../drops/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19h16M6 15l4-5 3 3 5-7"/></svg></span>
        <span class="link-txt"><b>실측 가격 단계 · 하락 목록</b><small>세일 전 가격이 지금 싼 편인지 확인</small></span>
        <span class="link-go">보기</span>
      </a>
      <a class="link-card" href="../">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16M4 12h16M4 17h10"/></svg></span>
        <span class="link-txt"><b>제품 {COUNT}개 전체 보기</b><small>세일 중인 제품 가격·할인코드 확인</small></span>
        <span class="link-go">보기</span>
      </a>
    </div>
  </section>

  <section class="doc-card" id="changelog" aria-labelledby="log-title">
    <div class="res-head">
      <h2 class="doc-h2" id="log-title" style="margin:0;">최근 확정·변경 로그</h2>
      <span class="badge badge-info">갱신 <time datetime="{esc(log_updated)}">{esc(log_updated)}</time></span>
    </div>
    <p class="doc-sub" style="margin-top:8px;">세일 일정이 확정되거나 내용이 바뀌면 이 타임라인에 1줄씩 쌓입니다. 사이트의 새 소식도 함께 남깁니다.</p>
    <ol class="sd-log" data-sd-changelog>
        {log_html}
    </ol>
    <p class="table-note">새 확정·변경 소식은 매일 운영 루틴에서 이 타임라인 맨 위에 추가합니다.</p>
  </section>

  <section class="doc-card" id="faq" aria-labelledby="faq-title">
    <h2 class="doc-h2" id="faq-title">자주 묻는 질문</h2>
    <div class="faq">
{faq_html}
    </div>
  </section>

{share_foot}

{foot_block("salecalendar")}
"""

    script_js = r"""
<script>
(function () {
  'use strict';
  var CODES = __CODES__;
  var ALL_CODES = __ALL_CODES__;
  var CODES_UPDATED = __CODES_UPDATED__;
  var EVENTS = __EVENTS__;
  var ICS_URL = __ICS_URL__;
  var DAY = 86400000;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function kstToday() { return new Date(Date.now() + 9 * 3600000).toISOString().slice(0, 10); }
  function addDays(iso, n) {
    var d = new Date(iso + 'T00:00:00Z');
    d.setUTCDate(d.getUTCDate() + n);
    return d.toISOString().slice(0, 10);
  }
  function daysBetween(a, b) {
    return Math.round((Date.parse(b + 'T00:00:00Z') - Date.parse(a + 'T00:00:00Z')) / DAY);
  }
  function ddayText(e, today) {
    var n = daysBetween(today, e.start);
    return n <= 0 ? 'D-day' : ('D-' + n);
  }
  function weekEnd(today) {
    var wd = new Date(today + 'T00:00:00Z').getUTCDay();
    var add = (7 - wd) % 7;
    return addDays(today, add);
  }
  function escHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function kindBadge(kind) {
    return kind === 'confirmed'
      ? '<span class="sd-badge sd-badge--confirmed">확정</span>'
      : '<span class="sd-badge sd-badge--expected">예상</span>';
  }
  function leftText(ms) {
    var t = Math.max(0, Math.floor(ms / 1000));
    var d = Math.floor(t / 86400), h = Math.floor((t % 86400) / 3600), m = Math.floor((t % 3600) / 60), s = t % 60;
    var out = [];
    if (d > 0) out.push(d + '일');
    out.push(pad(h) + '시간', pad(m) + '분', pad(s) + '초');
    return out.join(' ');
  }

  function stateFor(today) {
    var active = [], soon = [], closing = [], upcoming = [];
    var limit30 = addDays(today, 30);
    var wend = weekEnd(today);
    for (var i = 0; i < EVENTS.length; i++) {
      var e = EVENTS[i];
      if (e.end < today) continue;
      if (e.start <= today) {
        active.push(e);
      } else {
        upcoming.push(e);
        if (e.start <= limit30) soon.push(e);
      }
      if (e.end >= today && e.end <= wend) closing.push(e);
    }
    active.sort(function (a, b) {
      if (a.end !== b.end) return a.end < b.end ? -1 : 1;
      return (a.kind === 'confirmed' ? 0 : 1) - (b.kind === 'confirmed' ? 0 : 1);
    });
    closing.sort(function (a, b) {
      if (a.end !== b.end) return a.end < b.end ? -1 : 1;
      return (a.kind === 'confirmed' ? 0 : 1) - (b.kind === 'confirmed' ? 0 : 1);
    });
    return { active: active, soon: soon, closing: closing, upcoming: upcoming };
  }

  var lastActiveKey = '', lastUpcomingKey = '';

  function renderActive(st, today) {
    var box = $('[data-sd-active]');
    if (!box) return;
    var key = today + '|' + st.active.map(function (e) { return e.id; }).join(',');
    if (key !== lastActiveKey) {
      lastActiveKey = key;
      var html = '';
      for (var i = 0; i < st.active.length; i++) {
        var e = st.active[i];
        html += '<div class="sd-active-item' + (e.kind === 'confirmed' ? '' : ' is-expected') + '" data-sd-item="' + escHtml(e.id) + '">' +
          '<div class="sd-active-head">' + kindBadge(e.kind) + '<h3 class="sd-now-name">' + escHtml(e.name) + '</h3></div>' +
          '<p class="sd-now-period">' + escHtml(e.period) + '</p>' +
          '<p class="sd-left" data-sd-left="' + escHtml(e.id) + '">마감까지 남은 시간 계산 중…</p>' +
          '<p class="sd-basis"><b>근거</b> ' + escHtml(e.basis) + (e.detail ? ' · ' + escHtml(e.detail) : '') + '</p>' +
          '</div>';
      }
      box.innerHTML = html;
      var empty = $('[data-sd-active-empty]');
      if (empty) empty.hidden = st.active.length !== 0;
    }
    for (var j = 0; j < st.active.length; j++) {
      var it = st.active[j];
      var el = $('[data-sd-left="' + it.id + '"]');
      if (el) el.innerHTML = '마감까지 <b>' + leftText(Date.parse(it.end + 'T23:59:59+09:00') - Date.now()) + '</b> 남음';
    }
    var flag = $('[data-sd-flag]');
    if (flag) {
      if (st.active.length) {
        var hasConf = false;
        for (var k = 0; k < st.active.length; k++) if (st.active[k].kind === 'confirmed') hasConf = true;
        flag.textContent = (hasConf ? '확정' : '예상') + ' · 진행 중';
        flag.className = 'sd-flag' + (hasConf ? ' sd-flag--ok' : '');
      } else {
        flag.textContent = '진행 중인 세일 없음';
        flag.className = 'sd-flag sd-flag--off';
      }
    }
  }

  function renderSummary(st, today) {
    var a = $('[data-sd-sum-active]'), asub = $('[data-sd-sum-active-sub]');
    if (a) a.textContent = st.active.length + '건';
    if (asub) {
      asub.textContent = st.active.length ? st.active.map(function (e) { return e.tag || e.name; }).join(' · ') : '진행 중인 세일 없음';
    }
    var s = $('[data-sd-sum-soon]'), ssub = $('[data-sd-sum-soon-sub]');
    if (s) s.textContent = st.soon.length + '건';
    if (ssub) {
      ssub.textContent = st.soon.length
        ? (st.soon[0].name + ' ' + ddayText(st.soon[0], today) + (st.soon.length > 1 ? ' 외 ' + (st.soon.length - 1) + '건' : ''))
        : '30일 내 시작 일정 없음';
    }
    var c = $('[data-sd-sum-closing]'), csub = $('[data-sd-sum-closing-sub]');
    if (c) c.textContent = st.closing.length + '건';
    if (csub) {
      if (!st.closing.length) {
        csub.textContent = '이번 주 마감 일정 없음';
      } else {
        var e0 = st.closing[0];
        var dl = daysBetween(today, e0.end);
        csub.textContent = e0.name + ' ' + (dl <= 0 ? '오늘 마감' : 'D-' + dl) + (st.closing.length > 1 ? ' 외 ' + (st.closing.length - 1) + '건' : '');
      }
    }
  }

  function renderNext(st, today) {
    var nl = $('[data-sd-next-label]'), nd = $('[data-sd-dday-num]'), nb = $('[data-sd-next-badge]'),
      ns = $('[data-sd-next-sub]'), nbas = $('[data-sd-next-basis]');
    if (st.upcoming.length) {
      var e = st.upcoming[0];
      if (nl) nl.textContent = '다음 세일 · ' + e.name;
      if (nd) nd.textContent = ddayText(e, today);
      if (nb) {
        nb.hidden = false;
        nb.textContent = e.kind === 'confirmed' ? '확정' : '예상';
        nb.className = 'sd-badge ' + (e.kind === 'confirmed' ? 'sd-badge--confirmed' : 'sd-badge--expected');
      }
      if (ns) ns.textContent = e.period;
      if (nbas) nbas.textContent = '근거 · ' + e.basis;
    } else {
      if (nl) nl.textContent = '다음 세일 일정 준비 중';
      if (nd) nd.textContent = '—';
      if (nb) nb.hidden = true;
      if (ns) ns.textContent = '새 세일 일정은 유튜브·블로그에서 가장 먼저 공개됩니다.';
      if (nbas) nbas.textContent = '';
    }
  }

  function renderUpcoming(st, today) {
    var box = $('[data-sd-upcoming]');
    if (!box) return;
    var list = st.upcoming.slice(0, 8);
    var key = today + '|' + list.map(function (e) { return e.id; }).join(',');
    if (key === lastUpcomingKey) return;
    lastUpcomingKey = key;
    var html = '';
    for (var i = 0; i < list.length; i++) {
      var e = list[i];
      html += '<li class="sd-up-item' + (i === 0 ? ' is-next' : '') + '" data-sd-id="' + escHtml(e.id) + '">' +
        '<span class="sd-dday-chip">' + ddayText(e, today) + '</span>' +
        '<div class="sd-up-body"><div class="sd-up-head"><b>' + escHtml(e.name) + '</b>' + kindBadge(e.kind) + '</div>' +
        '<div class="sd-up-when"><time datetime="' + escHtml(e.start) + '">' + escHtml(e.period) + '</time></div>' +
        '<p class="sd-up-basis">근거 · ' + escHtml(e.basis) + '</p></div></li>';
    }
    box.innerHTML = html || '<li class="sd-up-empty">예정된 세일 일정이 없습니다.</li>';
  }

  function renderMonths(st, today) {
    var months = $$('.sd-month');
    var on = {};
    for (var i = 0; i < st.active.length; i++) on[parseInt(st.active[i].start.slice(5, 7), 10)] = true;
    if (!st.active.length && st.upcoming.length) on[parseInt(st.upcoming[0].start.slice(5, 7), 10)] = true;
    for (var j = 0; j < months.length; j++) months[j].classList.toggle('is-now', !!on[j + 1]);
  }

  function tick() {
    var today = kstToday();
    var st = stateFor(today);
    $$('[data-sd-today]').forEach(function (el) { el.textContent = today; el.setAttribute('datetime', today); });
    renderActive(st, today);
    renderSummary(st, today);
    renderNext(st, today);
    renderUpcoming(st, today);
    renderMonths(st, today);
  }

  function activeCodes() {
    var t = kstToday();
    return (ALL_CODES || []).filter(function (c) { return (!c.from || c.from <= t) && (!c.until || c.until >= t); });
  }

  function renderCodes() {
    var box = $('[data-sd-codes]'); if (!box) return;
    var empty = $('[data-sd-codes-empty]');
    var cnt = $('[data-sd-code-count]');
    var upd = $('[data-sd-codes-updated]');
    var list = activeCodes();
    if (upd) upd.textContent = CODES_UPDATED || '';
    if (cnt) cnt.textContent = '(' + list.length + '종)';
    box.innerHTML = '';
    list.forEach(function (c) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'coupon-chip';
      b.setAttribute('data-copy', c.code || '');
      b.setAttribute('data-placement', 'salecalendar_coupon');
      var code = document.createElement('code'); code.textContent = c.code || '';
      b.appendChild(code);
      b.appendChild(document.createTextNode(' · ' + (c.label || c.benefit || '') + ' '));
      var sp = document.createElement('span'); sp.textContent = '복사';
      b.appendChild(sp);
      box.appendChild(b);
    });
    if (empty) empty.hidden = list.length !== 0;
  }

  function refreshCodes() {
    if (!window.fetch) return;
    fetch('../data/codes.json', { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (d && Array.isArray(d.codes)) {
          ALL_CODES = d.codes;
          CODES_UPDATED = d.updated || CODES_UPDATED;
          renderCodes();
          tick();
        }
      })
      .catch(function () {});
  }

  function showToast(msg) {
    if (window.JGShare && JGShare.toast) return JGShare.toast(msg);
    if (typeof window.toast === 'function') return window.toast(msg);
  }
  function copyShare(text) {
    if (window.JGShare && JGShare.copyText) return JGShare.copyText(text);
    if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(text);
    return Promise.resolve(false);
  }
  function pageUrl() { return 'https://jikguguide.com/salecalendar/'; }
  function trackShare(method, extra) {
    var d = { type: 'tool', id: 'salecalendar', title: '알리익스프레스 세일 달력', url: pageUrl() };
    var ex = { placement: 'salecalendar_result', result_type: 'sale_calendar' };
    if (extra) for (var k in extra) if (Object.prototype.hasOwnProperty.call(extra, k)) ex[k] = extra[k];
    if (window.JGShare && JGShare.track) return JGShare.track(method, d, ex);
    if (typeof gtag === 'function') gtag('event', 'share_click', { method: method, content_type: 'tool', item_id: 'salecalendar', item_name: d.title, placement: 'salecalendar_result', link_url: d.url });
  }
  function buildText() {
    var today = kstToday(), st = stateFor(today);
    var lines = ['[직구가이드 알리익스프레스 세일 달력]'];
    if (st.active.length) {
      st.active.forEach(function (e) {
        lines.push((e.kind === 'confirmed' ? '[확정] ' : '[예상] ') + e.name + ' (' + e.period + ')');
      });
    } else {
      lines.push('지금 진행 중인 세일 없음');
    }
    if (st.upcoming.length) {
      var n = st.upcoming[0];
      lines.push('다음 세일: ' + (n.kind === 'confirmed' ? '[확정] ' : '[예상] ') + n.name + ' (' + n.period + ') · ' + ddayText(n, today));
    }
    var list = activeCodes();
    if (list.length) {
      lines.push('지금 쓸 수 있는 할인코드:');
      list.forEach(function (c) { lines.push('- ' + c.code + ' — ' + (c.label || c.benefit || '') + (c.until ? ' (~' + c.until + ')' : '')); });
    }
    lines.push('캘린더 구독: ' + ICS_URL);
    lines.push('👉 ' + pageUrl());
    return lines.join('\n');
  }

  var btnNow = document.getElementById('btn-copy-now');
  if (btnNow) btnNow.addEventListener('click', function () {
    copyShare(buildText()).then(function (ok) {
      if (!ok) { showToast('자동 복사가 막혔어요. 화면의 내용을 길게 눌러 복사해 주세요'); return; }
      showToast('진행 중인 세일·할인코드가 복사됐어요! 카톡·단톡방에 붙여넣기 하세요');
      trackShare('copy_result');
    });
  });
  var btnUrl = document.getElementById('btn-copy-url');
  if (btnUrl) btnUrl.addEventListener('click', function () {
    copyShare(pageUrl()).then(function (ok) {
      if (!ok) { showToast('주소창의 링크를 직접 복사해 주세요'); return; }
      showToast('세일 달력 링크가 복사됐어요! 즐겨찾기에 저장해 두세요');
      trackShare('copy_link');
    });
  });
  var btnIcs = document.getElementById('btn-copy-ics');
  if (btnIcs) btnIcs.addEventListener('click', function () {
    copyShare(ICS_URL).then(function (ok) {
      if (!ok) { showToast('구독 주소를 길게 눌러 복사해 주세요: ' + ICS_URL); return; }
      showToast('구독 URL이 복사됐어요! Google 캘린더 "URL로 추가" 또는 아이폰 캘린더에 붙여넣기 하세요');
      trackShare('copy_subscribe');
    });
  });

  renderCodes();
  tick();
  setInterval(tick, 1000);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) tick(); });
  refreshCodes();
})();
</script>
</body>
</html>
"""

    # JS가 읽는 일정 데이터 — 페이지·.ics 와 같은 단일 소스(sale_calendar_data)
    js_events = [
        {k: e[k] for k in ("id", "name", "tag", "kind", "period", "start", "end", "basis", "detail")}
        for e in all_events
    ]
    script_js = (
        script_js.replace("__CODES__", json.dumps(active_codes, ensure_ascii=False))
        .replace("__ALL_CODES__", json.dumps(codes, ensure_ascii=False))
        .replace("__CODES_UPDATED__", json.dumps(codes_updated, ensure_ascii=False))
        .replace("__EVENTS__", json.dumps(js_events, ensure_ascii=False))
        .replace("__ICS_URL__", json.dumps(sd.ICS_URL, ensure_ascii=False))
    )

    out = ROOT / "salecalendar" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body + script_js, encoding="utf-8")


# ============================================================================
# 2. /charger-match/ — 충전기·케이블·무선충전·보조배터리·차량용 W수 조합기
#    2026-12-25 확장: 풀 22개 → 49개(5개 카테고리) · #338 멀티탭 오분류 수정 ·
#    추가 장비 추천(무선충전/보조배터리/차량용) · 전체 충전 카탈로그(탭·필터)
# ============================================================================

DEVICES = [
    {"id": "phone", "name": "스마트폰", "watt": 25, "note": "USB-C PD·PPS 고속충전 기준"},
    {"id": "tablet", "name": "태블릿", "watt": 30, "note": "대형 태블릿 기준"},
    {"id": "switch", "name": "닌텐도 스위치", "watt": 39, "note": "독 모드 충전 기준(15V×2.6A)"},
    {"id": "earbuds", "name": "무선 이어폰·워치", "watt": 5, "note": "소형 충전"},
    {"id": "laptop65", "name": "노트북 65W", "watt": 65, "note": "45~65W급 노트북"},
    {"id": "laptop100", "name": "게이밍·고성능 노트북 100W", "watt": 100, "note": "100W PD 노트북"},
    {"id": "laptop140", "name": "크리에이터 노트북 140W+ (PD 3.1)", "watt": 140, "note": "PD 3.1 EPR 필요"},
]

# 충전 풀 5개 카테고리 (2026-12-25 확장)
KINDS = [
    ("charger", "GaN 충전기"),
    ("cable", "케이블"),
    ("wireless", "무선충전"),
    ("powerbank", "보조배터리"),
    ("carcharger", "차량용"),
]
KIND_LABEL = dict(KINDS)

# 풀에 넣는 제품 번호 → 카테고리. 제품명 문자열 classify 대신 번호로 못 박는다.
# - 기존 풀 22개 중 #338(오리코 케이블랩 65W GaN 여행용 멀티탭)은 콘센트 멀티탭인데
#   이름에 '케이블'이 있어 65W 케이블로 잘못 분류되던 버그 → 풀에서 제외한다.
# - 보유 제품(무선충전 #210·#213·#322, 고출력 보조배터리 #320·#200·#86, 차량용 #186·#230)과
#   신규 20종(#383~#402)을 함께 쓴다.
POOL_KIND: dict[int, str] = {}
for _n in (21, 64, 66, 69, 109, 146, 182, 187, 190, 221, 224, 251, 279, 280, 281, 282, 283, 284, 321,
           383, 384, 385, 386, 387, 388, 389, 390, 391):
    POOL_KIND[_n] = "charger"
for _n in (179, 261, 392, 393, 394, 395, 396):
    POOL_KIND[_n] = "cable"
for _n in (397, 398, 210, 213, 322):
    POOL_KIND[_n] = "wireless"
for _n in (399, 400, 320, 200, 86):
    POOL_KIND[_n] = "powerbank"
for _n in (401, 402, 186, 230):
    POOL_KIND[_n] = "carcharger"

# 제품명에 W·포트 수가 없는 제품의 확인된 사양 힌트
# (기존: 매거진·비교표 / 2026-12-25 신규 20종: work/charger-expand-20261225/verified_chargers.json 실측)
CHARGER_HINTS = {
    64: {"watt": 260, "ports": 4},    # 매거진 GaN·PD 3.1 가이드: 260W·릴 케이블 4개 내장
    69: {"ports": 6},                 # 제품명 GaN 6in1
    109: {"ports": 7},                # 100W 이상 GaN 충전기 비교표: 7in1
    146: {"ports": 6},                # 100W 이상 GaN 충전기 비교표: 6in1
    182: {"ports": 8},                # 100W 이상 GaN 충전기 비교표: 8포트
    221: {"ports": 6},                # 제품명 100W 6포트
    251: {"ports": 12},               # 제품명 1200W 12포트
    # 2026-12-25 신규 20종 — 실측 확인
    383: {"watt": 30, "ports": 1},    # 투키 GaN 30W KR (1C)
    384: {"watt": 45, "ports": 1},    # 베이스어스 45W (1C)
    385: {"watt": 45, "ports": 1},    # 유그린 45W X524 (USB-C 1)
    386: {"watt": 67, "ports": 4},    # 투키 67W 3C1A
    387: {"watt": 67, "ports": 3},    # 투키 67W 2C1A
    388: {"watt": 67, "ports": 3},    # 베이스어스 67W 1C + 내장 케이블 2
    389: {"watt": 140},               # 베이스어스 140W (멀티포트)
    390: {"watt": 140, "ports": 5},   # 투키 140W 5in1
    391: {"watt": 240, "ports": 6},   # 아소메텍 240W 6in1 (4C2A · 단일 포트 최대 140W)
    392: {"watt": 100},               # 유그린 100W 5A E-Marker
    393: {"watt": 240},               # 투키 240W 디스플레이
    394: {"watt": 240},               # beixi 240W 실리콘
    395: {"watt": 240},               # AUFU 240W 마그네틱
    396: {"watt": 100},               # 에사거 ㄱ자형 100W
    397: {"watt": 25, "ports": 3},    # 에사거 Qi2.2 25W 3in1
    398: {"watt": 15, "ports": 3},    # MagSafe 3in1 (15W급 · Qi2 미표기)
    399: {"watt": 140},               # 무브스피드 M25Pro 140W
    400: {"watt": 140},               # 유그린 165W (단일 포트 140W · 총출력 165W)
    401: {"watt": 165, "ports": 3},   # 벤션 165W 3포트
    402: {"watt": 100, "ports": 4},   # 베이스어스 4포트 (100W 옵션 기준 · 30~240W 옵션)
    # 보유 제품 추가
    213: {"watt": 25},                # 유그린 Qi2.2 25W 무선 충전기
    322: {"watt": 25},                # 유그린 Qi2.2 25W 차량용 무선충전 거치대
    320: {"watt": 140},               # 유그린 140W 25000mAh 보조배터리
    200: {"watt": 165},               # 벤션 165W 보조배터리
    86: {"watt": 300},                # 앤커 프라임 300W 보조배터리
    186: {"watt": 120},               # 베이스어스 120W 차량용 충전기
    230: {"watt": 100},               # 투키 100W 차량용 충전기
}

# 플러그 옵션 · KC 인증 — 2026-12-25 실측(product_overrides·product_notes) 근거가 있는 값만 적는다.
# 비어 있으면 '미확인'으로 두고 KR 플러그 필터에서 빼는 것이 안전하다.
PLUG_BY_N = {
    64: "KR/EU/US", 66: "EU", 69: "EU", 109: "US", 146: "EU/US/UK", 182: "EU", 187: "EU",
    221: "EU/US/UK/BR", 279: "KR", 321: "KR/US",
    383: "KR", 384: "EU", 385: "EU/US/UK", 386: "KR", 387: "KR/EU/US", 388: "EU",
    389: "EU/US", 390: "KR", 391: "KR/EU/US/UK/AU",
}
KC_BY_N = {279: "KC 인증", 321: "KC R-R-ugL-X757", 387: "KC HU101170-24015"}

STANDARD_CLASSES = [30, 45, 65, 100, 140, 240, 380, 550, 1200]


def _watt_of(p: dict) -> int | None:
    m = re.search(r"(\d{2,4})\s*W", p.get("name", ""))
    if m:
        return int(m.group(1))
    hint = CHARGER_HINTS.get(p["n"]) or {}
    return hint.get("watt")


def _ports_of(p: dict) -> int | None:
    name = p.get("name", "")
    m = re.search(r"(\d+)\s*포트", name) or re.search(r"(\d+)\s*in1", name, re.I)
    if m:
        return int(m.group(1))
    hint = CHARGER_HINTS.get(p["n"]) or {}
    return hint.get("ports")


def _rating(p: dict) -> float:
    try:
        return float(p.get("rating") or 0)
    except (TypeError, ValueError):
        return 0.0


def _cable_desc(name: str) -> str:
    for kw, lab in (("디스플레이", "디스플레이"), ("실리콘", "실리콘"), ("마그네틱", "마그네틱"),
                    ("ㄱ자형", "ㄱ자형"), ("수납형", "수납형"), ("E-Marker", "E-Marker")):
        if kw in name:
            return lab
    return ""


def _wireless_blurb(name: str, watt: int | None) -> str:
    bits = []
    if "Qi2.2" in name:
        bits.append("Qi2.2 25W")
    elif "Qi2" in name:
        bits.append("Qi2")
    elif "MagSafe" in name:
        bits.append("MagSafe 15W급 · Qi2 미표기")
    elif watt:
        bits.append(f"{watt}W 무선")
    if "차량용" in name:
        bits.append("차량용 거치대")
    elif "3in1" in name:
        bits.append("3in1 스탠드")
    elif "접이식" in name:
        bits.append("접이식 무선")
    return " · ".join(bits) or "무선충전"


def _pool_blurb(kind: str, p: dict, watt: int | None, ports: int | None, plug: str) -> str:
    name = p.get("name", "")
    if kind == "charger":
        bits = [f"{watt}W"] if watt else []
        if ports:
            bits.append(f"{ports}포트")
        if "KR" in plug.split("/"):
            bits.append("KR 플러그")
        elif plug:
            bits.append(f"{plug} 플러그")
        return " · ".join(bits)
    if kind == "cable":
        base = f"{watt}W" if watt else "허용 W 미표기"
        d = _cable_desc(name)
        return f"{base} · {d}" if d else base
    if kind == "wireless":
        return _wireless_blurb(name, watt)
    if kind == "powerbank":
        m = re.search(r"(\d+)mAh", name)
        bits = [f"{watt}W"] if watt else []
        if m:
            bits.append(f"{m.group(1)}mAh")
        return " · ".join(bits) or "보조배터리"
    # carcharger
    bits = [f"{watt}W"] if watt else []
    if ports:
        bits.append(f"{ports}포트")
    return " · ".join(bits) or "차량용 충전기"


def charger_pool() -> list[dict]:
    """products.json 에서 충전 풀(5개 카테고리)을 만든다(가격·이름 모두 데이터에서)."""
    pool = []
    for p in PRODUCTS:
        n = p["n"]
        kind = POOL_KIND.get(n)
        if not kind:
            continue
        watt = _watt_of(p)
        ports = _ports_of(p)
        plug = PLUG_BY_N.get(n, "")
        kc = KC_BY_N.get(n, "")
        pool.append({
            "n": n,
            "id": p["id"],
            "name": p["name"],
            "nameEn": p.get("nameEn", ""),
            "catLabel": KIND_LABEL.get(kind, ""),
            "kind": kind,
            "kindLabel": KIND_LABEL.get(kind, ""),
            "feature": p.get("feature", ""),
            "sale": p.get("sale", ""),
            "krw": p.get("krw"),
            "url": p.get("url", ""),
            "img": p.get("img", ""),
            "alt": alt_text.product_card_alt(p),
            "badge": verification_badge(p),
            "rating": p.get("rating"),
            "orders": p.get("orders", ""),
            "reviews": p.get("reviews", ""),
            "priceCheckedAt": p.get("priceCheckedAt") or PRICE_CHECKED,
            "watt": watt,
            "ports": ports,
            "plug": plug,
            "kr": ("KR" in plug.split("/")) if plug else False,
            "kc": kc,
            "blurb": _pool_blurb(kind, p, watt, ports, plug),
        })
    order = {k: i for i, (k, _) in enumerate(KINDS)}
    pool.sort(key=lambda x: (order.get(x["kind"], 9), x["watt"] or 0, -_rating(x), x["n"]))
    return pool


def cable_class(watt: int) -> dict:
    if watt <= 60:
        return {"label": "3A 케이블 (60W)", "short": "60W · 3A", "need": 60}
    if watt <= 100:
        return {"label": "100W 5A E-Marker", "short": "100W · 5A E-Marker", "need": 100}
    return {"label": "240W EPR (5A)", "short": "240W · 5A EPR", "need": 240}


def _card_html(p: dict, note: str, up: str = "../") -> str:
    img = thumbs.thumb_path(p['img'], up) if p.get("img") else f"{up}assets/logo.png"
    if p.get("krw"):
        price = f"약 {int(p['krw']):,}원"
    else:
        price = esc(p.get("sale") or "가격 확인")
    usd = f'<span class="pick-usd">{esc(p["sale"])}</span>' if str(p.get("sale", "")).startswith("$") else ""
    return (
        f'<article class="pick-card reveal is-visible" data-item-id="{esc(p["id"])}" data-item-name="{esc(p["name"])}" '
        f'data-item-category="{esc(p["catLabel"])}" data-item-list-name="charger_match" data-placement="charger_match">\n'
        f'  <a class="pick-img" href="{up}p/{p["n"]}/"><img src="{esc(img)}" alt="{esc(p["alt"])}" width="400" height="400" loading="lazy" decoding="async"></a>\n'
        f'  <div class="pick-body">\n'
        f'    <span class="pick-no">#{esc(p["id"])} · {esc(p["catLabel"])}</span>\n'
        f'    <a class="pick-name" href="{up}p/{p["n"]}/">{esc(p["name"])}</a>\n'
        f'    <p class="pick-note">{esc(note)}</p>\n'
        f'    <p class="pick-price">{price}{usd}<span class="pick-date">가격 확인일 {esc(p["priceCheckedAt"])}</span></p>\n'
        f'    <div class="pick-vb">{p["badge"]}</div>\n'
        f'    <div class="pick-cta">\n'
        f'      <a class="buy" href="{esc(p["url"])}" target="_blank" rel="nofollow sponsored noopener" data-placement="charger_match_cta">알리 현재가 확인</a>\n'
        f'      <a href="{up}p/{p["n"]}/">상세</a>\n'
        f'    </div>\n'
        f'  </div>\n'
        f'</article>'
    )


def _mini_card_html(p: dict, note: str, up: str = "../") -> str:
    img = thumbs.thumb_path(p["img"], up) if p.get("img") else f"{up}assets/logo.png"
    price = f"약 {int(p['krw']):,}원" if p.get("krw") else esc(p.get("sale") or "가격 확인")
    return (
        f'<article class="cm-mini" data-item-id="{esc(p["id"])}" data-item-name="{esc(p["name"])}" '
        f'data-item-category="{esc(p["catLabel"])}" data-item-list-name="charger_match_extra" data-placement="charger_match_extra">\n'
        f'  <a class="cm-mini-img" href="{up}p/{p["n"]}/"><img src="{esc(img)}" alt="{esc(p["alt"])}" width="400" height="400" loading="lazy" decoding="async"></a>\n'
        f'  <div class="cm-mini-body">\n'
        f'    <a class="cm-mini-name" href="{up}p/{p["n"]}/">{esc(p["name"])}</a>\n'
        f'    <p class="cm-mini-note">{esc(note)}</p>\n'
        f'    <p class="cm-mini-price">{price}</p>\n'
        f'    <div class="cm-mini-cta">\n'
        f'      <a class="buy" href="{esc(p["url"])}" target="_blank" rel="nofollow sponsored noopener" data-placement="charger_match_extra_cta">알리 현재가 확인</a>\n'
        f'      <a href="{up}p/{p["n"]}/">상세</a>\n'
        f'    </div>\n'
        f'  </div>\n'
        f'</article>'
    )


def _catalog_card_html(p: dict, up: str = "../") -> str:
    img = thumbs.thumb_path(p["img"], up) if p.get("img") else f"{up}assets/logo.png"
    if p.get("krw"):
        price = f"약 {int(p['krw']):,}원"
    else:
        price = esc(p.get("sale") or "가격 확인")
    usd = f'<span class="pick-usd">{esc(p["sale"])}</span>' if str(p.get("sale", "")).startswith("$") else ""
    bits = []
    if p.get("watt"):
        bits.append(f'<span class="cm-b cm-b--w">{p["watt"]}W</span>')
    if p.get("ports"):
        bits.append(f'<span class="cm-b">{p["ports"]}포트</span>')
    if p.get("kr"):
        bits.append('<span class="cm-b cm-b--kr">KR 플러그</span>')
    elif p.get("plug"):
        bits.append(f'<span class="cm-b cm-b--plug">{esc(p["plug"])} 플러그</span>')
    if p.get("kc"):
        bits.append(f'<span class="cm-b cm-b--kc">{esc(p["kc"])}</span>')
    meta = ""
    if p.get("rating"):
        meta = f'★{float(p["rating"]):.1f}'
        try:
            rv = int(str(p.get("reviews") or "0").replace(",", ""))
            if rv:
                meta += f" · 리뷰 {rv:,}"
        except ValueError:
            pass
        if p.get("orders"):
            meta += f" · {esc(p['orders'])} 판매"
    return (
        f'<article class="cm-item" data-n="{p["n"]}" data-kind="{p["kind"]}" data-kr="{1 if p.get("kr") else 0}" '
        f'data-watt="{p.get("watt") or 0}" data-item-id="{esc(p["id"])}" data-item-name="{esc(p["name"])}" '
        f'data-item-category="{esc(p["catLabel"])}" data-item-list-name="charger_catalog" data-placement="charger_catalog">\n'
        f'  <a class="cm-item-img" href="{up}p/{p["n"]}/"><img src="{esc(img)}" alt="{esc(p["alt"])}" width="400" height="400" loading="lazy" decoding="async"></a>\n'
        f'  <div class="cm-item-body">\n'
        f'    <span class="cm-item-kind">{esc(p["kindLabel"])}</span>\n'
        f'    <a class="cm-item-name" href="{up}p/{p["n"]}/">{esc(p["name"])}</a>\n'
        f'    <div class="cm-item-badges">{"".join(bits)}</div>\n'
        f'    <p class="cm-item-price">{price}{usd}<span class="pick-date">가격 확인일 {esc(p["priceCheckedAt"])}</span></p>\n'
        + (f'    <p class="cm-item-meta">{meta}</p>\n' if meta else '')
        + f'    <div class="cm-item-cta">\n'
        f'      <a class="buy" href="{esc(p["url"])}" target="_blank" rel="nofollow sponsored noopener" data-placement="charger_catalog_cta">알리 현재가 확인</a>\n'
        f'      <a href="{up}p/{p["n"]}/">상세</a>\n'
        f'    </div>\n'
        f'  </div>\n'
        f'</article>'
    )


def _recommend(pool: list[dict], total: int, max_need: int):
    """기기 조합 → 추천 GaN 충전기 4 · 케이블 4 · 추가 장비(무선/보조배터리/차량용) 3씩."""
    chargers = [p for p in pool if p["kind"] == "charger"]
    cables = [p for p in pool if p["kind"] == "cable"]
    cls_need = next((c for c in STANDARD_CLASSES if c >= total), STANDARD_CLASSES[-1])
    ok = [p for p in chargers if (p["watt"] or 0) >= total]
    ok.sort(key=lambda p: (p["watt"], -_rating(p), p.get("krw") or 10**9))
    picked = ok[:4]
    if len(picked) < 4:
        rest = sorted([p for p in chargers if p not in picked],
                      key=lambda p: (-(p["watt"] or 0), -_rating(p)))
        for p in rest:
            if len(picked) >= 4:
                break
            picked.append(p)
    cab_cls = cable_class(max_need)
    cab_ok = [p for p in cables if p.get("watt") and p["watt"] >= cab_cls["need"]]
    cab_ok.sort(key=lambda p: (p["watt"], -_rating(p), p.get("krw") or 10**9))
    cab_picked = cab_ok[:4]
    if len(cab_picked) < 4:
        cab_picked += [p for p in cables if not p.get("watt")][: 4 - len(cab_picked)]

    wireless = sorted([p for p in pool if p["kind"] == "wireless"],
                      key=lambda p: (-_rating(p), p.get("krw") or 10**9))[:3]
    pb = [p for p in pool if p["kind"] == "powerbank" and (p["watt"] or 0) >= max_need]
    if not pb:
        pb = [p for p in pool if p["kind"] == "powerbank"]
    pb.sort(key=lambda p: (p["watt"] or 0, -_rating(p), p.get("krw") or 10**9))
    cc = [p for p in pool if p["kind"] == "carcharger" and (p["watt"] or 0) >= max_need]
    if not cc:
        cc = [p for p in pool if p["kind"] == "carcharger"]
    cc.sort(key=lambda p: (-(p["watt"] or 0), -_rating(p), p.get("krw") or 10**9))

    extras = {
        "wireless": wireless,
        "powerbank": pb[:3],
        "carcharger": cc[:3],
    }
    return picked, cab_picked, extras, {"class": cls_need, "cable": cab_cls}


def _charger_note(p: dict, total: int, max_need: int) -> str:
    bits = [f"총출력 {p['watt']}W"]
    if p.get("ports"):
        bits.append(f"{p['ports']}포트")
    if p["watt"] >= total:
        bits.append(f"필요 합산 {total}W 충족")
    else:
        bits.append(f"필요 합산 {total}W에 부족")
    if p.get("kr"):
        bits.append("KR 플러그")
    elif p.get("plug"):
        bits.append(f"{p['plug']} 플러그(어댑터 확인)")
    if max_need > 100:
        bits.append("PD 3.1 규격 확인")
    return " · ".join(bits)


def _cable_note(p: dict, cab_cls: dict) -> str:
    if p.get("watt"):
        base = f"허용 {p['watt']}W · 필요 {cab_cls['label']} 충족"
    else:
        base = "허용 전류(W) 표기 없음 · 상품 페이지에서 3A/5A 확인"
    d = _cable_desc(p.get("name", ""))
    return f"{base} · {d}" if d else base


def _extra_note(kind: str, p: dict, max_need: int) -> str:
    w = p.get("watt") or 0
    b = p.get("blurb", "")
    if kind in ("powerbank", "carcharger"):
        if w >= max_need:
            b = (b + " · " if b else "") + f"최대 필요 {max_need}W 충족"
        else:
            b = (b + " · " if b else "") + f"최대 필요 {max_need}W보다 낮음"
    return b


def _charger_jsonld(faqs: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebApplication",
                "@id": f"{CHARGER_URL}#app",
                "name": "충전기·케이블 W수 조합기 — GaN·Qi2·보조배터리",
                "url": CHARGER_URL,
                "applicationCategory": "UtilitiesApplication",
                "operatingSystem": "Web",
                "inLanguage": "ko-KR",
                "description": "기기를 1~3개 고르면 필요한 총 출력(W), 권장 단일 포트 출력, 필요한 USB-C 케이블 스펙(60W 3A / 100W 5A E-Marker / 240W 5A EPR)을 계산하고 등록된 GaN 충전기·C-to-C 케이블·Qi2 무선충전·노트북 보조배터리·차량용 충전기를 추천하는 참고용 도구입니다.",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
                "publisher": {"@id": f"{SITE}/#organization"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "직구가이드", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": "충전기·케이블 조합기", "item": CHARGER_URL},
                ],
            },
            {
                "@type": "FAQPage",
                "@id": f"{CHARGER_URL}#faq",
                "mainEntity": [
                    {"@type": "Question", "name": re.sub(r"<[^>]+>", "", q),
                     "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}}
                    for q, a in faqs
                ],
            },
        ],
    }


# 도구 결과 아래 '조건 추천 제품 3개' (2026-12-29 2차 CTR 수술) — 실제 products.json 풀에서만 고른다.
# 판매 불가·이상 10종(price_level.EXCLUDED_FROM_DROPS)은 추천에서 제외한다.
TOOL_REC_EXCLUDED = {142, 221, 223, 233, 268, 272, 277, 289, 304, 327}


def _orders_num(s: object) -> int:
    st = str(s or "").replace(",", "").replace("+", "").strip()
    try:
        return int(float(st))
    except ValueError:
        return 0


def _tool_rec_pool(pool: list[dict]) -> list[dict]:
    return [p for p in pool if p["n"] not in TOOL_REC_EXCLUDED]


def _pick_tool_rec(rec_pool: list[dict], total: int) -> list[dict]:
    """합산 total W 이상을 내는 충전기 3개 — KR 플러그 · 평점 · 최저가 순으로 고르고 모자라면 출력순으로 채운다."""
    chargers = [p for p in rec_pool if p.get("kind") == "charger"]
    adequate = [p for p in chargers if (p.get("watt") or 0) >= total]
    picks: list[dict] = []

    def add(p: dict | None, note: str) -> None:
        if p is None or any(x["n"] == p["n"] for x in picks) or len(picks) >= 3:
            return
        q = dict(p)
        q["_note"] = note
        picks.append(q)

    if adequate:
        kr = sorted([p for p in adequate if p.get("kr")], key=lambda p: p.get("krw") or 10**12)[:1]
        for p in kr:
            add(p, f"KR 플러그 · 필요 {total}W 충족")
        top = sorted(adequate, key=lambda p: (-(p.get("rating") or 0), -_orders_num(p.get("orders"))))[:1]
        for p in top:
            add(p, f"평점 {p.get('rating')} · 필요 {total}W 충족")
        cheap = sorted(adequate, key=lambda p: p.get("krw") or 10**12)[:1]
        for p in cheap:
            add(p, f"가격 우선 · 필요 {total}W 충족")
        rest = sorted(adequate, key=lambda p: ((p.get("watt") or 0), -(p.get("rating") or 0), p.get("krw") or 10**12))
        for p in rest:
            add(p, f"필요 {total}W 충족 · {p.get('watt')}W")
    for p in sorted(chargers, key=lambda p: (-(p.get("watt") or 0), p.get("krw") or 10**12)):
        add(p, f"최대 출력 {p.get('watt')}W")
    return picks


def _tool_rec_card_html(p: dict, note: str, up: str = "../") -> str:
    img = thumbs.thumb_path(p["img"], up) if p.get("img") else f"{up}assets/logo.png"
    price = f"약 {int(p['krw']):,}원" if p.get("krw") else esc(p.get("sale") or "가격 확인")
    usd = f'<span class="pick-usd">{esc(p["sale"])}</span>' if str(p.get("sale", "")).startswith("$") else ""
    return (
        f'<article class="pick-card" data-item-id="{esc(p["id"])}" data-item-name="{esc(p["name"])}" '
        f'data-item-category="{esc(p["catLabel"])}" data-item-list-name="tool_rec" data-placement="tool_rec">'
        f'<a class="pick-img" href="{up}p/{p["n"]}/"><img src="{esc(img)}" alt="{esc(p["alt"])}" width="400" height="400" loading="lazy" decoding="async"></a>'
        f'<div class="pick-body">'
        f'<span class="pick-no">#{esc(p["id"])} · {esc(p["catLabel"])}</span>'
        f'<a class="pick-name" href="{up}p/{p["n"]}/">{esc(p["name"])}</a>'
        f'<p class="pick-note">{esc(note)}</p>'
        f'<p class="pick-price">{price}{usd}<span class="pick-date">가격 확인일 {esc(p["priceCheckedAt"])}</span></p>'
        f'<div class="pick-cta">'
        f'<a class="buy" href="{esc(p["url"])}" target="_blank" rel="nofollow sponsored noopener" data-placement="tool_rec">알리 현재가 확인</a>'
        f'<a href="{up}p/{p["n"]}/">상세</a>'
        f'</div></div></article>'
    )


def build_charger_match() -> None:
    pool = charger_pool()
    default_ports = ["laptop65", "phone", ""]
    dev_map = {d["id"]: d for d in DEVICES}
    needs = [dev_map[i]["watt"] for i in default_ports if i]
    total = sum(needs)
    max_need = max(needs) if needs else 0
    picked, cables, extras, info = _recommend(pool, total, max_need)
    cls_need = info["class"]
    cab_cls = info["cable"]

    port_rows = []
    for idx, pid in enumerate(default_ports):
        if pid:
            d = dev_map[pid]
            c = cable_class(d["watt"])
            port_rows.append(f"<tr><td>포트 {idx + 1}</td><td>{esc(d['name'])}</td><td class=\"num\">{d['watt']}W</td><td>{esc(c['label'])}</td></tr>")
        else:
            port_rows.append(f"<tr><td>포트 {idx + 1}</td><td>선택 안 함</td><td class=\"num\">—</td><td>—</td></tr>")
    port_table = (
        '<div class="table-wrap"><table class="doc-table">'
        '<thead><tr><th>포트</th><th>기기</th><th class="num">필요 출력</th><th>필요한 케이블</th></tr></thead>'
        f'<tbody>{"".join(port_rows)}</tbody></table></div>'
    )

    rec_pool = _tool_rec_pool(pool)
    rec_picks = _pick_tool_rec(rec_pool, total)
    tool_rec_cards = "\n".join(_tool_rec_card_html(p, p.get("_note", "")) for p in rec_picks)
    tool_rec_section = (
        '<section class="doc-card tool-rec" id="tool-rec" aria-labelledby="tool-rec-title">\n'
        '    <h2 class="doc-h2" id="tool-rec-title">이 조건 추천 제품 3개</h2>\n'
        f'    <p class="doc-sub" id="tool-rec-sub">합산 {total}W 이상을 낼 수 있는 확인 가능한 충전기 중 KR 플러그·평점·가격 기준으로 고른 3개입니다.</p>\n'
        '    <div class="pick-grid" id="tool-rec-grid">\n' + tool_rec_cards + '\n    </div>\n'
        '    <p class="table-note">가격은 products.json 실측 참고가이고 카드의 가격 확인일 기준입니다. 충전기 옵션(플러그·출력)에 따라 결제 금액이 달라질 수 있습니다.</p>\n'
        '  </section>\n'
    )

    charger_cards = "\n".join(_card_html(p, _charger_note(p, total, max_need)) for p in picked)
    cable_cards = "\n".join(_card_html(p, _cable_note(p, cab_cls)) for p in cables)
    extra_wireless = "\n".join(_mini_card_html(p, _extra_note("wireless", p, max_need)) for p in extras["wireless"])
    extra_powerbank = "\n".join(_mini_card_html(p, _extra_note("powerbank", p, max_need)) for p in extras["powerbank"])
    extra_carcharger = "\n".join(_mini_card_html(p, _extra_note("carcharger", p, max_need)) for p in extras["carcharger"])

    kind_counts = {k: sum(1 for p in pool if p["kind"] == k) for k, _ in KINDS}
    tab_btns = [f'<button type="button" class="cm-tab is-active" role="tab" aria-selected="true" data-kind="all">전체 <b>{len(pool)}</b></button>']
    for k, lab in KINDS:
        tab_btns.append(
            f'<button type="button" class="cm-tab" role="tab" aria-selected="false" data-kind="{k}">{esc(lab)} <b>{kind_counts.get(k, 0)}</b></button>'
        )
    catalog_tabs = "\n      ".join(tab_btns)
    catalog_cards = "\n".join(_catalog_card_html(p) for p in pool)

    faqs = [
        ("100W 충전기면 100W 노트북을 항상 100W로 충전할 수 있나요?",
         "아닙니다. 멀티포트 충전기는 총출력이 정해져 있어 여러 기기를 동시에 꽂으면 포트별 출력이 나뉩니다. 100W 노트북과 25W 스마트폰을 함께 충전하려면 합산 125W가 필요해 100W 제품에서는 노트북 출력이 65~70W로 떨어질 수 있습니다. 노트북을 항상 최대 속도로 충전하려면 140W 이상 멀티포트나 노트북 전용 포트가 있는 제품을 고르세요."),
        ("USB-C 케이블은 60W·100W·240W를 어떻게 구분하나요?",
         "케이블은 허용 전류와 전압으로 최대 출력이 정해집니다. 3A 케이블은 20V×3A=60W까지, 5A E-Marker 케이블은 20V×5A=100W까지입니다. 140W·240W는 PD 3.1 EPR(48V×5A)까지 지원하는 240W·50V 5A 케이블이 필요하고, 충전기·케이블·기기 세 가지가 모두 EPR을 지원해야 동작합니다."),
        ("닌텐도 스위치는 몇 W 충전기가 필요한가요?",
         "닌텐도 스위치 독 모드 충전은 USB-C PD 15V×2.6A, 약 39W를 요구합니다. 휴대 모드 충전만 한다면 더 낮은 출력으로도 충전되지만, 독을 쓰면서 충전하려면 39W 이상을 한 포트에서 낼 수 있는 PD 충전기를 고르세요. 이 계산기에서는 '닌텐도 스위치'를 선택하면 39W 기준으로 계산합니다."),
        ("고성능 노트북 140W는 어떤 충전기와 케이블이 필요한가요?",
         "140W 노트북은 PD 3.1 EPR(28V)을 쓰므로 140W 이상을 낼 수 있는 충전기와 240W(50V 5A) EPR 케이블이 필요합니다. 100W 케이블로는 100W까지만 충전됩니다. 노트북 어댑터에 적힌 출력(W)을 먼저 확인하고, 충전기·케이블·노트북이 모두 EPR을 지원하는지 보세요."),
        ("Qi2·MagSafe 무선충전 스탠드는 몇 W까지 나오나요?",
         "Qi2는 최대 15W, Qi2.2는 최대 25W(아이폰 25W 무선충전 기준)까지 지원하고, 일반 MagSafe 거치대는 15W급입니다. 무선충전 스탠드에 충전 어댑터가 포함되지 않는 경우가 많아 별도 USB-C 충전기(20W 이상)가 필요합니다. 등록 제품 중 에사거 Qi2.2 25W 3in1은 어댑터가 별도, MagSafe 3in1 스탠드는 Qi2 표기 없이 15W급입니다."),
        ("노트북용 고출력 보조배터리는 몇 W를 골라야 하나요?",
         "노트북 보조배터리는 단일 포트 출력이 노트북 최대 입력(W) 이상이어야 합니다. 65W 노트북은 65W 이상, 100W 노트북은 100W 이상, 140W 노트북(PD 3.1)은 140W 이상이 필요합니다. 이 계산기는 선택한 기기의 가장 큰 W를 기준으로 보조배터리를 추천합니다. 25000mAh(약 90Wh)는 기내 반입이 가능한 용량입니다."),
        ("한국 플러그(KR) 충전기는 어떻게 구분하나요?",
         "알리익스프레스 충전기는 같은 제품이라도 옵션에 EU·US·UK·KR 플러그가 나뉩니다. KR 플러그 옵션이 없으면 변환어댑터가 필요하므로 상품 페이지의 '플러그 유형' 옵션을 먼저 확인하세요. 아래 카탈로그의 'KR 플러그만' 필터는 실측으로 KR 플러그 옵션이 확인된 제품만 보여 줍니다(KC 인증번호가 표시된 제품은 배지로 표시)."),
        ("차량용 165W 충전기는 시거잭에서 정말 165W가 나오나요?",
         "차량 시거잭은 보통 12V×15A=180W 안팎까지 공급되므로 조건이 맞으면 165W 출력이 가능하지만, 실제 출력은 차량 시거잭 퓨즈 용량과 포트 분배에 따라 달라집니다. 표시 가격이 기본 100W 등 낮은 옵션 기준인 경우가 있어 결제 전 옵션을 확인하세요."),
        ("추천 카드의 가격은 실제 결제 금액인가요?",
         "아니요. 직구가이드 제품 데이터(products.json)에 기록된 실측 참고가이고 가격 확인일이 카드에 표시됩니다. 플러그(EU·US·KR)·출력(W) 옵션에 따라 가격이 달라지므로 결제 화면에서 최종 금액을 확인하세요. 추천 카드는 계산 결과에 맞는 등록 제품만 보여 주며, 조건이 부족한 제품은 표시하지 않습니다."),
    ]

    title = "충전기·케이블 W수 조합기 — GaN·Qi2·보조배터리 추천 | 직구가이드"
    desc = "기기 1~3개를 고르면 필요한 충전기 총출력(W)과 케이블 스펙을 계산하고, GaN 충전기·C-to-C 케이블·Qi2 무선충전·노트북 보조배터리·차량용 충전기 49개 중 알맞은 제품을 추천합니다."
    keywords = "USB-C PD 충전기 계산기, 충전기 와트 계산, 노트북 충전기 W, 100W 충전기, 140W 충전기, 240W 케이블, E-Marker 케이블, GaN 충전기 추천, Qi2 무선충전 스탠드, 노트북 보조배터리, 차량용 고속충전기"
    head = head_block(title=title, desc=desc, canonical=CHARGER_URL, keywords=keywords,
                      jsonld=_charger_jsonld(faqs))
    nav = doc_nav("charger-match").replace("%LOGO_ALT%", esc(alt_text.logo_alt("USB-C PD 충전기·케이블 W수 조합기")))
    share_text = "기기만 고르면 필요한 충전기 총출력(W)과 케이블 스펙(60W 3A·100W 5A·240W EPR)을 계산하고 GaN 충전기·케이블·Qi2 무선충전·보조배터리·차량용 충전기까지 추천해 줍니다."
    share_line = "[직구가이드] 충전기·케이블 W수 조합기 — 노트북·스위치·폰에 몇 W 충전기·케이블이 필요한지 1초 계산 👉 https://jikguguide.com/charger-match/"
    share_top = share_band("charger-match", "충전기·케이블 W수 조합기 | 직구가이드", share_text, share_line, CHARGER_URL)
    share_foot = share_band("charger-match", "충전기·케이블 W수 조합기 | 직구가이드", share_text, share_line, CHARGER_URL, foot=True)

    faq_html = "\n".join(
        f'      <details{" open" if i == 0 else ""}>\n        <summary>{esc(q)}</summary>\n        <p class="faq-a">{esc(a)}</p>\n      </details>'
        for i, (q, a) in enumerate(faqs)
    )

    def device_options(selected_id: str) -> str:
        rows = ['          <option value="">선택 안 함</option>']
        for d in DEVICES:
            sel = " selected" if d["id"] == selected_id else ""
            rows.append(f'          <option value="{d["id"]}"{sel}>{esc(d["name"])} — {d["watt"]}W</option>')
        return "\n".join(rows)

    opts1 = device_options(default_ports[0])
    opts2 = device_options(default_ports[1])
    opts3 = device_options(default_ports[2])

    page_css = """<style>
  .cm-ports{display:grid;grid-template-columns:1fr;gap:10px;}
  @media(min-width:680px){.cm-ports{grid-template-columns:repeat(3,minmax(0,1fr));}}
  .cm-port{border:1px solid #e5e7eb;border-radius:12px;padding:10px 12px;background:#f9fafb;}
  .cm-port label{display:block;font-size:12px;font-weight:800;color:#6b7280;margin-bottom:6px;}
  .cm-port select{width:100%;box-sizing:border-box;padding:10px;border:1px solid #d1d5db;border-radius:9px;font-size:13.5px;font-family:inherit;background:#fff;color:#111827;}
  .cm-port select:focus{outline:none;border-color:#E52528;box-shadow:0 0 0 3px rgba(229,37,40,.12);}
  .cm-port .cm-pw{margin:6px 0 0;font-size:12px;font-weight:700;color:#b91c1c;}
  .cm-presets{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px;}
  .cm-preset{border:1px solid #d1d5db;background:#fff;border-radius:999px;padding:6px 11px;font-size:12px;font-weight:700;color:#374151;cursor:pointer;font-family:inherit;}
  .cm-preset:hover{border-color:#E52528;color:#E52528;}
  .cm-spec{display:grid;grid-template-columns:1fr;gap:8px;margin-top:10px;}
  @media(min-width:680px){.cm-spec{grid-template-columns:repeat(3,minmax(0,1fr));}}
  .cm-spec div{border:1px solid #e5e7eb;border-radius:12px;padding:11px 13px;background:#fff;font-size:12px;line-height:1.55;color:#374151;}
  .cm-spec b{display:block;font-size:13px;color:#111827;margin-bottom:3px;}
  .cm-spec .on{border-color:#E52528;background:#fff5f5;}
  .cm-spec .on b{color:#b91c1c;}
  .cm-result-note{margin:4px 0 8px;font-size:13px;line-height:1.6;color:#374151;}
  .cm-warn{margin:8px 0 0;font-size:12px;line-height:1.55;color:#92400e;background:#fffbeb;border:1px solid #fde68a;border-radius:10px;padding:8px 10px;}
  .cm-block-title{font-size:14px;font-weight:800;color:#111827;margin:18px 0 4px;}
  .cm-extra-grid{display:grid;grid-template-columns:1fr;gap:8px;margin-top:6px;}
  @media(min-width:680px){.cm-extra-grid{grid-template-columns:repeat(3,minmax(0,1fr));}}
  .cm-mini{display:flex;gap:10px;border:1px solid #e5e7eb;border-radius:12px;padding:9px;background:#fff;min-width:0;}
  .cm-mini-img{flex:0 0 64px;width:64px;height:64px;border-radius:9px;overflow:hidden;border:1px solid #eef0f3;background:#f9fafb;}
  .cm-mini-img img{width:100%;height:100%;object-fit:cover;display:block;}
  .cm-mini-body{min-width:0;display:flex;flex-direction:column;gap:3px;}
  .cm-mini-name{font-size:13px;font-weight:800;color:#111827;text-decoration:none;line-height:1.35;overflow-wrap:anywhere;}
  .cm-mini-name:hover{color:#b91c1c;}
  .cm-mini-note{margin:0;font-size:11.5px;color:#6b7280;line-height:1.45;}
  .cm-mini-price{margin:0;font-size:12.5px;font-weight:800;color:#111827;}
  .cm-mini-cta{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:2px;font-size:12px;}
  .cm-mini-cta a{color:#374151;}
  .cm-tabs{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 8px;}
  .cm-tab{border:1px solid #d1d5db;background:#fff;border-radius:999px;padding:7px 12px;font-size:12.5px;font-weight:700;color:#374151;cursor:pointer;font-family:inherit;}
  .cm-tab b{font-weight:800;color:#b91c1c;margin-left:2px;}
  .cm-tab.is-active{background:#E52528;border-color:#E52528;color:#fff;}
  .cm-tab.is-active b{color:#fff;}
  .cm-filters{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:10px;}
  .cm-filter{border:1px solid #d1d5db;background:#fff;border-radius:999px;padding:6px 11px;font-size:12px;font-weight:700;color:#374151;cursor:pointer;font-family:inherit;}
  .cm-filter[aria-pressed="true"]{background:#111827;border-color:#111827;color:#fff;}
  .cm-count{font-size:12px;font-weight:700;color:#6b7280;margin-left:auto;}
  .cm-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px;}
  .cm-item{display:flex;flex-direction:column;border:1px solid #e5e7eb;border-radius:12px;overflow:hidden;background:#fff;min-width:0;}
  .cm-item[hidden]{display:none;}
  .cm-item-img{display:flex;align-items:center;justify-content:center;height:150px;padding:8px;box-sizing:border-box;background:#f9fafb;border-bottom:1px solid #f1f3f5;}
  .cm-item-img img{max-width:100%;max-height:100%;width:auto;height:auto;object-fit:contain;display:block;border-radius:6px;}
  .cm-item-body{display:flex;flex-direction:column;gap:5px;padding:10px 11px 11px;min-width:0;}
  .cm-item-kind{font-size:11px;font-weight:800;color:#6b7280;letter-spacing:.02em;}
  .cm-item-name{font-size:13px;font-weight:800;color:#111827;text-decoration:none;line-height:1.4;overflow-wrap:anywhere;}
  .cm-item-name:hover{color:#b91c1c;}
  .cm-item-badges{display:flex;flex-wrap:wrap;gap:4px;}
  .cm-b{display:inline-flex;align-items:center;font-size:11px;font-weight:800;padding:2px 7px;border-radius:999px;border:1px solid #e5e7eb;background:#f3f4f6;color:#374151;white-space:nowrap;}
  .cm-b--w{background:#fff7ed;border-color:#fed7aa;color:#c2410c;}
  .cm-b--kr{background:#ecfdf5;border-color:#a7f3d0;color:#047857;}
  .cm-b--plug{background:#eef2ff;border-color:#c7d2fe;color:#4338ca;}
  .cm-b--kc{background:#fef3c7;border-color:#fde68a;color:#92400e;}
  .cm-item-price{margin:0;font-size:13px;font-weight:800;color:#111827;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px;}
  .cm-item-price .pick-date{font-size:11px;font-weight:600;color:#9ca3af;width:100%;}
  .cm-item-meta{margin:0;font-size:11.5px;color:#6b7280;}
  .cm-item-cta{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:3px;font-size:12px;}
  .cm-item-cta a{color:#374151;}
  .tool-rec .pick-date{display:block;font-size:11px;font-weight:600;color:#9ca3af;margin-top:2px;}
  @media(max-width:420px){.cm-grid{grid-template-columns:1fr;}}
  @media(max-width:480px){.doc-links{max-width:100%;}}
</style>"""

    body = head.replace("%%PAGE_CSS%%", page_css)
    body += f"""
<body>
<a class="skip" href="#match">충전기 조합기로 바로가기</a>

{nav}

<main class="wrap doc-wrap" id="top">
  <nav class="doc-crumb" aria-label="경로">
    <a href="../">홈</a> › <a href="../guide/">직구 도구</a> › <span>충전기·케이블 조합기</span>
  </nav>

  <div class="doc-head">
    <span class="doc-eyebrow"><i></i>CHARGER MATCH</span>
    <h1 class="doc-title">충전기·케이블 W수 조합기</h1>
    <p class="doc-lead">기기를 고르면 <b>필요한 총 출력(W)</b>, <b>권장 단일 포트 출력</b>, <b>필요한 케이블 스펙</b>(60W 3A · 100W 5A E-Marker · 240W 5A EPR)을 계산해 <b>GaN 충전기·C-to-C 케이블</b>을 추천하고, <b>Qi2 무선충전·노트북 보조배터리·차량용 충전기</b>까지 함께 골라 줍니다. 아래 <b>전체 충전 카탈로그({len(pool)}개)</b>에서 카테고리·KR 플러그·100W↑ 필터로 둘러보세요.</p>
  </div>

{share_top}

{save_note()}

  <section class="doc-card" id="match" aria-labelledby="match-title">
    <h2 class="doc-h2" id="match-title">1. 충전할 기기 고르기 (최대 3포트)</h2>
    <div class="cm-ports" id="cm-ports">
      <div class="cm-port">
        <label for="cm-p1">포트 1</label>
        <select id="cm-p1" data-port="0">
{opts1}
        </select>
        <p class="cm-pw" data-pw="0"></p>
      </div>
      <div class="cm-port">
        <label for="cm-p2">포트 2</label>
        <select id="cm-p2" data-port="1">
{opts2}
        </select>
        <p class="cm-pw" data-pw="1"></p>
      </div>
      <div class="cm-port">
        <label for="cm-p3">포트 3</label>
        <select id="cm-p3" data-port="2">
{opts3}
        </select>
        <p class="cm-pw" data-pw="2"></p>
      </div>
    </div>
    <div class="cm-presets" aria-label="빠른 조합">
      <button type="button" class="cm-preset" data-preset="phone,,,">스마트폰만</button>
      <button type="button" class="cm-preset" data-preset="switch,phone,">스위치 독 + 폰</button>
      <button type="button" class="cm-preset" data-preset="laptop65,phone,">노트북 65W + 폰</button>
      <button type="button" class="cm-preset" data-preset="laptop100,tablet,phone">노트북 100W + 태블릿 + 폰</button>
      <button type="button" class="cm-preset" data-preset="laptop140,,">140W 노트북만</button>
    </div>
  </section>

  <section class="doc-card" id="result-card" aria-labelledby="res-title">
    <h2 class="doc-h2" id="res-title" style="margin-bottom:8px;">2. 계산 결과</h2>
    <div class="res-head">
      <span class="badge badge-info" id="cm-badge">{cls_need}W급 이상 권장</span>
      <span class="badge badge-info" id="cm-summary">노트북 65W · 스마트폰</span>
    </div>
    <p class="cm-result-note" id="cm-note">2개 기기 합산 <b>{total}W</b> — 가장 큰 기기는 <b>65W</b>입니다. 충전기는 합산 {total}W 이상, 노트북 포트는 단일 65W 이상을 낼 수 있어야 합니다.</p>
    <ul class="res-list">
      <li class="res-row"><span>필요한 총 출력(합산)</span><b id="cm-total">{total}W</b></li>
      <li class="res-row"><span>권장 단일 포트 출력</span><b id="cm-single">{max_need}W</b></li>
      <li class="res-row"><span>권장 충전기 총출력</span><b id="cm-class">{cls_need}W 이상</b></li>
      <li class="res-row"><span>필요한 케이블 스펙</span><b id="cm-cable">{esc(cab_cls['label'])}</b></li>
      <li class="res-row"><span>필요한 PD 규격</span><b id="cm-pd">{'PD 3.1 EPR (140W 이상)' if max_need > 100 else 'PD 3.0'}</b></li>
    </ul>
    <div class="res-total"><span>권장 충전기 총출력</span><b id="cm-total-big">{cls_need}W 이상</b></div>
    <div class="res-actions">
      <button type="button" class="share-btn share-btn--primary" id="btn-copy-result">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>
        조합 결과 복사
      </button>
      <button type="button" class="share-btn" id="btn-copy-url">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>
        이 조합 링크 복사
      </button>
    </div>
  </section>

  {tool_rec_section}
  <section class="doc-card" aria-labelledby="port-title">
    <h2 class="doc-h2" id="port-title">3. 포트별 필요 출력과 케이블</h2>
    <div id="cm-port-table">{port_table}</div>
    <p class="table-note">케이블은 기기별 최대 입력(W) 기준입니다. 스마트폰·태블릿처럼 60W 이하 기기는 3A 케이블로 충분하지만, 하나의 멀티포트 충전기에서 모든 기기를 충전한다면 가장 높은 스펙의 케이블을 기준으로 준비하세요.</p>
  </section>

  <section class="doc-card" aria-labelledby="spec-title">
    <h2 class="doc-h2" id="spec-title">케이블 스펙 한눈에</h2>
    <div class="cm-spec" id="cm-spec">
      <div data-cable="60"><b>3A 케이블 — 60W</b>20V × 3A. 대부분 충전기에 기본 동봉되는 케이블입니다. 100W 충전기에 꽂으면 60W로 제한됩니다.</div>
      <div data-cable="100"><b>5A E-Marker — 100W</b>20V × 5A. 케이블에 5A·100W 표기가 있고 E-Marker 칩이 들어 있습니다. 65W·100W 노트북 충전에 필요합니다.</div>
      <div data-cable="240"><b>240W EPR — 5A</b>48V × 5A(50V 5A). PD 3.1 EPR 케이블로 140W·240W 노트북 충전에 필요합니다. 충전기·케이블·기기가 모두 EPR을 지원해야 합니다.</div>
    </div>
    <p class="table-note">USB PD 3.0은 최대 20V × 5A = 100W, PD 3.1(EPR)은 28V·36V·48V로 올라가 최대 240W입니다.</p>
  </section>

  <section class="doc-card" aria-labelledby="rec-title">
    <h2 class="doc-h2" id="rec-title">4. 이 조합에 맞는 충전기</h2>
    <p class="doc-sub" id="cm-rec-sub">필요 합산 {total}W 이상을 낼 수 있는 등록 GaN 충전기입니다. 카드의 가격은 products.json 기준 실측 참고가입니다.</p>
    <div class="pick-grid" id="cm-chargers">
{charger_cards}
    </div>
    <p class="cm-warn">멀티포트 충전기는 동시 사용 시 포트별 출력이 나뉩니다. 노트북을 최대 속도로 충전해야 하면 '단일 포트 최대 출력'을 상품 페이지에서 확인하세요. 플러그(EU·US·KR) 옵션과 포함 케이블도 함께 확인하세요.</p>

    <h2 class="doc-h2" id="cable-rec-title" style="margin-top:22px;">5. 필요한 케이블</h2>
    <p class="doc-sub" id="cm-cable-sub">필요 스펙: {esc(cab_cls['label'])}. 등록된 C-to-C 케이블 제품입니다.</p>
    <div class="pick-grid" id="cm-cables">
{cable_cards}
    </div>
    <p class="table-note">케이블 카드의 가격·옵션은 알리 판매 페이지에서 확인하세요. 240W EPR 케이블은 60W·100W 충전에도 함께 쓸 수 있습니다.</p>
  </section>

  <section class="doc-card" aria-labelledby="extra-title">
    <h2 class="doc-h2" id="extra-title">6. 함께 있으면 좋은 추가 장비 <small style="font-weight:600;color:#6b7280;font-size:12px;">(선택)</small></h2>
    <p class="doc-sub">위 조합에 더해 무선충전 스탠드·노트북 보조배터리·차량용 충전기를 함께 추천합니다. 기기를 바꾸면 추천도 함께 바뀝니다.</p>

    <h3 class="cm-block-title">Qi2 · MagSafe 무선충전 스탠드</h3>
    <div class="cm-extra-grid" id="cm-extra-wireless">
{extra_wireless}
    </div>

    <h3 class="cm-block-title">노트북용 고출력 보조배터리</h3>
    <div class="cm-extra-grid" id="cm-extra-powerbank">
{extra_powerbank}
    </div>

    <h3 class="cm-block-title">차량용 고출력 충전기</h3>
    <div class="cm-extra-grid" id="cm-extra-carcharger">
{extra_carcharger}
    </div>
    <p class="table-note">추가 장비는 선택 품목입니다. 무선충전 스탠드 중에는 충전 어댑터가 별도인 제품이 있고, 차량용 충전기는 표시가가 기본 100W 옵션 기준인 제품이 있으니 상품 페이지의 옵션을 확인하세요.</p>
  </section>

  <section class="doc-card" id="catalog" aria-labelledby="catalog-title">
    <h2 class="doc-h2" id="catalog-title">7. 전체 충전 카탈로그 ({len(pool)}개)</h2>
    <p class="doc-sub">GaN 충전기 {kind_counts.get('charger', 0)} · 케이블 {kind_counts.get('cable', 0)} · 무선충전 {kind_counts.get('wireless', 0)} · 보조배터리 {kind_counts.get('powerbank', 0)} · 차량용 {kind_counts.get('carcharger', 0)}개 제품의 실측가·평점·플러그/KC 정보입니다. 카드를 누르면 제품 상세(/p/번호/)로 이동합니다.</p>
    <div class="cm-tabs" role="tablist" aria-label="충전 카테고리">
      {catalog_tabs}
    </div>
    <div class="cm-filters" aria-label="카탈로그 필터">
      <button type="button" class="cm-filter" data-filter="kr" aria-pressed="false">KR 플러그만</button>
      <button type="button" class="cm-filter" data-filter="w100" aria-pressed="false">100W↑</button>
      <span class="cm-count" id="cm-catalog-count" aria-live="polite">표시 {len(pool)}개</span>
    </div>
    <div class="cm-grid" id="cm-catalog">
{catalog_cards}
    </div>
    <p class="table-note">멀티탭·도킹 스테이션(예: 오리코 케이블랩 65W GaN 여행용 멀티탭)은 충전기·케이블 추천에서 제외합니다. 'KR 플러그만' 필터는 실측으로 KR 플러그 옵션이 확인된 제품만 보여 주며, KC 인증번호가 확인된 제품은 KC 배지로 표시합니다.</p>
  </section>

  <section class="doc-card" aria-labelledby="faq-title">
    <h2 class="doc-h2" id="faq-title">자주 묻는 질문</h2>
    <div class="faq">
{faq_html}
    </div>
  </section>

  <section class="doc-card">
    <h2 class="doc-h2">함께 보면 좋은 글</h2>
    <div class="tool-grid">
      <a class="link-card" href="../magazine/gan-charger-pd31-guide/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2.8h9L19 7v14.2H6z"/><path d="M9 11h7M9 15h5"/></svg></span>
        <span class="link-txt"><b>GaN 충전기·PD 3.1 가이드</b><small>100W·140W·240W 고르는 법</small></span>
        <span class="link-go">읽기</span>
      </a>
      <a class="link-card" href="../curations/gan-100w-chargers/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4.5" width="18" height="15" rx="2"/><path d="M3 9.5h18M9 9.5v10M15 9.5v10"/></svg></span>
        <span class="link-txt"><b>100W 이상 GaN 충전기 TOP 5</b><small>포트·PD 3.1·플러그 비교</small></span>
        <span class="link-go">보기</span>
      </a>
      <a class="link-card" href="../calculator/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2.5" width="16" height="19" rx="2.5"/><path d="M8 7h8M8 12h3M13 12h3M8 16.5h3M13 16.5h3"/></svg></span>
        <span class="link-txt"><b>관부가세 계산기</b><small>충전기 8% 관세·부가세 확인</small></span>
        <span class="link-go">계산</span>
      </a>
      <a class="link-card" href="../salecalendar/">
        <span class="link-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4.5" width="18" height="16" rx="2.5"/><path d="M3 9.5h18M8 2.8v4M16 2.8v4"/></svg></span>
        <span class="link-txt"><b>알리 세일 달력</b><small>진행 중인 할인코드 확인</small></span>
        <span class="link-go">보기</span>
      </a>
    </div>
  </section>

{share_foot}

{foot_block("charger-match")}

<script>
(function () {{
  'use strict';
  var DEVICES = {json.dumps(DEVICES, ensure_ascii=False)};
  var POOL = {json.dumps(pool, ensure_ascii=False)};
  var CLASSES = {json.dumps(STANDARD_CLASSES)};
  var PRICE_CHECKED = {json.dumps(PRICE_CHECKED)};
  var PAGE_URL = 'https://jikguguide.com/charger-match/';
  var state = {{ ports: ['laptop65', 'phone', ''], catKind: 'all', krOnly: false, w100: false }};

  var $ = function (s) {{ return document.querySelector(s); }};
  function esc(s) {{
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {{
      return {{ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }}[c];
    }});
  }}
  function devById(id) {{ for (var i = 0; i < DEVICES.length; i++) if (DEVICES[i].id === id) return DEVICES[i]; return null; }}
  function num(v) {{ var n = Number(v); return isNaN(n) ? 0 : n; }}

  function cableFor(w) {{
    if (w <= 60) return {{ label: '3A 케이블 (60W)', need: 60 }};
    if (w <= 100) return {{ label: '100W 5A E-Marker', need: 100 }};
    return {{ label: '240W EPR (5A)', need: 240 }};
  }}
  function classFor(total) {{
    for (var i = 0; i < CLASSES.length; i++) if (CLASSES[i] >= total) return CLASSES[i];
    return CLASSES[CLASSES.length - 1];
  }}
  function sortCost(a, b) {{ return (num(a.krw) || 1e12) - (num(b.krw) || 1e12); }}

  function recommend(pool, total, maxNeed) {{
    var chargers = pool.filter(function (p) {{ return p.kind === 'charger'; }});
    var cables = pool.filter(function (p) {{ return p.kind === 'cable'; }});
    var ok = chargers.filter(function (p) {{ return num(p.watt) >= total; }});
    ok.sort(function (a, b) {{ return (num(a.watt) - num(b.watt)) || (num(b.rating) - num(a.rating)) || sortCost(a, b); }});
    var picked = ok.slice(0, 4);
    if (picked.length < 4) {{
      var rest = chargers.filter(function (p) {{ return picked.indexOf(p) === -1; }});
      rest.sort(function (a, b) {{ return (num(b.watt) - num(a.watt)) || (num(b.rating) - num(a.rating)); }});
      for (var i = 0; i < rest.length && picked.length < 4; i++) picked.push(rest[i]);
    }}
    var cabCls = cableFor(maxNeed);
    var cabOk = cables.filter(function (p) {{ return num(p.watt) && num(p.watt) >= cabCls.need; }});
    cabOk.sort(function (a, b) {{ return (num(a.watt) - num(b.watt)) || (num(b.rating) - num(a.rating)) || sortCost(a, b); }});
    var cabPick = cabOk.slice(0, 4);
    var cabUnknown = cables.filter(function (p) {{ return !num(p.watt); }});
    for (var j = 0; j < cabUnknown.length && cabPick.length < 4; j++) cabPick.push(cabUnknown[j]);

    var wireless = pool.filter(function (p) {{ return p.kind === 'wireless'; }});
    wireless.sort(function (a, b) {{ return (num(b.rating) - num(a.rating)) || sortCost(a, b); }});

    var pb = pool.filter(function (p) {{ return p.kind === 'powerbank' && num(p.watt) >= maxNeed; }});
    if (!pb.length) pb = pool.filter(function (p) {{ return p.kind === 'powerbank'; }});
    pb.sort(function (a, b) {{ return (num(a.watt) - num(b.watt)) || (num(b.rating) - num(a.rating)) || sortCost(a, b); }});

    var cc = pool.filter(function (p) {{ return p.kind === 'carcharger' && num(p.watt) >= maxNeed; }});
    if (!cc.length) cc = pool.filter(function (p) {{ return p.kind === 'carcharger'; }});
    cc.sort(function (a, b) {{ return (num(b.watt) - num(a.watt)) || (num(b.rating) - num(a.rating)) || sortCost(a, b); }});

    return {{ chargers: picked, cables: cabPick, clsNeed: classFor(total), cabCls: cabCls,
      wireless: wireless.slice(0, 3), powerbank: pb.slice(0, 3), carcharger: cc.slice(0, 3) }};
  }}

  function cardHtml(p, note) {{
    var img = p.img ? ('../' + p.img.replace('assets/products/', 'assets/products/t/').replace(/\\.jpg$/, '.webp')) : '../assets/logo.png';
    var price = p.krw ? ('약 ' + Number(p.krw).toLocaleString('ko-KR') + '원') : esc(p.sale || '가격 확인');
    var usd = (p.sale && String(p.sale).charAt(0) === '$') ? '<span class="pick-usd">' + esc(p.sale) + '</span>' : '';
    return '<article class="pick-card reveal is-visible" data-item-id="' + esc(p.id) + '" data-item-name="' + esc(p.name) +
      '" data-item-category="' + esc(p.catLabel) + '" data-item-list-name="charger_match" data-placement="charger_match">' +
      '<a class="pick-img" href="../p/' + p.n + '/"><im' + 'g src="' + esc(img) + '" alt="' + esc(p.alt) + '" width="400" height="400" loading="lazy" decoding="async"></a>' +
      '<div class="pick-body">' +
      '<span class="pick-no">#' + esc(p.id) + ' · ' + esc(p.catLabel) + '</span>' +
      '<a class="pick-name" href="../p/' + p.n + '/">' + esc(p.name) + '</a>' +
      '<p class="pick-note">' + esc(note) + '</p>' +
      '<p class="pick-price">' + price + usd + '<span class="pick-date">가격 확인일 ' + esc(p.priceCheckedAt) + '</span></p>' +
      '<div class="pick-vb">' + (p.badge || '') + '</div>' +
      '<div class="pick-cta">' +
      '<a class="buy" href="' + esc(p.url) + '" target="_blank" rel="nofollow sponsored noopener" data-placement="charger_match_cta">알리 현재가 확인</a>' +
      '<a href="../p/' + p.n + '/">상세</a>' +
      '</div></div></article>';
  }}

  function miniHtml(p, note) {{
    var img = p.img ? ('../' + p.img.replace('assets/products/', 'assets/products/t/').replace(/\\.jpg$/, '.webp')) : '../assets/logo.png';
    var price = p.krw ? ('약 ' + Number(p.krw).toLocaleString('ko-KR') + '원') : esc(p.sale || '가격 확인');
    return '<article class="cm-mini" data-item-id="' + esc(p.id) + '" data-item-name="' + esc(p.name) +
      '" data-item-category="' + esc(p.catLabel) + '" data-item-list-name="charger_match_extra" data-placement="charger_match_extra">' +
      '<a class="cm-mini-img" href="../p/' + p.n + '/"><im' + 'g src="' + esc(img) + '" alt="' + esc(p.alt) + '" width="400" height="400" loading="lazy" decoding="async"></a>' +
      '<div class="cm-mini-body">' +
      '<a class="cm-mini-name" href="../p/' + p.n + '/">' + esc(p.name) + '</a>' +
      '<p class="cm-mini-note">' + esc(note) + '</p>' +
      '<p class="cm-mini-price">' + price + '</p>' +
      '<div class="cm-mini-cta">' +
      '<a class="buy" href="' + esc(p.url) + '" target="_blank" rel="nofollow sponsored noopener" data-placement="charger_match_extra_cta">알리 현재가 확인</a>' +
      '<a href="../p/' + p.n + '/">상세</a>' +
      '</div></div></article>';
  }}

  function extraNote(kind, p, maxNeed) {{
    var w = num(p.watt);
    var b = p.blurb || '';
    if (kind === 'powerbank' || kind === 'carcharger') {{
      var tail = (w >= maxNeed) ? ('최대 필요 ' + maxNeed + 'W 충족') : ('최대 필요 ' + maxNeed + 'W보다 낮음');
      b = b ? (b + ' · ' + tail) : tail;
    }}
    return b;
  }}

  var calcUseSent = 0;
  function trackCalcUse(total, maxNeed, count) {{
    var now = Date.now();
    if (now - calcUseSent < 4000) return;
    calcUseSent = now;
    var payload = {{
      calculator: 'charger_match', placement: 'charger_match_result', total_w: total, max_port_w: maxNeed,
      device_count: count, devices: state.ports.filter(Boolean).join(',')
    }};
    if (window.JGTrack) JGTrack.send('calculator_use', payload);
    else if (typeof gtag === 'function') gtag('event', 'calculator_use', payload);
  }}

  function currentDevs() {{
    return state.ports.map(devById).filter(Boolean);
  }}

  function render(doTrack) {{
    var devs = [];
    state.ports.forEach(function (id, i) {{
      var d = devById(id);
      var pw = document.querySelector('[data-pw="' + i + '"]');
      if (pw) pw.textContent = d ? (d.name + ' · ' + d.watt + 'W 기준') : '비워 두면 충전하지 않는 포트입니다';
      if (d) devs.push(d);
    }});
    var total = 0, maxNeed = 0;
    devs.forEach(function (d) {{ total += d.watt; if (d.watt > maxNeed) maxNeed = d.watt; }});
    var badge = $('#cm-badge'), summary = $('#cm-summary'), note = $('#cm-note');
    var elTotal = $('#cm-total'), elSingle = $('#cm-single'), elClass = $('#cm-class'), elCable = $('#cm-cable'), elPd = $('#cm-pd'), elBig = $('#cm-total-big');
    var portTable = $('#cm-port-table'), chargersBox = $('#cm-chargers'), cablesBox = $('#cm-cables');
    var recSub = $('#cm-rec-sub'), cabSub = $('#cm-cable-sub');
    var specBox = $('#cm-spec');
    var wBox = $('#cm-extra-wireless'), pbBox = $('#cm-extra-powerbank'), ccBox = $('#cm-extra-carcharger');

    if (!devs.length) {{
      if (badge) badge.textContent = '기기를 선택하세요';
      if (summary) summary.textContent = '포트 1~3에서 기기를 고르면 바로 계산됩니다';
      if (note) note.innerHTML = '충전할 기기를 하나 이상 선택하면 필요한 출력과 케이블을 계산해 줍니다.';
      if (elTotal) elTotal.textContent = '—';
      if (elSingle) elSingle.textContent = '—';
      if (elClass) elClass.textContent = '—';
      if (elCable) elCable.textContent = '—';
      if (elPd) elPd.textContent = '—';
      if (elBig) elBig.textContent = '—';
      if (portTable) portTable.innerHTML = '<p class="table-note">포트를 선택하면 기기별 필요 출력과 케이블이 여기에 표시됩니다.</p>';
      if (chargersBox) chargersBox.innerHTML = '';
      if (cablesBox) cablesBox.innerHTML = '';
      if (recSub) recSub.textContent = '기기를 선택하면 조건에 맞는 충전기를 보여 줍니다.';
      if (cabSub) cabSub.textContent = '기기를 선택하면 필요한 케이블을 보여 줍니다.';
      if (wBox) wBox.innerHTML = '';
      if (pbBox) pbBox.innerHTML = '';
      if (ccBox) ccBox.innerHTML = '';
      if (specBox) specBox.querySelectorAll('[data-cable]').forEach(function (x) {{ x.classList.remove('on'); }});
      renderToolRec([], 0);
      return;
    }}

    var clsNeed = classFor(total);
    var cabCls = cableFor(maxNeed);
    var rec = recommend(POOL, total, maxNeed);

    if (badge) badge.textContent = clsNeed + 'W급 이상 권장';
    if (summary) summary.textContent = devs.map(function (d) {{ return d.name; }}).join(' · ');
    if (note) {{
      note.innerHTML = devs.length + '개 기기 합산 <b>' + total + 'W</b> — 가장 큰 기기는 <b>' + esc(devs.slice().sort(function (a, b) {{ return b.watt - a.watt; }})[0].name) + ' (' + maxNeed + 'W)</b>입니다. 충전기는 합산 ' + total + 'W 이상, 그중 단일 포트에서 ' + maxNeed + 'W 이상을 낼 수 있어야 합니다.';
    }}
    if (elTotal) elTotal.textContent = total + 'W';
    if (elSingle) elSingle.textContent = maxNeed + 'W';
    if (elClass) elClass.textContent = clsNeed + 'W 이상';
    if (elCable) elCable.textContent = cabCls.label;
    if (elPd) elPd.textContent = maxNeed > 100 ? 'PD 3.1 EPR (140W 이상)' : 'PD 3.0';
    if (elBig) elBig.textContent = clsNeed + 'W 이상';

    var rows = '<div class="table-wrap"><table class="doc-table"><thead><tr><th>포트</th><th>기기</th><th class="num">필요 출력</th><th>필요한 케이블</th></tr></thead><tbody>';
    state.ports.forEach(function (id, i) {{
      var d = devById(id);
      if (d) {{
        var c = cableFor(d.watt);
        rows += '<tr><td>포트 ' + (i + 1) + '</td><td>' + esc(d.name) + '</td><td class="num">' + d.watt + 'W</td><td>' + esc(c.label) + '</td></tr>';
      }} else {{
        rows += '<tr><td>포트 ' + (i + 1) + '</td><td>선택 안 함</td><td class="num">—</td><td>—</td></tr>';
      }}
    }});
    rows += '</tbody></table></div>';
    if (portTable) portTable.innerHTML = rows;

    if (specBox) {{
      specBox.querySelectorAll('[data-cable]').forEach(function (x) {{
        x.classList.toggle('on', Number(x.getAttribute('data-cable')) === cabCls.need);
      }});
    }}

    if (chargersBox) {{
      chargersBox.innerHTML = rec.chargers.map(function (p) {{
        var bits = ['총출력 ' + p.watt + 'W'];
        if (p.ports) bits.push(p.ports + '포트');
        bits.push(num(p.watt) >= total ? ('필요 합산 ' + total + 'W 충족') : ('필요 합산 ' + total + 'W에 부족'));
        if (p.kr) bits.push('KR 플러그');
        else if (p.plug) bits.push(p.plug + ' 플러그(어댑터 확인)');
        if (maxNeed > 100) bits.push('PD 3.1 규격 확인');
        return cardHtml(p, bits.join(' · '));
      }}).join('');
    }}
    if (cablesBox) {{
      cablesBox.innerHTML = rec.cables.map(function (p) {{
        var note = p.watt ? ('허용 ' + p.watt + 'W · 필요 ' + cabCls.label + ' 충족') : '허용 전류(W) 표기 없음 · 상품 페이지에서 3A/5A 확인';
        return cardHtml(p, note);
      }}).join('');
    }}
    if (wBox) wBox.innerHTML = rec.wireless.map(function (p) {{ return miniHtml(p, extraNote('wireless', p, maxNeed)); }}).join('');
    if (pbBox) pbBox.innerHTML = rec.powerbank.map(function (p) {{ return miniHtml(p, extraNote('powerbank', p, maxNeed)); }}).join('');
    if (ccBox) ccBox.innerHTML = rec.carcharger.map(function (p) {{ return miniHtml(p, extraNote('carcharger', p, maxNeed)); }}).join('');

    if (recSub) recSub.textContent = '필요 합산 ' + total + 'W 이상을 낼 수 있는 등록 GaN 충전기입니다. 카드의 가격은 products.json 기준 실측 참고가입니다.';
    if (cabSub) cabSub.textContent = '필요 스펙: ' + cabCls.label + '. 등록된 C-to-C 케이블 제품입니다.';
    renderToolRec(devs, total);

    syncUrl();
    if (doTrack) trackCalcUse(total, maxNeed, devs.length);
  }}

  /* 이 조건 추천 제품 3개 (2026-12-29 2차 CTR 수술) — 판매 불가·이상 10종 제외, placement_group tool_rec */
  var TOOL_REC_EXCLUDED = [142, 221, 223, 233, 268, 272, 277, 289, 304, 327];
  var TOOL_REC_POOL = POOL.filter(function (p) {{ return TOOL_REC_EXCLUDED.indexOf(Number(p.n)) === -1; }});
  function ordersNum(p) {{ var s = String(p.orders || '').replace(/,/g, ''); var v = parseFloat(s); return isFinite(v) ? v : 0; }}
  function toolRecCardHtml(p, note) {{
    var img = p.img ? ('../' + p.img.replace('assets/products/', 'assets/products/t/').replace(/\\.jpg$/, '.webp')) : '../assets/logo.png';
    var price = p.krw ? ('약 ' + Number(p.krw).toLocaleString('ko-KR') + '원') : esc(p.sale || '가격 확인');
    var usd = (p.sale && String(p.sale).charAt(0) === '$') ? '<span class="pick-usd">' + esc(p.sale) + '</span>' : '';
    return '<article class="pick-card" data-item-id="' + esc(p.id) + '" data-item-name="' + esc(p.name) +
      '" data-item-category="' + esc(p.catLabel) + '" data-item-list-name="tool_rec" data-placement="tool_rec">' +
      '<a class="pick-img" href="../p/' + p.n + '/"><im' + 'g src="' + esc(img) + '" alt="' + esc(p.alt) + '" width="400" height="400" loading="lazy" decoding="async"></a>' +
      '<div class="pick-body">' +
      '<span class="pick-no">#' + esc(p.id) + ' · ' + esc(p.catLabel) + '</span>' +
      '<a class="pick-name" href="../p/' + p.n + '/">' + esc(p.name) + '</a>' +
      '<p class="pick-note">' + esc(note) + '</p>' +
      '<p class="pick-price">' + price + usd + '<span class="pick-date">가격 확인일 ' + esc(p.priceCheckedAt) + '</span></p>' +
      '<div class="pick-cta">' +
      '<a class="buy" href="' + esc(p.url) + '" target="_blank" rel="nofollow sponsored noopener" data-placement="tool_rec">알리 현재가 확인</a>' +
      '<a href="../p/' + p.n + '/">상세</a>' +
      '</div></div></article>';
  }}
  function pickToolRec(total) {{
    var chargers = TOOL_REC_POOL.filter(function (p) {{ return p.kind === 'charger' && num(p.watt) > 0; }});
    var adequate = chargers.filter(function (p) {{ return num(p.watt) >= total; }});
    var picks = [], used = {{}};
    function add(p, note) {{
      if (!p || used[p.n] || picks.length >= 3) return;
      used[p.n] = true;
      picks.push({{ p: p, note: note }});
    }}
    if (adequate.length) {{
      var kr = adequate.filter(function (p) {{ return p.kr; }}).sort(sortCost)[0];
      add(kr, 'KR 플러그 · 필요 ' + total + 'W 충족');
      var top = adequate.slice().sort(function (a, b) {{ return (num(b.rating) - num(a.rating)) || (ordersNum(b) - ordersNum(a)); }})[0];
      if (top) add(top, '평점 ' + top.rating + ' · 필요 ' + total + 'W 충족');
      var cheap = adequate.slice().sort(sortCost)[0];
      add(cheap, '가격 우선 · 필요 ' + total + 'W 충족');
      adequate.slice().sort(function (a, b) {{ return (num(a.watt) - num(b.watt)) || (num(b.rating) - num(a.rating)) || sortCost(a, b); }})
        .forEach(function (p) {{ add(p, '필요 ' + total + 'W 충족 · ' + p.watt + 'W'); }});
    }}
    chargers.slice().sort(function (a, b) {{ return (num(b.watt) - num(a.watt)) || sortCost(a, b); }})
      .forEach(function (p) {{ add(p, '최대 출력 ' + p.watt + 'W급'); }});
    return picks;
  }}
  function renderToolRec(devs, total) {{
    var grid = document.getElementById('tool-rec-grid');
    var sub = document.getElementById('tool-rec-sub');
    if (!grid) return;
    var picks;
    if (!devs || !devs.length) {{
      picks = TOOL_REC_POOL.filter(function (p) {{ return p.kind === 'charger' && num(p.watt) >= 30; }})
        .sort(function (a, b) {{ return (ordersNum(b) - ordersNum(a)) || (num(b.rating) - num(a.rating)); }})
        .slice(0, 3)
        .map(function (p) {{ return {{ p: p, note: (p.blurb || '') + ' · 많이 찾는 충전기' }}; }});
      if (sub) sub.textContent = '기기를 고르면 조건에 맞는 충전기 3개로 바뀝니다. 지금은 많이 찾는 충전기입니다.';
    }} else {{
      picks = pickToolRec(total);
      if (sub) sub.textContent = '합산 ' + total + 'W 이상을 낼 수 있는 확인 가능한 충전기 중 KR 플러그·평점·가격 기준으로 고른 3개입니다.';
    }}
    grid.innerHTML = picks.map(function (x) {{ return toolRecCardHtml(x.p, x.note); }}).join('');
  }}

  function applyCatalog() {{
    var cards = document.querySelectorAll('#cm-catalog .cm-item');
    var shown = 0;
    for (var i = 0; i < cards.length; i++) {{
      var c = cards[i];
      var ok = true;
      if (state.catKind !== 'all' && c.getAttribute('data-kind') !== state.catKind) ok = false;
      if (state.krOnly && c.getAttribute('data-kr') !== '1') ok = false;
      if (state.w100 && !(Number(c.getAttribute('data-watt')) >= 100)) ok = false;
      if (ok) {{
        if (c.hasAttribute('hidden')) c.removeAttribute('hidden');
        shown++;
      }} else if (!c.hasAttribute('hidden')) {{
        c.setAttribute('hidden', '');
      }}
    }}
    var cnt = document.getElementById('cm-catalog-count');
    if (cnt) cnt.textContent = '표시 ' + shown + '개';
  }}

  function syncUrl() {{
    if (!window.history || !history.replaceState) return;
    var p = new URLSearchParams();
    state.ports.forEach(function (id, i) {{ if (id) p.set('p' + (i + 1), id); }});
    var qs = p.toString();
    try {{ history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '')); }} catch (e) {{}}
  }}
  function readUrl() {{
    var p = new URLSearchParams(location.search);
    var any = false;
    for (var i = 0; i < 3; i++) {{
      var v = p.get('p' + (i + 1));
      if (v && devById(v)) {{ state.ports[i] = v; any = true; }}
      else if (v === '') state.ports[i] = '';
    }}
    return any;
  }}

  function showToast(msg) {{
    if (window.JGShare && JGShare.toast) return JGShare.toast(msg);
  }}
  function copyShare(text) {{
    if (window.JGShare && JGShare.copyText) return JGShare.copyText(text);
    if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(text);
    return Promise.resolve(false);
  }}
  function shareUrl() {{ return location.origin + location.pathname + (location.search || ''); }}
  function trackShare(method, extra) {{
    var d = {{ type: 'tool', id: 'charger-match', title: '충전기·케이블 W수 조합기', url: shareUrl() }};
    var ex = {{ placement: 'charger_match_result', result_type: 'charger_match' }};
    if (extra) for (var k in extra) if (Object.prototype.hasOwnProperty.call(extra, k)) ex[k] = extra[k];
    if (window.JGShare && JGShare.track) return JGShare.track(method, d, ex);
    if (typeof gtag === 'function') gtag('event', 'share_click', {{ method: method, content_type: 'tool', item_id: 'charger-match', item_name: d.title, placement: 'charger_match_result', link_url: d.url }});
  }}
  function buildText() {{
    var devs = currentDevs();
    var lines = ['[직구가이드 충전기·케이블 W수 조합기]'];
    if (!devs.length) {{ lines.push('기기를 선택하면 필요한 충전기 W와 케이블 스펙을 계산해 줍니다.'); }}
    else {{
      var total = 0, maxNeed = 0;
      devs.forEach(function (d) {{ total += d.watt; if (d.watt > maxNeed) maxNeed = d.watt; }});
      var cabCls = cableFor(maxNeed);
      lines.push('기기: ' + devs.map(function (d) {{ return d.name + ' (' + d.watt + 'W)'; }}).join(' + '));
      lines.push('필요한 총 출력(합산): ' + total + 'W');
      lines.push('권장 단일 포트 출력: ' + maxNeed + 'W');
      lines.push('권장 충전기 총출력: ' + classFor(total) + 'W 이상');
      lines.push('필요한 케이블: ' + cabCls.label);
      lines.push('필요한 PD 규격: ' + (maxNeed > 100 ? 'PD 3.1 EPR (140W 이상)' : 'PD 3.0'));
    }}
    lines.push('👉 ' + shareUrl());
    return lines.join('\\n');
  }}

  document.querySelectorAll('select[data-port]').forEach(function (sel) {{
    sel.addEventListener('change', function () {{
      var i = Number(sel.getAttribute('data-port'));
      state.ports[i] = sel.value;
      render(true);
      if (window.JGTrack) JGTrack.send('filter_use', {{ filter_type: 'charger_match', filter_value: state.ports.filter(Boolean).join(',') || 'none', placement: 'charger_match' }});
    }});
  }});
  document.querySelectorAll('.cm-preset').forEach(function (b) {{
    b.addEventListener('click', function () {{
      var pres = (b.getAttribute('data-preset') || '').split(',');
      state.ports = [pres[0] || '', pres[1] || '', pres[2] || ''];
      syncSelects();
      render(true);
    }});
  }});
  function syncSelects() {{
    document.querySelectorAll('select[data-port]').forEach(function (sel) {{
      var i = Number(sel.getAttribute('data-port'));
      sel.value = state.ports[i] || '';
    }});
  }}

  document.querySelectorAll('.cm-tab').forEach(function (b) {{
    b.addEventListener('click', function () {{
      state.catKind = b.getAttribute('data-kind') || 'all';
      document.querySelectorAll('.cm-tab').forEach(function (x) {{
        var on = x === b;
        x.classList.toggle('is-active', on);
        x.setAttribute('aria-selected', on ? 'true' : 'false');
      }});
      applyCatalog();
      if (window.JGTrack) JGTrack.send('filter_use', {{ filter_type: 'charger_catalog', filter_value: state.catKind, placement: 'charger_catalog' }});
    }});
  }});
  document.querySelectorAll('.cm-filter').forEach(function (b) {{
    b.addEventListener('click', function () {{
      var f = b.getAttribute('data-filter');
      var on = b.getAttribute('aria-pressed') !== 'true';
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      if (f === 'kr') state.krOnly = on;
      if (f === 'w100') state.w100 = on;
      applyCatalog();
      if (window.JGTrack) JGTrack.send('filter_use', {{ filter_type: 'charger_catalog', filter_value: f + ':' + (on ? 'on' : 'off'), placement: 'charger_catalog' }});
    }});
  }});

  var btnResult = document.getElementById('btn-copy-result');
  if (btnResult) btnResult.addEventListener('click', function () {{
    if (!currentDevs().length) {{ showToast('기기를 먼저 하나 이상 선택해 주세요.'); return; }}
    copyShare(buildText()).then(function (ok) {{
      if (!ok) {{ showToast('자동 복사가 막혔어요. 화면의 내용을 길게 눌러 복사해 주세요'); return; }}
      showToast('충전기 조합 결과가 복사됐어요! 카톡·단톡방에 붙여넣기 하세요');
      trackShare('copy_result');
    }});
  }});
  var btnUrl = document.getElementById('btn-copy-url');
  if (btnUrl) btnUrl.addEventListener('click', function () {{
    copyShare(shareUrl()).then(function (ok) {{
      if (!ok) {{ showToast('주소창의 링크를 직접 복사해 주세요'); return; }}
      showToast('조합 링크가 복사됐어요! 즐겨찾기에 저장해 두세요');
      trackShare('copy_link');
    }});
  }});

  readUrl();
  syncSelects();
  render(false);
  applyCatalog();
}})();
</script>
</body>
</html>
"""
    out = ROOT / "charger-match" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")

def main() -> None:
    # 세일 달력 구독용 iCalendar(.ics) — 페이지와 같은 단일 소스(sale_calendar_data)로 먼저 생성
    import build_sales_ics
    build_sales_ics.main()
    build_salecalendar()
    build_charger_match()
    # 대표 이미지·관련 링크 카드·썸네일 (2026-12-24 시안성 고도화)
    import related
    for slug in ("salecalendar", "charger-match"):
        p = ROOT / slug / "index.html"
        if p.exists():
            related.apply_visuals_to_file(p)
    # 테무 할인·혜택 허브 (/temu-deals/) — data/temu_deals.json + temu_matches.json 로 다시 만든다
    import build_temu_deals
    build_temu_deals.main()
    tp = ROOT / "temu-deals" / "index.html"
    if tp.exists():
        related.apply_visuals_to_file(tp)
    # 실측 가격 단계·하락 코너 (/drops/) — price_history.json + tools/price_level.py
    import build_drops
    build_drops.main()
    print("Generated /salecalendar/, /charger-match/, /temu-deals/ and /drops/")


if __name__ == "__main__":
    main()

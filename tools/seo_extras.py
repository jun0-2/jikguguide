#!/usr/bin/env python3
"""정적 SEO 보완물 생성기 (build_pages.py 가 호출).

    python3 tools/seo_extras.py   # 단독 실행도 가능

1) site/404.html — GitHub Pages 기본 404 대체 커스텀 404.
   임의 깊이의 URL 에서 열리므로 모든 CSS·링크·이미지 경로를 `/...` 루트 절대경로로 쓴다.
   `noindex, follow` 이고 sitemap.xml 에는 넣지 않는다(index.html 이 아니므로 build_sitemap 이 거르지 않는다).
2) 홈(index.html) `#grid` 안의 정적 상품 fallback —
   JS 가 있으면 `html.js .home-fallback{display:none}` 으로 숨고 app.js 의 render(true) 가 grid 를 비운 뒤
   기존과 똑같이 그린다(충돌·중복 0). JS 없는 크롤러·독자에게는 대표 상품 24개 링크가 보인다.
   `<!-- home-fallback:start -->` ~ `<!-- home-fallback:end -->` 사이를 매 빌드마다 다시 만든다.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

from site_data import CATS, COUNT, PRICE_CHECKED

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
SITE = "https://jikguguide.com"

# 홈 정적 fallback: 8개 브랜드 대표 1종 + 최신 추가 제품 16종 = 24종
BRAND_REPS = [236, 224, 44, 320, 122, 59, 26, 46]   # 샤오미·베이스어스·레노버·유그린·오리코·에디파이어·네이처하이크·GMKtec
RECENT_COUNT = 16


def esc(s: object) -> str:
    return html.escape(str(s or ""), quote=True)


def _krw_text(n: int | None) -> str:
    """app.js 의 krwText 와 같은 표기 (약 24만 1천원)."""
    if not n:
        return ""
    if n < 10000:
        return f"약 {n:,}원"
    man = n // 10000
    rest = round((n % 10000) / 1000)
    return f"약 {man}만{' ' + str(rest) + '천' if rest else ''}원".replace("  ", " ")


def _hex_rgb(hex_color: str) -> str:
    h = (hex_color or "#6B7280").lstrip("#")
    if len(h) == 3:
        h = "".join(c + c for c in h)
    n = int(h, 16)
    return f"{(n >> 16) & 255},{(n >> 8) & 255},{n & 255}"


# ---------------------------------------------------------------- 404.html
NOT_FOUND_DESC = (
    "요청하신 주소의 페이지를 찾을 수 없습니다. 직구가이드 홈에서 제품 검색, 관부가세 계산기·알리 세일 달력·"
    "브랜드관·카테고리별 추천 등 인기 페이지로 바로 이동해 보세요."
)


def build_404(products: list[dict], cats: dict) -> str:
    import alt_text

    logo_alt = alt_text.logo_alt("알리익스프레스 직구·할인코드 허브")
    nav_links = [
        ("/calculator/", "관부가세 계산기"),
        ("/tracking/", "통관·배송조회"),
        ("/sizechart/", "사이즈표"),
        ("/salecalendar/", "세일 달력"),
        ("/charger-match/", "충전기 조합"),
        ("/guide/", "가이드"),
        ("/qna/", "Q&amp;A"),
        ("/brands/", "브랜드관"),
        ("/curations/", "비교표"),
        ("/magazine/", "매거진"),
        ("/", f"제품 {COUNT}개"),
    ]
    nav_html = "\n".join(f'      <a class="doc-link" href="{href}">{label}</a>' for href, label in nav_links)
    cat_links = [
        ("/c/mini-pc/", "미니PC·태블릿"),
        ("/c/tech/", "테크·가젯"),
        ("/c/power/", "충전·전원"),
        ("/c/living/", "생활·조명"),
        ("/c/av/", "카메라·오디오"),
        ("/c/outdoor/", "아웃도어·캠핑"),
        ("/c/car/", "자동차·드라이브"),
    ]
    cat_chips = " ".join(f'<a class="cat-chip" href="{href}">{esc(label)}</a>' for href, label in cat_links)
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, follow">
<title>페이지를 찾을 수 없습니다 (404) | 직구가이드</title>
<meta name="description" content="{esc(NOT_FOUND_DESC)}">
<meta name="theme-color" content="#E52528">
<script>document.documentElement.classList.add('js');</script>
<meta name="google-adsense-account" content="ca-pub-3271996001342132">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}/404.html">
<meta property="og:title" content="페이지를 찾을 수 없습니다 (404) | 직구가이드">
<meta property="og:description" content="{esc(NOT_FOUND_DESC)}">
<meta property="og:image" content="{SITE}/assets/og-home.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기">
<meta property="og:site_name" content="직구가이드">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="페이지를 찾을 수 없습니다 (404) | 직구가이드">
<meta name="twitter:description" content="{esc(NOT_FOUND_DESC)}">
<meta name="twitter:image" content="{SITE}/assets/og-home.jpg">
<meta name="twitter:image:alt" content="직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="{SITE}/rss.xml">
<link rel="shortcut icon" href="/favicon.ico">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="stylesheet" href="/styles.css">
<style>
  .nf-tools{{display:grid;gap:10px;grid-template-columns:1fr;margin:0;padding:0;list-style:none;}}
  @media(min-width:560px){{.nf-tools{{grid-template-columns:repeat(2,minmax(0,1fr));}}}}
  .nf-tools a{{display:flex;flex-direction:column;gap:2px;padding:14px 16px;border:1px solid var(--line,#e5e7eb);border-radius:14px;background:#fff;text-decoration:none;color:inherit;}}
  .nf-tools a:hover{{border-color:#E52528;}}
  .nf-tools b{{font-size:14.5px;font-weight:800;}}
  .nf-tools small{{font-size:12.5px;color:var(--muted,#6b7280);}}
  .nf-cats{{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;}}
  .nf-cats a{{padding:7px 12px;border-radius:999px;border:1px solid var(--line,#e5e7eb);background:#fff;font-size:12.5px;font-weight:600;color:#374151;text-decoration:none;}}
  .nf-cats a:hover{{border-color:#E52528;color:#B81C1F;}}
</style>
</head>
<body>
<a class="skip" href="#main">본문으로 바로가기</a>
<header class="doc-nav">
  <div class="wrap doc-nav-in">
    <a class="doc-brand" href="/"><img src="/assets/logo.png" alt="{esc(logo_alt)}" width="28" height="28">직구가이드</a>
    <nav class="doc-links" aria-label="직구 도구">
{nav_html}
    </nav>
  </div>
</header>
<main class="wrap doc-wrap" id="main">
  <nav class="doc-crumb" aria-label="경로"><a href="/">홈</a> › <span>404</span></nav>
  <div class="doc-head">
    <span class="doc-eyebrow"><i></i>404 NOT FOUND</span>
    <h1 class="doc-title">페이지를 찾을 수 없습니다</h1>
    <p class="doc-lead">주소가 바뀌었거나 지워진 페이지입니다. 아래 <b>인기 도구</b>로 이동하거나, 홈에서 <b>제품명·번호</b>로 검색해 보세요.</p>
  </div>

  <section aria-labelledby="nf-tools-title">
    <h2 class="doc-h2" id="nf-tools-title">인기 도구·바로 가기</h2>
    <ul class="nf-tools">
      <li><a href="/calculator/"><b>관부가세 계산기</b><small>면세 한도 $150과 예상 관세·부가세를 바로 계산</small></a></li>
      <li><a href="/salecalendar/"><b>알리 세일 달력</b><small>다음 세일 일정과 할인코드 기간 확인</small></a></li>
      <li><a href="/brands/"><b>브랜드관</b><small>샤오미·베이스어스·GMKtec 등 8개 브랜드 정리</small></a></li>
      <li><a href="/c/tech/"><b>테크·가젯 추천</b><small>모니터·키보드·SSD 등 카테고리별 모음</small></a></li>
      <li><a href="/qna/"><b>문의 · Q&amp;A</b><small>관세·통관·할인코드 자주 묻는 질문과 문의 폼</small></a></li>
      <li><a href="/"><b>직구가이드 홈</b><small>제품 {COUNT}개 검색·카테고리별 보기</small></a></li>
    </ul>
  </section>

  <section aria-labelledby="nf-cats-title" style="margin-top:18px;">
    <h2 class="doc-h2" id="nf-cats-title">카테고리별 추천</h2>
    <div class="nf-cats">{cat_chips}</div>
  </section>

  <p class="doc-sub" style="margin-top:18px;">※ 이 페이지의 알리익스프레스·테무(Temu) 제휴 링크를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다. 가격 확인일: {esc(PRICE_CHECKED)}.</p>
  <p class="doc-sub"><a href="/privacy/">개인정보 처리방침</a> · <a href="/guide/">직구 초보 가이드</a> · <a href="/tracking/">통관·배송 조회</a> · <a href="/sizechart/">사이즈 변환표</a> · <a href="/charger-match/">충전기·케이블 조합기</a></p>
</main>
<script src="/share.js" defer></script>
</body>
</html>
"""


def write_404(products: list[dict], cats: dict) -> Path:
    out = ROOT / "404.html"
    out.write_text(build_404(products, cats), encoding="utf-8")
    return out


# ---------------------------------------------------------------- 홈 정적 fallback
def pick_fallback_items(products: list[dict]) -> list[dict]:
    by_n = {p["n"]: p for p in products}
    picked: list[int] = []
    for n in BRAND_REPS:
        if n in by_n and n not in picked:
            picked.append(n)
    for p in sorted(products, key=lambda x: x["n"], reverse=True):
        if len(picked) >= len(BRAND_REPS) + RECENT_COUNT:
            break
        if p["n"] not in picked:
            picked.append(p["n"])
    return [by_n[n] for n in picked]


def _card_html(p: dict, cats: dict) -> str:
    import alt_text

    c = cats.get(p["cat"], {})
    label = c.get("label", "테크·가젯")
    rgb = _hex_rgb(c.get("color", "#6B7280"))
    img = p.get("img") or ""
    thumb = img.replace("assets/products/", "assets/products/t/").rsplit(".", 1)[0] + ".webp" if img else ""
    has_img = bool(thumb) and (ROOT / thumb).exists()
    usd = bool(re.match(r"^\$", p.get("sale") or ""))
    sale = p.get("sale") or "가격 확인"
    krw = _krw_text(p.get("krw"))
    vb = "직접 사용 확인" if p.get("verifiedInUse") else "사양·영상 확인"
    feat = (p.get("feature") or "").strip()
    return f"""        <article class="card">
          <a class="card-link" href="p/{p['n']}/">
            <div class="thumb{' has-img' if has_img else ''}" style="--cr:{rgb}">
              {f'<img class="thumb-img" src="{esc(thumb)}" alt="{esc(alt_text.product_card_alt(p))}" width="400" height="400" loading="lazy" decoding="async">' if has_img else ''}
              <span class="num">{esc(p['id'])}</span>
              <span class="cat">{esc(label)}</span>
            </div>
            <div class="card-body">
              <h3 class="card-name">{esc(p['name'])}</h3>
              <p class="card-feat">{esc(feat)}</p>
              <div class="card-price">
                <span class="sale{' usd' if usd else ''}">{esc(sale)}</span>
              </div>
              {f'<div class="card-krw">{esc(krw)}</div>' if (usd and krw) else ''}
              <span class="card-vb">{vb}</span>
              <span class="card-cta">자세히 보기
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>
              </span>
            </div>
          </a>
        </article>"""


def build_fallback_html(products: list[dict], cats: dict) -> str:
    items = pick_fallback_items(products)
    cards = "\n".join(_card_html(p, cats) for p in items)
    return (
        '<div class="home-fallback">\n'
        + cards
        + "\n        </div>"
    )


START = "<!-- home-fallback:start -->"
END = "<!-- home-fallback:end -->"


def sync_home_fallback(products: list[dict], cats: dict) -> bool:
    text = INDEX.read_text(encoding="utf-8")
    if START not in text or END not in text:
        return False
    block = build_fallback_html(products, cats)
    new = re.sub(
        re.escape(START) + r".*?" + re.escape(END),
        lambda _m: f"{START}\n{block}\n{END}",
        text,
        count=1,
        flags=re.S,
    )
    if new != text:
        INDEX.write_text(new, encoding="utf-8")
        return True
    return False


def main() -> None:
    data = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))
    products = data["products"]
    cats = {c["id"]: c for c in data["categories"] if c["id"] != "all"}
    write_404(products, cats)
    changed = sync_home_fallback(products, cats)
    print(f"seo_extras: 404.html written, home fallback {'updated' if changed else 'unchanged'} ({len(pick_fallback_items(products))} cards)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""생성된 모든 페이지의 마지막 정리 단계.

    python3 tools/finalize_output.py

1) 페이지별 제품 수 표기를 len(products) 로 통일 (메뉴·푸터·메타·본문의 '261개'/'311개')
2) '최저가' 표현을 '알리 현재 판매가 확인' 계열로 교체
3) <head> 에 RSS 피드 링크가 없으면 삽입
4) share.js 가 없으면 삽입 (GA4 이벤트 공통 수집)
5) 푸터에 개인정보 처리방침 링크가 없으면 삽입
6) 전 페이지 파비콘·애플터치아이콘·매니페스트 링크를 루트 절대경로 블록으로 통일
7) 전 페이지 robots 메타(max-image-preview:large 등) 보강
8) og:image / twitter:image 를 1200x630 대표 OG 이미지로 승격하고 width·height·alt 보강
   (제품 상세는 제품 사진과 900x900 크기·제품명 alt)
9) 제품 수(COUNT)가 바뀌었으면 브랜드 아이콘·OG 이미지를 다시 만든다
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

from site_data import COUNT, PRICE_CHECKED, SITE

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"tools", ".git", "__pycache__", "node_modules"}
# 손대면 안 되는 파일 (검색엔진·포털 소유확인 토큰 페이지)
SKIP_FILES = {"naver6a5a37259f0a71cdc85879b508aacb86.html", "7c9e2a4b1d8f3056a2c4e6b8d0f1a3c5.txt"}

# 문맥에 맞춘 교체 — 위에서부터 먼저 적용한다 (긴 표현 우선)
WORDING = [
    ("알리익스프레스 최저가 보기", "알리익스프레스에서 현재 판매가 확인"),
    ("최저가 확인 링크", "현재 판매가 확인 링크"),
    ("최저가 페이지", "판매 페이지"),
    ("최저가를 바로 확인", "현재 판매가를 바로 확인"),
    ("최저가 링크", "현재 판매가 확인 링크"),
    ("'일단 되는' 최저가", "'일단 되는' 가성비"),
    ("램 교체 가능 · 최저가", "램 교체 가능 · 가성비"),
    ("알리 직구 최저가", "알리 직구 현재가"),
    ("알리 최저가", "알리 현재가"),
    ("최저가 확인", "알리 현재가 확인"),
    ("최저가", "현재 판매가"),
]


def _html_files() -> list[Path]:
    out = []
    for f in ROOT.rglob("*.html"):
        rel = f.relative_to(ROOT)
        if f.name in SKIP_FILES or any(part in SKIP_DIRS for part in rel.parts[:-1]):
            continue
        out.append(f)
    return out


def _text_files() -> list[Path]:
    out = []
    for name in ("llms.txt", "llms-full.txt", "rss.xml"):
        p = ROOT / name
        if p.exists():
            out.append(p)
    return out


def _rel_prefix(path: Path) -> str:
    depth = len(path.relative_to(ROOT).parts) - 1
    return "../" * depth


def normalize_counts(text: str) -> str:
    count = str(COUNT)
    # 과거 배포 시점의 제품 수 표기(311·352·382 등)를 현재 COUNT 로 통일한다.
    known = sorted({"261", "311", "314", "295", "352", "382", "402", count}, key=len, reverse=True)
    num = "|".join(known)
    # '제품 261개', '전체 311개 보기', '꿀템 311개를', '(311종)' 등 — 숫자+개/종
    text = re.sub(rf"(?<![\d.,$])({num})(\s?)(개|종)", rf"{count}\2\3", text)
    # <b>311</b><span>제품</span> 같은 통계 표기
    text = re.sub(rf"(?<![\d.,$])({num})(</b><span>제품</span>)", rf"{count}\2", text)
    return text


def sync_price_date(text: str) -> str:
    """본문·푸터에 남은 '가격 확인일: YYYY-MM-DD' 를 data/site_meta.json 값으로 맞춘다."""
    return re.sub(r"가격 확인일: \d{4}-\d{2}-\d{2}", f"가격 확인일: {PRICE_CHECKED}", text)


# 검색어 맥락으로 쓰는 '최저가 구매법'(가이드 제목·H1)은 상품 가격을 '최저가'라고 단정하는 표현이 아니므로
# 아래 WORDING 치환에서 제외한다. (2026-12-29)
# 2026-12-30: /about/ 페이지의 '"최저가" 대신 가격 단계로 표시'·'"최저가"라고 단정하지 않습니다' 처럼
# 가격 단정 표현을 부정하며 인용한 문구도 치환 대상에서 제외한다.
KEEP_PHRASES = ("최저가 구매법", '"최저가"')


def normalize_wording(text: str) -> str:
    kept = {p: f"\x00KEEP{chr(65 + i)}\x00" for i, p in enumerate(KEEP_PHRASES)}
    for p, token in kept.items():
        text = text.replace(p, token)
    for old, new in WORDING:
        text = text.replace(old, new)
    for p, token in kept.items():
        text = text.replace(token, p)
    return text


def ensure_adsense_meta(text: str) -> str:
    """Google AdSense 소유권 확인 메타 태그가 없으면 <head> 에 넣는다 (자동광고 스크립트는 넣지 않음)."""
    if "google-adsense-account" in text or "</head>" not in text:
        return text
    meta = '<meta name="google-adsense-account" content="ca-pub-3271996001342132">'
    m = re.search(r'(<meta charset="utf-8">)', text)
    if m:
        return text[: m.end()] + "\n" + meta + text[m.end():]
    return text.replace("</head>", meta + "\n</head>", 1)


def ensure_head_links(text: str) -> str:
    if 'type="application/rss+xml"' in text or "</head>" not in text:
        return text
    link = (
        f'<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="{SITE}/rss.xml">'
    )
    m = re.search(r'(<link rel="canonical"[^>]*>)', text)
    if m:
        return text[: m.end()] + "\n" + link + text[m.end():]
    return text.replace("</head>", link + "\n</head>", 1)


def ensure_share_js(text: str, prefix: str) -> str:
    if "share.js" in text or "</body>" not in text:
        return text
    return text.replace("</body>", f'<script src="{prefix}share.js" defer></script>\n</body>', 1)


def _meta_value(text: str, key: str) -> str:
    m = re.search(
        rf'<meta\s+(?:name|property)="{re.escape(key)}"\s+content="([^"]*)"', text
    )
    if m:
        return m.group(1)
    m = re.search(rf'<meta\s+content="([^"]*)"\s+(?:name|property)="{re.escape(key)}"', text)
    return m.group(1) if m else ""


def ensure_social_meta(text: str) -> str:
    """twitter:card · og:site_name · og:description 이 빠진 페이지를 기존 메타에서 파생해 채운다(멱등).

    새 정적 페이지가 소셜 메타를 빼먹어도 전 페이지 누락 0을 유지하기 위한 안전망이다.
    """
    if "</head>" not in text:
        return text
    title_m = re.search(r"<title[^>]*>(.*?)</title>", text, re.S)
    title = title_m.group(1).strip() if title_m else ""
    desc = _meta_value(text, "description")
    og_title = _meta_value(text, "og:title") or title
    og_desc = _meta_value(text, "og:description") or desc
    og_image = _meta_value(text, "og:image") or f"{SITE}/assets/og-home.jpg"
    add: list[str] = []
    if "og:description" not in text and og_desc:
        add.append(f'<meta property="og:description" content="{og_desc}">')
    if "og:site_name" not in text:
        add.append('<meta property="og:site_name" content="직구가이드">')
    if "twitter:card" not in text:
        add += [
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:title" content="{og_title}">',
            f'<meta name="twitter:description" content="{og_desc}">',
            f'<meta name="twitter:image" content="{og_image}">',
        ]
    if not add:
        return text
    block = "\n".join(add)
    for anchor in (r'(<meta property="og:image"[^>]*>)', r'(<meta property="og:title"[^>]*>)'):
        m = re.search(anchor, text)
        if m:
            return text[: m.end()] + "\n" + block + text[m.end():]
    return text.replace("</head>", block + "\n</head>", 1)


# ---------------------------------------------------------------- 브랜드/SEO 메타 (2026-12-25)
# 파비콘·매니페스트는 루트 절대경로 한 벌로 통일한다. 구글이 홈이 아닌 하위 페이지를
# 크롤할 때도 같은 아이콘을 읽고, 네이버·다음·카카오톡 미리보기도 같은 파일을 쓴다.
ICON_LINKS = [
    '<link rel="shortcut icon" href="/favicon.ico">',
    '<link rel="icon" href="/favicon.ico" sizes="any">',
    '<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">',
    '<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">',
    '<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">',
    '<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">',
    '<link rel="manifest" href="/site.webmanifest">',
]
ICON_BLOCK = "\n".join(ICON_LINKS)
ICON_TAG_RE = re.compile(
    r'[ \t]*<link\b[^>]*\brel="(?:shortcut icon|icon|apple-touch-icon(?:-precomposed)?|manifest)"[^>]*>[ \t]*\n?',
    re.I,
)
ROBOTS_META = '<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">'
OG_BRAND_PATH = "/assets/og-home.jpg"
OG_BRAND_URL = f"{SITE}{OG_BRAND_PATH}"
OG_BRAND_ALT = f"직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기"


def ensure_icons(text: str) -> str:
    """전 페이지 <head> 의 아이콘·매니페스트 링크를 루트 절대경로 ICON_BLOCK 하나로 통일한다(멱등)."""
    if "</head>" not in text or ICON_BLOCK in text:
        return text
    text = ICON_TAG_RE.sub("", text)
    if '<link rel="stylesheet"' in text:
        return text.replace('<link rel="stylesheet"', ICON_BLOCK + '\n<link rel="stylesheet"', 1)
    return text.replace("</head>", ICON_BLOCK + "\n</head>", 1)


def ensure_robots_meta(text: str) -> str:
    """검색 결과 큰 이미지 미리보기·긴 스니펫을 허용하는 robots 메타를 넣는다.

    404.html 처럼 이미 noindex robots 메타가 있는 페이지는 건드리지 않는다.
    """
    if "</head>" not in text or '<meta name="robots"' in text:
        return text
    m = re.search(r'(<meta name="description"[^>]*>)', text)
    if m:
        return text[: m.end()] + "\n" + ROBOTS_META + text[m.end():]
    m = re.search(r'(<meta charset="utf-8">)', text)
    if m:
        return text[: m.end()] + "\n" + ROBOTS_META + text[m.end():]
    return text.replace("</head>", ROBOTS_META + "\n</head>", 1)


def _strip_meta(text: str, attr: str, key: str) -> str:
    return re.sub(rf'[ \t]*<meta\s+{attr}="{re.escape(key)}"[^>]*>[ \t]*\n?', "", text)


_IMG_DIM_CACHE: dict[str, tuple[int, int] | None] = {}


def _local_image_size(url: str) -> tuple[int, int] | None:
    """사이트 안의 이미지 URL → 실제 픽셀 크기(제품 사진은 900·800 등이 섞여 있다)."""
    path = url[len(SITE):] if url.startswith(SITE) else url
    path = path.split("?")[0]
    if path in _IMG_DIM_CACHE:
        return _IMG_DIM_CACHE[path]
    size: tuple[int, int] | None = None
    try:
        from PIL import Image
        with Image.open(ROOT / path.lstrip("/")) as im:
            size = im.size
    except Exception:
        size = None
    _IMG_DIM_CACHE[path] = size
    return size


def _title_of(text: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", text, re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def ensure_brand_og(text: str) -> str:
    """og:image·twitter:image 에 크기·종류·alt 를 붙이고, 로고(96px)를 쓰던 허브 페이지는
    1200x630 대표 OG 이미지로 승격한다. 제품 상세는 제품 사진(900x900)을 유지한다(멱등)."""
    if "</head>" not in text:
        return text
    og_img = _meta_value(text, "og:image")
    if not og_img:
        return text

    if og_img.startswith("/"):
        abs_img = SITE + og_img
        text = re.sub(
            r'(<meta\s+property="og:image"\s+content=")' + re.escape(og_img) + '(")',
            lambda m: m.group(1) + abs_img + m.group(2), text, count=1,
        )
        og_img = abs_img

    base = og_img.split("?")[0].lower()
    if base.endswith("/assets/logo.png") or base.endswith("/assets/og-home.jpg"):
        for attr, key in (("property", "og:image"), ("name", "twitter:image")):
            text = re.sub(
                rf'(<meta\s+{attr}="{key}"\s+content=")[^"]*(")',
                lambda m: m.group(1) + OG_BRAND_URL + m.group(2), text, count=1,
            )
        og_img = OG_BRAND_URL
        mtype, width, height, alt = "image/jpeg", "1200", "630", OG_BRAND_ALT
    elif "/assets/products/" in og_img:
        mtype = "image/jpeg"
        size = _local_image_size(og_img)
        width, height = (str(size[0]), str(size[1])) if size else ("900", "900")
        alt = _meta_value(text, "og:title") or _title_of(text)
    else:
        mtype = (
            "image/webp" if base.endswith(".webp") else
            "image/png" if base.endswith(".png") else
            "image/jpeg" if base.endswith((".jpg", ".jpeg")) else ""
        )
        width = height = ""
        alt = _meta_value(text, "og:title") or _title_of(text)
    alt = html.escape(alt, quote=True)

    for key in ("og:image:type", "og:image:width", "og:image:height", "og:image:alt"):
        text = _strip_meta(text, "property", key)
    text = _strip_meta(text, "name", "twitter:image:alt")

    extra = []
    if mtype:
        extra.append(f'<meta property="og:image:type" content="{mtype}">')
    if width:
        extra.append(f'<meta property="og:image:width" content="{width}">')
    if height:
        extra.append(f'<meta property="og:image:height" content="{height}">')
    if alt:
        extra.append(f'<meta property="og:image:alt" content="{alt}">')
    m = re.search(r'<meta\s+property="og:image"\s+content="[^"]*"\s*/?>', text)
    if m and extra:
        text = text[: m.end()] + "\n" + "\n".join(extra) + text[m.end():]
    tm = re.search(r'<meta\s+name="twitter:image"\s+content="[^"]*"\s*/?>', text)
    if tm and alt:
        text = text[: tm.end()] + f'\n<meta name="twitter:image:alt" content="{alt}">' + text[tm.end():]
    return text


def ensure_privacy_link(text: str, prefix: str) -> str:
    if "privacy/" in text or "</footer>" not in text:
        return text
    idx = text.rfind("</footer>")
    block = f'\n    <p class="foot-links"><a href="{prefix}privacy/">개인정보 처리방침</a></p>\n  '
    return text[:idx] + block + text[idx:]


def ensure_about_link(text: str, prefix: str) -> str:
    """푸터 '개인정보 처리방침' 앵커 바로 뒤에 '소개·검증 기준'(/about/) 링크를 이어 붙인다(멱등).

    전 페이지(홈·제품·카테고리·가이드·도구 등)의 푸터에 privacy 앵커가 정확히 한 번 있어
    그 앵커를 기준으로 넣는다. 이미 about 링크가 있으면 건드리지 않는다.
    """
    if f'href="{prefix}about/"' in text or 'href="/about/"' in text:
        return text
    for anchor, href in (
        (f'<a href="{prefix}privacy/">개인정보 처리방침</a>', f'{prefix}about/'),
        ('<a href="/privacy/">개인정보 처리방침</a>', '/about/'),
    ):
        if anchor in text:
            return text.replace(anchor, f'{anchor} · <a href="{href}">소개·검증 기준</a>', 1)
    return text


# ---------------------------------------------------------------- 우측 하단 제휴 플로팅 버튼 (2026-12-28)
# 전 페이지 오른쪽 아래 알리익스프레스(빨강)·테무(주황) 버튼을 같은 모양으로 넣는다.
# 링크 값은 data/floating_links.json 한 곳에서 읽는다(단일 데이터 소스).
FAB_START = "<!-- jg-fab:start -->"
FAB_END = "<!-- jg-fab:end -->"
FAB_DATA = ROOT / "data" / "floating_links.json"


def _load_fab_config() -> dict | None:
    try:
        return json.loads(FAB_DATA.read_text(encoding="utf-8"))
    except Exception:
        return None


def fab_html(cfg: dict, above_bar: bool = False, prefix: str = "") -> str:
    """알리·테무 플로팅 버튼 마크업. 페이지 안에 고정 하단 구매 바(sticky-buy)가 있으면
    모바일에서 그 위로 띄우도록 jg-fab--bar 클래스를 붙인다.
    버튼 안은 텍스트 대신 브랜드 앱 아이콘 이미지(assets/icons/*.webp, alt="")를 넣는다.
    테무 버튼에는 추천 코드를 data-copy-code 로 실어 클릭 시 share.js 가 클립보드로 복사한다."""
    ali = cfg["aliexpress"]
    temu = cfg["temu"]
    ali_url = html.escape(ali["url"], quote=True)
    temu_url = html.escape(temu["url"], quote=True)
    ali_icon = html.escape(ali.get("icon", "assets/icons/aliexpress.webp"), quote=True)
    temu_icon = html.escape(temu.get("icon", "assets/icons/temu.webp"), quote=True)
    ali_label = html.escape(ali.get("label", "알리 특가 보기"))
    temu_label = html.escape(temu.get("label", "테무 30%·쿠폰"))
    ali_tip = html.escape(ali.get("tip", "제휴"))
    temu_tip = html.escape(temu.get("tip", f"코드 {temu.get('code', '')} · 제휴"))
    temu_code = html.escape(str(temu.get("code", "")), quote=True)
    copy_attr = f' data-copy-code="{temu_code}"' if temu_code else ""
    copy_aria = f"추천 코드 {temu_code} 자동 복사, " if temu_code else ""
    copy_title = f" — 추천 코드 {temu_code} 자동 복사" if temu_code else ""
    cls = "jg-fab jg-fab--bar" if above_bar else "jg-fab"
    return (
        f'{FAB_START}\n'
        f'<div class="{cls}" id="jg-fab" role="complementary" aria-label="제휴 바로가기">\n'
        f'  <a class="jg-fab-btn jg-fab-ali" href="{ali_url}" target="_blank" rel="sponsored noopener noreferrer" '
        f'data-placement="floating_fab" data-ga="floating_fab" data-platform="aliexpress" '
        f'aria-label="알리익스프레스 특가 보기 — 제휴 링크, 새 창에서 열림" title="알리 특가 보기 — 제휴 링크 (새 창)">'
        f'<img class="jg-fab-img" src="{prefix}{ali_icon}" width="44" height="44" alt="" aria-hidden="true" decoding="async">'
        f'<span class="jg-fab-tip">{ali_label} <em>{ali_tip}</em></span></a>\n'
        f'  <a class="jg-fab-btn jg-fab-temu" href="{temu_url}" target="_blank" rel="sponsored noopener noreferrer"{copy_attr} '
        f'data-placement="floating_fab" data-ga="floating_fab" data-platform="temu" '
        f'aria-label="테무 30% 할인·150,000원 쿠폰 — {copy_aria}제휴 링크, 새 창에서 열림" '
        f'title="테무 30%·쿠폰{copy_title} · 제휴 링크 (새 창)">'
        f'<img class="jg-fab-img" src="{prefix}{temu_icon}" width="44" height="44" alt="" aria-hidden="true" decoding="async">'
        f'<span class="jg-fab-tip">{temu_label} <em>{temu_tip}</em></span></a>\n'
        f'</div>\n'
        f'{FAB_END}'
    )


def ensure_fab(text: str, cfg: dict | None, prefix: str = "") -> str:
    """전 페이지에 플로팅 버튼 블록을 넣는다(멱등 — 이미 있으면 같은 위치에서 최신 값으로 교체)."""
    if not cfg or "</body>" not in text:
        return text
    block = fab_html(cfg, above_bar='class="sticky-buy"' in text, prefix=prefix)
    if FAB_START in text and FAB_END in text:
        a = text.index(FAB_START)
        b = text.index(FAB_END, a) + len(FAB_END)
        return text[:a] + block + text[b:]
    idx = text.rfind("</body>")
    return text[:idx] + block + "\n" + text[idx:]


# 정적 도구·가이드 페이지 상단 로고 alt 에 결합할 네이버 핵심 검색어 (data/naver_keywords.json 조사)
STATIC_LOGO_TOPICS = {
    "calculator": "해외직구 관부가세 계산기",
    "tracking": "해외직구 통관조회",
    "sizechart": "해외직구 사이즈표",
    "salecalendar": "알리익스프레스 세일 달력",
    "charger-match": "USB-C PD 충전기·케이블 조합기",
    "guide": "알리익스프레스 직구하는법·직구 초보 가이드",
}


def _logo_tag(chunk: str, size: str) -> str:
    if re.search(r"\bwidth\s*=", chunk):
        return chunk
    return re.sub(r'(<img [^>]*?)\s*(/?>)', rf'\1 width="{size}" height="{size}" \2', chunk, count=1)


def ensure_logo_dims(text: str) -> str:
    """doc-brand(28px) · seo-brand(24px) 로고 <img> 에 width/height 를 넣어 레이아웃 이동(CLS)을 막는다."""
    if "assets/logo.png" not in text:
        return text
    text = re.sub(r'(<a class="doc-brand"[^>]*>\s*<img [^>]*assets/logo\.png[^>]*>)',
                  lambda m: _logo_tag(m.group(1), "28"), text)
    text = re.sub(r'(<a class="seo-brand"[^>]*>\s*<img [^>]*assets/logo\.png[^>]*>)',
                  lambda m: _logo_tag(m.group(1), "24"), text)
    return text


_PROD_IMG_RE = re.compile(r"assets/products/(\d{3})\.jpg")


def ensure_card_thumb(text: str) -> tuple[str, int]:
    """카드 안 제품 사진(정적 HTML 에 남아 있는 것)을 경량 썸네일(assets/products/t/NNN.webp)로 바꾸고
    width/height 를 채운다. 제품 상세 대표 이미지(<div class="prod-img"> 안)는 원본을 유지한다."""
    if "assets/products/" not in text:
        return text, 0
    count = 0

    def swap_img(m: re.Match) -> str:
        nonlocal count
        tag = m.group(0)
        if 'assets/products/t/' in tag or 'width="900"' in tag:
            return tag

        def repl(mm: re.Match) -> str:
            nonlocal count
            stem = mm.group(1)
            rel = f"assets/products/t/{stem}.webp"
            if not (ROOT / rel).exists():
                return mm.group(0)
            count += 1
            return f"assets/products/t/{stem}.webp"

        new = _PROD_IMG_RE.sub(repl, tag)
        if new != tag and not re.search(r"\bwidth\s*=", new):
            new = re.sub(r"(<img [^>]*?)\s*(/?>)", r'\1 width="400" height="400" \2', new, count=1)
        return new

    # 제품 상세 대표 이미지는 CSS 클래스로 구분: prod-img 안 img 는 원본 유지
    parts = re.split(r'(<div class="prod-img">.*?</div>)', text, flags=re.S)
    for i, part in enumerate(parts):
        if i % 2 == 1:
            continue  # prod-img 블록은 그대로
        parts[i] = re.sub(r"<img [^>]*assets/products/[^>]*>", swap_img, part)
    return "".join(parts), count


def ensure_doc_logo_alt(text: str, rel_dir: str = "") -> str:
    """정적 페이지(doc-brand)의 빈 alt 로고를 페이지 핵심 검색어와 결합한 alt 로 채운다.

    build_pages·build_content 가 만드는 페이지는 각 빌더가 alt 를 직접 넣으므로 여기서는
    손대지 않는다. 정적 HTML(가이드·도구 페이지)만 빈 alt 로 남기 때문이다.
    """
    if 'class="doc-brand"' not in text:
        return text
    if not re.search(r'<a class="doc-brand"[^>]*>\s*<img [^>]*alt=""', text):
        return text
    top = rel_dir.split("/")[0] if rel_dir not in ("", ".") else ""
    topic = STATIC_LOGO_TOPICS.get(top, "") if rel_dir == top else ""
    if not topic:
        m = re.search(r'<h1[^>]*class="doc-title"[^>]*>(.*?)</h1>', text, flags=re.S)
        topic = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""
    if not topic:
        t = re.search(r"<title>(.*?)</title>", text, flags=re.S)
        topic = re.sub(r"\s*\|.*$", "", re.sub(r"<[^>]+>", "", t.group(1))).strip() if t else ""
    if not topic:
        return text
    alt = html.escape(f"직구가이드 로고 — {topic}", quote=True)
    return re.sub(
        r'(<a class="doc-brand"[^>]*>\s*<img [^>]*alt=")(")',
        lambda mm: mm.group(1) + alt + mm.group(2),
        text,
        count=1,
    )


def run(verbose: bool = True) -> dict[str, int]:
    stats = {"files": 0, "counts": 0, "wording": 0, "adsense": 0, "rss": 0, "share": 0, "privacy": 0, "logo_alt": 0, "fab": 0}
    fab_cfg = _load_fab_config()
    # 제품 수가 바뀌었으면 파비콘·OG 이미지의 "N개" 문구와 매니페스트를 다시 만든다
    try:
        import build_brand_assets
        build_brand_assets.ensure_current()
    except Exception as e:  # 이미지 도구가 없어도 HTML 정리는 계속한다
        print(f"finalize: brand asset check skipped ({e})")
    for path in _html_files() + _text_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        orig = text
        before = text
        text = normalize_counts(text)
        if text != before:
            stats["counts"] += 1
        before = text
        text = normalize_wording(text)
        text = sync_price_date(text)
        if text != before:
            stats["wording"] += 1
        if path.suffix == ".html":
            prefix = _rel_prefix(path)
            before = text
            text, _ct = ensure_card_thumb(text)
            if _ct:
                stats["card_thumb"] = stats.get("card_thumb", 0) + 1
            text = ensure_logo_dims(text)
            text = ensure_doc_logo_alt(text, str(path.relative_to(ROOT).parent).replace("\\", "/"))
            if text != before:
                stats["logo_alt"] += 1
            before = text
            text = ensure_adsense_meta(text)
            if text != before:
                stats["adsense"] += 1
            before = text
            text = ensure_social_meta(text)
            if text != before:
                stats["social"] = stats.get("social", 0) + 1
            before = text
            text = ensure_icons(text)
            if text != before:
                stats["icons"] = stats.get("icons", 0) + 1
            before = text
            text = ensure_robots_meta(text)
            if text != before:
                stats["robots"] = stats.get("robots", 0) + 1
            before = text
            text = ensure_brand_og(text)
            if text != before:
                stats["og"] = stats.get("og", 0) + 1
            before = text
            text = ensure_head_links(text)
            if text != before:
                stats["rss"] += 1
            before = text
            text = ensure_share_js(text, prefix)
            if text != before:
                stats["share"] += 1
            before = text
            text = ensure_privacy_link(text, prefix)
            if text != before:
                stats["privacy"] += 1
            before = text
            text = ensure_about_link(text, prefix)
            if text != before:
                stats["about_link"] = stats.get("about_link", 0) + 1
            before = text
            text = ensure_fab(text, fab_cfg, prefix)
            if text != before:
                stats["fab"] += 1
        if text != orig:
            import os
            if os.environ.get("JG_DEBUG"):
                print("CHANGED:", path)
            path.write_text(text, encoding="utf-8")
            stats["files"] += 1
    # 10) 전 페이지 styles.css·app.js·share.js ?v= 해시를 현재 값으로 통일
    #     (build_tools·build_privacy 등이 템플릿에서 페이지를 다시 쓸 때 ?v= 가 빠지는 회귀를 막는다)
    try:
        import build_content
        stats["css_version"] = build_content.apply_css_version()
    except Exception as e:  # 해시 보정이 실패해도 나머지 정리는 마친다
        print(f"finalize: css version step skipped ({e})")
    if verbose:
        show = {k: 0 for k in ("files", "counts", "wording", "adsense", "rss", "share", "privacy",
                               "logo_alt", "social", "icons", "robots", "og")}
        show.update(stats)
        print(
            "finalize: {files} files updated · counts {counts} · wording {wording} · "
            "adsense meta {adsense} · rss {rss} · share.js {share} · privacy link {privacy} · "
            "logo alt {logo_alt} · icons {icons} · robots {robots} · og {og} · fab {fab}".format(**show)
        )
    return stats


def main() -> None:
    run()


if __name__ == "__main__":
    sys.exit(main())

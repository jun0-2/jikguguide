#!/usr/bin/env python3
"""생성된 모든 페이지의 마지막 정리 단계.

    python3 tools/finalize_output.py

1) 페이지별 제품 수 표기를 len(products) 로 통일 (메뉴·푸터·메타·본문의 '261개'/'311개')
2) '최저가' 표현을 '알리 현재 판매가 확인' 계열로 교체
3) <head> 에 RSS 피드 링크가 없으면 삽입
4) share.js 가 없으면 삽입 (GA4 이벤트 공통 수집)
5) 푸터에 개인정보 처리방침 링크가 없으면 삽입
"""
from __future__ import annotations

import html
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
    known = sorted({"261", "311", "314", "295", count}, key=len, reverse=True)
    num = "|".join(known)
    # '제품 261개', '전체 311개 보기', '꿀템 311개를', '(311종)' 등 — 숫자+개/종
    text = re.sub(rf"(?<![\d.,$])({num})(\s?)(개|종)", rf"{count}\2\3", text)
    # <b>311</b><span>제품</span> 같은 통계 표기
    text = re.sub(rf"(?<![\d.,$])({num})(</b><span>제품</span>)", rf"{count}\2", text)
    return text


def sync_price_date(text: str) -> str:
    """본문·푸터에 남은 '가격 확인일: YYYY-MM-DD' 를 data/site_meta.json 값으로 맞춘다."""
    return re.sub(r"가격 확인일: \d{4}-\d{2}-\d{2}", f"가격 확인일: {PRICE_CHECKED}", text)


def normalize_wording(text: str) -> str:
    for old, new in WORDING:
        text = text.replace(old, new)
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


def ensure_privacy_link(text: str, prefix: str) -> str:
    if "privacy/" in text or "</footer>" not in text:
        return text
    idx = text.rfind("</footer>")
    block = f'\n    <p class="foot-links"><a href="{prefix}privacy/">개인정보 처리방침</a></p>\n  '
    return text[:idx] + block + text[idx:]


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
    stats = {"files": 0, "counts": 0, "wording": 0, "adsense": 0, "rss": 0, "share": 0, "privacy": 0, "logo_alt": 0}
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
        if text != orig:
            import os
            if os.environ.get("JG_DEBUG"):
                print("CHANGED:", path)
            path.write_text(text, encoding="utf-8")
            stats["files"] += 1
    if verbose:
        print(
            "finalize: {files} files updated · counts {counts} · wording {wording} · "
            "adsense meta {adsense} · rss {rss} · share.js {share} · privacy link {privacy} · logo alt {logo_alt}".format(**stats)
        )
    return stats


def main() -> None:
    run()


if __name__ == "__main__":
    sys.exit(main())

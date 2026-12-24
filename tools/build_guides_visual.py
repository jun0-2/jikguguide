#!/usr/bin/env python3
"""정적 가이드 16편 · /guide/ 목록 · 정적 도구 페이지(계산기·통관조회·사이즈표)에
대표 이미지·인라인 도해·관련 제품 스트립·관련 링크 카드를 넣는다.

    python3 tools/build_guides_visual.py

- 가이드 페이지는 별도 빌더 없이 site/guide/{slug}/index.html 로 직접 관리되므로
  이 스크립트가 HTML 에 idempotent 하게 끼워 넣는다(이미 들어 있으면 건너뜀).
- 매거진·비교표·브랜드·Q&A·제품 상세·세일달력·충전기조합은 각 빌더가 직접 출력한다.
"""
from __future__ import annotations

import posixpath
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import alt_text  # noqa: E402
import related  # noqa: E402

ROOT = HERE.parent
TAG_RE = re.compile(r"<[^>]+>")


def resolve(target: str, page_path: str) -> str | None:
    target = (target or "").strip()
    if not target or target.startswith(("http://", "https://", "#", "mailto:", "tel:", "javascript:")):
        return None
    clean = target.split("#")[0].split("?")[0]
    if not clean:
        return None
    if clean.startswith("/"):
        p = posixpath.normpath(clean)
    else:
        p = posixpath.normpath(posixpath.join(page_path, clean))
    if not p.endswith("/"):
        p += "/"
    if not p.startswith("/"):
        p = "/" + p
    return p


def thumb_for(target_path: str, prefix: str) -> tuple[str, str] | None:
    if target_path in related.PAGES:
        return related.thumb_src(target_path, prefix)
    m = re.fullmatch(r"/p/(\d+)/", target_path)
    if m:
        n = int(m.group(1))
        p = related.BY_N.get(n)
        if p and p.get("img"):
            return f"{prefix}{p['img']}", alt_text.product_card_alt(p)
    return None


def enrich_link_cards(text: str, page_path: str, prefix: str) -> tuple[str, int]:
    """<a class="link-card" href="..."> 안에 대상 페이지·제품의 썸네일을 넣는다."""
    pat = re.compile(r'<a class="link-card" href="([^"]+)"([^>]*)>(\s*)(<span class="link-thumb">)?')

    def repl(m: re.Match) -> str:
        if m.group(4):
            return m.group(0)
        tp = resolve(m.group(1), page_path)
        t = thumb_for(tp, prefix) if tp else None
        if not t:
            return m.group(0)
        img, alt = t
        thumb = (
            f'<span class="link-thumb"><img src="{related.esc(img)}" alt="{related.esc(alt)}" '
            f'loading="lazy" decoding="async"></span>{m.group(3)}'
        )
        return f'<a class="link-card" href="{m.group(1)}"{m.group(2)}>{m.group(3)}{thumb}'

    out, n = pat.subn(repl, text)
    return out, n


# ---------------------------------------------------------------- 가이드 본문

def _body_bounds(text: str) -> tuple[int, int] | None:
    start_m = re.search(r'<div class="article-body" id="body">', text)
    if not start_m:
        return None
    start = start_m.end()
    end = text.find("\n    </div>", start)
    if end < 0:
        return None
    return start, end


def insert_guide_blocks(text: str, slug: str, prefix: str) -> tuple[str, int]:
    page_path = f"/guide/{slug}/"
    blocks = related.GUIDE_INLINE.get(slug, [])
    added = 0
    for i, b in enumerate(blocks):
        key = f"g-{slug}-{i}"
        if f'data-jg="{key}"' in text:
            continue
        if "stem" in b:
            key_name = b["stem"]
            if key_name in text and f'data-jg="{key}"' not in text:
                # 이미 같은 일러스트가 들어 있으면 중복 삽입 방지
                pass
            frag = related.inline_figure(key_name, b["alt"], b["caption"], prefix, key=key)
        elif "products" in b:
            frag = related.product_strip(b["products"], prefix, b.get("heading", ""), key=key)
        else:
            continue
        bounds = _body_bounds(text)
        if not bounds:
            break
        start, end = bounds
        before = b.get("before", "END")
        if before == "END":
            ins = end
            new = f"\n      {frag}"
        else:
            body = text[start:end]
            h2s = list(re.finditer(r"<h2[^>]*>(.*?)</h2>", body, re.S))
            target = None
            for hm in h2s:
                if TAG_RE.sub("", hm.group(1)).strip().startswith(before):
                    target = start + hm.start()
                    break
            if target is None:
                ins = end
                new = f"\n      {frag}"
            else:
                ins = target
                new = f"{frag}\n      "
        text = text[:ins] + new + text[ins:]
        added += 1
    return text, added


def add_hero(text: str, page_path: str, prefix: str) -> tuple[str, int]:
    if 'class="doc-hero' in text:
        return text, 0
    hero = related.hero_html(page_path, prefix)
    if not hero:
        return text, 0
    m = re.search(r'<div class="doc-head[^"]*">.*?</div>[ \t]*\n', text, re.S)
    if not m:
        return text, 0
    return text[:m.end()] + f"  {hero}\n\n" + text[m.end():], 1


def replace_related_section(text: str, page_path: str, prefix: str, heading: str = "") -> tuple[str, int]:
    if "data-jg-related" in text:
        return text, 0
    if heading:
        hub = related.related_hub(page_path, prefix, heading=heading)
    else:
        hub = related.related_hub(page_path, prefix)
    if not hub:
        return text, 0
    m = re.search(r'[ \t]*<section[^>]*>\s*<h2 class="doc-h2">이어서 읽기</h2>.*?</section>\s*', text, re.S)
    if m:
        return text[:m.start()] + "  " + hub + "\n\n" + text[m.end():], 1
    fm = re.search(r'[ \t]*<footer class="article-foot">', text)
    if fm:
        return text[:fm.start()] + "  " + hub + "\n\n" + text[fm.start():], 1
    return text, 0


def patch_guide(slug: str) -> dict:
    path = ROOT / "guide" / slug / "index.html"
    text = path.read_text(encoding="utf-8")
    orig = text
    prefix = "../../"
    page_path = f"/guide/{slug}/"
    stats = {"hero": 0, "inline": 0, "related": 0, "thumbs": 0}
    text, stats["hero"] = add_hero(text, page_path, prefix)
    text, stats["inline"] = insert_guide_blocks(text, slug, prefix)
    text, stats["related"] = replace_related_section(text, page_path, prefix)
    text, stats["thumbs"] = enrich_link_cards(text, page_path, prefix)
    if text != orig:
        path.write_text(text, encoding="utf-8")
    return stats


# ---------------------------------------------------------------- /guide/ 목록

def patch_guide_index() -> dict:
    path = ROOT / "guide" / "index.html"
    text = path.read_text(encoding="utf-8")
    orig = text
    stats = {"thumbs": 0, "related": 0}
    if 'class="guide-thumb"' not in text:
        pat = re.compile(
            r'(<a class="guide-card" href=")([^"]+)(" data-cat="[^"]*">)\n(.*?)\n      </a>',
            re.S,
        )

        def repl(m: re.Match) -> str:
            href = m.group(2)
            tp = resolve(href, "/guide/")
            t = related.thumb_src(tp, "../") if tp in related.PAGES else ("", "")
            if not t[0]:
                return m.group(0)
            inner = "\n".join("  " + line for line in m.group(4).split("\n"))
            stats["thumbs"] += 1
            return (
                f'{m.group(1)}{href}{m.group(3)}\n'
                f'        <img class="guide-thumb" src="{related.esc(t[0])}" alt="{related.esc(t[1])}" '
                f'loading="lazy" decoding="async">\n'
                f'        <span class="guide-body">\n{inner}\n        </span>\n      </a>'
            )

        text = pat.sub(repl, text)
    text, stats["related"] = replace_related_section(
        text, "/guide/", "../", heading="함께 보면 좋은 비교표·매거진·직구 도구"
    )
    if text != orig:
        path.write_text(text, encoding="utf-8")
    return stats


# ---------------------------------------------------------------- 정적 도구

STATIC_TOOLS = ["calculator", "tracking", "sizechart"]


def patch_static_tool(slug: str) -> dict:
    path = ROOT / slug / "index.html"
    text = path.read_text(encoding="utf-8")
    orig = text
    page_path = f"/{slug}/"
    prefix = "../"
    stats = {"related": 0, "thumbs": 0}
    text, stats["thumbs"] = enrich_link_cards(text, page_path, prefix)
    if "data-jg-related" not in text:
        hub = related.related_hub(page_path, prefix)
        fm = re.search(r'[ \t]*<footer class="article-foot">', text)
        if hub and fm:
            text = text[: fm.start()] + "  " + hub + "\n\n" + text[fm.start():]
            stats["related"] = 1
    if text != orig:
        path.write_text(text, encoding="utf-8")
    return stats


def main() -> None:
    total = {"hero": 0, "inline": 0, "related": 0, "thumbs": 0}
    for slug in related.GUIDE_INLINE:
        s = patch_guide(slug)
        for k in total:
            total[k] += s.get(k, 0)
    s = patch_guide_index()
    for k in ("related", "thumbs"):
        total[k] += s.get(k, 0)
    for slug in STATIC_TOOLS:
        s = patch_static_tool(slug)
        for k in ("related", "thumbs"):
            total[k] += s.get(k, 0)
    print("guides visual:", total)


if __name__ == "__main__":
    main()

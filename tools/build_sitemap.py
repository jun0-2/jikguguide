#!/usr/bin/env python3
"""sitemap.xml 생성 — 실제 HTML 콘텐츠 해시가 바뀐 URL 만 lastmod 갱신.

    python3 tools/build_sitemap.py

- 사이트 폴더의 모든 index.html + llms.txt / llms-full.txt / rss.xml 을 URL 로 잡는다(파일이 곧 SSOT).
- data/sitemap_state.json 에 URL 별 {hash, lastmod} 를 기록한다.
- 해시가 같으면 예전 lastmod 를 유지하고, 달라진 URL 만 오늘 날짜로 갱신한다.
- 변경된 URL 목록을 돌려주므로 tools/ping_indexnow.py 가 검색엔진 전송에 쓴다.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from site_data import BY_N, META, SITE
import price_level

ROOT = Path(__file__).resolve().parent.parent
STATE_PATH = ROOT / "data" / "sitemap_state.json"

SKIP_DIRS = {"tools", ".git", "node_modules", "__pycache__"}


def _rules(url: str) -> tuple[str, str]:
    """(changefreq, priority) — URL 모양으로 정한다."""
    path = url[len(SITE):]
    if path in ("/", ""):
        return "daily", "1.0"
    if path.startswith("/p/"):
        return "weekly", "0.8"
    if path.startswith("/c/"):
        return "weekly", "0.9"
    if path in ("/qna/",):
        return "daily", "0.9"
    if path in ("/calculator/", "/tracking/", "/sizechart/", "/salecalendar/", "/drops/", "/temu-deals/", "/charger-match/", "/guide/"):
        return "weekly", "0.9"
    if path in ("/llms.txt", "/llms-full.txt", "/rss.xml"):
        return "daily", "0.7"
    if path in ("/privacy/", "/about/"):
        return "monthly", "0.4"
    return "weekly", "0.8"


def collect(root: Path = ROOT) -> dict[str, Path]:
    urls: dict[str, Path] = {}
    for f in root.rglob("index.html"):
        rel = f.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts[:-1]):
            continue
        parent = str(rel.parent).replace("\\", "/")
        if parent.startswith("p/"):
            # 검색 색인 품질 게이트(price_level.indexable_product 단일 소스) — 판매 불가(UNAVAILABLE) 또는
            # 상세 보강(product_details.json)이 없는 자동 생성 페이지는 sitemap 에서 뺀다.
            # build_pages.py 가 같은 함수로 그 페이지들에 meta robots noindex, follow 를 넣는다.
            try:
                prod = BY_N.get(int(parent[2:]))
            except ValueError:
                prod = None
            if prod is not None and not price_level.indexable_product(prod):
                continue
        url = f"{SITE}/" if parent == "." else f"{SITE}/{parent}/"
        urls[url] = f
    for name in ("llms.txt", "llms-full.txt", "rss.xml"):
        p = root / name
        if p.exists():
            urls[f"{SITE}/{name}"] = p
    return urls


def write(today: str | None = None) -> tuple[int, list[str]]:
    import datetime as _dt

    today = today or _dt.date.today().isoformat()
    state: dict = {"urls": {}}
    if STATE_PATH.exists():
        try:
            state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            state = {"urls": {}}
    prev = state.get("urls", {})

    files = collect()
    new_state: dict[str, dict] = {}
    changed: list[str] = []
    for url, path in files.items():
        digest = hashlib.md5(path.read_bytes()).hexdigest()
        old = prev.get(url) or {}
        if old.get("hash") == digest and old.get("lastmod"):
            lastmod = old["lastmod"]
        else:
            lastmod = today
            if old:
                changed.append(url)
            else:
                changed.append(url)   # 신규 URL 도 전송 대상
        new_state[url] = {"hash": digest, "lastmod": lastmod}

    ordered = sorted(files, key=lambda u: (u != f"{SITE}/", u.count("/"), u))
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for url in ordered:
        freq, prio = _rules(url)
        lines.append(
            f"  <url><loc>{url}</loc><lastmod>{new_state[url]['lastmod']}</lastmod>"
            f"<changefreq>{freq}</changefreq><priority>{prio}</priority></url>"
        )
    lines.append("</urlset>\n")
    (ROOT / "sitemap.xml").write_text("\n".join(lines), encoding="utf-8")

    STATE_PATH.write_text(
        json.dumps(
            {
                "updated": today,
                "note": "URL 별 콘텐츠 해시. 해시가 바뀐 URL만 sitemap.xml lastmod 를 갱신하고 IndexNow 로 보낸다.",
                "urls": dict(sorted(new_state.items())),
            },
            ensure_ascii=False,
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )
    return len(files), changed


def main() -> None:
    total, changed = write()
    print(f"sitemap.xml: {total} URLs, {len(changed)} changed since last build")
    for u in changed[:15]:
        print("  ~", u)
    if len(changed) > 15:
        print(f"  … 외 {len(changed) - 15}건")


if __name__ == "__main__":
    sys.exit(main())

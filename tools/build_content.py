#!/usr/bin/env python3
"""브랜드관(/brands/) · 비교표(/curations/) · 매거진(/magazine/) 14개 페이지를 만든다.

    python3 tools/build_content.py

제품 정보는 data/products.json 만 읽는다. 새 제품·가격을 코드에 직접 쓰지 않는다.
styles.css 가 바뀌면 모든 index.html 의 `styles.css?v=` 값을 새 해시로 바꿔
배포 직후 예전 CSS가 캐시에 남는 문제를 막는다.
"""
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / "content"))

import brands  # noqa: E402
import curations  # noqa: E402
import magazine  # noqa: E402
import related  # noqa: E402


def css_version() -> str:
    """styles.css + app.js + share.js 묶음 해시 — 하나만 바뀌어도 버전이 올라간다."""
    h = hashlib.md5()
    for name in ("styles.css", "app.js", "share.js"):
        f = ROOT / name
        if f.exists():
            h.update(f.read_bytes())
    return h.hexdigest()[:10]


def apply_css_version() -> int:
    """모든 index.html 의 styles.css 링크에 현재 CSS 해시를 붙인다."""
    ver = css_version()
    changed = 0
    for f in ROOT.rglob("index.html"):
        text = f.read_text(encoding="utf-8")
        if "styles.css" not in text:
            continue
        new = re.sub(r'href="((?:\.\./)*)styles\.css(?:\?v=[\w.]+)?"', rf'href="\1styles.css?v={ver}"', text)
        new = re.sub(r'src="((?:\.\./)*)app\.js(?:\?v=[\w.]+)?"', rf'src="\1app.js?v={ver}"', new)
        new = re.sub(r'src="((?:\.\./)*)share\.js(?:\?v=[\w.]+)?"', rf'src="\1share.js?v={ver}"', new)
        if new != text:
            f.write_text(new, encoding="utf-8")
            changed += 1
    return changed


def rebuild(verbose: bool = True) -> list[str]:
    urls: list[str] = []
    urls += brands.build()
    urls += curations.build()
    urls += magazine.build()
    # 2026-12-24 시안성 고도화 — 대표 이미지 · 목록 썸네일 · 관련 링크 카드
    for u in urls:
        f = ROOT / u / "index.html"
        if f.exists():
            related.apply_visuals_to_file(f)
    apply_css_version()
    if verbose:
        print(f"Generated {len(urls)} content pages (css v{css_version()}):")
        for u in urls:
            print(f"  /{u}")
    return urls


def main() -> None:
    rebuild()


if __name__ == "__main__":
    main()

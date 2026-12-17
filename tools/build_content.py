#!/usr/bin/env python3
"""브랜드관(/brands/) · 비교표(/curations/) · 매거진(/magazine/) 14개 페이지를 만든다.

    python3 tools/build_content.py

제품 정보는 data/products.json 만 읽는다. 새 제품·가격을 코드에 직접 쓰지 않는다.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "content"))

import brands  # noqa: E402
import curations  # noqa: E402
import magazine  # noqa: E402


def main() -> None:
    urls: list[str] = []
    urls += brands.build()
    urls += curations.build()
    urls += magazine.build()
    print(f"Generated {len(urls)} content pages:")
    for u in urls:
        print(f"  /{u}")


if __name__ == "__main__":
    main()

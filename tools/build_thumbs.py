#!/usr/bin/env python3
"""제품 카드용 경량 썸네일 생성기 — assets/products/t/{번호}.webp

    python3 tools/build_thumbs.py [--force]

원본 assets/products/{번호}.jpg (평균 90KB, 900px)를 카드 표시 폭(≤480px)에 맞춰
400px 폭 WebP(q74)로 줄인다(평균 15~25KB). 홈 그리드·Q&A·매거진·관련 카드가 쓴다.
제품 상세(/p/n/) 대표 이미지는 원본을 그대로 쓴다.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "products"
DST = SRC / "t"
WIDTH = 400
QUALITY = 74


def make(force: bool = False) -> tuple[int, int]:
    DST.mkdir(parents=True, exist_ok=True)
    made = skipped = 0
    for src in sorted(SRC.glob("*.jpg")):
        dst = DST / f"{src.stem}.webp"
        if dst.exists() and not force and dst.stat().st_mtime >= src.stat().st_mtime:
            skipped += 1
            continue
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        if im.width > WIDTH:
            h = max(1, round(im.height * WIDTH / im.width))
            im = im.resize((WIDTH, h), Image.LANCZOS)
        im.save(dst, "WEBP", quality=QUALITY, method=4)
        made += 1
    return made, skipped


def main() -> None:
    force = "--force" in sys.argv
    made, skipped = make(force)
    total = sum(p.stat().st_size for p in DST.glob("*.webp"))
    print(f"thumbs: made {made}, skipped {skipped}, {len(list(DST.glob('*.webp')))} files, {total/1024/1024:.1f}MB")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""브랜드 아이콘(파비콘)·앱 매니페스트·대표 OG 이미지를 제품 수에 맞춰 만든다.

    python3 tools/build_brand_assets.py

생성 파일 (사이트 루트 기준)
  /favicon.ico              멀티 사이즈(16·32·48) ICO
  /favicon-48x48.png        48x48  (Google 권장: 48 배수 정사각형)
  /favicon-96x96.png        96x96
  /favicon-192x192.png      192x192 (안드로이드 홈 화면·PWA)
  /apple-touch-icon.png     180x180 (iOS)
  /assets/brand-logo-512.png 512x512 (Organization.logo · manifest 512)
  /site.webmanifest         웹 앱 매니페스트 (name/short_name 직구가이드)
  /assets/og-home.jpg       1200x630 대표 공유 이미지 (OG·트위터·카카오톡·네이버)

디자인
  빨간 브랜드 바탕(#E52528) + 흰 링 + 흰 말풍선 안의 빨간 체크 —
  기존 로고(logo-256.png)의 심볼을 살려 18px 원형에서도 또렷하도록 글자를 뺀
  고대비 정사각형 아이콘으로 그린다.
  OG 이미지의 "추천제품 N개" 문구는 data/products.json 의 제품 수(COUNT)를 따른다.
  제품 수가 바뀌면 finalize_output.py 가 이 스크립트를 다시 실행한다.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from site_data import COUNT, SITE

ROOT = Path(__file__).resolve().parent.parent
STATE_PATH = ROOT / "data" / "brand_assets.json"

RED = (229, 37, 40, 255)        # #E52528
RED_DEEP = (188, 24, 28, 255)   # 그라디언트 끝
WHITE = (255, 255, 255, 255)
FONT_KR = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

OG_IMAGE_PATH = "/assets/og-home.jpg"
OG_IMAGE_URL = f"{SITE}{OG_IMAGE_PATH}"
OG_WIDTH, OG_HEIGHT = 1200, 630


def og_alt() -> str:
    return f"직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기"


# ---------------------------------------------------------------- symbol ----

def _draw_symbol(draw: ImageDraw.ImageDraw, size: int, *, rounded: bool, bg: bool = True) -> None:
    """1024 기준 좌표를 size 에 맞춰 그린다 (정사각형 심볼).

    bg=False 이면 빨간 바탕 없이 흰 링·말풍선만 투명 배경 위에 그린다(OG 이미지용).
    """
    s = size / 1024.0

    def p(v: float) -> float:
        return v * s

    # 1) 빨간 바탕 — 둥근 사각형(파비콘) 또는 꽉 찬 사각형(iOS)
    if bg:
        if rounded:
            draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=p(210), fill=RED)
        else:
            draw.rectangle([0, 0, size - 1, size - 1], fill=RED)

    # 2) 흰 링 (기존 로고의 테두리 원)
    cx = cy = p(512)
    r_out, r_in = p(478), p(438)
    draw.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=WHITE)
    draw.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=RED if bg else (0, 0, 0, 0))

    # 3) 흰 말풍선 (꼬리는 왼쪽 아래)
    bx, by = p(512), p(488)
    rx, ry = p(292), p(268)
    draw.ellipse([bx - rx, by - ry, bx + rx, by + ry], fill=WHITE)
    # 꼬리: 원의 왼쪽 아래(약 200°~250°)에서 아래로 뻗는 삼각형
    import math
    a1, a2 = math.radians(118), math.radians(162)
    tip = (p(372), p(806))
    p1 = (bx + rx * math.cos(a1), by + ry * math.sin(a1))
    p2 = (bx + rx * math.cos(a2), by + ry * math.sin(a2))
    draw.polygon([p1, tip, p2], fill=WHITE)
    # 꼬리와 원 사이 이음새의 빨간 틈 제거
    draw.ellipse([bx - rx + p(30), by - ry + p(30), bx + rx - p(30), by + ry - p(30)], fill=WHITE)

    # 4) 빨간 체크 — 굵고 둥근 획
    stroke = p(78)
    pts = [(p(392), p(486)), (p(476), p(578)), (p(642), p(384))]
    draw.line(pts, fill=RED, width=int(stroke), joint="curve")
    for x, y in pts:
        draw.ellipse([x - stroke / 2, y - stroke / 2, x + stroke / 2, y + stroke / 2], fill=RED)


def _symbol_image(size: int, *, rounded: bool = True, bg: bool = True, supersample: int = 4) -> Image.Image:
    frame = Image.new("RGBA", (1024 * supersample, 1024 * supersample), (0, 0, 0, 0))
    _draw_symbol(ImageDraw.Draw(frame), 1024 * supersample, rounded=rounded, bg=bg)
    return frame.resize((size, size), Image.LANCZOS)


# -------------------------------------------------------------- og image ----

def _font(px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_KR, px)


def _bold_text(draw: ImageDraw.ImageDraw, xy, text, font, fill, bold: int) -> None:
    """Noto Sans Regular 한 가지뿐이라 stroke_width 로 굵기를 흉내 낸다."""
    draw.text(xy, text, font=font, fill=fill, stroke_width=bold, stroke_fill=fill)


def build_og(path: Path) -> None:
    W, H = OG_WIDTH, OG_HEIGHT
    img = Image.new("RGB", (W, H), RED[:3])
    px = img.load()
    # 왼쪽 위 밝은 빨강 → 오른쪽 아래 짙은 빨강 대각선 그라디언트
    for y in range(H):
        for x in range(W):
            t = (x / W * 0.55 + y / H * 0.45)
            r = int(RED[0] + (RED_DEEP[0] - RED[0]) * t)
            g = int(RED[1] + (RED_DEEP[1] - RED[1]) * t)
            b = int(RED[2] + (RED_DEEP[2] - RED[2]) * t)
            px[x, y] = (r, g, b)
    d = ImageDraw.Draw(img, "RGBA")

    # 오른쪽 큰 심볼 — 흰 링·말풍선·체크만 투명 배경 위에
    mark = _symbol_image(404, bg=False)
    img.paste(mark, (W - 404 - 40, H - 404 - 40), mark)
    LEFT_MAX = W - 404 - 40 - 36  # 왼쪽 글자가 심볼을 침범하지 않게

    # 왼쪽 위 브랜드 로고 줄
    small = _symbol_image(92, bg=False)
    img.paste(small, (72, 62), small)
    _bold_text(d, (184, 68), "직구가이드", _font(54), WHITE, 2)
    d.text((186, 128), "jikguguide.com", font=_font(27), fill=(255, 235, 235))

    # 메인 카피 — 왼쪽 영역에 맞게 글자 크기를 자동으로 줄인다
    head = f"알리 추천제품 {COUNT}개"
    hs = 100
    while hs > 56 and d.textlength(head, font=_font(hs)) + 8 > LEFT_MAX - 72:
        hs -= 2
    _bold_text(d, (72, 222), head, _font(hs), WHITE, 4)
    line2 = "할인코드 · 관부가세 계산기"
    s2 = 60
    while s2 > 36 and d.textlength(line2, font=_font(s2)) + 4 > LEFT_MAX - 72:
        s2 -= 2
    _bold_text(d, (72, 352), line2, _font(s2), WHITE, 2)
    sub = "실측가·평점부터 통관조회·사이즈표까지 한곳에"
    s3 = 32
    while s3 > 22 and d.textlength(sub, font=_font(s3)) > LEFT_MAX - 72:
        s3 -= 1
    d.text((74, 430), sub, font=_font(s3), fill=(255, 232, 232))

    # 하단 칩 3개
    chips = ["검증 추천제품", "이달의 할인코드", "관부가세 계산기"]
    x = 72
    f = _font(31)
    for text in chips:
        tw = d.textlength(text, font=f)
        box = [x, 522, x + tw + 44, 582]
        d.rounded_rectangle(box, radius=30, fill=WHITE)
        d.text((x + 22, 534), text, font=f, fill=(190, 24, 28))
        x = box[2] + 14

    img.save(path, "JPEG", quality=84, optimize=True, progressive=True)


# ---------------------------------------------------------------- manifest ---

def build_manifest(path: Path) -> None:
    manifest = {
        "name": "직구가이드",
        "short_name": "직구가이드",
        "description": f"알리익스프레스 검증 추천제품 {COUNT}개와 이달의 할인코드, 관부가세 계산기·통관조회·사이즈표를 한곳에 모은 직구 허브",
        "lang": "ko-KR",
        "id": "/",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#FFFFFF",
        "theme_color": "#E52528",
        "icons": [
            {"src": "/favicon-192x192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "/assets/brand-logo-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        ],
    }
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ build ----

def build(verbose: bool = True) -> dict:
    outputs: list[str] = []

    # 파비콘 PNG (정사각형, 모서리 둥글게)
    sizes = {48: "favicon-48x48.png", 96: "favicon-96x96.png", 192: "favicon-192x192.png"}
    for size, name in sizes.items():
        _symbol_image(size).save(ROOT / name, "PNG", optimize=True)
        outputs.append(name)

    # favicon.ico — 16·32·48 멀티 사이즈
    ico = _symbol_image(256)
    ico.save(ROOT / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    outputs.append("favicon.ico")

    # apple-touch-icon: iOS 가 자체 마스크를 씌우므로 꽉 찬 사각형(투명 모서리 없음)
    _symbol_image(180, rounded=False).convert("RGB").save(ROOT / "apple-touch-icon.png", "PNG", optimize=True)
    outputs.append("apple-touch-icon.png")

    # Organization.logo · manifest 512
    _symbol_image(512).save(ROOT / "assets" / "brand-logo-512.png", "PNG", optimize=True)
    outputs.append("assets/brand-logo-512.png")

    # 대표 OG 이미지
    build_og(ROOT / "assets" / "og-home.jpg")
    outputs.append("assets/og-home.jpg")

    # 웹 앱 매니페스트
    build_manifest(ROOT / "site.webmanifest")
    outputs.append("site.webmanifest")

    state = {
        "count": COUNT,
        "ogImage": OG_IMAGE_PATH,
        "ogImageUrl": OG_IMAGE_URL,
        "ogWidth": OG_WIDTH,
        "ogHeight": OG_HEIGHT,
        "ogAlt": og_alt(),
        "files": outputs,
    }
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if verbose:
        og_bytes = (ROOT / "assets" / "og-home.jpg").stat().st_size
        print(
            f"brand assets: {len(outputs)} files for COUNT={COUNT} · og-home.jpg {og_bytes:,} bytes "
            f"({OG_WIDTH}x{OG_HEIGHT})"
        )
    return state


def ensure_current() -> bool:
    """제품 수가 바뀌었거나 핵심 파일이 빠졌으면 다시 만든다. 다시 만들었으면 True."""
    need = False
    if not STATE_PATH.exists():
        need = True
    else:
        try:
            state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            if state.get("count") != COUNT:
                need = True
        except json.JSONDecodeError:
            need = True
    for name in ("favicon.ico", "favicon-48x48.png", "favicon-96x96.png", "favicon-192x192.png",
                 "apple-touch-icon.png", "site.webmanifest", "assets/brand-logo-512.png", "assets/og-home.jpg"):
        if not (ROOT / name).exists():
            need = True
    if need:
        build(verbose=True)
    return need


def main() -> int:
    build()
    return 0


if __name__ == "__main__":
    sys.exit(main())

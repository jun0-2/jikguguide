#!/usr/bin/env python3
"""제품 이미지 → 카드용 경량 썸네일 경로 변환 헬퍼.

assets/products/{번호}.jpg → assets/products/t/{번호}.webp (build_thumbs.py 가 생성).
썸네일이 없으면 원본 경로를 그대로 돌려준다.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_CACHE: dict[str, bool] = {}


def is_product_img(img: str) -> bool:
    return bool(img) and img.startswith("assets/products/") and img.endswith(".jpg")


def thumb_rel(img: str) -> str:
    """사이트 루트 기준 상대 경로 (예: assets/products/t/046.webp)."""
    if not is_product_img(img):
        return img
    stem = img[len("assets/products/"):-len(".jpg")]
    rel = f"assets/products/t/{stem}.webp"
    if rel not in _CACHE:
        _CACHE[rel] = (ROOT / rel).exists()
    return rel if _CACHE[rel] else img


def thumb_path(img: str, up: str = "") -> str:
    """페이지 기준 경로 (up: '../' 등)."""
    return up + thumb_rel(img) if is_product_img(img) else (up + img if img else up + "assets/logo.png")

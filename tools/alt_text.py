#!/usr/bin/env python3
"""이미지 alt 텍스트 생성기.

네이버 검색 자동완성 API(ac.search.naver.com)로 조사한 연관검색어를
제품·페이지에 맞춰 자연스럽게 결합한다. 과도한 키워드 나열 없이
이미지 하나에 핵심 키워드 하나만 붙인다.

    data/naver_keywords.json   카테고리·브랜드·허브·제품군별 키워드 (조사 원본은 tmp/naver_alt_keywords.json)

사용:
    from alt_text import product_main_alt, product_card_alt, logo_alt
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_DATA = json.loads((ROOT / "data" / "naver_keywords.json").read_text(encoding="utf-8"))

HUB: dict = _DATA.get("hub", {})
CATEGORIES: dict = _DATA.get("categories", {})
BRANDS: dict = _DATA.get("brands", {})
_SUBTYPE_RULES = [
    (re.compile(r["pattern"]), r.get("cat", ""), r["keyword"]) for r in _DATA.get("subtypes", [])
]

CATEGORY_KEYWORD = {cid: c["keyword"] for cid, c in CATEGORIES.items()}


def keyword_for(p: dict) -> str:
    """제품 하나에 붙일 네이버 연관검색어 하나 (제품군 우선, 없으면 카테고리)."""
    name = p.get("name", "")
    cat = p.get("cat", "")
    for rx, rule_cat, kw in _SUBTYPE_RULES:
        if rule_cat and rule_cat != cat:
            continue
        if rx.search(name):
            return kw
    return CATEGORY_KEYWORD.get(cat, "알리 직구")


def product_main_alt(p: dict) -> str:
    """제품 상세(/p/{n}/) 대표 이미지 — 제품명 + 알리익스프레스 직구 + 네이버 연관검색어."""
    return f"{p['name']} - 알리익스프레스 직구 {keyword_for(p)} 실측 이미지"


def product_card_alt(p: dict) -> str:
    """목록·비교표·매거진·홈 카드 이미지."""
    return f"{p['name']} ({keyword_for(p)} · 알리 직구 추천)"


def brand_card_alt(p: dict, brand_slug: str) -> str:
    """브랜드관 제품 카드 — 브랜드 검색어 + 제품군 키워드."""
    b = BRANDS.get(brand_slug) or {}
    brand_ko = b.get("ko") or brand_slug
    kw = keyword_for(p)
    if kw == brand_ko:
        return f"{p['name']} ({brand_ko} · 알리 직구 추천)"
    return f"{p['name']} ({brand_ko} 직구 · {kw} · 알리 추천)"


def logo_alt(topic: str) -> str:
    """상단·푸터 로고 — 페이지 주제와 사이트 이름을 결합."""
    topic = (topic or "").strip()
    if not topic:
        return "직구가이드 로고 — 알리익스프레스 직구·할인코드 허브"
    return f"직구가이드 로고 — {topic}"


def hub_topic(key: str) -> str:
    return (HUB.get(key) or {}).get("topic", "")


def hub_keywords(key: str) -> list[str]:
    return list((HUB.get(key) or {}).get("keywords", []))


def category_logo_topic(cat_id: str, cat_label: str = "") -> str:
    c = CATEGORIES.get(cat_id) or {}
    return c.get("logo_topic") or f"{c.get('label') or cat_label} 추천 모음"


def brand_logo_topic(slug: str, brand_ko: str = "") -> str:
    b = BRANDS.get(slug) or {}
    ko = b.get("ko") or brand_ko
    return f"{ko} 직구 가이드"


if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(ROOT / "tools"))
    products = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))["products"]
    for p in products:
        print(f"#{p['id']} [{p['cat']}] {p['name']}")
        print(f"   kw : {keyword_for(p)}")
        print(f"   main: {product_main_alt(p)}")
        print(f"   card: {product_card_alt(p)}")

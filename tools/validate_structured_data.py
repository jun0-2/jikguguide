#!/usr/bin/env python3
"""제품 페이지(/p/{n}/)의 JSON-LD·필수 요소 검증.

    python3 tools/validate_structured_data.py

직구가이드는 직접 판매하지 않는 제휴(어필리에이트) 사이트이므로, Google 이 요구하는
판매자(Merchant) 데이터 중 **실시간으로 확인되지 않는 항목은 넣지 않는다**:
    - offers.availability          (재고는 알리 화면에서만 확인 가능)
    - offers.shippingDetails       (무료배송·배송기간 보장 불가)
    - offers.hasMerchantReturnPolicy (반품 조건 보장 불가)

검사 항목
1. JSON-LD 블록이 파싱되고 Product 노드가 있다
2. name · image · description · sku · brand · category(Google Product Taxonomy) · offers 가 있다
3. offers 에 price · priceCurrency · url 이 있고, 금지 필드는 없다
4. aggregateRating 은 products.json 에 실측 평점이 있는 제품에만, 값이 일치
5. 페이지에 가격 확인일 표기 · 검증 배지 · 모바일 하단 CTA 가 있다
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from site_data import BY_N, PRICE_CHECKED, PRODUCTS

ROOT = Path(__file__).resolve().parent.parent
LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)

# Google Product Taxonomy(https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt)
VALID_GPC_PATHS = {
    "Electronics",
    "Electronics > Computers > Desktop Computers",
    "Electronics > Electronics Accessories > Power",
    "Home & Garden > Lighting",
    "Electronics > Audio",
    "Sporting Goods > Outdoor Recreation",
    "Vehicles & Parts",
}
FORBIDDEN_OFFER_FIELDS = ("availability", "shippingDetails", "hasMerchantReturnPolicy")


def main() -> int:
    errors: list[str] = []
    rated = unrated = 0

    for p in PRODUCTS:
        n = p["n"]
        page = ROOT / "p" / str(n) / "index.html"
        if not page.exists():
            errors.append(f"#{n}: missing {page}")
            continue
        html = page.read_text(encoding="utf-8")
        m = LD_RE.search(html)
        if not m:
            errors.append(f"#{n}: no JSON-LD block")
            continue
        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError as e:
            errors.append(f"#{n}: JSON parse error: {e}")
            continue

        graph = data.get("@graph", [])
        product = next((g for g in graph if g.get("@type") == "Product"), None)
        if not product:
            errors.append(f"#{n}: no Product node")
            continue

        for field in ("name", "image", "description", "sku", "brand", "category", "offers"):
            if not product.get(field):
                errors.append(f"#{n}: Product.{field} missing")

        if (product.get("brand") or {}).get("name") in (None, "", "Unbranded"):
            # 브랜드 미상 제품은 'Unbranded' 로 명시하는 것을 허용하되, 키가 비면 실패
            if not (product.get("brand") or {}).get("name"):
                errors.append(f"#{n}: Product.brand.name missing")

        cat = product.get("category")
        if not isinstance(cat, list) or not cat:
            errors.append(f"#{n}: Product.category missing")
        else:
            cc = cat[0]
            if (
                cc.get("@type") != "CategoryCode"
                or cc.get("inCodeSet") != "https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt"
                or cc.get("codeValue") not in VALID_GPC_PATHS
            ):
                errors.append(f"#{n}: Product.category is not a valid Google Product Taxonomy CategoryCode: {cc!r}")

        offer = product.get("offers") or {}
        if offer.get("@type") != "Offer":
            errors.append(f"#{n}: offers.@type != Offer")
        if offer.get("priceCurrency") != "KRW" or not offer.get("price"):
            errors.append(f"#{n}: Offer price/priceCurrency invalid: {offer.get('price')!r} {offer.get('priceCurrency')!r}")
        if not str(offer.get("url", "")).startswith("http"):
            errors.append(f"#{n}: Offer.url missing")
        for bad in FORBIDDEN_OFFER_FIELDS:
            if bad in offer:
                errors.append(f"#{n}: Offer.{bad} 는 실시간 확인이 안 되는 항목이라 넣으면 안 됩니다")
        if offer.get("price") and p.get("krw") and int(offer["price"]) != int(p["krw"]):
            errors.append(f"#{n}: Offer.price {offer['price']} != products.json krw {p['krw']}")

        # aggregateRating: 실측 평점이 있는 제품에만, 값 일치
        has_rating = bool(p.get("rating")) and float(p["rating"]) > 0
        ar = product.get("aggregateRating")
        if has_rating:
            rated += 1
            if not ar or float(ar.get("ratingValue", 0)) != float(p["rating"]):
                errors.append(f"#{n}: aggregateRating missing/mismatch for rated product")
            if not ar.get("reviewCount"):
                errors.append(f"#{n}: aggregateRating.reviewCount missing")
        else:
            unrated += 1
            if ar:
                errors.append(f"#{n}: aggregateRating present without measured rating")

        # 페이지 요소
        if PRICE_CHECKED and f"가격 확인일" not in html:
            errors.append(f"#{n}: 가격 확인일 표기 없음")
        if 'class="vbadge' not in html:
            errors.append(f"#{n}: 검증 배지 없음")
        if 'class="sticky-buy"' not in html:
            errors.append(f"#{n}: 모바일 하단 고정 CTA 없음")
        if "수수료를 제공받을 수 있습니다" not in html:
            errors.append(f"#{n}: 제휴 수수료 안내 없음")

    print(f"Checked {len(PRODUCTS)} product pages: {rated} with real aggregateRating, {unrated} without rating (no fake ratings).")
    if errors:
        print(f"FAIL: {len(errors)} issue(s)")
        for e in errors[:60]:
            print(" -", e)
        return 1
    print("OK: Product JSON-LD(제휴형) · 가격 확인일 · 검증 배지 · 하단 CTA 모두 정상.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

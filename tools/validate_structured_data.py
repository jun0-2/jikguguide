#!/usr/bin/env python3
"""제품 페이지(/p/{n}/)의 JSON-LD·필수 요소 검증.

    python3 tools/validate_structured_data.py

직구가이드는 직접 판매하지 않는 제휴(어필리에이트) 사이트이므로, Google 판매자 목록
(Merchant listings) 대상이 아니다. 실시간으로 확인되지 않는 가격·재고·배송·반품 정보를
구조화 데이터에 넣으면 판매자 목록 경고(availability · shippingDetails ·
hasMerchantReturnPolicy)가 생기므로 Product JSON-LD 에서 **offers 를 넣지 않는다**.

검사 항목
1. JSON-LD 블록이 파싱되고 Product 노드가 있다
2. Product 에 offers 가 **없다** (판매자 목록 비대상)
3. name · image · description · sku · brand · category(Google Product Taxonomy) 가 있다
4. aggregateRating 은 products.json 에 실측 평점이 있는 제품에만, 값이 일치
5. 페이지에 가격 확인일 표기 · 검증 배지 · 모바일 하단 CTA · 제휴 고지가 있다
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
    "Home & Garden > Household Appliances",
    "Home & Garden > Kitchen & Dining",
    "Home & Garden > Household Supplies",
    "Health & Beauty > Personal Care",
    "Electronics > Video > Projectors",
    "Electronics > Audio",
    "Sporting Goods > Outdoor Recreation",
    "Vehicles & Parts",
}
REQUIRED_PRODUCT_FIELDS = ("name", "image", "description", "sku", "brand", "category")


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

        for field in REQUIRED_PRODUCT_FIELDS:
            if not product.get(field):
                errors.append(f"#{n}: Product.{field} missing")

        # 제휴 사이트: 판매자 목록 비대상이므로 offers(Offer) 금지
        if "offers" in product:
            errors.append(f"#{n}: Product.offers 는 제휴 사이트에서 넣으면 안 됩니다")
        if any(g.get("@type") in ("Offer", "AggregateOffer") for g in graph):
            errors.append(f"#{n}: Offer 노드가 그래프에 남아 있습니다")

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
    print("OK: Product JSON-LD(제휴형, offers 없음) · 가격 확인일 · 검증 배지 · 하단 CTA 모두 정상.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

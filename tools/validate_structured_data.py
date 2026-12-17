#!/usr/bin/env python3
"""Validate JSON-LD on the 311 product pages (/p/{n}/index.html).

Checks every page's <script type="application/ld+json"> parses with json.loads and that
the Product node carries the Merchant listing fields Google flagged:
brand, Google Product Taxonomy category, shippingDetails, hasMerchantReturnPolicy.
Also asserts aggregateRating is present only where products.json has a real rating.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
# Google Product Taxonomy(https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt)에
# 존재하는 경로만 허용한다. (2026-12-17 taxonomy 파일 대조 완료)
VALID_GPC_PATHS = {
    "Electronics",
    "Electronics > Computers > Desktop Computers",
    "Electronics > Electronics Accessories > Power",
    "Home & Garden > Lighting",
    "Electronics > Audio",
    "Sporting Goods > Outdoor Recreation",
    "Vehicles & Parts",
}


def main() -> int:
    products = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))["products"]
    errors: list[str] = []
    rated = unrated = 0

    for p in products:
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

        for field in ("name", "image", "sku", "offers"):
            if not product.get(field):
                errors.append(f"#{n}: Product.{field} missing")

        brand = (product.get("brand") or {}).get("name")
        if not brand:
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
        if offer.get("priceCurrency") != "KRW" or not offer.get("price"):
            errors.append(f"#{n}: Offer price/priceCurrency invalid: {offer.get('price')!r} {offer.get('priceCurrency')!r}")
        if offer.get("availability") != "https://schema.org/InStock":
            errors.append(f"#{n}: Offer.availability missing")

        sd = offer.get("shippingDetails") or {}
        if sd.get("@type") != "OfferShippingDetails":
            errors.append(f"#{n}: offers.shippingDetails missing/wrong type")
        else:
            rate = sd.get("shippingRate") or {}
            dest = sd.get("shippingDestination") or {}
            dt = sd.get("deliveryTime") or {}
            if rate.get("@type") != "MonetaryAmount" or rate.get("value") != 0:
                errors.append(f"#{n}: shippingRate invalid: {rate!r}")
            if rate.get("currency") != offer.get("priceCurrency"):
                errors.append(f"#{n}: shippingRate.currency {rate.get('currency')} != offer currency {offer.get('priceCurrency')}")
            if dest.get("@type") != "DefinedRegion" or dest.get("addressCountry") != "KR":
                errors.append(f"#{n}: shippingDestination invalid: {dest!r}")
            if dt.get("@type") != "ShippingDeliveryTime" or not dt.get("transitTime") or not dt.get("handlingTime"):
                errors.append(f"#{n}: deliveryTime incomplete: {dt!r}")

        rp = offer.get("hasMerchantReturnPolicy") or {}
        if rp.get("@type") != "MerchantReturnPolicy":
            errors.append(f"#{n}: offers.hasMerchantReturnPolicy missing/wrong type")
        else:
            if rp.get("applicableCountry") != "KR":
                errors.append(f"#{n}: return policy applicableCountry invalid")
            if rp.get("returnPolicyCategory") != "https://schema.org/MerchantReturnFiniteReturnWindow":
                errors.append(f"#{n}: returnPolicyCategory invalid")
            if rp.get("merchantReturnDays") != 15:
                errors.append(f"#{n}: merchantReturnDays invalid")
            if rp.get("returnMethod") != "https://schema.org/ReturnByMail":
                errors.append(f"#{n}: returnMethod invalid")
            if rp.get("returnFees") not in (
                "https://schema.org/ReturnFeesCustomerResponsibility",
                "https://schema.org/FreeReturn",
            ):
                errors.append(f"#{n}: returnFees invalid")

        # aggregateRating: 실제 평점이 있는 제품에만, 값이 일치해야 함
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

        # 리뷰 텍스트 데이터가 없으므로 review 속성은 넣지 않음 (가짜 리뷰 금지)

    print(f"Checked {len(products)} product pages: {rated} with real aggregateRating, {unrated} without rating (no fake ratings).")
    if errors:
        print(f"FAIL: {len(errors)} issue(s)")
        for e in errors[:60]:
            print(" -", e)
        return 1
    print("OK: all pages have valid JSON-LD, brand, GPC category, shippingDetails, hasMerchantReturnPolicy.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

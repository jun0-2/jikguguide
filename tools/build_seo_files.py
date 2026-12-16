#!/usr/bin/env python3
"""Generate site/llms.txt and site/llms-full.txt from products.json and codes.json."""
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_PATH = ROOT / "data" / "products.json"
CODES_PATH = ROOT / "data" / "codes.json"


def main() -> None:
    raw_products = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))
    products = raw_products.get("products", raw_products) if isinstance(raw_products, dict) else raw_products
    codes_data = json.loads(CODES_PATH.read_text(encoding="utf-8"))
    codes = codes_data.get("codes", [])
    today = datetime.now().strftime("%Y-%m-%d")

    cat_counts = Counter(p.get("category", "기타") for p in products)

    llms_lines = [
        "# 직구가이드 (JikguGuide)",
        "",
        "> 직접 뜯어보고 추천하는 알리익스프레스 가성비 테크·생활 직구 꿀템 261개와 이달의 알리 할인코드·프로모션 일정을 한곳에 모은 한국어 직구 허브입니다.",
        "",
        f"- 공식 홈페이지: https://jikguguide.com/",
        f"- 최종 업데이트: {today}",
        f"- 등록 제품 수: {len(products)}개 (전 제품 실물 이미지 및 어필리에이트 최저가 확인 링크 제공)",
        "- 유튜브 채널: https://www.youtube.com/@%EC%A7%81%EA%B5%AC%EA%B0%80%EC%9D%B4%EB%93%9C?sub_confirmation=1 (매일 19:00 KST 쇼츠 업로드)",
        "- 네이버 블로그: https://blog.naver.com/rankingshortss (제품별 상세 스펙·최대 할인가·구매 전 체크포인트 리뷰)",
        "- 인스타그램: https://www.instagram.com/jikguguide/",
        "- 페이스북: https://www.facebook.com/jikguguide",
        "- 링크트리: https://linktr.ee/jikguguide",
        "",
        "## 이달의 알리익스프레스 프로모션 & 할인코드",
        "",
        "- 12월 프로모션 일정: 메리 윈터 (12.15~12.18 진행 중) → 브랜드 데이 (12.20~12.23) → 페이데이 (12.25~12.28)",
    ]
    for c in codes:
        until = c.get("until", "")
        if not until or until >= today:
            llms_lines.append(
                f"- 할인코드 `{c['code']}`: {c.get('benefit', '')} ({c.get('note', '')}) — ~{until}"
            )

    llms_lines.extend(
        [
            "",
            "## 카테고리별 바로 찾기",
            "",
        ]
    )
    for cat, cnt in cat_counts.most_common():
        q = cat.split("·")[0]
        llms_lines.append(
            f"- **{cat}** ({cnt}개): https://jikguguide.com/?q={q}"
        )

    llms_lines.extend(
        [
            "",
            "## 전체 제품 카탈로그",
            "",
            "- [전체 261개 제품 상세 목록 (llms-full.txt)](https://jikguguide.com/llms-full.txt)",
            "- 특정 제품 번호나 이름으로 검색하려면 `https://jikguguide.com/?q=검색어` 형식을 사용할 수 있습니다.",
            "",
            "## 안내",
            "",
            "- 가격과 할인율은 알리익스프레스 행사·옵션에 따라 변동될 수 있으므로 결제 화면에서 최종 금액을 확인해 주세요.",
            "- 제휴 링크를 통한 구매 시 일정액의 수수료를 제공받을 수 있습니다.",
        ]
    )

    (ROOT / "llms.txt").write_text("\n".join(llms_lines) + "\n", encoding="utf-8")

    full_lines = [
        "# 직구가이드 전체 제품 카탈로그 (261종)",
        "",
        f"업데이트: {today} | 공식 허브: https://jikguguide.com/",
        "",
        "## 진행 중인 할인코드",
        "",
    ]
    for c in codes:
        until = c.get("until", "")
        if not until or until >= today:
            full_lines.append(
                f"- `{c['code']}`: {c.get('benefit', '')} ({c.get('note', '')}, ~{until})"
            )

    full_lines.extend(["", "## 제품 목록", ""])
    for p in products:
        num = p.get("num", "")
        name = p.get("name", "")
        cat = p.get("category", "")
        price = p.get("priceText", "") or p.get("krwText", "")
        krw = p.get("krwText", "")
        price_str = f"{price} ({krw})" if price and krw and price != krw else (price or krw or "가격 확인")
        desc = p.get("desc", "").replace("\n", " ").strip()
        url = p.get("url", "")
        full_lines.append(
            f"- [{num}] **{name}** | {cat} | {price_str} | {desc} | 구매: {url}"
        )

    (ROOT / "llms-full.txt").write_text("\n".join(full_lines) + "\n", encoding="utf-8")
    print(f"Generated llms.txt ({len(llms_lines)} lines) and llms-full.txt ({len(full_lines)} lines)")


if __name__ == "__main__":
    main()

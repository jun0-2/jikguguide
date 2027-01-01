#!/usr/bin/env python3
"""RSS 2.0 피드(/rss.xml) 생성.

    python3 tools/build_feed.py

최신 Q&A·매거진·가이드·비교표·브랜드관·제품을 한 피드에 담는다.
lastBuildDate 는 가격 확인일 기준으로 고정해, 내용이 바뀌지 않으면 파일도 바뀌지 않게 한다
(sitemap lastmod 가 매번 흔들리지 않도록).
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path

from site_data import COUNT, PRICE_CHECKED, PRODUCTS, QNA_ITEMS, SITE, esc, krw_text

ROOT = Path(__file__).resolve().parent.parent
KST = timezone(timedelta(hours=9))

GUIDES = [
    ("guide/", "직구 초보 가이드 — 처음 알리익스프레스를 시작하는 순서", "guide"),
    ("guide/power-bank-guide/", "2027 알리 보조배터리 추천 9종 — 20000mAh 기내 반입 Wh 계산·45W~300W 실측가 비교", "guide"),
    ("guide/gan-charger-buying-guide/", "알리 GaN 충전기 고르는 법 — 65W·100W·140W·240W 체크리스트와 실측 20종 비교", "guide"),
    ("guide/anc-earphone-headphone-guide/", "알리 ANC 무선이어폰·헤드폰 추천 5종 — 5~10만 원대 실측 비교", "guide"),
    ("guide/vacuum-cleaner-guide/", "알리 무선청소기·로봇청소기 비교 추천 7종 — 흡입력·KC·$150 관부가세", "guide"),
    ("guide/desk-setup-keyboard-hub/", "2027 데스크셋업 — 알리 기계식 키보드·C타입 허브·휴대용 모니터 실측 비교", "guide"),
    ("guide/chinese-new-year-2027/", "2027 중국 춘절 직구 구매 가이드 — 공식 연휴 2/5~13·주문 마감·배송 지연 대처", "guide"),
    ("guide/first-aliexpress/", "알리익스프레스 처음 하는 법 — 가입부터 첫 주문까지", "guide"),
    ("guide/temu-first-buy/", "테무 첫구매 할인 — 신규회원 쿠폰코드 acd847434·앱 설치 혜택과 알리 비교", "guide"),
    ("guide/ai-smart-glasses/", "AI 안경·스마트 선글라스 비교 가이드 — 오디오형·카메라형·화면형 차이와 알리 8천~6만 원대 실사용 체크", "guide"),
    ("guide/customs-duty/", "해외직구 관부가세 완벽 정리 — 면세 한도와 계산법", "guide"),
    ("guide/personal-customs-code/", "개인통관고유부호(P번호) 발급·조회·변경", "guide"),
    ("guide/customs-code-2027/", "2027년 개인통관고유부호 갱신 — 생일이 첫 만료일, 만료 전후 30일(총 60일) 안에 갱신", "guide"),
    ("guide/mini-pc-tech-checklist/", "미니PC·태블릿·전자기기 직구 체크리스트", "guide"),
    ("guide/coupon-refund-tips/", "알리 할인코드 중복 적용 · 무료반환·분쟁 환불", "guide"),
    ("guide/hapsan-tax/", "해외직구 합산과세 기준 — 예시 6개로 정리", "guide"),
    ("guide/customs-refund/", "해외직구 관세환급 방법 — 반품하면 6개월 안에", "guide"),
    ("guide/electronics-import/", "전자기기 직구 전 필수 확인 — 전파인증·전압·AS", "guide"),
    ("guide/dcc-block/", "해외원화결제(DCC) 차단하고 3~8% 아끼는 법", "guide"),
    ("guide/english-address-forwarder/", "해외직구 영문주소 쓰는 법 & 배대지 기본 7단계", "guide"),
    ("guide/aliexpress-coupon-stack/", "알리 최저가 구매법 완전정리 — 할인 중복 순서·8개 브랜드 스토어 쿠폰·2027 초이스 데이", "guide"),
    ("guide/aliexpress-discount-code/", "2027년 1월 알리 할인코드·초이스 데이 총정리 — 공식 코드 5종 공개·1월 1일 00:00 시작", "guide"),
    ("guide/mini-pc-import-cost/", "알리 미니PC 관세 포함 실구매가 총정리 — $150 면세·부가세 10%", "guide"),
    ("guide/supplements-6-bottles/", "해외직구 영양제 6병 통관 기준 — 금지 성분·목록통관 예외", "guide"),
    ("guide/customs-hold-solution/", "해외직구 통관 보류·지연 원인 5가지와 해결 방법", "guide"),
    ("guide/amazon-taobao-guide/", "아마존·타오바오 직구 차이점과 배대지 활용 기준", "guide"),
    ("guide/aliexpress-choice-vs-normal/", "알리익스프레스 Choice(초이스) vs 일반 셀러 차이", "guide"),
    ("guide/mini-pc-windows-check/", "직구 미니PC 수령 후 필수 체크 5가지 — 윈도우 정품·초기화·발열·전원", "guide"),
    ("guide/car-accessories-by-model/", "차종별 자동차 용품 가이드 — 2026 국내 판매 TOP 10 차종별 알리 차량용품", "guide"),
    ("guide/car-tesla/", "테슬라 모델 Y·3 차량용품 — 주니퍼·하이랜드·기존형 구분", "guide"),
    ("guide/car-hyundai/", "현대차 차종별 차량용품 — 그랜저 GN7·아반떼 CN7·쏘나타 DN8·싼타페 MX5·투싼 NX4", "guide"),
    ("guide/car-kia/", "기아차 차종별 차량용품 — 쏘렌토 MQ4·스포티지 NQ5·카니발 KA4·셀토스 SP2·레이", "guide"),
]

MAGAZINE = [
    ("magazine/mini-pc-n100-n150-ryzen/", "인텔 N100 vs N150 vs 라이젠 미니PC — 무엇이 다르고 무엇을 사야 하나"),
    ("magazine/december-aliexpress-sale-strategy/", "12월 알리 세일 — 메리 윈터·브랜드 데이·페이데이에서 손해 안 보는 법"),
    ("magazine/gan-charger-pd31-guide/", "GaN 충전기와 PD 3.1 — 100W·140W·240W를 실패 없이 고르는 법"),
]

CURATIONS = [
    ("curations/budget-mini-pc/", "10만~20만원대 가성비 미니PC 비교표"),
    ("curations/desk-setup-gadgets/", "직장인 데스크셋업·충전 가젯 필수품 비교"),
    ("curations/camping-car-essentials/", "차박·캠핑·자동차 가성비 필수품 비교"),
    ("curations/under-200k-mini-pc/", "20만원대 이하 가성비 미니PC 비교 TOP 5"),
    ("curations/gan-100w-chargers/", "100W 이상 GaN 고속충전기·충전 스테이션 비교 TOP 5"),
    ("curations/retro-handheld-compare/", "레트로 휴대용 게임기 비교 — 레트로이드 포켓 6 · 앤버닉 RG DS Plus · RG SP · 아야네오"),
    ("curations/minipc-cpu-compare/", "미니PC CPU별 비교 — 인텔 N95·N150·펜티엄 vs 라이젠·i9"),
    ("curations/danawa-hot-picks/", "국내 인기 직구 소액템 16종 — AI 안경·스마트 선글라스 포함"),
    ("curations/tesla-model-y-accessories/", "테슬라 모델 Y 추천 용품 총정리 — 주니퍼·기존형·YL 세대별 12종"),
    ("curations/gan-charger-65w-100w/", "65W·100W GaN 충전기 비교 추천 — 플러그·KC·베이스어스 스토어 쿠폰"),
    ("curations/aliexpress-vs-temu-price/", "알리 vs 테무 가격·혜택 비교 — 실측 60종·추천 코드 acd847434"),
]

BRANDS = [
    ("brands/xiaomi/", "샤오미(Xiaomi/Mijia) 직구 가이드 — 생활가전·웨어러블"),
    ("brands/baseus/", "베이스어스(Baseus) 직구 가이드 — 충전기·보조배터리"),
    ("brands/lenovo/", "레노버(Lenovo) 직구 가이드 — 샤오신 패드·리전"),
    ("brands/ugreen/", "유그린(UGREEN) 직구 가이드 — 허브·충전기"),
    ("brands/orico/", "오리코(ORICO) 직구 가이드 — 인클로저·DAS"),
]


def _rfc2822(day: str, hour: int = 9) -> str:
    """'2026-12-17' → RFC 822 (KST 오전 9시) 문자열."""
    y, m, d = (int(x) for x in day.split("-"))
    return format_datetime(datetime(y, m, d, hour, 0, 0, tzinfo=KST))


def _item(title: str, link: str, desc: str, pub: str, category: str, guid: str | None = None) -> str:
    return (
        "<item>\n"
        f"  <title>{esc(title)}</title>\n"
        f"  <link>{esc(link)}</link>\n"
        f"  <guid isPermaLink=\"{'true' if guid is None else 'false'}\">{esc(guid or link)}</guid>\n"
        f"  <description>{esc(desc)}</description>\n"
        f"  <category>{esc(category)}</category>\n"
        f"  <pubDate>{_rfc2822(pub)}</pubDate>\n"
        "</item>"
    )


def build() -> Path:
    price_day = PRICE_CHECKED or datetime.now(KST).strftime("%Y-%m-%d")
    items: list[str] = []

    # 1) 공개 Q&A
    for qi in QNA_ITEMS:
        path = f"qna/#{qi.get('id', '')}"
        items.append(
            _item(
                f"Q. {qi.get('question', '')}",
                f"{SITE}/{path}",
                qi.get("answer", ""),
                qi.get("date", price_day),
                "Q&A",
            )
        )

    # 2) 매거진 · 가이드 · 비교표 · 브랜드관
    for path, title in MAGAZINE:
        items.append(_item(title, f"{SITE}/{path}", title, price_day, "매거진"))
    for path, title, _cat in GUIDES:
        items.append(_item(title, f"{SITE}/{path}", title, price_day, "가이드"))
    for path, title in CURATIONS:
        items.append(_item(title, f"{SITE}/{path}", title, price_day, "비교표"))
    for path, title in BRANDS:
        items.append(_item(title, f"{SITE}/{path}", title, price_day, "브랜드관"))

    # 3) 최신 제품 (최근 번호 60개)
    for p in sorted(PRODUCTS, key=lambda x: x["n"], reverse=True)[:60]:
        items.append(
            _item(
                f"#{p['id']} {p['name']} — {krw_text(p)}",
                f"{SITE}/p/{p['n']}/",
                f"{p.get('nameEn', '')} · {p.get('feature', '')} 참고가 {krw_text(p)} (가격 확인일 {price_day})",
                price_day,
                "제품",
            )
        )

    xml = "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
            "<channel>",
            f"  <title>직구가이드 — 알리 추천제품 {COUNT}개·할인코드</title>",
            f"  <link>{SITE}/</link>",
            f"  <description>알리익스프레스 검증 추천제품 {COUNT}개를 실측 가격·평점과 함께 정리했습니다. "
            "이달의 할인코드와 관부가세 계산기·통관조회·사이즈표·브랜드관 8곳까지 한곳에서 확인하세요.</description>",
            "  <language>ko-KR</language>",
            f"  <lastBuildDate>{_rfc2822(price_day)}</lastBuildDate>",
            f"  <atom:link href=\"{SITE}/rss.xml\" rel=\"self\" type=\"application/rss+xml\"/>",
            f"  <copyright>© 2026 직구가이드</copyright>",
            "  <generator>jikguguide build_feed.py</generator>",
            "  <image>",
            f"    <url>{SITE}/favicon-96x96.png</url>",
            "    <title>직구가이드</title>",
            f"    <link>{SITE}/</link>",
            "  </image>",
            *("  " + line.replace("\n", "\n  ") for line in items),
            "</channel>",
            "</rss>",
            "",
        ]
    )
    out = ROOT / "rss.xml"
    out.write_text(xml, encoding="utf-8")
    return out


def main() -> None:
    out = build()
    print(f"Generated {out.name} ({out.stat().st_size:,} bytes, {len(QNA_ITEMS)} Q&A + "
          f"{len(MAGAZINE)} magazine + {len(GUIDES)} guides + {len(CURATIONS)} curations + {len(BRANDS)} brands + 60 products)")


if __name__ == "__main__":
    sys.exit(main())

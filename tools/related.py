#!/usr/bin/env python3
"""페이지 간 연관성(내부 링크 허브) · 대표 이미지 레지스트리 — 2026-12-24 시안성 고도화.

가이드·매거진·비교표·브랜드·도구·Q&A·제품 상세 페이지가 서로 문맥에 맞게
이어지도록 짧은 카드형 링크 블록(related-hub)과 썸네일을 만든다.

- 모든 이미지는 site/assets/editorial/ (에디토리얼 커버·도해) 또는
  site/assets/products/ (실물 제품 사진) 만 쓴다. 외부 이미지 없음.
- 경로는 사이트 루트 기준 절대 경로("/guide/customs-duty/")로 적고,
  각 페이지 깊이에 맞춰 상대 경로(prefix)로 바꿔 출력한다.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import thumbs  # noqa: E402  (카드용 경량 썸네일 경로 헬퍼)

_DATA = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))
PRODUCTS = _DATA["products"]
BY_N = {p["n"]: p for p in PRODUCTS}

ED = "assets/editorial/"
TH = "assets/editorial/thumbs/"


def esc(s: object) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


# ---------------------------------------------------------------------------
# 페이지 레지스트리 — 사이트 루트 기준 경로 → 카드에 들어갈 제목·설명·이미지
#   tag  : 카드 상단 작은 라벨 (가이드·비교표·도구·매거진·브랜드관)
#   title: 카드 굵은 제목
#   desc : 한 줄 설명
#   img  : 대표 커버(1200x675 WebP) / thumb: 카드 썸네일(480x270 WebP)
#   alt  : 이미지 대체 텍스트(의미 있는 문장)
# ---------------------------------------------------------------------------
PAGES: dict[str, dict] = {
    # ---- 가이드 31편 ----
    "/guide/chinese-new-year-2027/": {
        "tag": "가이드 · 중국 춘절", "title": "2027 중국 춘절 직구 구매 가이드",
        "desc": "공식 연휴 2/5~13·주문 마감·배송조회 대처·분쟁 기한",
        "stem": "cover-guide-cny-2027",
        "alt": "2027년 2월 달력에 표시된 중국 춘절 연휴 2월 5일~13일 — 2027 중국 춘절 직구 주문 마감 가이드",
    },
    "/guide/ai-smart-glasses/": {
        "tag": "가이드 · AI 안경", "title": "AI 안경·스마트 선글라스 비교 가이드",
        "desc": "오디오형·카메라형·화면형 차이와 1~6만 원대 실사용 함정",
        "stem": "cover-guide-ai-smart-glasses",
        "alt": "GUHUAVMI M02S AI 카메라 스마트 안경 실물 제품 사진 — AI 안경·스마트 선글라스 비교 가이드",
    },
    "/guide/first-aliexpress/": {
        "tag": "가이드 · 입문", "title": "알리익스프레스 처음 하는 법",
        "desc": "가입·개인통관고유부호·결제·배송 추적까지 7단계",
        "stem": "cover-guide-first-aliexpress",
        "alt": "스마트폰과 쇼핑백·택배 상자·신분증 일러스트 — 알리익스프레스 첫 직구 안내",
    },
    "/guide/temu-first-buy/": {
        "tag": "가이드 · 입문", "title": "테무 첫구매 할인·추천 코드",
        "desc": "acd847434·앱 설치 혜택·알리 vs 테무 비교 60종",
        "stem": "cover-guide-temu-first-buy",
        "alt": "테무 첫구매 할인 추천 코드 acd847434와 30% 할인·150,000원 쿠폰 묶음 일러스트 — 테무 신규 앱 첫 구매 가이드",
    },
    "/guide/customs-duty/": {
        "tag": "가이드 · 세금·통관", "title": "관부가세 완벽 정리",
        "desc": "$150 면세 한도, 목록통관 vs 일반통관, 합산과세",
        "stem": "cover-guide-customs-duty",
        "alt": "저울 위 택배 상자와 세금 계산 일러스트 — 해외직구 관부가세 계산 안내",
    },
    "/guide/hapsan-tax/": {
        "tag": "가이드 · 세금·통관", "title": "합산과세 기준과 예시 6개",
        "desc": "같은 날·같은 판매자 주문이 합쳐지는 이유",
        "stem": "cover-guide-hapsan-tax",
        "alt": "작은 택배 세 개가 큰 택배로 합쳐지는 저울 일러스트 — 합산과세 기준 안내",
    },
    "/guide/personal-customs-code/": {
        "tag": "가이드 · 세금·통관", "title": "개인통관고유부호(P번호)",
        "desc": "1분 발급·조회·변경과 통관 오류 해결",
        "stem": "cover-guide-personal-customs-code",
        "alt": "여권·신분증·바코드 휴대폰과 통관 도장 일러스트 — 개인통관고유부호 발급 안내",
    },
    "/guide/customs-code-2027/": {
        "tag": "가이드 · 세금·통관", "title": "2027 개인통관고유부호 갱신",
        "desc": "생일이 첫 만료일, 전후 30일(총 60일) 안에 갱신",
        "stem": "cover-guide-customs-code-2027",
        "alt": "2027년 달력의 생일 표시와 개인통관고유부호 카드 일러스트 — 2027년 개인통관고유부호 갱신 안내",
    },
    "/guide/customs-refund/": {
        "tag": "가이드 · 세금·통관", "title": "관세환급 방법",
        "desc": "반품하면 6개월 안에, 200만원 이하 간이 신청",
        "stem": "cover-guide-customs-refund",
        "alt": "택배 상자에서 지갑으로 동전이 돌아오는 일러스트 — 직구 관세환급 안내",
    },
    "/guide/mini-pc-tech-checklist/": {
        "tag": "가이드 · 전자기기", "title": "미니PC·태블릿 직구 체크리스트",
        "desc": "전파인증 1대 면제, 220V 어댑터, 관세 0% 품목",
        "stem": "cover-guide-mini-pc-tech-checklist",
        "alt": "GMKtec G3S 미니PC 실물 제품 사진 — 미니PC 직구 체크리스트 대표 이미지",
    },
    "/guide/electronics-import/": {
        "tag": "가이드 · 전자기기", "title": "전자기기 직구 전 필수 확인",
        "desc": "전파인증 1대 면제·1년 재판매 금지·전압과 AS",
        "stem": "cover-guide-electronics-import",
        "alt": "전원 플러그와 방패 체크·전파 일러스트 — 전자기기 직구 전파인증 안내",
    },
    "/guide/coupon-refund-tips/": {
        "tag": "가이드 · 할인·환불", "title": "무료반품·분쟁 환불 팁",
        "desc": "5일 무료반품 조건과 분쟁(Dispute) 절차",
        "stem": "cover-guide-coupon-refund-tips",
        "alt": "열린 택배 상자와 반품 화살표·방패 일러스트 — 알리 무료반품·환불 안내",
    },
    "/guide/aliexpress-coupon-stack/": {
        "tag": "가이드 · 결제·할인", "title": "알리 최저가 구매법 완전정리",
        "desc": "할인 중복 순서·8개 브랜드 스토어 쿠폰·2027 초이스 데이 준비",
        "stem": "cover-guide-aliexpress-coupon-stack",
        "alt": "겹쳐 놓은 할인 쿠폰과 동전·신용카드 일러스트 — 알리익스프레스 최저가 구매법 안내",
    },
    "/guide/dcc-block/": {
        "tag": "가이드 · 결제·할인", "title": "해외원화결제(DCC) 차단",
        "desc": "원화로 결제하면 3~8% 더 내는 이유",
        "stem": "cover-guide-dcc-block",
        "alt": "신용카드와 동전 더미·환전 화살표 일러스트 — 해외원화결제 DCC 차단 안내",
    },
    "/guide/english-address-forwarder/": {
        "tag": "가이드 · 배송·주소", "title": "영문주소 & 배대지 7단계",
        "desc": "아파트 동·호수 표기와 배대지 신청서",
        "stem": "cover-guide-english-address-forwarder",
        "alt": "배송 라벨이 붙은 택배 상자와 비행기 경로 일러스트 — 영문주소·배대지 안내",
    },
    "/guide/supplements-6-bottles/": {
        "tag": "가이드 · 세금·통관", "title": "영양제 6병 통관 기준",
        "desc": "6병·$150 두 기준과 금지 성분",
        "stem": "cover-guide-supplements-6-bottles",
        "alt": "영양제 여섯 병과 돋보기·방패 일러스트 — 해외직구 영양제 6병 통관 기준",
    },
    "/guide/customs-hold-solution/": {
        "tag": "가이드 · 세금·통관", "title": "통관 보류·지연 해결 방법",
        "desc": "원인 5가지와 세관·관세사 연락 순서",
        "stem": "cover-guide-customs-hold-solution",
        "alt": "세관 차단봉 앞에서 멈춘 택배 상자와 시계 일러스트 — 통관 보류 해결 안내",
    },
    "/guide/amazon-taobao-guide/": {
        "tag": "가이드 · 배송·주소", "title": "아마존·타오바오 직구 차이",
        "desc": "$200 vs $150, 직배송·배대지 활용 기준",
        "stem": "cover-guide-amazon-taobao-guide",
        "alt": "비행기와 화물선 경로가 배대지 창고로 향하는 일러스트 — 아마존·타오바오 직구 안내",
    },
    "/guide/aliexpress-choice-vs-normal/": {
        "tag": "가이드 · 결제·할인", "title": "알리 Choice vs 일반 셀러",
        "desc": "배송기간·무료반품·환불·가격 비교",
        "stem": "cover-guide-aliexpress-choice-vs-normal",
        "alt": "두 택배 상자와 저울 일러스트 — 알리 Choice와 일반 셀러 비교 안내",
    },
    "/guide/mini-pc-windows-check/": {
        "tag": "가이드 · 전자기기", "title": "미니PC 수령 후 체크 5가지",
        "desc": "윈도우 정품·초기화·발열·전원 플러그",
        "stem": "cover-guide-mini-pc-windows-check",
        "alt": "GMKtec G3 Ultra 미니PC 실물 제품 사진 — 미니PC 수령 후 확인 대표 이미지",
    },
    "/guide/car-accessories-by-model/": {
        "tag": "가이드 · 자동차", "title": "차종별 자동차 용품 가이드",
        "desc": "2026 국내 판매 TOP 10 차종별 알리 차량용품 총정리",
        "stem": "cover-guide-car-accessories-by-model",
        "alt": "칼린킷 무선 카플레이 어댑터 실물 제품 사진 — 2026 국내 판매 TOP 10 차종별 차량용품 가이드",
    },
    "/guide/car-tesla/": {
        "tag": "가이드 · 테슬라", "title": "테슬라 모델 Y·3 차량용품",
        "desc": "주니퍼·하이랜드·기존형 구분과 12종 호환 정리",
        "stem": "cover-guide-car-tesla",
        "alt": "테슬라 모델 Y 주니퍼 TPE 바닥 매트 실물 제품 사진 — 테슬라 차량용품 가이드",
    },
    "/guide/car-hyundai/": {
        "tag": "가이드 · 현대", "title": "현대차 차종별 차량용품",
        "desc": "그랜저 GN7·아반떼 CN7·쏘나타 DN8·싼타페 MX5·투싼 NX4",
        "stem": "cover-guide-car-hyundai",
        "alt": "현대 그랜저 GN7 가죽 스마트키 케이스 실물 제품 사진 — 현대차 차량용품 가이드",
    },
    "/guide/car-kia/": {
        "tag": "가이드 · 기아", "title": "기아차 차종별 차량용품",
        "desc": "쏘렌토 MQ4·스포티지 NQ5·카니발 KA4·셀토스 SP2·레이",
        "stem": "cover-guide-car-kia",
        "alt": "기아 셀토스 맞춤형 트렁크 매트 실물 제품 사진 — 기아차 차량용품 가이드",
    },
    # ---- 매거진 3편 ----
    "/magazine/mini-pc-n100-n150-ryzen/": {
        "tag": "매거진 · 칩 비교", "title": "N100 vs N150 vs 라이젠 미니PC",
        "desc": "미니PC 칩 7종을 코어·GPU·전력으로 비교",
        "stem": "cover-magazine-mini-pc-chips",
        "alt": "CPU 칩 네 개가 나란히 놓인 일러스트 — 미니PC 프로세서 비교 매거진",
    },
    "/magazine/december-aliexpress-sale-strategy/": {
        "tag": "매거진 · 세일 전략", "title": "12월 알리 세일 손해 안 보는 법",
        "desc": "메리 윈터·브랜드 데이·페이데이 세일 전략",
        "stem": "cover-magazine-sale-strategy",
        "alt": "달력과 쇼핑카트·선물 상자 일러스트 — 12월 알리익스프레스 세일 전략",
    },
    "/magazine/gan-charger-pd31-guide/": {
        "tag": "매거진 · 충전 규격", "title": "GaN 충전기와 PD 3.1",
        "desc": "100W·140W·240W를 실패 없이 고르는 법",
        "stem": "cover-magazine-gan-charger-pd31-guide",
        "alt": "140W 디지털 디스플레이 충전기 실물 제품 사진 — GaN PD 3.1 충전기 안내",
    },
    # ---- 비교표 7편 ----
    "/curations/budget-mini-pc/": {
        "tag": "비교표 · 미니PC", "title": "10만~20만원대 미니PC 비교표",
        "desc": "GMKtec G3S vs BNCF BPad X1 포함 6종",
        "stem": "cover-curation-budget-mini-pc",
        "alt": "GMKtec G3S 미니PC 실물 제품 사진 — 10만~20만원대 미니PC 비교표 대표 이미지",
    },
    "/curations/desk-setup-gadgets/": {
        "tag": "비교표 · 데스크셋업", "title": "직장인 데스크셋업·충전 가젯",
        "desc": "허브·모니터·충전기를 한 표로",
        "stem": "cover-curation-desk-setup-gadgets",
        "alt": "UGREEN 디스플레이 USB-C 허브 실물 제품 사진 — 데스크셋업 가젯 비교표 대표 이미지",
    },
    "/curations/camping-car-essentials/": {
        "tag": "비교표 · 차박·캠핑", "title": "차박·캠핑·자동차 필수템",
        "desc": "보조배터리·랜턴·점프스타터 비교",
        "stem": "cover-curation-camping-car-essentials",
        "alt": "60000mAh 대용량 보조배터리 실물 제품 사진 — 차박·캠핑 장비 비교표 대표 이미지",
    },
    "/curations/under-200k-mini-pc/": {
        "tag": "비교표 · 미니PC", "title": "20만원 이하 미니PC TOP 5",
        "desc": "10만원대 서브 PC부터 가성비 5종",
        "stem": "cover-curation-under-200k-mini-pc",
        "alt": "MLLSE M2 미니PC 실물 제품 사진 — 20만원 이하 미니PC 비교표 대표 이미지",
    },
    "/curations/gan-100w-chargers/": {
        "tag": "비교표 · 충전기", "title": "100W 이상 GaN 충전기 TOP 5",
        "desc": "6포트·140W·380W 충전 스테이션 비교",
        "stem": "cover-curation-gan-100w-chargers",
        "alt": "유그린 100W 6포트 충전기 실물 제품 사진 — 100W 이상 GaN 충전기 비교표 대표 이미지",
    },
    "/curations/retro-handheld-compare/": {
        "tag": "비교표 · 레트로 게임기", "title": "레트로 휴대용 게임기 비교",
        "desc": "레트로이드 포켓 6·앤버닉·아야네오",
        "stem": "cover-curation-retro-handheld-compare",
        "alt": "레트로이드 포켓 6 게임기 실물 제품 사진 — 레트로 휴대용 게임기 비교표 대표 이미지",
    },
    "/curations/minipc-cpu-compare/": {
        "tag": "비교표 · 미니PC", "title": "미니PC CPU별 비교",
        "desc": "N95·N150·펜티엄 vs 라이젠·i9 11종",
        "stem": "cover-curation-minipc-cpu-compare",
        "alt": "FIREBAT R3 미니PC 실물 제품 사진 — 미니PC CPU별 비교표 대표 이미지",
    },
    "/curations/danawa-hot-picks/": {
        "tag": "비교표 · 인기 소액템", "title": "국내 인기 직구 소액템 16종",
        "desc": "AI 안경·스마트 선글라스 3종 포함 2026-12-28 큐레이션",
        "stem": "cover-curation-danawa-hot-picks",
        "alt": "클립형 오픈이어 무선 이어폰 실물 제품 사진 — 국내 인기 직구 소액템 16종 큐레이션",
    },
    "/guide/aliexpress-discount-code/": {
        "tag": "가이드 · 할인·결제", "title": "2027년 1월 알리 할인코드·초이스 데이",
        "desc": "2027 새해 세일 1/1~7 진행 중 · 공식 코드 5종·네이버페이 7,000원 할인",
        "stem": "cover-guide-aliexpress-discount-code",
        "alt": "할인코드와 달력 일러스트 — 알리익스프레스 2027년 1월 할인코드·초이스 데이 총정리",
    },
    "/guide/mini-pc-import-cost/": {
        "tag": "가이드 · 세금·통관", "title": "알리 미니PC 관세 포함 실구매가",
        "desc": "$150 면세 기준·부가세 10% 계산·모델별 실측가 표",
        "stem": "cover-guide-mini-pc-import-cost",
        "alt": "미니PC와 계산기 일러스트 — 알리 미니PC 관세 포함 실구매가 총정리",
    },
    # ---- 2027-01-01 핵심 키워드 가이드 5편 ----
    "/guide/power-bank-guide/": {
        "tag": "가이드 · 보조배터리", "title": "알리 보조배터리 추천 9종과 기내 반입 규정",
        "desc": "2027년 100Wh 초과 반입 금지 · 20000mAh=74Wh 계산 · 45W~300W 실측 비교",
        "stem": "cover-guide-power-bank",
        "alt": "알리 보조배터리 추천 9종과 2027 기내 반입 100Wh 규정 — 보조배터리 실측 비교 가이드",
    },
    "/guide/vacuum-cleaner-guide/": {
        "tag": "가이드 · 청소기", "title": "알리 무선청소기·로봇청소기 비교 추천",
        "desc": "흡입력·KC·$150 관부가세(청소기 8%)·EU 플러그 · 7종 실측",
        "stem": "cover-guide-vacuum",
        "alt": "알리 무선청소기·로봇청소기 7종 실측 비교와 $150 관부가세 — 청소기 직구 가이드",
    },
    "/guide/anc-earphone-headphone-guide/": {
        "tag": "가이드 · ANC 오디오", "title": "알리 ANC 무선이어폰·헤드폰 추천 5종",
        "desc": "QCY MeloBuds N70·에디파이어 W820NB Plus·W830NB 실측 · 5~10만 원대",
        "stem": "cover-guide-anc",
        "alt": "알리 ANC 무선이어폰·헤드폰 5종 실측 비교 — 노이즈캔슬링 5~10만 원대 가이드",
    },
    "/guide/desk-setup-keyboard-hub/": {
        "tag": "가이드 · 데스크셋업", "title": "2027 데스크셋업 — 키보드·허브·휴대용 모니터",
        "desc": "AULA F108 PRO·유그린 허브·제우스랩 모니터 3만~20만 원 실측표",
        "stem": "cover-guide-desk-setup",
        "alt": "알리 데스크셋업 — 기계식 키보드·USB-C 허브·휴대용 모니터 3만~20만 원 실측 비교",
    },
    "/guide/gan-charger-buying-guide/": {
        "tag": "가이드 · 충전기", "title": "알리 GaN 충전기 고르는 법 — 65W~240W",
        "desc": "단일 포트 출력·EU 플러그(돼지코 X)·E-Marker 5A·KC 번호 19종 실측",
        "stem": "cover-guide-gan-charger",
        "alt": "알리 GaN 충전기 65W·100W·140W·240W 고르는 법 — E-Marker 케이블과 EU 플러그 가이드",
    },
    "/curations/tesla-model-y-accessories/": {
        "tag": "비교표 · 테슬라", "title": "테슬라 모델 Y 추천 용품 총정리",
        "desc": "주니퍼·기존형·YL 세대별 매트·수납·거치대 실측가",
        "stem": "cover-curation-tesla-model-y-accessories",
        "alt": "테슬라 모델 Y 주니퍼 TPE 바닥 매트 실물 제품 사진 — 테슬라 모델 Y 추천 용품 큐레이션",
    },
    "/curations/gan-charger-65w-100w/": {
        "tag": "비교표 · 충전기", "title": "65W·100W GaN 충전기 비교 추천",
        "desc": "플러그(KR/EU/US)·베이스어스 스토어 쿠폰·주의 포함",
        "stem": "cover-curation-gan-charger-65w-100w",
        "alt": "GaN 충전기 실물 제품 사진 — 65W·100W GaN 충전기 비교 추천",
    },
    "/curations/aliexpress-vs-temu-price/": {
        "tag": "비교표 · 알리 vs 테무", "title": "알리 vs 테무 가격·혜택 비교",
        "desc": "실측 60종 가격 차이·추천 코드 acd847434·배송 차이",
        "stem": "cover-curation-aliexpress-vs-temu-price",
        "alt": "알리와 테무 가격을 나란히 비교한 일러스트 — 알리익스프레스 vs 테무 가격·혜택 비교",
    },
    # ---- 브랜드관 5곳 ----
    "/brands/xiaomi/": {
        "tag": "브랜드관 · 샤오미", "title": "샤오미(Xiaomi/Mijia) 직구 가이드",
        "desc": "생활가전·웨어러블을 가장 넓게 덮는 브랜드",
        "stem": "cover-brand-xiaomi",
        "alt": "샤오미 H501 SE 드라이어 실물 제품 사진 — 샤오미 직구 가이드 대표 이미지",
    },
    "/brands/baseus/": {
        "tag": "브랜드관 · 베이스어스", "title": "베이스어스(Baseus) 직구 가이드",
        "desc": "충전기·보조배터리에서 가장 많이 팔리는 이름",
        "stem": "cover-brand-baseus",
        "alt": "베이스어스 100W 충전기 실물 제품 사진 — 베이스어스 직구 가이드 대표 이미지",
    },
    "/brands/lenovo/": {
        "tag": "브랜드관 · 레노버", "title": "레노버(Lenovo/Xiaoxin/Legion) 직구 가이드",
        "desc": "중국 내수 태블릿의 가성비를 대표하는 이름",
        "stem": "cover-brand-lenovo",
        "alt": "레노버 리전 Y700 5세대 태블릿 실물 제품 사진 — 레노버 직구 가이드 대표 이미지",
    },
    "/brands/ugreen/": {
        "tag": "브랜드관 · 유그린", "title": "유그린(UGREEN) 직구 가이드",
        "desc": "허브·충전기 스펙이 가장 촘촘한 브랜드",
        "stem": "cover-brand-ugreen",
        "alt": "유그린 100W 6포트 충전기 실물 제품 사진 — 유그린 직구 가이드 대표 이미지",
    },
    "/brands/orico/": {
        "tag": "브랜드관 · 오리코", "title": "오리코(ORICO) 직구 가이드",
        "desc": "SSD 인클로저·DAS·멀티탭의 실속 브랜드",
        "stem": "cover-brand-orico",
        "alt": "오리코 5베이 DAS 실물 제품 사진 — 오리코 직구 가이드 대표 이미지",
    },
    "/brands/edifier/": {
        "tag": "브랜드관 · 에디파이어", "title": "에디파이어(Edifier) 직구 가이드",
        "desc": "데스크 스피커와 포터블 사운드의 가성비 브랜드",
        "stem": "cover-brand-edifier",
        "alt": "에디파이어 M60 스피커 실물 제품 사진 — 에디파이어 직구 가이드 대표 이미지",
    },
    "/brands/naturehike/": {
        "tag": "브랜드관 · 네이처하이크", "title": "네이처하이크(Naturehike) 직구 가이드",
        "desc": "캠핑 장비를 가볍고 저렴하게 맞추는 브랜드",
        "stem": "cover-brand-naturehike",
        "alt": "네이처하이크 수직 바베큐 스토브 실물 제품 사진 — 네이처하이크 직구 가이드 대표 이미지",
    },
    "/brands/gmktec/": {
        "tag": "브랜드관 · GMKtec", "title": "GMKtec 미니PC 직구 가이드",
        "desc": "N95부터 라이젠까지, 가성비 미니PC 전문 브랜드",
        "stem": "cover-brand-gmktec",
        "alt": "GMKtec NucBox M10 미니PC 실물 제품 사진 — GMKtec 직구 가이드 대표 이미지",
    },
    # ---- 도구 5종 ----
    "/calculator/": {
        "tag": "도구 · 관부가세", "title": "관부가세 계산기",
        "desc": "면세 한도 초과 여부와 예상 세금 1초 계산",
        "stem": "cover-tool-calculator",
        "alt": "계산기와 택배 상자·영수증 일러스트 — 해외직구 관부가세 계산기",
    },
    "/tracking/": {
        "tag": "도구 · 통관조회", "title": "통관·배송 조회",
        "desc": "유니패스·택배사 조회 바로가기",
        "stem": "cover-tool-tracking",
        "alt": "택배 화물차와 운송장 바코드 일러스트 — 해외직구 통관·배송 조회",
    },
    "/sizechart/": {
        "tag": "도구 · 사이즈표", "title": "해외 사이즈 변환표",
        "desc": "의류·신발·속옷·수영복 사이즈 비교",
        "stem": "cover-tool-sizechart",
        "alt": "옷·신발과 줄자 일러스트 — 해외직구 사이즈 변환표",
    },
    "/salecalendar/": {
        "tag": "도구 · 세일 달력", "title": "알리 세일 달력",
        "desc": "연간 세일 일정과 진행 중인 세일 D-day",
        "stem": "cover-magazine-sale-strategy",
        "alt": "달력과 쇼핑카트 일러스트 — 알리익스프레스 세일 달력",
    },
    "/temu-deals/": {
        "tag": "도구 · 테무 혜택", "title": "테무 할인·혜택 총정리",
        "desc": "추천 코드 acd847434·무료배송 13,000원·공식 보장·알리 vs 테무 60종",
        "stem": "cover-temu-deals",
        "alt": "테무 할인·혜택 요약 — 추천 코드 acd847434와 30% 할인·150,000원 쿠폰 묶음, 반품 90일·가격 조정 30일·배송 지연 크레딧",
    },
    "/charger-match/": {
        "tag": "도구 · 충전기 조합", "title": "충전기·케이블 조합기",
        "desc": "기기 1~3개로 필요한 W수와 케이블 계산",
        "stem": "cover-magazine-gan-charger-pd31-guide",
        "alt": "140W 충전기 실물 제품 사진 — USB-C PD 충전기·케이블 조합기",
    },
    # ---- 허브 ----
    "/guide/": {
        "tag": "허브 · 가이드", "title": "직구 초보 가이드 31편",
        "desc": "가입부터 통관·결제·차량용품·AI 안경·중국 춘절까지 순서대로",
        "stem": "cover-guide-first-aliexpress",
        "alt": "스마트폰과 택배 상자 일러스트 — 직구 초보 가이드 모음",
    },
    "/magazine/": {
        "tag": "허브 · 매거진", "title": "테크 매거진 3편",
        "desc": "미니PC 칩·세일 전략·충전 규격 리포트",
        "stem": "cover-magazine-mini-pc-chips",
        "alt": "CPU 칩 일러스트 — 직구가이드 테크 매거진",
    },
    "/curations/": {
        "tag": "허브 · 비교표", "title": "예산·용도별 비교표 11편",
        "desc": "미니PC·충전기·게임기·차박 장비·인기 소액템 비교",
        "stem": "cover-curation-budget-mini-pc",
        "alt": "GMKtec G3S 미니PC 실물 제품 사진 — 예산·용도별 비교표 모음",
    },
    "/brands/": {
        "tag": "허브 · 브랜드관", "title": "알리 핵심 브랜드 8곳",
        "desc": "샤오미·베이스어스·레노버·유그린·오리코·에디파이어·네이처하이크·GMKtec",
        "stem": "cover-brand-baseus",
        "alt": "베이스어스 100W 충전기 실물 제품 사진 — 알리 핵심 브랜드 비교",
    },
    "/qna/": {
        "tag": "허브 · Q&A", "title": "직구 Q&A 25건",
        "desc": "관세·통관·할인코드·배송 자주 묻는 질문",
        "stem": "inline-qna-search",
        "alt": "돋보기로 상품 카드를 찾는 일러스트 — 직구가이드 Q&A",
    },
}


def img_paths(entry: dict, prefix: str) -> tuple[str, str]:
    stem = entry["stem"]
    return f"{prefix}{ED}{stem}.webp", f"{prefix}{TH}{stem}.webp"


# ---------------------------------------------------------------------------
# 페이지별 '함께 보면 좋은' 링크 (문맥 매칭, 3~4개)
# ---------------------------------------------------------------------------
RELATED: dict[str, list[str]] = {
    # guides
    "/guide/first-aliexpress/": ["/guide/personal-customs-code/", "/guide/customs-duty/", "/guide/mini-pc-tech-checklist/", "/guide/temu-first-buy/"],
    "/guide/customs-duty/": ["/calculator/", "/guide/hapsan-tax/", "/guide/customs-refund/", "/tracking/"],
    "/guide/hapsan-tax/": ["/calculator/", "/guide/customs-duty/", "/guide/customs-hold-solution/", "/guide/customs-refund/"],
    "/guide/personal-customs-code/": ["/guide/customs-code-2027/", "/guide/customs-duty/", "/guide/first-aliexpress/", "/tracking/"],
    "/guide/customs-code-2027/": ["/guide/personal-customs-code/", "/guide/customs-hold-solution/", "/guide/customs-duty/", "/tracking/"],
    "/guide/temu-first-buy/": ["/guide/first-aliexpress/", "/guide/coupon-refund-tips/", "/guide/customs-code-2027/", "/calculator/"],
    "/guide/customs-refund/": ["/guide/customs-duty/", "/guide/coupon-refund-tips/", "/calculator/", "/tracking/"],
    "/guide/mini-pc-tech-checklist/": ["/guide/electronics-import/", "/guide/mini-pc-windows-check/", "/magazine/mini-pc-n100-n150-ryzen/", "/curations/budget-mini-pc/"],
    "/guide/electronics-import/": ["/guide/mini-pc-tech-checklist/", "/guide/customs-duty/", "/magazine/gan-charger-pd31-guide/", "/charger-match/"],
    "/guide/coupon-refund-tips/": ["/guide/aliexpress-coupon-stack/", "/guide/customs-refund/", "/guide/dcc-block/", "/salecalendar/"],
    "/guide/aliexpress-coupon-stack/": ["/brands/", "/salecalendar/", "/temu-deals/", "/guide/chinese-new-year-2027/", "/calculator/", "/guide/dcc-block/", "/guide/coupon-refund-tips/"],
    "/guide/aliexpress-discount-code/": ["/salecalendar/", "/guide/aliexpress-coupon-stack/", "/guide/chinese-new-year-2027/", "/calculator/", "/temu-deals/"],
    "/guide/mini-pc-import-cost/": ["/calculator/", "/curations/minipc-cpu-compare/", "/curations/under-200k-mini-pc/", "/guide/mini-pc-tech-checklist/"],
    "/guide/dcc-block/": ["/guide/aliexpress-coupon-stack/", "/guide/customs-duty/", "/calculator/", "/salecalendar/"],
    "/guide/english-address-forwarder/": ["/guide/personal-customs-code/", "/guide/customs-duty/", "/guide/amazon-taobao-guide/", "/tracking/"],
    "/guide/supplements-6-bottles/": ["/guide/customs-duty/", "/guide/hapsan-tax/", "/guide/customs-hold-solution/", "/calculator/"],
    "/guide/customs-hold-solution/": ["/tracking/", "/guide/personal-customs-code/", "/guide/hapsan-tax/", "/calculator/"],
    "/guide/amazon-taobao-guide/": ["/guide/english-address-forwarder/", "/guide/customs-duty/", "/calculator/", "/tracking/"],
    "/guide/aliexpress-choice-vs-normal/": ["/guide/coupon-refund-tips/", "/guide/aliexpress-coupon-stack/", "/guide/first-aliexpress/", "/magazine/december-aliexpress-sale-strategy/"],
    "/guide/mini-pc-windows-check/": ["/guide/mini-pc-tech-checklist/", "/guide/electronics-import/", "/magazine/mini-pc-n100-n150-ryzen/", "/curations/budget-mini-pc/"],
    "/guide/car-accessories-by-model/": ["/guide/car-tesla/", "/guide/car-hyundai/", "/guide/car-kia/", "/curations/camping-car-essentials/"],
    "/guide/car-tesla/": ["/curations/tesla-model-y-accessories/", "/guide/car-accessories-by-model/", "/guide/car-hyundai/", "/guide/car-kia/", "/guide/electronics-import/"],
    "/guide/car-hyundai/": ["/guide/car-accessories-by-model/", "/guide/car-tesla/", "/guide/car-kia/", "/guide/customs-duty/"],
    "/guide/car-kia/": ["/guide/car-accessories-by-model/", "/guide/car-tesla/", "/guide/car-hyundai/", "/guide/coupon-refund-tips/"],
    "/guide/ai-smart-glasses/": ["/curations/danawa-hot-picks/", "/guide/electronics-import/", "/guide/mini-pc-tech-checklist/", "/calculator/"],
    "/guide/chinese-new-year-2027/": ["/salecalendar/", "/tracking/", "/calculator/", "/guide/customs-code-2027/"],
    # 2027-01-01 핵심 키워드 가이드 5편
    "/guide/power-bank-guide/": ["/guide/gan-charger-buying-guide/", "/charger-match/", "/calculator/", "/guide/aliexpress-discount-code/", "/guide/electronics-import/"],
    "/guide/vacuum-cleaner-guide/": ["/calculator/", "/guide/customs-duty/", "/guide/electronics-import/", "/guide/aliexpress-discount-code/", "/guide/chinese-new-year-2027/"],
    "/guide/anc-earphone-headphone-guide/": ["/guide/electronics-import/", "/guide/coupon-refund-tips/", "/guide/gan-charger-buying-guide/", "/c/av/", "/calculator/"],
    "/guide/desk-setup-keyboard-hub/": ["/curations/desk-setup-gadgets/", "/guide/gan-charger-buying-guide/", "/magazine/gan-charger-pd31-guide/", "/guide/electronics-import/", "/calculator/"],
    "/guide/gan-charger-buying-guide/": ["/charger-match/", "/curations/gan-charger-65w-100w/", "/curations/gan-100w-chargers/", "/magazine/gan-charger-pd31-guide/", "/guide/power-bank-guide/"],
    # magazine
    "/magazine/mini-pc-n100-n150-ryzen/": ["/curations/minipc-cpu-compare/", "/curations/budget-mini-pc/", "/guide/mini-pc-tech-checklist/", "/guide/mini-pc-windows-check/"],
    "/magazine/december-aliexpress-sale-strategy/": ["/salecalendar/", "/guide/aliexpress-coupon-stack/", "/guide/coupon-refund-tips/", "/calculator/"],
    "/magazine/gan-charger-pd31-guide/": ["/charger-match/", "/curations/gan-100w-chargers/", "/guide/electronics-import/", "/calculator/"],
    # curations
    "/curations/budget-mini-pc/": ["/magazine/mini-pc-n100-n150-ryzen/", "/guide/mini-pc-tech-checklist/", "/curations/under-200k-mini-pc/", "/calculator/"],
    "/curations/desk-setup-gadgets/": ["/magazine/gan-charger-pd31-guide/", "/curations/gan-100w-chargers/", "/charger-match/", "/guide/electronics-import/"],
    "/curations/camping-car-essentials/": ["/guide/car-accessories-by-model/", "/guide/electronics-import/", "/guide/customs-duty/", "/calculator/", "/tracking/"],
    "/curations/under-200k-mini-pc/": ["/guide/mini-pc-import-cost/", "/curations/budget-mini-pc/", "/magazine/mini-pc-n100-n150-ryzen/", "/guide/mini-pc-tech-checklist/", "/calculator/"],
    "/curations/gan-100w-chargers/": ["/curations/gan-charger-65w-100w/", "/magazine/gan-charger-pd31-guide/", "/charger-match/", "/guide/electronics-import/", "/curations/desk-setup-gadgets/"],
    "/curations/retro-handheld-compare/": ["/guide/electronics-import/", "/guide/mini-pc-tech-checklist/", "/calculator/", "/curations/under-200k-mini-pc/"],
    "/curations/minipc-cpu-compare/": ["/guide/mini-pc-import-cost/", "/magazine/mini-pc-n100-n150-ryzen/", "/curations/budget-mini-pc/", "/guide/mini-pc-windows-check/", "/calculator/"],
    "/curations/danawa-hot-picks/": ["/guide/ai-smart-glasses/", "/curations/desk-setup-gadgets/", "/guide/electronics-import/", "/curations/"],
    "/curations/tesla-model-y-accessories/": ["/guide/car-tesla/", "/guide/car-accessories-by-model/", "/curations/camping-car-essentials/", "/calculator/"],
    "/curations/gan-charger-65w-100w/": ["/charger-match/", "/curations/gan-100w-chargers/", "/magazine/gan-charger-pd31-guide/", "/guide/aliexpress-discount-code/"],
    "/curations/aliexpress-vs-temu-price/": ["/temu-deals/", "/guide/temu-first-buy/", "/guide/aliexpress-discount-code/", "/guide/coupon-refund-tips/"],
    # brands
    "/brands/xiaomi/": ["/guide/customs-duty/", "/curations/desk-setup-gadgets/", "/guide/coupon-refund-tips/", "/calculator/"],
    "/brands/baseus/": ["/magazine/gan-charger-pd31-guide/", "/curations/gan-100w-chargers/", "/charger-match/", "/guide/electronics-import/"],
    "/brands/lenovo/": ["/curations/budget-mini-pc/", "/guide/mini-pc-tech-checklist/", "/guide/mini-pc-windows-check/", "/magazine/mini-pc-n100-n150-ryzen/"],
    "/brands/ugreen/": ["/curations/desk-setup-gadgets/", "/guide/electronics-import/", "/charger-match/", "/magazine/gan-charger-pd31-guide/"],
    "/brands/orico/": ["/guide/electronics-import/", "/curations/desk-setup-gadgets/", "/guide/coupon-refund-tips/", "/calculator/"],
    "/brands/edifier/": ["/guide/electronics-import/", "/curations/desk-setup-gadgets/", "/guide/coupon-refund-tips/", "/calculator/"],
    "/brands/naturehike/": ["/curations/camping-car-essentials/", "/guide/electronics-import/", "/guide/customs-duty/", "/calculator/"],
    "/brands/gmktec/": ["/guide/mini-pc-tech-checklist/", "/guide/mini-pc-windows-check/", "/curations/budget-mini-pc/", "/magazine/mini-pc-n100-n150-ryzen/"],
    # tools
    "/calculator/": ["/guide/hapsan-tax/", "/guide/customs-hold-solution/", "/guide/electronics-import/", "/guide/customs-refund/"],
    "/tracking/": ["/guide/customs-hold-solution/", "/guide/english-address-forwarder/", "/guide/hapsan-tax/", "/guide/customs-refund/"],
    "/sizechart/": ["/guide/first-aliexpress/", "/guide/aliexpress-choice-vs-normal/", "/guide/english-address-forwarder/", "/guide/customs-duty/"],
    "/salecalendar/": ["/guide/aliexpress-discount-code/", "/guide/chinese-new-year-2027/", "/temu-deals/", "/guide/aliexpress-coupon-stack/", "/guide/dcc-block/", "/calculator/"],
    "/temu-deals/": ["/curations/aliexpress-vs-temu-price/", "/salecalendar/", "/guide/temu-first-buy/", "/calculator/", "/guide/coupon-refund-tips/"],
    "/charger-match/": ["/guide/electronics-import/", "/curations/desk-setup-gadgets/", "/guide/customs-duty/", "/guide/coupon-refund-tips/"],
    # hubs
    "/guide/": ["/curations/", "/magazine/", "/salecalendar/", "/charger-match/"],
    "/magazine/": ["/curations/", "/guide/", "/calculator/", "/salecalendar/"],
    "/curations/": ["/curations/danawa-hot-picks/", "/guide/ai-smart-glasses/", "/magazine/", "/guide/"],
    "/brands/": ["/guide/", "/curations/", "/calculator/", "/magazine/"],
    "/qna/": ["/calculator/", "/tracking/", "/guide/customs-duty/", "/guide/first-aliexpress/"],
    # 카테고리 허브 — 노출은 있는데 클릭이 없던 비교표·가이드로 본문 링크를 뻗어 준다(2026-12-29)
    "/c/mini-pc/": ["/guide/mini-pc-import-cost/", "/curations/minipc-cpu-compare/", "/curations/under-200k-mini-pc/", "/guide/mini-pc-tech-checklist/", "/guide/mini-pc-windows-check/"],
    "/c/power/": ["/curations/gan-charger-65w-100w/", "/curations/gan-100w-chargers/", "/charger-match/", "/magazine/gan-charger-pd31-guide/", "/guide/customs-duty/", "/guide/gan-charger-buying-guide/", "/guide/power-bank-guide/"],
    "/c/car/": ["/curations/tesla-model-y-accessories/", "/guide/car-accessories-by-model/", "/guide/car-tesla/", "/guide/car-hyundai/", "/guide/car-kia/"],
    "/c/tech/": ["/guide/ai-smart-glasses/", "/curations/danawa-hot-picks/", "/curations/desk-setup-gadgets/", "/guide/electronics-import/", "/guide/desk-setup-keyboard-hub/"],
    "/c/living/": ["/guide/customs-duty/", "/curations/danawa-hot-picks/", "/guide/coupon-refund-tips/", "/guide/aliexpress-coupon-stack/", "/guide/vacuum-cleaner-guide/"],
    "/c/outdoor/": ["/curations/camping-car-essentials/", "/guide/electronics-import/", "/calculator/", "/guide/aliexpress-coupon-stack/"],
    "/c/av/": ["/curations/desk-setup-gadgets/", "/guide/ai-smart-glasses/", "/curations/retro-handheld-compare/", "/guide/aliexpress-coupon-stack/", "/guide/anc-earphone-headphone-guide/"],
}


def prefix_for_depth(depth: int) -> str:
    return "../" * depth


def rel_href(target: str, prefix: str) -> str:
    """사이트 루트 기준 경로 → 페이지 깊이에 맞는 상대 경로."""
    if target.startswith(("http://", "https://", "#")):
        return target
    return f"{prefix}{target.lstrip('/')}"


# ---- 카드 HTML -------------------------------------------------------------

def related_card(target: str, prefix: str) -> str:
    e = PAGES.get(target)
    if not e:
        return ""
    cover, thumb = img_paths(e, prefix)
    return (
        f'<a class="related-card" href="{esc(rel_href(target, prefix))}">\n'
        f'      <span class="related-thumb"><img src="{esc(thumb)}" alt="{esc(e["alt"])}" loading="lazy" decoding="async"></span>\n'
        f'      <span class="related-body"><span class="related-kicker">{esc(e["tag"])}</span>'
        f'<b>{esc(e["title"])}</b><small>{esc(e["desc"])}</small></span>\n'
        f'    </a>'
    )


def related_hub(page_path: str, prefix: str, heading: str = "함께 보면 좋은 가이드·비교표·도구",
                targets: list[str] | None = None, tag_id: str = "") -> str:
    """페이지 하단 카드형 내부 링크 블록. 이미 같은 블록이 있으면 빈 문자열."""
    targets = targets if targets is not None else RELATED.get(page_path, [])
    cards = "\n    ".join(c for c in (related_card(t, prefix) for t in targets) if c)
    if not cards:
        return ""
    hid = f' id="{esc(tag_id)}"' if tag_id else ""
    return (
        f'<section class="related-hub reveal" data-jg-related{hid}>\n'
        f'  <h2 class="doc-h2">{esc(heading)}</h2>\n'
        f'  <div class="related-grid">\n    {cards}\n  </div>\n'
        f'</section>'
    )


def hero_html(page_path: str, prefix: str, extra_class: str = "") -> str:
    e = PAGES.get(page_path)
    if not e:
        return ""
    cover, _ = img_paths(e, prefix)
    cls = f"doc-hero {extra_class}".strip()
    return (
        f'<figure class="{cls}">'
        f'<img src="{esc(cover)}" alt="{esc(e["alt"])}" width="1200" height="675" decoding="async" fetchpriority="high">'
        f'</figure>'
    )


def thumb_src(page_path: str, prefix: str) -> tuple[str, str]:
    e = PAGES.get(page_path)
    if not e:
        return "", ""
    _, thumb = img_paths(e, prefix)
    return thumb, e["alt"]


# ---- 제품 상세(/p/{n}/) → 관련 가이드·비교표·브랜드관 -------------------------

CAT_RELATED: dict[str, list[str]] = {
    # 2026-12-29 AI 팀 감사: 인바운드가 3~17개로 죽어 있던 고전환 비교표·쿠폰 가이드로
    # 제품 페이지(418개)에서 문맥 링크를 자동으로 뻗는다. 마지막 자리는 브랜드관으로 교체될 수 있다.
    "mini-pc": ["/guide/mini-pc-import-cost/", "/curations/minipc-cpu-compare/", "/curations/under-200k-mini-pc/", "/guide/mini-pc-tech-checklist/"],
    "power": ["/curations/gan-charger-65w-100w/", "/curations/gan-100w-chargers/", "/charger-match/", "/magazine/gan-charger-pd31-guide/"],
    "tech": ["/guide/aliexpress-discount-code/", "/guide/electronics-import/", "/curations/danawa-hot-picks/", "/curations/desk-setup-gadgets/"],
    "av": ["/guide/aliexpress-discount-code/", "/guide/electronics-import/", "/guide/ai-smart-glasses/", "/curations/desk-setup-gadgets/"],
    "living": ["/guide/aliexpress-discount-code/", "/guide/customs-duty/", "/curations/danawa-hot-picks/", "/guide/coupon-refund-tips/"],
    "outdoor": ["/guide/aliexpress-discount-code/", "/curations/camping-car-essentials/", "/guide/electronics-import/", "/calculator/"],
    "car": ["/curations/tesla-model-y-accessories/", "/guide/car-accessories-by-model/", "/curations/camping-car-essentials/", "/guide/car-tesla/"],
}
BRAND_SLUG = {"Xiaomi": "xiaomi", "Baseus": "baseus", "Lenovo": "lenovo", "UGREEN": "ugreen", "ORICO": "orico",
              "Edifier": "edifier", "Naturehike": "naturehike", "GMKtec": "gmktec"}
# 차종별 차량용품 30종(#353~#382) — products.json 의 carBrand 값으로 브랜드 가이드에 연결
CAR_BRAND_GUIDE = {
    "tesla": "/guide/car-tesla/",
    "hyundai": "/guide/car-hyundai/",
    "kia": "/guide/car-kia/",
    "universal": "/guide/car-accessories-by-model/",
}


def related_for_product(cat: str, brand_name: str = "", product: dict | None = None) -> list[str]:
    base = list(CAT_RELATED.get(cat, ["/guide/customs-duty/", "/calculator/", "/guide/coupon-refund-tips/", "/tracking/"]))
    slug = BRAND_SLUG.get(brand_name)
    if slug:
        target = f"/brands/{slug}/"
        if target not in base:
            base[-1] = target
    car_brand = str((product or {}).get("carBrand") or "").strip().lower()
    guide = CAR_BRAND_GUIDE.get(car_brand)
    if guide and guide in PAGES:
        base = [guide] + [x for x in base if x != guide]
    return base[:4]


def related_hub_for_product(cat: str, brand_name: str, prefix: str = "../../", product: dict | None = None) -> str:
    targets = related_for_product(cat, brand_name, product)
    cards = "\n    ".join(related_card(t, prefix) for t in targets if t in PAGES)
    return (
        '<section class="related-hub reveal" id="related-guides" aria-labelledby="related-guides-title">\n'
        '    <h2 class="sec-title" id="related-guides-title">이 제품, 더 알아보기 — 관련 가이드·비교표</h2>\n'
        f'    <div class="related-grid">\n    {cards}\n  </div>\n'
        '  </section>'
    )


def product_mini_card(n: int, prefix: str, cls: str = "inline-prod") -> str:
    """번호만으로 실물 제품 사진 + 이름 + 참고가 미니 카드."""
    p = BY_N.get(n)
    if not p:
        return ""
    img = thumbs.thumb_path(p.get("img") or "assets/logo.png", prefix)
    price = f"약 {p['krw']:,}원" if p.get("krw") else (p.get("sale") or "가격 확인")
    import alt_text  # noqa: E402

    alt = alt_text.product_card_alt(p)
    return (
        f'<a class="{cls}" href="{prefix}p/{n}/">'
        f'<img src="{esc(img)}" alt="{esc(alt)}" width="400" height="400" loading="lazy" decoding="async">'
        f'<span class="inline-prod-txt"><b>#{esc(p["id"])} {esc(p["name"])}</b><small>{esc(price)}</small></span></a>'
    )


def qna_product_card(n: int, prefix: str) -> str:
    """Q&A 답변 안 미니 상품 카드 — 실물 사진 + 번호·이름 + 참고가."""
    p = BY_N.get(n)
    if not p:
        return ""
    img = thumbs.thumb_path(p.get("img") or "assets/logo.png", prefix)
    price = f"약 {p['krw']:,}원" if p.get("krw") else (p.get("sale") or "가격 확인")
    import alt_text  # noqa: E402

    alt = alt_text.product_card_alt(p)
    return (
        f'<a class="qna-prod" href="{prefix}p/{n}/" data-item-id="{esc(p["id"])}" data-item-name="{esc(p["name"])}">'
        f'<img src="{esc(img)}" alt="{esc(alt)}" width="46" height="46" loading="lazy" decoding="async">'
        f'<span><b>#{esc(p["id"])} {esc(p["name"])}</b><small>{esc(price)}</small></span>'
        f'<span class="qna-prod-go">상세 →</span></a>'
    )


def product_strip(nums: list[int], prefix: str, heading: str = "이 글의 주제와 관련된 제품", key: str = "") -> str:
    cards = "".join(product_mini_card(n, prefix) for n in nums if n in BY_N)
    mark = f' data-jg="{esc(key)}"' if key else ""
    return (
        f'<div class="inline-prods"{mark}>\n'
        f'  <p class="inline-prods-h">{esc(heading)}</p>\n'
        f'  <div class="inline-prods-grid">{cards}</div>\n'
        f'</div>'
    )


def inline_figure(stem: str, alt: str, caption: str, prefix: str, key: str = "") -> str:
    mark = f' data-jg="{esc(key)}"' if key else ""
    return (
        f'<figure class="doc-figure"{mark}>'
        f'<img src="{esc(prefix)}{ED}{esc(stem)}.webp" alt="{esc(alt)}" width="1200" height="675" loading="lazy" decoding="async">'
        f'<figcaption>{esc(caption)}</figcaption>'
        f'</figure>'
    )


# ---- 가이드 페이지 본문에 넣는 도해·제품 스트립 위치 ---------------------------
#   before: 이 접두어로 시작하는 <h2> 바로 앞에 넣는다. "END" 면 본문 끝.
GUIDE_INLINE: dict[str, list[dict]] = {
    "first-aliexpress": [
        {"before": "4단계", "stem": "inline-guide-first-aliexpress-2",
         "alt": "다섯 단계 표시가 점선 길을 따라 쇼핑카트와 택배로 이어지는 일러스트 — 알리 첫 주문 순서",
         "caption": "가입·P번호·결제·배송 추적까지, 처음 한 번만 이 순서를 지키면 됩니다."},
        {"before": "END", "products": [46, 224, 90], "heading": "첫 주문에 많이 사는 제품 — 미니PC·충전기·스마트밴드"},
    ],
    "temu-first-buy": [
        {"before": "2. 초보자가", "stem": "inline-guide-temu-first-buy-2",
         "alt": "앱 설치 — 설치 후 1시간 이내 코드 입력 — 13,000원 이상 첫 주문 순서를 보여 주는 타임라인 도해 — 테무 신규 앱 첫 구매 가이드",
         "caption": "코드는 앱을 처음 설치한 뒤 1시간 이내에 입력해야 합니다(테무 공식 FAQ 기준). 조건·혜택은 앱 내 표시 기준입니다."},
        {"before": "END", "products": [392, 279, 387, 322], "heading": "이 글에서 비교한 테무 매칭 대표 4종 — 상세 페이지에서 알리·테무 가격 나란히 보기"},
    ],
    "customs-duty": [
        {"before": "4. 품목별", "stem": "inline-guide-customs-duty-2",
         "alt": "택배가 면세 한도 기준선을 넘는 순간 저울과 동전이 함께 표시된 일러스트 — 관부가세 계산",
         "caption": "한도($150)는 '물품가격' 기준입니다. 넘는 순간 초과분이 아니라 금액 전체에 세금이 붙습니다."},
        {"before": "6. 자주 하는 오해", "products": [46, 47, 262], "heading": "예시에 나온 미니PC처럼 — ITA 관세 0% 전자기기"},
    ],
    "hapsan-tax": [
        {"before": "4. 면세 판정", "stem": "inline-guide-hapsan-tax-2",
         "alt": "작은 택배 세 개가 하나의 큰 택배로 합쳐지는 일러스트 — 합산과세 기준",
         "caption": "같은 날 같은 셀러에서 주문하면 따로 배송돼도 한 건으로 합쳐서 판정합니다."},
        {"before": "END", "products": [20, 262, 279], "heading": "금액대 예시로 자주 나오는 제품 — 어댑터·미니PC·충전기"},
    ],
    "personal-customs-code": [
        {"before": "4. 조회", "stem": "inline-guide-personal-customs-code-2",
         "alt": "휴대폰 QR코드와 신분증·통관 도장 일러스트 — 개인통관고유부호 발급·조회",
         "caption": "유니패스에서 1분이면 발급되고, 잊어버렸을 때도 같은 화면에서 조회할 수 있습니다."},
        {"before": "END", "products": [46, 224], "heading": "P번호 입력 후 많이 사는 제품"},
    ],
    "customs-code-2027": [
        {"before": "2. 대상별", "stem": "inline-guide-customs-code-2027-2",
         "alt": "2026년 이전 발급 — 2027년 생일 만료 — 만료 전후 30일 갱신 — 1년 연장 순서를 보여 주는 타임라인 도해 — 2027년 개인통관고유부호 갱신",
         "caption": "만료일을 가운데 두고 앞뒤 30일, 총 60일이 갱신 신청 기간입니다. 놓치면 만료 30일이 지난 뒤 해지될 수 있습니다."},
        {"before": "END", "products": [46, 224, 262], "heading": "P번호 갱신 후 다시 주문이 몰리는 제품 — 미니PC·충전기"},
    ],
    "customs-refund": [
        {"before": "4. 얼마가 돌아오나", "stem": "inline-guide-customs-refund-2",
         "alt": "지갑으로 동전이 돌아오는 화살표와 영수증 일러스트 — 해외직구 관세환급",
         "caption": "관세환급은 수입신고 수리일부터 6개월 안에, 원판매자에게 반품한 경우 신청할 수 있습니다."},
    ],
    "mini-pc-tech-checklist": [
        {"before": "3. 세금은", "stem": "inline-guide-mini-pc-tech-checklist-2",
         "alt": "체크리스트 클립보드와 미니PC·플러그 어댑터 일러스트 — 미니PC 직구 체크리스트",
         "caption": "전파인증·어댑터·세금·통관·수령 확인을 한 장으로 정리했습니다."},
        {"before": "END", "products": [46, 47, 45, 262], "heading": "체크리스트 통과 후 비교해 볼 만한 제품"},
    ],
    "electronics-import": [
        {"before": "5. 전압과 플러그", "stem": "inline-guide-electronics-import-2",
         "alt": "여러 나라 전원 플러그와 변압기·인증 배지 일러스트 — 전자기기 직구 전압·플러그 확인",
         "caption": "돼지코(플러그 변환)와 변압기(110V→220V)는 완전히 다른 물건입니다."},
    ],
    "coupon-refund-tips": [
        {"before": "4. 무료반품", "stem": "inline-guide-coupon-refund-tips-2",
         "alt": "열린 택배 상자와 반품 화살표·방패 일러스트 — 무료반품·분쟁 환불 절차",
         "caption": "받은 날 개봉 영상부터가 증거입니다. 5일 무료반품과 분쟁 절차를 구분하세요."},
        {"before": "END", "products": [66, 221, 179], "heading": "환불·분쟁이 잦은 충전기·케이블 — 옵션 확인용"},
    ],
    "aliexpress-coupon-stack": [
        {"before": "4. 코드가 안 먹는", "stem": "inline-guide-aliexpress-coupon-stack-2",
         "alt": "겹쳐 놓은 할인 쿠폰과 동전·신용카드 일러스트 — 알리 할인코드 겹쳐 쓰기",
         "caption": "스토어·팔로우 쿠폰 → 플랫폼 쿠폰·할인코드 → 코인 → 카드·페이 즉시할인 순서가 중요합니다."},
    ],
    "dcc-block": [
        {"before": "4. 막는 방법", "stem": "inline-guide-dcc-block-2",
         "alt": "신용카드와 동전 더미·환전 화살표 일러스트 — 해외원화결제 DCC 차단",
         "caption": "원화(₩)로 결제하면 환전이 두 번 일어나 3~8%를 더 냅니다."},
    ],
    "english-address-forwarder": [
        {"before": "5. 배대지 기본", "stem": "inline-guide-english-address-forwarder-2",
         "alt": "주소 라벨이 붙은 택배 상자와 집·비행기 경로 일러스트 — 영문주소·배대지 기본",
         "caption": "아파트 동·호수는 Street address 2번째 줄에, P번호는 받는 사람 정보에 적습니다."},
    ],
    "supplements-6-bottles": [
        {"before": "4. 금액이 $150", "stem": "inline-guide-supplements-6-bottles-2",
         "alt": "영양제 여섯 병이 검사 라인 앞에 놓인 일러스트 — 영양제 6병·150달러 통관 기준",
         "caption": "영양제는 '6병'과 '$150' 두 기준을 모두 봐야 합니다."},
    ],
    "customs-hold-solution": [
        {"before": "7. 해결 순서", "stem": "inline-guide-customs-hold-solution-2",
         "alt": "세관 차단봉 앞에서 멈춘 택배 상자와 시계·전화기 일러스트 — 통관 보류 해결 순서",
         "caption": "보류 문구에 적힌 사유를 먼저 확인하고, 받는 사람 이름·P번호부터 대조합니다."},
        {"before": "END", "products": [46, 224, 48], "heading": "전파인증·요건확인 대상이 되기 쉬운 전자기기"},
    ],
    "amazon-taobao-guide": [
        {"before": "5. 직배송과 배대지", "stem": "inline-guide-amazon-taobao-guide-2",
         "alt": "비행기와 화물선 경로가 배대지 창고로 모이는 일러스트 — 아마존·타오바오 직구",
         "caption": "발송국(중국발 $150, 미국발 $200)과 품목, 금액 세 조건이 맞아야 합니다."},
    ],
    "aliexpress-choice-vs-normal": [
        {"before": "5. 가격과 할인", "stem": "inline-guide-aliexpress-choice-vs-normal-2",
         "alt": "두 택배 상자를 나란히 비교한 일러스트 — 알리 Choice와 일반 셀러 차이",
         "caption": "Choice가 항상 싼 것은 아니고, 무료반품은 '표시가 있는 상품'에만 붙습니다."},
        {"before": "END", "products": [66, 221, 46], "heading": "Choice·일반 셀러 모두에서 많이 사는 제품"},
    ],
    "mini-pc-windows-check": [
        {"before": "3. 발열·소음", "stem": "inline-guide-mini-pc-windows-check-2",
         "alt": "미니PC와 모니터·체크리스트 일러스트 — 미니PC 수령 후 윈도우·발열 확인",
         "caption": "받은 날 개봉 영상과 옵션 대조부터, 윈도우 인증·초기화·발열 테스트를 순서대로."},
    ],
    "chinese-new-year-2027": [
        {"before": "3. 배송조회", "stem": "inline-guide-cny-2027-timeline",
         "alt": "1월 초 주문 여유 → 1월 중순 속도 저하 → 1월 하순 사실상 마감 → 2월 5~13일 공식 연휴 → 2월 14일~2월 말 적체 해소로 이어지는 2027 중국 춘절 직구 타임라인 도해",
         "caption": "주문 지연·발송 재개 구간은 과거 패턴 기반 예상치입니다. 알리·테무 공식 공지는 2026-12-28 현재 미발표이며, 국내 창고·국내 발송 상품은 춘절 영향이 없습니다."},
    ],
    # ---- 자동차·차종별 가이드 4편 (2026-12-25) ----
    "car-accessories-by-model": [
        {"before": "4. 안전·녹화·내비", "products": [379, 322, 186, 158],
         "heading": "전원·충전·커넥티비티 — 무선 카플레이 · Qi2 충전 거치대 · 차량 충전기 · 점프스타터"},
        {"before": "5. 세차·청소·관리", "products": [82, 29, 229, 25],
         "heading": "안전·녹화·내비 — 블랙박스 · 룸미러 · 카플레이 HUD"},
        {"before": "6. 공기·계절·편의", "products": [380, 381, 193, 72],
         "heading": "세차·청소·관리 — 차량 청소기 · 스노폼 랜스 · 고압 세차건"},
        {"before": "7. 구매 전 체크리스트", "products": [316, 328, 313, 382],
         "heading": "공기·계절·편의 — 에어펌프 · 터보 제트팬 · 앞유리 선쉐이드"},
    ],
    "car-tesla": [
        {"before": "3. 모델 Y 기존형", "products": [353, 354, 355, 357, 363, 364],
         "heading": "모델 Y 주니퍼(2025+) 전용 — 매트 · 선쉐이드 · 보호필름 · 수납 · 머드플랩"},
        {"before": "4. 모델 3 하이랜드·기존형", "products": [356, 358, 359, 360, 361, 362],
         "heading": "모델 Y 기존형(2020~2024)과 모델 3 하이랜드 공용 — 수납 · 거치 · 허브"},
    ],
    "car-hyundai": [
        {"before": "3. 아반떼 CN7", "products": [365, 186, 163, 382],
         "heading": "그랜저 GN7 추천 — 스마트키 케이스 · 차량 충전기 · 블루투스 수신기 · 선쉐이드"},
        {"before": "4. 쏘나타 DN8", "products": [366, 379, 322, 173],
         "heading": "아반떼 CN7 추천 — 패들 시프트 커버 · 무선 카플레이 · Qi2 거치대 · 차량 선풍기"},
        {"before": "5. 싼타페 MX5", "products": [367, 186, 300, 379],
         "heading": "쏘나타 DN8 추천 — 콘솔 스크린 필름 · 차량 충전기 · 카플레이 모니터 · 무선 카플레이"},
        {"before": "6. 투싼 NX4", "products": [368, 369, 380, 382],
         "heading": "싼타페 MX5 추천 — 무선충전 패드 · 컵홀더 인서트 · 차량 청소기 · 선쉐이드"},
        {"before": "7. 구매 전 체크리스트", "products": [370, 316, 322, 158],
         "heading": "투싼 NX4 추천 — 콘솔 트레이 · 에어펌프 · Qi2 거치대 · 점프스타터"},
    ],
    "car-kia": [
        {"before": "3. 스포티지 NQ5", "products": [371, 372, 322, 380],
         "heading": "쏘렌토 MQ4 추천 — 센터 콘솔 수납함 · 무선충전 패드 · Qi2 거치대 · 차량 청소기"},
        {"before": "4. 카니발 KA4", "products": [373, 374, 379, 382],
         "heading": "스포티지 NQ5 추천 — 콘솔 트레이 · 히든 암레스트 박스 · 무선 카플레이 · 선쉐이드"},
        {"before": "5. 셀토스 SP2", "products": [375, 376, 316, 173],
         "heading": "카니발 KA4 추천 — 센터 콘솔 정리함 · 팔걸이 트레이 · 에어펌프 · 차량 선풍기"},
        {"before": "6. 레이", "products": [377, 379, 380, 186],
         "heading": "셀토스 SP2 추천 — 트렁크 매트 · 무선 카플레이 · 차량 청소기 · 차량 충전기"},
        {"before": "7. 구매 전 체크리스트", "products": [378, 382, 163, 186],
         "heading": "기아 레이 추천 — LED 실내등 키트 · 선쉐이드 · 블루투스 수신기 · 차량 충전기"},
    ],
}

QNA_CATEGORY_IMG: dict[str, tuple[str, str]] = {
    "제품 추천": ("assets/products/046.jpg", "GMKtec G3S 미니PC 실물 제품 사진 — Q&A 제품 추천"),
    "할인코드 · 구매": (ED + "cover-guide-aliexpress-coupon-stack.webp", "겹쳐 놓은 할인 쿠폰 일러스트 — Q&A 할인코드·구매"),
    "통관 · 관세": (ED + "cover-guide-customs-duty.webp", "저울 위 택배 상자 일러스트 — Q&A 통관·관세"),
    "제품 찾기": (ED + "inline-qna-search.webp", "돋보기로 상품 카드를 찾는 일러스트 — Q&A 제품 찾기"),
    "배송 · 반품": (ED + "cover-guide-english-address-forwarder.webp", "주소 라벨이 붙은 택배 상자 일러스트 — Q&A 배송·반품"),
    "협업 · 제안": (ED + "inline-qna-collab.webp", "악수하는 두 사람 일러스트 — Q&A 협업·제안"),
}



# ===========================================================================
# 정적 HTML 후처리 — 생성된 페이지(매거진·비교표·브랜드·도구 등)에 일괄 적용
# ===========================================================================
import posixpath  # noqa: E402
import re  # noqa: E402

TAG_RE = re.compile(r"<[^>]+>")


def resolve_target(target: str, page_path: str) -> str | None:
    target = (target or "").strip()
    if not target or target.startswith(("http://", "https://", "#", "mailto:", "tel:", "javascript:")):
        return None
    clean = target.split("#")[0].split("?")[0]
    if not clean:
        return None
    p = posixpath.normpath(clean if clean.startswith("/") else posixpath.join(page_path, clean))
    if not p.endswith("/"):
        p += "/"
    return p if p.startswith("/") else "/" + p


def _thumb_for(target_path: str, prefix: str) -> tuple[str, str] | None:
    if target_path in PAGES:
        return thumb_src(target_path, prefix)
    m = re.fullmatch(r"/p/(\d+)/", target_path)
    if m:
        p = BY_N.get(int(m.group(1)))
        if p and p.get("img"):
            import alt_text  # noqa: E402
            return thumbs.thumb_path(p['img'], prefix), alt_text.product_card_alt(p)
    return None


def enrich_link_cards(text: str, page_path: str, prefix: str) -> tuple[str, int]:
    """<a class="link-card" href="..."> 안에 대상 페이지·제품의 썸네일을 넣는다(있으면 건너뜀)."""
    pat = re.compile(r'<a class="link-card" href="([^"]+)"([^>]*)>(\s*)(<span class="link-thumb">)?')
    inserted = 0

    def repl(m: re.Match) -> str:
        nonlocal inserted
        if m.group(4):
            return m.group(0)
        tp = resolve_target(m.group(1), page_path)
        t = _thumb_for(tp, prefix) if tp else None
        if not t:
            return m.group(0)
        img, alt = t
        inserted += 1
        thumb = (
            f'<span class="link-thumb"><img src="{esc(img)}" alt="{esc(alt)}" '
            f'loading="lazy" decoding="async"></span>{m.group(3)}'
        )
        return f'<a class="link-card" href="{m.group(1)}"{m.group(2)}>{m.group(3)}{thumb}'

    out = pat.sub(repl, text)
    return out, inserted


def decorate_cards(text: str, page_path: str, prefix: str) -> tuple[str, int]:
    """hub-card · guide-card · brand-card 목록 카드에 대표 썸네일을 넣는다."""
    changed = 0
    if 'class="hub-thumb"' not in text:
        pat = re.compile(r'(<a class="hub-card[^"]*"[^>]*href=")([^"]+)("[^>]*>)\n(.*?)\n      </a>', re.S)

        def repl(m: re.Match) -> str:
            nonlocal changed
            tp = resolve_target(m.group(2), page_path)
            t = thumb_src(tp, prefix) if tp in PAGES else ("", "")
            if not t[0]:
                return m.group(0)
            inner = "\n".join("  " + line for line in m.group(4).split("\n"))
            changed += 1
            return (
                f'{m.group(1)}{m.group(2)}{m.group(3)}\n'
                f'        <img class="hub-thumb" src="{esc(t[0])}" alt="{esc(t[1])}" loading="lazy" decoding="async">\n'
                f'        <span class="hub-body">\n{inner}\n        </span>\n      </a>'
            )

        text = pat.sub(repl, text)

    if 'class="guide-thumb"' not in text:
        pat = re.compile(r'(<a class="guide-card"[^>]*href=")([^"]+)("[^>]*>)\n(.*?)\n      </a>', re.S)

        def repl_g(m: re.Match) -> str:
            nonlocal changed
            tp = resolve_target(m.group(2), page_path)
            t = thumb_src(tp, prefix) if tp in PAGES else ("", "")
            if not t[0]:
                return m.group(0)
            inner = "\n".join("  " + line for line in m.group(4).split("\n"))
            changed += 1
            return (
                f'{m.group(1)}{m.group(2)}{m.group(3)}\n'
                f'        <img class="guide-thumb" src="{esc(t[0])}" alt="{esc(t[1])}" loading="lazy" decoding="async">\n'
                f'        <span class="guide-body">\n{inner}\n        </span>\n      </a>'
            )

        text = pat.sub(repl_g, text)

    if 'class="brand-thumb"' not in text:
        pat = re.compile(r'(<a class="brand-card[^"]*"[^>]*href=")([^"]+)("[^>]*>)\n(.*?)\n      </a>', re.S)

        def repl_b(m: re.Match) -> str:
            nonlocal changed
            tp = resolve_target(m.group(2), page_path)
            t = thumb_src(tp, prefix) if tp in PAGES else ("", "")
            if not t[0]:
                return m.group(0)
            inner = "\n".join("  " + line for line in m.group(4).split("\n"))
            changed += 1
            return (
                f'{m.group(1)}{m.group(2)}{m.group(3)}\n'
                f'        <img class="brand-thumb" src="{esc(t[0])}" alt="{esc(t[1])}" loading="lazy" decoding="async">\n'
                f'        <span class="brand-body">\n{inner}\n        </span>\n      </a>'
            )

        text = pat.sub(repl_b, text)
    return text, changed


def add_hero_html(text: str, page_path: str, prefix: str) -> tuple[str, int]:
    if 'class="doc-hero' in text or page_path not in PAGES:
        return text, 0
    hero = hero_html(page_path, prefix)
    m = re.search(r'<div class="doc-head[^"]*">.*?</div>[ \t]*\n', text, re.S)
    if not hero or not m:
        return text, 0
    return text[: m.end()] + f"  {hero}\n\n" + text[m.end():], 1


def add_related_section(text: str, page_path: str, prefix: str, heading: str = "") -> tuple[str, int]:
    if "data-jg-related" in text:
        return text, 0
    hub = related_hub(page_path, prefix, heading=heading) if heading else related_hub(page_path, prefix)
    if not hub:
        return text, 0
    m = re.search(r'[ \t]*<section[^>]*>\s*<h2 class="doc-h2">이어서 읽기</h2>.*?</section>\s*', text, re.S)
    if m:
        return text[: m.start()] + "  " + hub + "\n\n" + text[m.end():], 1
    fm = re.search(r'[ \t]*<footer class="(?:article|seo)-foot">', text)
    if fm:
        return text[: fm.start()] + "  " + hub + "\n\n" + text[fm.start():], 1
    return text, 0


def apply_visuals_to_html(text: str, page_path: str, prefix: str, heading: str = "") -> tuple[str, dict]:
    stats = {"hero": 0, "related": 0, "cards": 0, "thumbs": 0}
    text, stats["hero"] = add_hero_html(text, page_path, prefix)
    text, stats["cards"] = decorate_cards(text, page_path, prefix)
    text, stats["related"] = add_related_section(text, page_path, prefix, heading)
    text, stats["thumbs"] = enrich_link_cards(text, page_path, prefix)
    return text, stats


def apply_visuals_to_file(path: Path, heading: str = "") -> dict:
    rel = path.relative_to(ROOT)
    depth = len(rel.parts) - 1
    prefix = "../" * depth
    page_path = "/" + "/".join(rel.parts[:-1]) + ("/" if len(rel.parts) > 1 else "")
    text = path.read_text(encoding="utf-8")
    new, stats = apply_visuals_to_html(text, page_path, prefix, heading)
    if new != text:
        path.write_text(new, encoding="utf-8")
    return stats


if __name__ == "__main__":
    print(f"PAGES {len(PAGES)} · RELATED {len(RELATED)} · GUIDE_INLINE {len(GUIDE_INLINE)}")
    missing = [p for p in RELATED if p not in PAGES]
    print("RELATED without PAGES:", missing)
    bad = [t for ts in RELATED.values() for t in ts if t not in PAGES]
    print("targets without PAGES:", sorted(set(bad)))
    for e in PAGES.values():
        for d in (ROOT / ED, ROOT / TH):
            if not (d / f"{e['stem']}.webp").exists():
                print("MISSING IMG", e["stem"])

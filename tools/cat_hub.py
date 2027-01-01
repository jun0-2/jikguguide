#!/usr/bin/env python3
"""카테고리 7개 '구매 의사결정 허브' 확장 (2026-12-29 AI 팀 개편 ②).

    from cat_hub import hub_html, faqs, faq_jsonld, filter_script

- /c/{cat_id}/ 페이지 상단에 3줄 추천 기준 · 가격대 빠른 필터 칩 · 구매 전 확인(주의) ·
  관련 랜딩 바로가기를 넣고, 하단에 자주 묻는 질문(FAQ) 블록을 붙인다.
- 새 제품·가격을 지어내지 않는다: 문구는 카탈로그 실측 데이터의 사실만 쓰고,
  필터 칩 구간·개수는 products.json 의 krw 로 빌드 시점에 계산한다.
- FAQPage JSON-LD 도 같은 FAQ 목록에서 만든다(단일 소스).
"""
from __future__ import annotations

import re

from site_data import BY_N, esc


def _count(items: list[dict], lo: int | None, hi: int | None) -> int:
    n = 0
    for p in items:
        v = p.get("krw") or 0
        if lo is not None and v < lo:
            continue
        if hi is not None and v > hi:
            continue
        n += 1
    return n


# 카테고리별 의사결정 요약 — 문구·구간·FAQ·랜딩 링크의 단일 소스.
#   bands: (data-band, 라벨, 최소 krw, 최대 krw=None)
CAT_HUB: dict[str, dict] = {
    "mini-pc": {
        "title": "미니PC·태블릿, 이렇게 고르세요",
        "criteria": [
            ("10만 원대 입문", "문서·웹서핑·영상 감상용 서브 PC나 휴대용 태블릿 — 15만 원 이하(#262 MLLSE M2·#045 BNCF BPad X1)부터 봅니다."),
            ("20~40만 원대 사무·학습", "GMKtec G3S(#046)·FIREBAT R3(#263)·GenMachine(#265)·샤오신 패드처럼 CPU(N150·7430U·5300U)와 옵션을 비교합니다."),
            ("50만 원 이상 작업·게임", "라이젠 6600H·H255·i9(#050·#266·#267)과 고성능 태블릿(#043) — 램·SSD가 포함된 완본체인지 먼저 확인합니다."),
        ],
        "bands": [
            ("0-150000", "15만 원 이하", 0, 150000),
            ("150000-350000", "15~35만 원", 150000, 350000),
            ("350000-600000", "35~60만 원", 350000, 600000),
            ("600000-", "60만 원 이상", 600000, None),
        ],
        "cautions": [
            "표시 가격은 가장 저렴한 옵션 기준일 수 있어요 — 램·SSD 용량을 올리면 결제 금액이 크게 달라집니다(#048은 SSD 없는 베어본 기본).",
            "윈도우 11 포함 여부와 정품 인증 방식(정품 키·디지털 라이선스)을 옵션 설명에서 확인하세요.",
            "220V 어댑터 지원과 플러그 형태(EU/UK/US)를 확인하세요. 어댑터가 없는 옵션도 있습니다.",
            "미니PC·태블릿은 전자기기(ITA)로 관세 0%지만, $150(약 20만 원대)을 넘으면 부가세 10%가 붙습니다 → 관부가세 계산기.",
            "태블릿은 구글 플레이 지원(ZUI 등 중국 전용 OS 여부)과 KC 인증 표기를 확인하세요.",
        ],
        "links": [
            ("../../guide/mini-pc-import-cost/", "미니PC 관세 포함 실구매가", "옵션가·부가세까지 합친 실제 결제 금액"),
            ("../../curations/minipc-cpu-compare/", "미니PC CPU별 비교", "N95·N150 vs 라이젠·i9 11종"),
            ("../../curations/under-200k-mini-pc/", "20만 원 이하 미니PC TOP 5", "10만 원대 서브 PC부터"),
            ("../../guide/aliexpress-discount-code/", "2027년 1월 할인코드·초이스 데이", "공식 코드 5종 진행 중 · 1/7 23:59 종료"),
        ],
        "mustcheck": {
            "title": "알리 미니PC 구매 전 꼭 확인해야 할 3가지 (관세·전원·윈도우)",
            "items": [
                ("관세", "미니PC·태블릿은 전자기기(ITA)로 관세 0%입니다. 다만 물품가격이 $150을 넘으면 과세가격 전체에 부가세 10%가 붙어요 — $200 미니PC면 부가세 약 27,080원(환율 1,354원 기준)."),
                ("전원", "100-240V 프리볼트라 대부분 국내에서 쓸 수 있지만, 기본 플러그가 EU·US·UK인 옵션이 있어요. EU(C·F형) 플러그는 한국 콘센트와 같은 규격이라 바로 꽂을 수 있고, US·UK 플러그는 변환 어댑터가 필요해요 — 옵션에서 플러그를 확인하세요."),
                ("윈도우", "윈도우 11 포함 여부와 정품 인증 방식(정품 키·디지털 라이선스), 램·SSD 용량 옵션을 결제 화면에서 확인하세요. 베어본 옵션은 저장장치(SSD)가 없습니다."),
            ],
            "ctas": [
                ("../../guide/mini-pc-import-cost/", "미니PC 관세 포함 실구매가 보기"),
                ("../../calculator/", "관부가세 계산기로 예상 세금 계산"),
            ],
        },
        "faqs": [
            ("미니PC는 어느 CPU를 골라야 하나요?",
             "웹서핑·문서·영상 감상이면 인텔 N100·N150·i3-4030U로 충분하고, 사무·멀티태스킹은 라이젠 5 7430U·6600H·H255가 낫습니다. 게임·작업까지 하면 i9-10980HK·라이젠 7 H255에 램 16GB 이상·SSD 512GB 이상을 권합니다."),
            ("표시 가격 그대로 결제하면 되나요?",
             "아니요. 미니PC는 램·SSD 옵션에 따라 가격이 크게 달라집니다. 표시가는 보통 최소 옵션 기준이므로 결제 화면에서 램·SSD 용량과 윈도우 포함 여부를 고른 뒤 최종 금액을 확인하세요."),
            ("미니PC도 관부가세를 내나요?",
             "미니PC·태블릿은 전자기기(ITA)로 관세율 0%입니다. 다만 물품가격이 $150을 넘으면 부가세 10%가 붙습니다. 한도는 초과분이 아니라 과세가격 전체에 적용돼요."),
            ("전원 어댑터는 한국에서 바로 쓸 수 있나요?",
             "대부분 100-240V 프리볼트이지만 플러그가 EU·UK·US인 경우가 있어요. EU(C·F형) 플러그는 한국 콘센트와 같은 규격이라 바로 꽂히고, US·UK 플러그는 변환 어댑터가 필요합니다 — 옵션에서 플러그를 확인하세요."),
            ("150달러 넘으면 관세 얼마?",
             "관세 0%·부가세 10%입니다. 미니PC·태블릿은 전자기기(ITA)로 관세율이 0%이고, 물품가격이 $150을 넘으면 과세가격(물품가격+국제운임) 전체의 10%가 부가세로 붙습니다. $200 미니PC(환율 1,354원 기준)면 부가세 약 27,080원입니다. 관부가세 계산기에서 금액별로 확인하세요."),
        ],
    },
    "power": {
        "title": "충전·전원, 이렇게 고르세요",
        "criteria": [
            ("폰·태블릿만이면 30~45W", "투키 30W KR 플러그(#383)·베이스어스 45W(#384)·유그린 45W(#385) — 한국형 KR 플러그가 있는 제품이 편합니다."),
            ("노트북이면 65W 또는 100W", "유그린 65W(#279)·베이스어스 65W(#282)와 유그린 100W(#321)·베이스어스 100W(#066·#224) — 노트북 최대 입력 W를 먼저 확인하세요."),
            ("데스크 통합이면 140W+ 멀티포트", "140W 디스플레이(#146)·베이스어스 140W(#389)·아소메텍 240W(#391)·하기비스 380W(#182) — 동시 충전 시 포트별 출력이 나뉩니다."),
        ],
        "bands": [
            ("0-20000", "2만 원 이하", 0, 20000),
            ("20000-40000", "2~4만 원", 20000, 40000),
            ("40000-80000", "4~8만 원", 40000, 80000),
            ("80000-", "8만 원 이상", 80000, None),
        ],
        "cautions": [
            "플러그 옵션(KR/US/EU)을 결제 화면에서 확인하세요 — #221 유그린 100W 6포트는 기본 옵션이 65W US이고 100W KR 옵션은 품절 상태로 보입니다.",
            "총출력(W)과 단일 포트 최대 출력은 다릅니다. 140W·240W 충전에는 5A·E-Marker 케이블이 필요합니다.",
            "KC 인증 표기가 없는 제품은 판매자에게 인증번호를 확인하세요(#386·#389·#391 안내).",
            "보조배터리는 100Wh(약 27,000mAh) 이하만 기내 반입할 수 있습니다 — 용량 표기 확인.",
            "충전기·전원 기기는 관세 8%($150 초과 시 부가세 10%) — 계산기로 확인하세요.",
        ],
        "links": [
            ("../../curations/gan-charger-65w-100w/", "65W·100W GaN 충전기 비교", "플러그·쿠폰·케이블 주의까지"),
            ("../../curations/gan-100w-chargers/", "100W 이상 충전기 TOP 5", "포트·PD 3.1·충전 스테이션"),
            ("../../charger-match/", "충전기·케이블 조합기", "기기 1~3개로 필요 W수 계산"),
            ("../../guide/aliexpress-discount-code/", "2027년 1월 할인코드·초이스 데이", "공식 코드 5종 진행 중 · 1/7 23:59 종료"),
        ],
        "mustcheck": {
            "title": "알리 GaN 충전기 구매 전 확인 — 출력·포트·플러그·KC",
            "items": [
                ("출력", "표기의 W는 충전기 총출력이고, 단일 포트 최대 출력과 다릅니다. 140W·240W 충전에는 5A·E-Marker 케이블이 필요해요."),
                ("포트", "노트북(65~100W)과 폰·태블릿을 같이 꽂으면 포트별 출력이 나뉩니다. 멀티포트는 합산 출력에 여유가 있는지 확인하세요."),
                ("플러그·KC", "KR 플러그와 EU(C·F형) 플러그는 한국 콘센트(C·F형)와 같은 규격이라 바로 꽂을 수 있고, US·UK·AU 플러그는 변환 어댑터가 필요합니다. KC 인증번호가 표시된 제품은 표기를 확인하고, 없는 제품은 판매자에게 인증번호를 요청하세요."),
            ],
            "ctas": [
                ("../../charger-match/", "충전기·케이블 W수 조합기로 내 기기 필요 W 계산"),
                ("../../curations/gan-charger-65w-100w/", "65W·100W GaN 충전기 비교 추천 보기"),
            ],
            "table": [279, 387, 66, 321, 390, 389, 391],
            "table_title": "65W·100W·140W·240W GaN 충전기 출력·플러그·KC 비교표",
        },
        "faqs": [
            ("65W와 100W 충전기는 어떤 기준으로 고르나요?",
             "노트북이 65W(PD)까지 받으면 65W 충전기로 충분하고, 100W 노트북·고속 충전이 필요하면 100W를 고릅니다. 멀티포트로 폰까지 동시에 꽂으면 포트별 출력이 나뉘므로 총출력에 여유가 있는 제품을 고르세요."),
            ("한국형(KR) 플러그와 EU·US 플러그는 어떻게 다른가요?",
             "KR 플러그와 EU(C·F형) 플러그는 한국 220V 콘센트(C·F형)에 그대로 꽂을 수 있고, US·UK·AU 플러그는 변환 어댑터가 필요합니다. 옵션에 KR이 있는지 결제 화면에서 확인하고, 접지형(3핀)은 핀 모양도 확인하세요."),
            ("베이스어스 스토어 쿠폰은 지금도 받을 수 있나요?",
             "2026-12-29 확인 기준 베이스어스 BASEUS Official Store에 코드형 스토어 쿠폰 4단계(₩1,390 이상 ₩1,377 할인~₩5,520 이상 ₩5,506 할인)가 걸려 있었습니다. 대부분 2026/12/31 만료이므로 결제 전 스토어 페이지에서 확인하세요."),
            ("충전기 직구는 세금이 붙나요?",
             "충전기·전원 기기는 관세 8% 품목입니다. 물품가격이 $150 이하이면 면세 한도 안에서 통관되고, 넘으면 과세가격 전체에 관세 8%와 부가세 10%가 붙습니다."),
            ("140W 충전기, 모든 포트에서 140W가 나오나요?",
             "아니요. 표기된 출력은 충전기 총출력이고, 여러 포트를 동시에 꽂으면 포트별 출력이 나뉩니다. 노트북 1대를 140W로 충전하려면 단일 포트 최대 출력이 140W(PD 3.1 EPR)이고 5A·E-Marker 케이블을 쓰는 제품인지 확인하세요."),
            ("KC 인증 표기가 없는 충전기는 사면 안 되나요?",
             "국내 판매 제품은 KC 인증 대상이지만 해외직구 개인사용 제품은 표기가 없는 경우가 있어요. KC 인증번호가 표시된 제품(투키 67W 디지털 디스플레이 KR(#387) 등)은 표기를 확인할 수 있고, 표기가 없는 제품은 판매자에게 인증번호를 요청해 확인하는 편이 안전합니다."),
        ],
    },
    "tech": {
        "title": "테크·가젯, 이렇게 고르세요",
        "criteria": [
            ("3만 원 이하 소액", "도킹 허브·외장 케이스·케이스·청소 키트 — 하나 사면 확실히 편해지는 주변기기부터."),
            ("3~10만 원 주변기기", "SSD·램·허브·거치대·마우스·키보드처럼 연결 규격(USB-C 세대·PD·규격)만 맞으면 바로 쓰는 제품."),
            ("10만 원 이상 본체·모니터", "노트북 램(#052)·SSD(#051)·포터블 모니터(#081·#111)·스마트워치(#152) — 규격·해상도·전파인증을 먼저 확인합니다."),
        ],
        "bands": [
            ("0-30000", "3만 원 이하", 0, 30000),
            ("30000-100000", "3~10만 원", 30000, 100000),
            ("100000-", "10만 원 이상", 100000, None),
        ],
        "cautions": [
            "램은 DDR4/DDR5·노트북(SO-DIMM) 규격을, SSD는 2280/2230 길이와 NVMe/SATA를 먼저 확인하세요.",
            "포터블 모니터는 연결 기기의 USB-C DP Alt Mode·PD 출력과 주사율을 확인하세요.",
            "와이파이·블루투스 내장 기기는 모델별 1대까지 전파인증 면제, 1년 안에 재판매하면 안 됩니다.",
            "전자기기(ITA)는 관세 0%지만 $150을 넘으면 부가세 10% — 계산기로 확인하세요.",
        ],
        "links": [
            ("../../curations/danawa-hot-picks/", "국내 인기 직구 소액템 16종", "AI 안경·이어폰·마이크·스마트링"),
            ("../../guide/ai-smart-glasses/", "AI 안경·스마트 선글라스 비교", "오디오형·카메라형·화면형 차이"),
            ("../../guide/electronics-import/", "전자기기 직구 전 필수 확인", "전파인증 1대 면제·전압·AS"),
            ("../../guide/aliexpress-discount-code/", "2027년 1월 할인코드·초이스 데이", "공식 코드 5종 진행 중 · 1/7 23:59 종료"),
        ],
        "faqs": [
            ("노트북 램·SSD는 아무거나 사면 되나요?",
             "아니요. 램은 DDR4/DDR5와 SO-DIMM(노트북용) 여부를, SSD는 2280·2230 길이와 NVMe/SATA 규격을 노트북 사양표에서 확인한 뒤 골라야 합니다."),
            ("전자기기 직구도 세금을 내나요?",
             "컴퓨터·스마트폰·모니터 등 ITA 대상은 관세 0%지만, 물품가격이 $150을 넘으면 부가세 10%가 붙습니다. 일반 가전(모니터·스피커 일부)은 관세 8%가 적용될 수 있어 계산기로 확인하는 편이 안전합니다."),
            ("전파인증(KC)이 없는 기기는 어떻게 하나요?",
             "와이파이·블루투스 기기는 모델별 1대까지 자기사용 전파인증이 면제되고, 1년 안에 판매하면 안 됩니다. KC 인증 표기가 없는 제품은 판매자에게 인증번호를 확인하세요."),
            ("소액템은 배송비가 더 붙지 않나요?",
             "제품마다 무료배송 기준이 달라요(예: ₩10,000 이상 무료배송). 결제 화면에서 배송비를 확인하고, $150 면세 한도 안에서 묶어 사는 편이 좋습니다."),
        ],
    },
    "living": {
        "title": "생활·조명, 이렇게 고르세요",
        "criteria": [
            ("2만 원 이하 소액", "무드등·미니 조명·클리너·면도기처럼 하나 사면 생활이 편해지는 소액템."),
            ("2~5만 원 주방·조명", "에어프라이어 소형·스탠드·수납·계량 — 220V와 소비전력을 확인하세요."),
            ("5만 원 이상 가전", "무선청소기·로봇청소기·에어프라이어·가습기·안마 — 전원·플러그·KC·A/S를 먼저 봅니다."),
        ],
        "bands": [
            ("0-20000", "2만 원 이하", 0, 20000),
            ("20000-50000", "2~5만 원", 20000, 50000),
            ("50000-", "5만 원 이상", 50000, None),
        ],
        "cautions": [
            "220V 지원 여부와 플러그 형태(EU·US·중국 I형)를 확인하세요 — 변환 어댑터나 변압기가 필요할 수 있습니다.",
            "가전 제품은 소비전력(W)·정격과 KC 인증 표기를 확인하고, 한국어 설명·A/S 가능 여부를 봅니다.",
            "조명은 밝기(루멘)·색온도·타이머·앱 연동 지원 여부를 확인하세요.",
            "생활·주방 가전은 관세 8%일 수 있고 $150을 넘으면 부가세 10% — 계산기로 확인하세요.",
        ],
        "links": [
            ("../../curations/danawa-hot-picks/", "국내 인기 직구 소액템 16종", "2026-12-28 인기 트렌드 큐레이션"),
            ("../../guide/customs-duty/", "관부가세 완벽 정리", "$150 면세·합산과세·계산식"),
            ("../../calculator/", "관부가세 계산기", "품목·금액으로 예상 세액 1초 계산"),
            ("../../guide/aliexpress-discount-code/", "2027년 1월 할인코드·초이스 데이", "공식 코드 5종 진행 중 · 1/7 23:59 종료"),
        ],
        "faqs": [
            ("중국 플러그 제품은 한국에서 쓸 수 있나요?",
             "220V 전압 자체는 대부분 맞지만 콘센트 모양이 다르면 변환 어댑터(돼지코)가 필요합니다. 모터·히터가 있는 가전은 110V 전용 여부와 정격 소비전력을 꼭 확인하세요."),
            ("생활 가전도 KC 인증이 필요한가요?",
             "전기를 쓰는 국내 판매 제품은 KC 인증 대상이지만, 해외직구 개인 사용 제품은 표기가 없는 경우가 많습니다. 판매자에게 인증번호를 확인하고, 무브랜드 제품은 안전 표기·리뷰를 꼼꼼히 보세요."),
            ("주방가전·청소기 직구는 세금이 얼마나 붙나요?",
             "일반 가전은 관세 8%가 적용될 수 있고, 물품가격이 $150을 넘으면 관세와 부가세 10%가 과세가격 전체에 붙습니다. 결제 전 관부가세 계산기로 예상액을 확인하세요."),
            ("배송이 오래 걸리나요?",
             "알리 표준 배송은 보통 1~3주이고, 초이스·무료배송 상품은 더 빠른 경우가 많습니다. 배송 기간과 반품 조건은 결제 화면의 안내를 따릅니다."),
        ],
    },
    "av": {
        "title": "카메라·오디오, 이렇게 고르세요",
        "criteria": [
            ("3만 원 이하 입문", "이어폰·케이블·클립 마이크·미니 조명 — 촬영·녹음 장비를 가볍게 시작할 때."),
            ("3~10만 원 실전 장비", "웹캠·마이크·액션캠·헤드셋 — 연결 단자(USB-C·3.5mm·XLR)와 전원 방식을 확인합니다."),
            ("10만 원 이상 사운드", "에디파이어 스피커(#060·#061)·노이즈캔슬링 헤드폰(#343)·AI 카메라(#001) — 거치 공간과 입력 단자를 먼저 봅니다."),
        ],
        "bands": [
            ("0-30000", "3만 원 이하", 0, 30000),
            ("30000-100000", "3~10만 원", 30000, 100000),
            ("100000-", "10만 원 이상", 100000, None),
        ],
        "cautions": [
            "마이크·이어폰은 연결 규격(Type-C·Lightning·3.5mm·XLR)과 케이블 포함 여부를 확인하세요.",
            "스피커·헤드폰 앰프는 입력 단자와 220V 전원, 스피커는 유·무선 지원을 확인합니다.",
            "촬영 장비는 앱 연동·한국어 지원·마운트 규격(1/4인치 나사 등)을 확인하세요.",
            "음향·영상 기기는 관세 8%($150 초과 시 부가세 10%)일 수 있어요 — 계산기로 확인하세요.",
        ],
        "links": [
            ("../../curations/desk-setup-gadgets/", "직장인 데스크셋업·충전 가젯", "허브·모니터·입력기기·스피커"),
            ("../../guide/ai-smart-glasses/", "AI 안경·스마트 선글라스 비교", "오디오형·카메라형·화면형 차이"),
            ("../../guide/aliexpress-discount-code/", "2027년 1월 할인코드·초이스 데이", "공식 코드 5종 진행 중 · 1/7 23:59 종료"),
            ("../../curations/danawa-hot-picks/", "국내 인기 직구 소액템 16종", "클립 오픈이어·라발리어 마이크"),
        ],
        "faqs": [
            ("무선 이어폰·마이크는 전파인증이 면제되나요?",
             "블루투스·와이파이를 쓰는 기기는 모델별 1대까지 자기사용 전파인증이 면제됩니다. 다만 1년 안에 재판매하면 안 되고, KC 인증 표기가 없는 제품은 판매자에게 확인하는 편이 좋습니다."),
            ("에디파이어 스피커는 어느 모델을 골라야 하나요?",
             "책상용 소형이면 M60(#059)·MR4 MK2(#061), 더 큰 소리를 원하면 M90(#060)이 있고, 서브우퍼(#107)까지 조합할 수 있습니다. 책상 크기와 입력 단자를 먼저 확인하세요."),
            ("마이크·오디오 장비도 관부가세가 붙나요?",
             "일반 가전·음향은 관세 8%가 적용될 수 있고, $150을 넘으면 부가세 10%가 함께 붙습니다. $150 이하면 목록통관 면세 한도 안에서 받을 수 있어요."),
            ("스마트폰에 바로 꽂아 쓸 수 있나요?",
             "이어폰·마이크는 단자 규격(Type-C·Lightning·3.5mm)이 기기와 맞아야 하고, 아이폰은 Lightning 또는 USB-C 어댑터가 필요할 수 있습니다. 상품 옵션에서 단자를 고를 수 있는지 확인하세요."),
        ],
    },
    "outdoor": {
        "title": "아웃도어·캠핑, 이렇게 고르세요",
        "criteria": [
            ("2만 원 이하 소액", "손전등·랜턴·침낭 압축 가방·목욕 타월 — 캠핑 가방에 하나씩 넣어 두는 필수템."),
            ("2~5만 원 캠핑 장비", "버너·에어펌프 소형·랜턴·의자 — 가스 규격과 배터리 용량을 확인합니다."),
            ("5만 원 이상 전원·에어", "에어펌프(#231·#316)·블로어(#080)·에어 매트리스(#348)·배터리 — 야외 전원과 무게를 먼저 봅니다."),
        ],
        "bands": [
            ("0-20000", "2만 원 이하", 0, 20000),
            ("20000-50000", "2~5만 원", 20000, 50000),
            ("50000-", "5만 원 이상", 50000, None),
        ],
        "cautions": [
            "버너·스토브는 가스 규격(부탄·이소부탄)과 KC 인증 표기를 확인하세요.",
            "랜턴·에어펌프는 배터리 용량·충전 방식(USB-C·태양광)과 방수·방진(IP) 등급을 확인합니다.",
            "캠핑용 전기 제품은 220V 지원과 소비전력(W)을 확인하세요 — 차박용 인버터·파워뱅크 용량 계산 필요.",
            "보조배터리·랜턴은 기내 반입 기준(100Wh 이하)을 확인하고, 캠핑·아웃도어 용품은 관세 8%일 수 있습니다.",
        ],
        "links": [
            ("../../curations/camping-car-essentials/", "차박·캠핑·자동차 필수템 비교", "전원·조명·공기·수납·차량 장비"),
            ("../../guide/electronics-import/", "전자기기 직구 전 필수 확인", "전파인증 1대 면제·전압·AS"),
            ("../../calculator/", "관부가세 계산기", "품목·금액으로 예상 세액 1초 계산"),
            ("../../guide/aliexpress-discount-code/", "2027년 1월 할인코드·초이스 데이", "공식 코드 5종 진행 중 · 1/7 23:59 종료"),
        ],
        "faqs": [
            ("캠핑 버너·스토브는 그냥 사도 되나요?",
             "가스 규격(부탄·이소부탄)과 KC 인증 표기를 확인해야 합니다. 국내 가스 캔과 호환되는지, 접이식 받침·점화 방식은 어떤지 판매 페이지에서 확인하세요."),
            ("에어펌프·랜턴은 배터리가 들어 있나요?",
             "제품마다 다릅니다. 내장 배터리인지, AA·C 건전지인지, 충전 방식이 USB-C인지 옵션·상세 설명에서 확인하고, 기내 반입이 필요하면 100Wh 이하인지 봅니다."),
            ("차박용 전기 장비는 220V를 쓸 수 있나요?",
             "220V 가전을 쓰려면 파워뱅크·인버터의 정격 출력(W)이 기기 소비전력을 넘어야 합니다. 전기포트·에어프라이어처럼 고출력 제품은 차량 전원으로 부족할 수 있어요."),
            ("아웃도어 용품 관부가세는 얼마인가요?",
             "캠핑·자동차 용품은 관세 8%가 적용될 수 있고, $150을 넘으면 관세와 부가세 10%가 붙습니다. $150 이하면 면세 한도 안에서 통관됩니다."),
        ],
    },
    "car": {
        "title": "자동차·드라이브, 이렇게 고르세요",
        "criteria": [
            ("1.5만 원 이하 꾸밈·수납", "차종 전용 키케이스·콘솔 트레이·무선충전 패드·썬쉐이드 — 차종·연식을 먼저 확인합니다."),
            ("1.5~3만 원 테슬라·수납", "테슬라 모델 Y 주니퍼 매트·수납함·거치대(#353~#364) — 세대(주니퍼/기존형/YL)를 옵션에서 고릅니다."),
            ("3~8만 원 편의·전원", "카플레이 모니터(#300·#301)·점프스타터(#158)·차량용 청소기(#193)·스노우폼(#381)."),
            ("8만 원 이상 블랙박스·HUD", "3채널 블랙박스(#029)·룸미러(#229)·HUD(#025) — 녹화 규격과 설치 난이도를 확인합니다."),
        ],
        "bands": [
            ("0-15000", "1.5만 원 이하", 0, 15000),
            ("15000-30000", "1.5~3만 원", 15000, 30000),
            ("30000-80000", "3~8만 원", 30000, 80000),
            ("80000-", "8만 원 이상", 80000, None),
        ],
        "cautions": [
            "차종·연식(테슬라 모델 Y 주니퍼 2025+ vs 기존형 2020~2024, 모델 3 하이랜드 2024+)을 옵션에서 고르세요 — 세대가 다르면 맞지 않습니다.",
            "차량 전원(12V/24V)과 퓨즈 용량, 블랙박스·디스플레이의 한국어 지원·녹화 규격을 확인하세요.",
            "자동차 용품은 관세 8%가 적용될 수 있고 $150을 넘으면 부가세 10%가 붙습니다.",
            "일부 테슬라 용품은 리뷰·판매량이 유사상품 집계를 포함합니다 — 카드의 '리뷰 유사상품 집계' 배지를 참고하세요.",
        ],
        "links": [
            ("../../curations/tesla-model-y-accessories/", "테슬라 모델 Y 추천 용품 총정리", "주니퍼·기존형·YL 세대별 큐레이션"),
            ("../../guide/car-tesla/", "테슬라 모델 Y·3 차량용품 가이드", "주니퍼·하이랜드 호환 정리"),
            ("../../guide/car-accessories-by-model/", "차종별 자동차 용품 가이드", "국내 판매 TOP 10 차종"),
            ("../../guide/aliexpress-discount-code/", "2027년 1월 할인코드·초이스 데이", "공식 코드 5종 진행 중 · 1/7 23:59 종료"),
        ],
        "faqs": [
            ("테슬라 모델 Y 주니퍼와 기존형 부품이 호환되나요?",
             "아니요. 2025년 이후 모델 Y 주니퍼는 실내 형상이 바뀌어 바닥 매트·트렁크 수납·머드플랩이 주니퍼 전용입니다. 콘솔 수납함·에어벤트 커버·거치대는 옵션에서 연식을 나눠 고르세요."),
            ("블랙박스·카플레이 화면은 아무 차에나 맞나요?",
             "전원·거치 방식과 차량 실내 크기에 따라 다릅니다. 12V 전원, 흡착·클립 거치 여부, 미러 교체형인지 확인하고, 한국어 지원과 A/S 조건도 함께 보세요."),
            ("차량용품 직구는 세금이 붙나요?",
             "자동차 용품은 관세 8%가 적용되는 품목이 있고, 물품가격이 $150을 넘으면 관세와 부가세 10%가 과세가격 전체에 붙습니다. 계산기로 예상 세액을 확인하세요."),
            ("테슬라 모델 Y 용품은 어떤 순서로 사면 좋나요?",
             "바닥 매트(#353)와 콘솔 수납(#356)처럼 매일 쓰는 것부터, 모니터 보호필름(#355)·거치대(#360)·허브(#362) 순서로 추가하는 편이 좋습니다. 세대별 옵션명을 결제 화면에서 다시 확인하세요."),
        ],
    },
}


def bands_for(cat_id: str, items: list[dict]) -> list[tuple[str, str, int, int | None, int]]:
    """[(data-band, 라벨, lo, hi, 개수)] — 개수는 products.json 실측 가격으로 계산."""
    out = []
    for key, label, lo, hi in CAT_HUB.get(cat_id, {}).get("bands", []):
        out.append((key, label, lo, hi, _count(items, lo, hi)))
    return out


def hub_html(cat_id: str, items: list[dict], up: str = "../../") -> str:
    """카테고리 상단 의사결정 요약 카드 HTML (제품 그리드 바로 위)."""
    cfg = CAT_HUB.get(cat_id)
    if not cfg:
        return ""
    crit = "".join(
        f'<li><b>{esc(t)}</b><span>{esc(d)}</span></li>' for t, d in cfg["criteria"]
    )
    bands = bands_for(cat_id, items)
    chips = [f'<button type="button" class="cat-band is-active" data-band="all" aria-pressed="true">전체 ({len(items)})</button>']
    for key, label, lo, hi, cnt in bands:
        chips.append(
            f'<button type="button" class="cat-band" data-band="{esc(key)}" aria-pressed="false">{esc(label)} ({cnt})</button>'
        )
    cautions = "".join(f"<li>{esc(c)}</li>" for c in cfg["cautions"])
    links = "".join(
        f'<a class="cat-link" href="{esc(href)}"><b>{esc(label)}</b><span>{esc(desc)} →</span></a>'
        for href, label, desc in cfg["links"]
    )
    return f"""  <section class="cat-hub reveal" aria-labelledby="cat-hub-title">
    <h2 class="cat-hub-title" id="cat-hub-title">{esc(cfg["title"])}</h2>
    <ol class="cat-criteria">{crit}</ol>
    <div class="cat-filter" role="group" aria-label="가격대 빠른 필터">
      <span class="cat-filter-label">가격대 빠른 필터</span>
      {"".join(chips)}
    </div>
    <div class="cat-warn">
      <b>구매 전 확인</b>
      <ul>{cautions}</ul>
    </div>
    <nav class="cat-links" aria-label="함께 보면 좋은 비교·가이드">{links}</nav>
  </section>
"""


def faqs(cat_id: str) -> list[tuple[str, str]]:
    return list(CAT_HUB.get(cat_id, {}).get("faqs", []))


def faq_block(cat_id: str) -> str:
    items = faqs(cat_id)
    if not items:
        return ""
    rows = []
    for i, (q, a) in enumerate(items):
        rows.append(
            f'    <details{" open" if i == 0 else ""}>\n'
            f'      <summary>{esc(q)}</summary>\n'
            f'      <p class="faq-a">{esc(a)}</p>\n'
            f'    </details>'
        )
    return (
        '  <section class="cat-faq doc-card" id="faq" aria-labelledby="cat-faq-title">\n'
        '    <h2 class="doc-h2" id="cat-faq-title">자주 묻는 질문</h2>\n'
        '    <div class="faq">\n' + "\n".join(rows) + "\n    </div>\n  </section>\n"
    )


def faq_jsonld(cat_id: str, page_url: str) -> dict | None:
    items = faqs(cat_id)
    if not items:
        return None
    return {
        "@type": "FAQPage",
        "@id": f"{page_url}#faq",
        "mainEntity": [
            {
                "@type": "Question",
                "name": re.sub(r"<[^>]+>", "", q),
                "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)},
            }
            for q, a in items
        ],
    }


def _power_table_html(rows: list[int], title: str, up: str = "../../") -> str:
    """GaN 충전기 출력·포트·플러그·KC 비교표 — 값은 products.json·확인 메모에서만 읽는다."""
    from site_data import BY_N

    try:
        from build_tools import KC_BY_N, PLUG_BY_N, _ports_of, _watt_of
    except Exception:
        return ""
    body = []
    for n in rows:
        p = BY_N.get(n)
        if not p:
            continue
        watt = _watt_of(p)
        ports = _ports_of(p)
        plug = PLUG_BY_N.get(n) or "미확인"
        kc = KC_BY_N.get(n) or "표기 없음"
        krw = p.get("krw") or 0
        price = f"약 {int(krw):,}원" if krw else esc(p.get("sale") or "가격 확인")
        checked = p.get("priceCheckedAt") or ""
        body.append(
            "<tr>"
            f'<td><a href="{up}p/{n}/"><b>#{esc(p["id"])} {esc(p["name"])}</b></a></td>'
            f'<td class="num">{watt}W</td>'
            f'<td class="num">{str(ports) + "포트" if ports else "—"}</td>'
            f'<td>{esc(plug)}</td>'
            f'<td>{esc(kc)}</td>'
            f'<td class="num">{esc(price)}<span class="sub">확인일 {esc(checked)}</span></td>'
            "</tr>"
        )
    if not body:
        return ""
    return (
        f'<h3 class="doc-h3" style="margin-top:16px;">{esc(title)}</h3>'
        '<div class="table-wrap"><table class="doc-table"><thead><tr>'
        '<th>제품</th><th class="num">총출력</th><th class="num">포트</th><th>플러그</th><th>KC 표기</th><th class="num">실측가</th>'
        "</tr></thead><tbody>" + "".join(body) + "</tbody></table></div>"
        '<p class="table-note">출력·포트·플러그·KC 표기는 제품명과 2026-12-25~29 실측 확인 메모 기준입니다. 포트 수가 표시되지 않은 제품은 상품 페이지에서 확인하세요.</p>'
    )


def check_section(cat_id: str, up: str = "../../") -> str:
    """카테고리 허브의 '구매 전 꼭 확인' + CTA 버튼(+ 충전기 비교표) 섹션."""
    mc = (CAT_HUB.get(cat_id) or {}).get("mustcheck")
    if not mc:
        return ""
    items = "".join(f"<li><b>{esc(k)}</b><span>{esc(t)}</span></li>" for k, t in mc["items"])
    ctas = "".join(
        f'<a class="cat-cta-btn" href="{esc(h)}">{esc(l)} →</a>' for h, l in mc.get("ctas", [])
    )
    table = ""
    if mc.get("table"):
        table = _power_table_html(mc["table"], mc.get("table_title", ""), up)
    return (
        f'  <section class="doc-card cat-check" id="must-check" aria-labelledby="cat-check-title">\n'
        f'    <h2 class="doc-h2" id="cat-check-title">{esc(mc["title"])}</h2>\n'
        f'    <ul class="cat-check-list">{items}</ul>\n'
        f'    {table}\n'
        f'    <div class="cat-cta-row">{ctas}</div>\n'
        "  </section>\n"
    )


# 허브 → 함께 비교되는 제품(다른 카테고리 포함) 10선 — 색인된 허브에서 /p/ 링크를 넓히는 교차 링크.
# 번호는 모두 products.json 에 있는 상품이며, 판매 불가·이상 10종(price_level.EXCLUDED_FROM_DROPS)은 뺀다.
CROSS_LISTS: dict[str, list[int]] = {
    "mini-pc": [4, 12, 51, 52, 66, 17, 32, 61, 314, 91],
    "power": [4, 19, 161, 199, 171, 188, 70, 158, 328, 313],
}


def cross_section(cat_id: str, up: str = "../../") -> str:
    """색인된 허브 하단 '함께 비교되는 제품 10선' — 제품별 고유 요약(누구에게·가격대·평점·주문)을 붙인 정적 링크 표."""
    from site_data import BY_N

    nums = CROSS_LISTS.get(cat_id) or []
    rows = []
    for n in nums:
        p = BY_N.get(n)
        if not p:
            continue
        krw = p.get("krw") or 0
        price = f"약 {krw:,}원" if krw else esc(p.get("sale") or "가격 확인")
        rating = p.get("rating") or 0
        orders = p.get("orders") or ""
        cat_label = (CATS_LABEL.get(p.get("cat"), p.get("cat") or ""))
        metric = []
        if rating:
            metric.append(f"평점 {rating}")
        if orders:
            metric.append(f"주문 {orders}")
        note = f"{cat_label} · " + (" · ".join(metric) if metric else "실측 가격")
        rows.append(
            "<tr>"
            f'<td><a href="{up}p/{n}/"><b>#{esc(p["id"])} {esc(p["name"])}</b></a><span class="sub">{esc(note)}</span></td>'
            f'<td class="num">{esc(price)}</td>'
            f'<td>{esc(p.get("priceCheckedAt") or "")}</td>'
            "</tr>"
        )
    if not rows:
        return ""
    return (
        '  <section class="doc-card" id="cross-products" aria-labelledby="cross-title">\n'
        '    <h2 class="doc-h2" id="cross-title">함께 비교되는 제품 10선</h2>\n'
        '    <p class="doc-sub">이 허브를 본 분들이 같이 찾는 제품을 실측가·확인일과 함께 모았어요. 제품명을 누르면 상세로 이동합니다.</p>\n'
        '    <div class="table-wrap"><table class="doc-table"><thead><tr><th>제품</th><th class="num">실측가</th><th>가격 확인일</th></tr></thead><tbody>'
        + "".join(rows)
        + "</tbody></table></div>\n  </section>\n"
    )


# 카테고리 id → 한글 라벨 (products.json categories)
CATS_LABEL: dict[str, str] = {
    "mini-pc": "미니PC·태블릿", "tech": "테크·가젯", "power": "충전·전원", "living": "생활·조명",
    "av": "카메라·오디오", "outdoor": "아웃도어·캠핑", "car": "자동차·드라이브",
}


# 카테고리 페이지 전용 — 가격대 필터 칩 동작 (외부 라이브러리 없음)
FILTER_JS = """<script>
(function () {
  var box = document.querySelector('.cat-filter');
  var grid = document.querySelector('.seo-wrap > .rel-grid');
  if (!box || !grid) return;
  var cards = Array.prototype.slice.call(grid.querySelectorAll('.rel-card'));
  box.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('button[data-band]') : null;
    if (!b) return;
    var btns = box.querySelectorAll('button[data-band]');
    for (var i = 0; i < btns.length; i++) {
      var on = btns[i] === b;
      btns[i].classList.toggle('is-active', on);
      btns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    var band = b.getAttribute('data-band') || 'all';
    var min = 0, max = Infinity;
    if (band !== 'all') {
      var m = band.split('-');
      min = parseInt(m[0], 10) || 0;
      max = m[1] ? parseInt(m[1], 10) : Infinity;
    }
    cards.forEach(function (c) {
      var v = parseInt(c.getAttribute('data-price') || '0', 10) || 0;
      c.hidden = !(band === 'all' || (v >= min && v <= max));
    });
    if (window.JGTrack) {
      window.JGTrack.send('filter_use', { filter_type: 'category_price', filter_value: band, placement: 'cat_hub_chip' });
    }
  });
})();
</script>"""


# 카테고리 페이지 공통 CSS (build_pages.PAGE_CSS 에 붙인다)
HUB_CSS = """
  /* 카테고리 구매 의사결정 허브 (2026-12-29 AI 팀 개편 ②) */
  .cat-hub{margin:14px 0 16px;padding:16px 16px 14px;background:#fff;border:1px solid #e5e7eb;border-radius:16px;box-shadow:0 2px 10px rgba(0,0,0,.04);}
  .cat-hub-title{margin:0 0 10px;font-size:17px;font-weight:800;letter-spacing:-.02em;color:#111827;}
  .cat-criteria{list-style:none;margin:0 0 12px;padding:0;display:grid;gap:7px;}
  .cat-criteria li{display:flex;flex-direction:column;gap:2px;padding:8px 11px;border-radius:10px;background:#f9fafb;border:1px solid #eef0f3;font-size:13px;line-height:1.55;color:#374151;}
  .cat-criteria b{font-size:12.5px;font-weight:800;color:#B81C1F;}
  .cat-filter{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 12px;}
  .cat-filter-label{width:100%;font-size:12px;font-weight:800;color:#5C6776;letter-spacing:-.01em;}
  .cat-band{appearance:none;border:1px solid #e5e7eb;background:#fff;border-radius:999px;padding:7px 11px;font-size:12.5px;font-weight:700;color:#374151;cursor:pointer;font-variant-numeric:tabular-nums;}
  .cat-band.is-active{background:#111827;border-color:#111827;color:#fff;}
  .cat-band:focus-visible{outline:2px solid #111827;outline-offset:2px;}
  .cat-warn{margin:0 0 12px;padding:11px 13px;border-radius:12px;background:#fffbeb;border:1px solid #fde68a;}
  .cat-warn>b{display:block;margin-bottom:5px;font-size:12.5px;font-weight:800;color:#7c2d12;}
  .cat-warn ul{margin:0;padding-left:16px;font-size:12.5px;line-height:1.6;color:#78350f;}
  .cat-warn li+li{margin-top:3px;}
  .cat-links{display:grid;grid-template-columns:1fr;gap:7px;}
  @media(min-width:680px){.cat-links{grid-template-columns:1fr 1fr;}}
  .cat-link{display:flex;flex-direction:column;gap:2px;padding:9px 12px;border-radius:10px;border:1px solid #e5e7eb;background:#fff;text-decoration:none;}
  .cat-link b{font-size:13px;font-weight:800;color:#111827;}
  .cat-link span{font-size:12px;color:#6b7280;}
  .cat-link:hover{border-color:#E52528;}
  .cat-link:hover b{color:#B81C1F;}
  .cat-faq{margin-top:18px;background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:16px 18px;}
  /* 구매 전 확인 섹션 + CTA 버튼 (2026-12-29 2차 CTR 수술) */
  .cat-check{margin:14px 0 0;}
  .cat-check-list{list-style:none;margin:0 0 12px;padding:0;display:grid;gap:8px;}
  .cat-check-list li{display:flex;flex-direction:column;gap:2px;padding:9px 12px;border-radius:10px;background:#f9fafb;border:1px solid #eef0f3;font-size:13px;line-height:1.6;color:#374151;}
  .cat-check-list b{font-size:12.5px;font-weight:800;color:#B81C1F;}
  .cat-cta-row{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px;}
  .cat-cta-btn{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:0 14px;border-radius:10px;background:#E52528;color:#fff;font-size:12.5px;font-weight:800;text-decoration:none;letter-spacing:-.02em;}
  .cat-cta-btn:hover{background:#B81C1F;}
  .cat-cta-btn:focus-visible{outline:2px solid #111827;outline-offset:2px;}
"""

#!/usr/bin/env python3
"""Generate site/llms.txt and site/llms-full.txt from products.json and codes.json."""
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from site_data import (AFFILIATE_DISCLOSURE, COUNT, PRICE_CHECKED, PRODUCTS as SSOT_PRODUCTS,  # noqa: E402
                       QNA_ITEMS, CODES as SSOT_CODES)

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_PATH = ROOT / "data" / "products.json"
CODES_PATH = ROOT / "data" / "codes.json"


def main() -> None:
    raw_products = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))
    products = raw_products.get("products", raw_products) if isinstance(raw_products, dict) else raw_products
    cat_labels = {}
    if isinstance(raw_products, dict):
        for c in raw_products.get("categories", []):
            if c.get("id") and c.get("id") != "all":
                cat_labels[c["id"]] = c.get("label", c["id"])
    codes_data = json.loads(CODES_PATH.read_text(encoding="utf-8"))
    codes = codes_data.get("codes", [])
    today = datetime.now().strftime("%Y-%m-%d")
    # 허브 카드 수(가이드·비교표) — 실제 폴더의 index.html 개수에서 센다(2026-12-29: 26편·11편)
    _guide_n = sum(1 for d in (ROOT / "guide").iterdir() if d.is_dir() and (d / "index.html").exists())
    _cur_n = sum(1 for d in (ROOT / "curations").iterdir() if d.is_dir() and (d / "index.html").exists())

    # 실측 가격 단계(/drops/) 집계 — tools/price_level.py 단일 로직만 쓴다
    import price_level as _pl
    _level_rows = _pl.analyze_all(products)
    _level_sum = _pl.summarize(_level_rows)
    _level_by_pid = {r["pid"]: r for r in _level_rows}

    # 브랜드관에 실제로 실린 브랜드 수 — brands.py 의 BRANDS 정의와 같은 규칙을 쓴다.
    def _brand_counts() -> tuple[int, list[tuple[str, str, int]]]:
        try:
            from build_pages import product_brand

            wanted = [("xiaomi", "샤오미(Xiaomi/Mijia)", "Xiaomi"), ("baseus", "베이스어스(Baseus)", "Baseus"),
                      ("lenovo", "레노버(Lenovo/Xiaoxin/Legion)", "Lenovo"), ("ugreen", "유그린(UGREEN)", "UGREEN"),
                      ("orico", "오리코(ORICO)", "ORICO"), ("edifier", "에디파이어(Edifier)", "Edifier"),
                      ("naturehike", "네이처하이크(Naturehike)", "Naturehike"), ("gmktec", "GMKtec", "GMKtec")]
            c = Counter(product_brand(p) for p in products)
            rows = [(slug, label, c.get(brand, 0)) for slug, label, brand in wanted]
            return sum(r[2] for r in rows), rows
        except Exception:
            return 0, []
    brand_total, brand_rows = _brand_counts()

    def cat_name(p):
        return cat_labels.get(p.get("cat", ""), p.get("category", "기타"))

    def code_benefit(c):
        return c.get("label") or c.get("benefit", "")

    cat_counts = Counter(cat_name(p) for p in products)

    llms_lines = [
        "# 직구가이드 (JikguGuide)",
        "",
        f"> 직접 뜯어보고 추천하는 알리익스프레스 가성비 테크·생활 직구 꿀템 {len(products)}개와 이달의 알리 할인코드·프로모션 일정을 한곳에 모은 한국어 직구 허브입니다.",
        "",
        f"- 공식 홈페이지: https://jikguguide.com/",
        f"- 관부가세 계산기 (면세 한도·예상 세액): https://jikguguide.com/calculator/",
        f"- 화물 통관·배송 조회 (유니패스·택배사): https://jikguguide.com/tracking/",
        f"- 사이즈 변환표 (의류·신발·속옷·수영복 / 한·미·유럽·일본·중국 + 브랜드별 사이즈표 42곳·추가 164곳): https://jikguguide.com/sizechart/",
        f"- 알리익스프레스 세일 달력 (연간 세일 일정·진행 중 세일·다음 세일 D-day): https://jikguguide.com/salecalendar/",
        f"- 알리익스프레스 실측 가격 단계·하락 모음 (실측 기록만으로 판정한 관측 최저·저렴한 단계 {_level_sum['low']}개·높은 단계 {_level_sum['high']}개): https://jikguguide.com/drops/",
        f"- 충전기·케이블 W수 조합기 (GaN 충전기·C-to-C 케이블·Qi2 무선충전·노트북 보조배터리·차량용 충전기 49개 카탈로그·필터·기기별 필요 출력 계산): https://jikguguide.com/charger-match/",
        f"- 직구 초보 가이드 허브 ({_guide_n}편): https://jikguguide.com/guide/",
        f"- 브랜드관(알리 핵심 브랜드 {len(brand_rows)}곳): https://jikguguide.com/brands/",
        f"- 예산·용도별 TOP 비교표 ({_cur_n}편): https://jikguguide.com/curations/",
        f"- 테크 매거진(칩·세일·충전 규격): https://jikguguide.com/magazine/",
        f"- 제품 추천 요청·협업 문의 & Q&A: https://jikguguide.com/qna/",
        f"- 사이트 소개·운영 원칙 (가격 확인일·실측 가격 단계·검증 기준·제휴 고지·정정 절차): https://jikguguide.com/about/",
        f"- 테무 할인·혜택 총정리 (신규회원·첫구매 쿠폰·무료배송·알리 vs 테무 60종 비교): https://jikguguide.com/temu-deals/",
        f"- 최종 업데이트: {today}",
        f"- 등록 제품 수: {len(products)}개 (전 제품 실물 이미지 및 알리 현재 판매가 확인 링크 제공)",
        f"- 가격 확인일: 제품별 개별 확인일 표기 · 최신 {today} (알리익스프레스 판매 페이지 기준, 옵션·세일·환율에 따라 결제 금액은 달라질 수 있음)",
        "- 유튜브 채널: https://www.youtube.com/@%EC%A7%81%EA%B5%AC%EA%B0%80%EC%9D%B4%EB%93%9C?sub_confirmation=1 (매일 19:00 KST 쇼츠 업로드)",
        "- 티스토리 블로그: https://juding.tistory.com/ (하루 3편 — 아침 가이드·할인코드·자동차, 점심 테크·가젯·충전, 저녁 미니PC·태블릿·큐레이션)",
        "- 네이버 블로그: https://blog.naver.com/rankingshortss (제품별 상세 스펙·구매 전 체크포인트 리뷰 — 네이버 블로그 앱에서 하루 1편 복붙 발행)",
        "- X(트위터): https://x.com/BAUHAUS_tistory (매일 실측가·새 제품 소식)",
        "- 인스타그램: https://www.instagram.com/jikguguide/",
        "- 페이스북: https://www.facebook.com/jikguguide",
        "- 링크트리: https://linktr.ee/jikguguide",
        "",
        "## 이달의 알리익스프레스 프로모션 & 할인코드",
        "",
        "- 알리익스프레스 2027 새해 세일: 1월 1일 00:00 시작~1월 7일 23:59 진행 중(알리 코리아 홈·세일 Venue 표기) · 공식 할인코드 5종 KRNY40(₩500,000↑ ₩53,000)·KRNY23(₩300,000↑ ₩31,000)·KRNY16(₩200,000↑ ₩21,000)·KRNY09(₩100,000↑ ₩11,500)·KRNY04(₩50,000↑ ₩6,000) 지금 적용 · 네이버페이 결제 할인 10만원 이상 결제 시 7,000원 즉시할인(1/1 00:00~1/7 23:59 한국시간·선착순 한정수량) · 토스페이 결제 즉시할인은 12.31 23:59 종료. 다음 세일 D-day·새 할인코드는 세일 달력에서 갱신: https://jikguguide.com/salecalendar/",
        "- 2027 중국 춘절: 설날 2/6(토) · 중국 공식 연휴 2/5~13(9일) — 알리·테무 2027 춘절 공지 미발표(2026-12-28 기준), 주문 마감·배송 지연 대처: https://jikguguide.com/guide/chinese-new-year-2027/",
    ]
    for c in codes:
        until = c.get("until", "")
        if (not c.get("from") or c["from"] <= today) and (not until or until >= today):
            extra = c.get("note", "")
            llms_lines.append(
                f"- 할인코드 `{c['code']}`: {code_benefit(c)}" + (f" ({extra})" if extra else "") + f" — ~{until}"
            )
    if not any((not c.get("from") or c["from"] <= today) and (not c.get("until") or c["until"] >= today) for c in codes):
        llms_lines.append("- 지금 바로 적용되는 공통 코드는 없습니다. 2027 새해 세일(2027-01-01 00:00 시작 확인) 공식 코드 5종 KRNY40·23·16·09·04가 1월 1일부터 적용됩니다: https://jikguguide.com/guide/aliexpress-discount-code/")

    llms_lines.extend(
        [
            "",
            f"## 직구 도구 · 초보 가이드 ({_guide_n}편)",
            "",
            "- 관부가세 계산기: https://jikguguide.com/calculator/ — 품목·금액·통화를 넣으면 면세 한도($150 / 미국발 $200) 초과 여부와 예상 관세·부가세를 계산",
            "- 화물 통관·배송 조회: https://jikguguide.com/tracking/ — 운송장·B/L 번호로 유니패스·CJ대한통운·한진·롯데·우체국·로젠·17TRACK 조회, 통관 단계와 보류 원인 정리",
            "- 사이즈 변환표: https://jikguguide.com/sizechart/ — 의류(90~110·44~88), 신발(mm·US·UK·EU), 속옷·브라(70A~90D), 수영복·래쉬가드를 한국·미국·유럽·일본·중국 기준으로 비교·변환하고, 폴로 랄프로렌·나이키·아크테릭스·라코스테·몽클레르·룰루레몬 등 브랜드 42곳의 공식 사이즈표와 추가 164개 브랜드의 사이즈 방식을 함께 정리",
            "- 알리익스프레스 세일 달력: https://jikguguide.com/salecalendar/ — 초이스 데이·브랜드 데이·페이데이 등 연간 세일 일정과 진행 중인 할인코드(codes.json 자동 갱신), 다음 세일까지 D-day 계산 (공식 확인 일정과 통상 일정 구분)",
            f"- 알리익스프레스 실측 가격 단계·하락 코너: https://jikguguide.com/drops/ — 직구가이드가 알리 판매 페이지에서 직접 확인한 실측 판매가 기록(price_history.json, {_level_sum['points']}회)만으로 각 제품의 가격 위치를 판정. 관측 최저~관측 최고 범위에서 아래 25% 이내는 '저렴한 단계'(최근 실측이 관측 최저면 '관측 최저'), 25~75%는 '보통 단계', 위 25% 이상은 '높은 단계', 기록이 2회 미만은 '관측 시작', 가격이 같으면 '가격 변동 없음'. 기준일 {_level_sum['latest']}: 저렴한 단계 {_level_sum['low']}개·높은 단계 {_level_sum['high']}개·가격 변동 없음 {_level_sum['flat']}개·관측 시작 {_level_sum['start']}개(2회 이상 관측 {_level_sum['observed']}개). 판매자 표시 정가·할인율은 쓰지 않음",
            "- 충전기·케이블 W수 조합기: https://jikguguide.com/charger-match/ — 스마트폰·태블릿·닌텐도 스위치·노트북 65W·100W·140W를 1~3포트로 고르면 필요한 총출력(W)·단일 포트 출력·케이블 스펙(60W 3A / 100W 5A E-Marker / 240W 5A EPR)을 계산하고, 등록된 GaN 충전기 28개·C-to-C 케이블 7개·Qi2/MagSafe 무선충전 5개·노트북 보조배터리 5개·차량용 고출력 충전기 4개(총 49개) 중 알맞은 제품을 추천. 전체 충전 카탈로그에서 카테고리 탭·KR 플러그만·100W↑ 필터로 탐색 가능",
            "- 알리익스프레스 처음 하는 법: https://jikguguide.com/guide/first-aliexpress/",
            "- 2027 중국 춘절 직구 구매 가이드(국무원 발표 공식 연휴 2/5~13 9일·설날 2/6·대체 근무 1/31·2/14·알리·테무 주문 마감 시기(과거 패턴 예상)·배송조회 상태별 대처·분쟁 기한·할인 일정 확정/예상): https://jikguguide.com/guide/chinese-new-year-2027/",
            "- 테무 할인·혜택 총정리(신규회원·첫구매 쿠폰·무료배송·카테고리별 핫딜): https://jikguguide.com/temu-deals/",
            "- 테무 첫구매 할인·신규회원 쿠폰코드(추천 코드 acd847434·앱 설치 후 1시간 이내 입력·30% 할인·150,000원 쿠폰 묶음·무료배송 13,000원·알리 vs 테무 비교 60종): https://jikguguide.com/guide/temu-first-buy/",
            "- AI 안경·스마트 선글라스 비교 가이드(오디오형·카메라형·화면형(HUD) 3분류·알리 8천~6만 원대 3종 실측·4K 표기 vs 1080p 30fps·Wi-Fi 전송용·언어 표기 함정): https://jikguguide.com/guide/ai-smart-glasses/",
            "- 해외직구 관부가세 완벽 정리: https://jikguguide.com/guide/customs-duty/",
            "- 개인통관고유부호(P번호) 발급·조회·변경: https://jikguguide.com/guide/personal-customs-code/",
            "- 2027년 개인통관고유부호 갱신(유효기간 1년·생일 기준·만료 전후 30일·전자상거래 통관포털): https://jikguguide.com/guide/customs-code-2027/",
            "- 미니PC·태블릿·전자기기 직구 체크리스트: https://jikguguide.com/guide/mini-pc-tech-checklist/",
            "- 알리 할인코드 중복 적용 · 무료반품·분쟁 환불: https://jikguguide.com/guide/coupon-refund-tips/",
            "- 해외직구 합산과세 기준(예시 6개): https://jikguguide.com/guide/hapsan-tax/",
            "- 해외직구 관세환급 방법(반품·200만원 이하 간이 신청): https://jikguguide.com/guide/customs-refund/",
            "- 전자기기 직구 전 필수 확인(전파인증 1대·1년 규칙·전압): https://jikguguide.com/guide/electronics-import/",
            "- 해외원화결제(DCC) 차단 방법: https://jikguguide.com/guide/dcc-block/",
            "- 영문주소 쓰는 법 & 배대지 7단계: https://jikguguide.com/guide/english-address-forwarder/",
            "- 알리 최저가 구매법 완전정리(스토어·팔로우 쿠폰 → 플랫폼 쿠폰·할인코드 → 코인 → 카드·페이 즉시할인 순서, 최소 주문금액, 8개 브랜드 스토어 쿠폰 실측 2026-12-29, 2027 1월 초이스 데이 준비): https://jikguguide.com/guide/aliexpress-coupon-stack/",
            "- 알리익스프레스 2027년 1월 할인코드·초이스 데이 총정리(2027-01-01 기준 2027 새해 세일 1/1~1/7 진행 중·공식 할인코드 5종 KRNY40·23·16·09·04·네이버페이 10만원↑ 7,000원 즉시 할인 1/1~1/7·코드 적용 순서·2027 세일 일정): https://jikguguide.com/guide/aliexpress-discount-code/",
            "- 알리 미니PC 관세 포함 실구매가 총정리($150 면세 기준·전자기기 ITA 관세 0%·부가세 10% 계산 공식·정상 판매 미니PC 14종 실측가와 관부가세 포함 추정가 표·2026-12-29): https://jikguguide.com/guide/mini-pc-import-cost/",
            "- 알리 보조배터리 추천 9종·2027 기내 반입 규정(2027-01-01부터 100Wh 초과 기내 반입 금지·100Wh 이하 1인당 2개·mAh×3.7V÷1000 Wh 계산표·45W~300W 9종 실측가·KC 인증·$150 관부가세·IATA DGR 제68판): https://jikguguide.com/guide/power-bank-guide/",
            "- 알리 GaN 충전기 고르는 법(65W·100W·140W·240W 충전기 20종+E-Marker 케이블 6종 실측·단일 포트 최대 출력 vs 총출력·EU(C·F형) 플러그는 돼지코 불필요·100W=5A E-Marker·240W=6A EPR·KC 인증번호 2종·기본 옵션 US 플러그 함정): https://jikguguide.com/guide/gan-charger-buying-guide/",
            "- 알리 ANC 노이즈캔슬링 무선이어폰·헤드폰 추천 5종(QCY MeloBuds N70·에디파이어 W820NB Plus·W830NB·ES850NB·베이스어스 EP10 실측·-49dB·-45dB는 판매 페이지 표기·ANC 켬/끔 재생시간·멀티포인트 미확인·ENC와 ANC 차이·KC R-R-B6s-A00107): https://jikguguide.com/guide/anc-earphone-headphone-guide/",
            "- 알리 무선청소기·로봇청소기 비교 추천 7종(유원트 V600·V500 Ultra·ABIR K30 로봇청소기·유원트 M50 침구 청소기·고압 스팀청소기·차량용 청소기·$150 면세 vs 청소기 관세 8% 계산·EU 플러그·KC 미표기·소모품): https://jikguguide.com/guide/vacuum-cleaner-guide/",
            "- 2027 신학기·재택 데스크셋업(알리 기계식 키보드 AULA F108 PRO·F99 Pro·아코 에어 키보드·USB-C 허브 7종·휴대용 모니터 3종·3만~20만 원 예산표·기본 옵션 6-in-1·7-in-1·Non-Touch 함정·모니터 관세 8%): https://jikguguide.com/guide/desk-setup-keyboard-hub/",
            "- 해외직구 영양제 6병 통관 기준(금지 성분·목록통관 예외): https://jikguguide.com/guide/supplements-6-bottles/",
            "- 해외직구 통관 보류·지연 원인 5가지와 해결 방법: https://jikguguide.com/guide/customs-hold-solution/",
            "- 아마존·타오바오 직구 차이점과 배대지 활용 기준: https://jikguguide.com/guide/amazon-taobao-guide/",
            "- 알리익스프레스 Choice vs 일반 셀러 차이(무료반품·배송기간): https://jikguguide.com/guide/aliexpress-choice-vs-normal/",
            "- 직구 미니PC 수령 후 필수 체크 5가지(윈도우 정품·초기화·발열·전원 플러그): https://jikguguide.com/guide/mini-pc-windows-check/",
            "- 차종별 자동차 용품 가이드(2026 국내 판매 TOP 10 차종): https://jikguguide.com/guide/car-accessories-by-model/",
            "- 테슬라 모델 Y·3 차량용품(주니퍼·하이랜드·기존형 구분): https://jikguguide.com/guide/car-tesla/",
            "- 현대차 차종별 차량용품(그랜저 GN7·아반떼 CN7·쏘나타 DN8·싼타페 MX5·투싼 NX4): https://jikguguide.com/guide/car-hyundai/",
            "- 기아차 차종별 차량용품(쏘렌토 MQ4·스포티지 NQ5·카니발 KA4·셀토스 SP2·레이): https://jikguguide.com/guide/car-kia/",
            "",
            f"## 브랜드관 (제품 {brand_total}개를 브랜드 기준으로 정리)",
            "",
            f"- 브랜드 {len(brand_rows)}곳 비교 허브: https://jikguguide.com/brands/ — 정품 공식 스토어 판별 5단계, 브랜드별 관세율·A/S 정리",
            *[f"- {label} {cnt}개: https://jikguguide.com/brands/{slug}/" for slug, label, cnt in brand_rows],
            "",
            f"## 예산·용도별 TOP 비교표 ({_cur_n}편)",
            "",
            f"- 비교표 허브 ({_cur_n}편): https://jikguguide.com/curations/",
            "- 10만~20만원대 가성비 미니PC: https://jikguguide.com/curations/budget-mini-pc/ — GMKtec G3S·BNCF BPad X1 비교",
            "- 직장인 데스크셋업·충전 가젯: https://jikguguide.com/curations/desk-setup-gadgets/ — 허브·100W 충전기·보조모니터",
            "- 차박·캠핑·자동차 필수템: https://jikguguide.com/curations/camping-car-essentials/ — 전원·조명·점프스타터",
            "- 20만원대 이하 가성비 미니PC TOP 5: https://jikguguide.com/curations/under-200k-mini-pc/ — MLLSE M2·GMKtec G3S·GenMachine·i9/N150 비교",
            "- 100W 이상 GaN 고속충전기 TOP 5: https://jikguguide.com/curations/gan-100w-chargers/ — 포트 구성·PD 3.1·한국형 플러그·실측가 비교",
            "- 레트로 휴대용 게임기 비교: https://jikguguide.com/curations/retro-handheld-compare/ — 레트로이드 포켓 6·앤반닉 RG DS Plus·RG SP·아야네오 포켓 어드밴스 4종 화면·실측가 비교",
            "- 미니PC CPU별 비교: https://jikguguide.com/curations/minipc-cpu-compare/ — 인텔 N95·N150·펜티엄 7505 vs 라이젠 7430U·6600H·H255·i9-10980HK 11종 비교",
            "- 국내 인기 직구 소액템 16종(2026-12-28): https://jikguguide.com/curations/danawa-hot-picks/ — AI 안경·스마트 선글라스 3종(#403~#405)·클립 오픈이어 이어폰·라발리어 마이크·ARGB 케이스 팬·WiFi 6 어댑터·VGR V-353·R09 스마트링 비교",
            "- 테슬라 모델 Y 추천 용품 총정리: https://jikguguide.com/curations/tesla-model-y-accessories/ — 모델 Y 주니퍼(2025+)·기존형(2020~2024)·YL 세대별 호환이 확인된 12종(#353~#364) 실측가·평점·옵션 주의·구매 순서(2026-12-25 확인)",
            "- 65W·100W GaN 충전기 비교 추천: https://jikguguide.com/curations/gan-charger-65w-100w/ — 유그린·에사거·투키·베이스어스·오리코 14종 실측가·플러그(KR/EU/US)·KC 표기·베이스어스 공식 스토어 쿠폰 4단계·#221 유그린 100W 6포트 옵션 주의(2026-12-29 확인)",
            "- 알리 vs 테무 가격·혜택 비교: https://jikguguide.com/curations/aliexpress-vs-temu-price/ — 실측 60종 가격 비교(테무 표시가 낮은 상품 45종·알리 15종·동일 모델 2종 AULA 키보드)·테무 추천 코드 acd847434(30% 할인·150,000원 쿠폰 묶음)·무료배송 13,000원·반품 90일·가격 조정 30일(2026-12-27~29)",
            "",
            "## 테크 매거진",
            "",
            "- 매거진 허브: https://jikguguide.com/magazine/",
            "- N100 vs N150 vs 라이젠 미니PC 칩 비교: https://jikguguide.com/magazine/mini-pc-n100-n150-ryzen/",
            "- 12월 알리 세일 전략(메리 윈터·브랜드 데이·페이데이): https://jikguguide.com/magazine/december-aliexpress-sale-strategy/",
            "- GaN 충전기·PD 3.1 가이드: https://jikguguide.com/magazine/gan-charger-pd31-guide/",
            "",
            "## 카테고리별 바로 찾기",
            "",
        ]
    )
    if cat_labels:
        for cid, label in cat_labels.items():
            cnt = cat_counts.get(label, 0)
            llms_lines.append(f"- **{label}** ({cnt}개): https://jikguguide.com/c/{cid}/")
    else:
        for cat, cnt in cat_counts.most_common():
            q = cat.split("·")[0]
            llms_lines.append(f"- **{cat}** ({cnt}개): https://jikguguide.com/?q={q}")
    # 브랜드별 사이즈표 상세 페이지 42곳 (2026-12-25 · tools/build_sizechart_brands.py)
    sb_path = ROOT.parent / "work" / "sizechart-brands-20261225" / "brands_data.json"
    if sb_path.exists():
        try:
            sb_brands = json.loads(sb_path.read_text(encoding="utf-8")).get("brands", [])
        except Exception:
            sb_brands = []
        if sb_brands:
            llms_lines.extend([
                "",
                f"## 브랜드별 의류 사이즈표 상세 ({len(sb_brands)}곳)",
                "",
                "- 허브: https://jikguguide.com/sizechart/ — 국가별 일반 환산표·신발·속옷·수영복 변환기 + 브랜드 42곳 카드(각 카드에서 상세 페이지로 이동)",
                "",
            ])
            for sb in sb_brands:
                llms_lines.append(
                    f"- {sb['ko']} ({sb['en']}, {sb['country']} · {sb['category']}): "
                    f"https://jikguguide.com/sizechart/{sb['id']}/ — {sb['target']} / {sb['items']}"
                )

    llms_lines.extend(
        [
            "",
            "## 전체 제품 카탈로그",
            "",
            f"- [전체 {len(products)}개 제품 상세 목록 (llms-full.txt)](https://jikguguide.com/llms-full.txt)",
            "- 특정 제품 번호나 이름으로 검색하려면 `https://jikguguide.com/?q=검색어` 형식을 사용할 수 있습니다.",
            "",
            "## 안내",
            "",
            "- 가격과 할인율은 알리익스프레스·테무(Temu) 행사·옵션에 따라 변동될 수 있으므로 결제 화면에서 최종 금액을 확인해 주세요.",
            "- 알리익스프레스·테무(Temu) 제휴 링크를 통한 구매 시 일정액의 수수료를 제공받을 수 있습니다.",
        ]
    )

    (ROOT / "llms.txt").write_text("\n".join(llms_lines) + "\n", encoding="utf-8")

    full_lines = [
        f"# 직구가이드 전체 제품 카탈로그 ({len(products)}종)",
        "",
        f"업데이트: {today} | 공식 허브: https://jikguguide.com/",
        "직구 도구: 관부가세 계산기 https://jikguguide.com/calculator/ · 통관·배송 조회 https://jikguguide.com/tracking/ · 사이즈 변환표 https://jikguguide.com/sizechart/ · 세일 달력 https://jikguguide.com/salecalendar/ · 실측 가격 단계 https://jikguguide.com/drops/ · 충전기·케이블·Qi2·보조배터리·차량용 조합기 https://jikguguide.com/charger-match/ · 초보 가이드({_guide_n}편) https://jikguguide.com/guide/",
        f"브랜드관 https://jikguguide.com/brands/ · 비교표({_cur_n}편) https://jikguguide.com/curations/ · 매거진 https://jikguguide.com/magazine/ · 초보 가이드({_guide_n}편) https://jikguguide.com/guide/",
        "사이트 소개·운영 원칙(가격 확인·검증 기준·제휴 고지·정정 절차) https://jikguguide.com/about/",
        "주요 비교 랜딩: 2027년 1월 할인코드·초이스 데이 https://jikguguide.com/guide/aliexpress-discount-code/ · 미니PC 관세 포함 실구매가 https://jikguguide.com/guide/mini-pc-import-cost/ · 보조배터리 기내 반입·추천 9종 https://jikguguide.com/guide/power-bank-guide/ · GaN 충전기 고르는 법 https://jikguguide.com/guide/gan-charger-buying-guide/ · ANC 이어폰·헤드폰 5종 https://jikguguide.com/guide/anc-earphone-headphone-guide/ · 무선청소기·로봇청소기 7종 https://jikguguide.com/guide/vacuum-cleaner-guide/ · 데스크셋업 키보드·허브·모니터 https://jikguguide.com/guide/desk-setup-keyboard-hub/ · 테슬라 모델 Y 용품 https://jikguguide.com/curations/tesla-model-y-accessories/ · 65W·100W GaN 충전기 https://jikguguide.com/curations/gan-charger-65w-100w/ · 알리 vs 테무 가격 비교 https://jikguguide.com/curations/aliexpress-vs-temu-price/",
        "",
        f"가격 확인일 제품별 개별 확인일 표기 · 최신 {today} · {AFFILIATE_DISCLOSURE}",
        "",
        "## 진행 중인 할인코드",
        "",
    ]
    for c in codes:
        until = c.get("until", "")
        if (not c.get("from") or c["from"] <= today) and (not until or until >= today):
            extra = c.get("note", "")
            full_lines.append(
                f"- `{c['code']}`: {code_benefit(c)}" + (f" ({extra})" if extra else "") + f", ~{until}"
            )
    if not any((not c.get("from") or c["from"] <= today) and (not c.get("until") or c["until"] >= today) for c in codes):
        full_lines.append("- 지금 바로 적용되는 공통 코드는 없습니다. 2027 새해 세일(2027-01-01 00:00 시작 확인) 공식 코드 5종 KRNY40·23·16·09·04가 1월 1일부터 적용됩니다: https://jikguguide.com/guide/aliexpress-discount-code/")

    full_lines.extend(["", "## 제품 목록", ""])
    for p in products:
        num = p.get("id") or p.get("num", "")
        name = p.get("name", "")
        cat = cat_name(p)
        sale = p.get("sale") or p.get("priceText", "")
        krw = p.get("krw")
        krw_txt = (f"약 {krw:,}원" if isinstance(krw, int) and krw else p.get("krwText", ""))
        price_str = f"{sale} ({krw_txt})" if sale and krw_txt else (sale or krw_txt or "가격 확인")
        desc = (p.get("feature") or p.get("desc", "")).replace("\n", " ").strip()
        url = p.get("url", "")
        page = f"https://jikguguide.com/p/{p.get('n')}/" if p.get("n") else ""
        lv_row = _level_by_pid.get(str(num))
        lv_txt = ""
        if lv_row:
            lv_label = _pl.LEVEL_LABEL[lv_row["level"]]
            if lv_row["level"] == "low" and lv_row["is_lowest"]:
                lv_label += "(관측 최저)"
            lv_txt = f" | 가격 단계: {lv_label}"
        full_lines.append(
            f"- [{num}] **{name}** | {cat} | {price_str} | {desc} | 상세: {page} | 구매: {url}{lv_txt}"
        )

    (ROOT / "llms-full.txt").write_text("\n".join(full_lines) + "\n", encoding="utf-8")
    print(f"Generated llms.txt ({len(llms_lines)} lines) and llms-full.txt ({len(full_lines)} lines)")


if __name__ == "__main__":
    main()

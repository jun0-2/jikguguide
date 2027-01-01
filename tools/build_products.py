#!/usr/bin/env python3
"""직구가이드 딜 허브 — 제품 데이터 생성기

`downloads/ali_tech_sheet_20261216.xlsx` (구글 드라이브 '직구가이드' 시트의 사본)를 읽어
`site/data/products.json` 과 `site/data/meta.json` 을 만든다.

사용법:
    python3 site/tools/build_products.py

시트를 새로 내려받았으면 경로만 바꿔 실행하면 사이트 제품 목록이 그대로 갱신된다.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]          # site/
WORKSPACE = ROOT.parent                              # workspace root
SHEET_DIR = WORKSPACE / "downloads"
_sheets = sorted(SHEET_DIR.glob("ali_tech_sheet*.xlsx"), key=lambda f: f.stat().st_mtime)
SHEET = _sheets[-1] if _sheets else SHEET_DIR / "ali_tech_sheet.xlsx"   # 가장 최근 내려받은 시트 사본
OUT_PRODUCTS = ROOT / "data" / "products.json"
IMAGES = ROOT / "data" / "images.json"          # {"images": {"001": {"file": "assets/products/001.jpg", "src": "aliexpress"}}}
ASSET_DIR = ROOT / "assets" / "products"

# 2026-12-16 open.er-api.com 기준 USD/KRW. 표시용 참고 환율.
USD_KRW = 1340.71
RATE_NOTE = "2026-12-16 기준"

CATEGORIES = [
    ("all", "전체", "#E52528"),
    ("mini-pc", "미니PC·태블릿", "#4F63E8"),
    ("tech", "테크·가젯", "#7B5BF5"),
    ("power", "충전·전원", "#E9A11B"),
    ("living", "생활·조명", "#F0722F"),
    ("av", "카메라·오디오", "#0E9AA7"),
    ("outdoor", "아웃도어·캠핑", "#2E9E5B"),
    ("car", "자동차·드라이브", "#5A6B85"),
]
CAT_LABEL = {c[0]: c[1] for c in CATEGORIES}

# 이름에 이 단어가 있으면 해당 카테고리 (위에서부터 먼저 맞는 규칙 적용)
RULES = [
    ("car", r"차량|카플레이|블랙박스|시거잭|점프\s?스타터|HUD|룸미러|오토캐스트|핸들 거치|컵홀더|투키"),
    ("mini-pc", r"미니PC|GMKtec|FIREBAT|샤오신 패드|패드 프로|리전 Y700|iPlay|킹콩 미니 러기드|태블릿|게임기|아야네오|레트로이드|앤버닉|리전 C700|전자책|MP4 플레이어"),
    ("av", r"카메라|웹캠|이어폰|헤드폰|스피커|사운드바|마이크|앰프|서브우퍼|망원경|뷰파인더|망원 렌즈|내시경|에디파이어|사운드|오디오|QCY|HTC 디스플레이"),
    ("outdoor", r"캠핑|네이처하이크|폴대|스토브|낚싯대|백팩|휠 가방|담요|방수 폰 케이스|헤드램프|손전등|블로어|에어펌프|에어 펌프|FLEXTAIL|울프박스|웍스|에어 컴프레서|모기 킬러|랜턴"),
    ("power", r"충전|보조배터리|멀티탭|어댑터|케이블|건전지|전원|발전|스테이션|Qi2|무선 충전|릴선"),
    ("living", r"다리미|청소기|선풍기|가습기|드라이어|면도기|트리머|구강세정기|무드등|조명|랜턴|캔들|실링팬|저울|커피|그라인더|전기포트|디스펜서|손난로|온열|마사지건|모기|물총|보온병|돋보기|프린터|공기질|장미|수납|행거|정리"),
]
# 위 규칙에 걸리지 않는 제품은 아래 기본값
DEFAULT_CAT = "tech"

# 규칙보다 우선하는 개별 지정 (제품명만 보고 애매한 것들)
OVERRIDES = {
    13: "living",    # 맥큐빅 HY300 Max (미니 프로젝터)
    17: "power",     # 실내 걸이형 다기능 릴선
    70: "outdoor",   # 태양광 충전식 캠핑 랜턴
    121: "tech",     # 맥 미니 디스플레이 도킹 스테이션
    137: "tech",     # 디스플레이 SATA USB 어댑터
    171: "living",   # 충전식 초미니 계란형 무드등
    108: "outdoor",  # 무선 터보 송풍기
    16: "tech",      # 초소형 컬러 사진 프린터
    18: "living",    # 카드형 다목적 라이트
    22: "outdoor",   # WUBEN G5 EDC 손전등
    23: "tech",      # 분실 방지 손목시계
    30: "av",        # 초미니 클립 라이트 (촬영 조명)
    31: "outdoor",   # 휴대용 미니 모기 퇴치기
    39: "tech",      # GT3 스크린 미니 드론
    56: "living",    # 유원트 V500 무선청소기
    57: "living",    # 유원트 V500 Ultra
    58: "living",    # 조너 P20 Pro 로봇청소기
    65: "outdoor",   # 버니플라이 알루미늄 캐리어
    72: "car",       # 브러시리스 무선 고압 세차건
    73: "outdoor",   # 진공 압축 백팩
    74: "living",    # 파나소시 방수 전기면도기
    77: "tech",      # 울란지 자동 폰 삼각대
    80: "outdoor",   # 울프박스 DF200 블로어
    83: "tech",      # 아코 에어 키보드
    85: "tech",      # 8BitDo Pro 3 게임패드
    88: "tech",      # 어메이즈핏 헬리오 링
    99: "living",    # DOCO 헤어드라이어
    101: "tech",     # 투버튼 페이지 터너 리모컨
    102: "living",   # 다기능 전동 청소 브러시
    104: "mini-pc",  # 4인치 MP4 플레이어
    110: "tech",     # 알루미늄 접이식 거치대
    112: "living",   # 다기능 전동 바디 트리머
    115: "outdoor",  # 네이처하이크 88L 접이식 휠 가방
    122: "tech",     # 오리코 5베이 DAS
    130: "living",   # 미니 컵 정밀 커피 저울
    134: "tech",     # 레노버 Y700 아케이드 조이스틱 베이스
    139: "outdoor",  # 디지털 주야간 망원경 → 야외 관측
    141: "tech",     # 1.8인치 귀 내시경 카메라
    144: "av",       # 게이밍 스트리밍 마이크
    145: "tech",     # ALIENTEK USB 테스터
    148: "living",   # LED 조명 내장 실링팬
    149: "power",    # 스컬앤코 점프게이트 독
    150: "tech",     # 마그네틱 스마트폰 플로어 스탠드
    156: "tech",     # 델리 무선 전동 드라이버 세트
    158: "car",      # 올인원 점프 스타터
    159: "tech",     # 썬딜 TD80 Pro 프로젝터
    160: "tech",     # 베이스어스 카메라 탐지기
    161: "tech",     # 접이식 실리콘 휴대폰 거치대
    162: "living",   # 샤오미 미지아 코털 트리머
    167: "living",   # 충전식 전동 원두 그라인더
    169: "av",       # 고독스 투명 뷰파인더 카메라
    172: "outdoor",  # 마그네틱 미니 플래시
    175: "outdoor",  # 텔레신 다이빙 방수 폰 케이스
    181: "tech",     # 무브스피드 LCD SSD 스틱
    183: "living",   # 유원트 M50 침구 청소기
    184: "tech",     # 오리코 초슬림 마그네틱 인클로저
    185: "outdoor",  # 웍스 WU094 미니 블로어
    186: "car",      # 베이스어스 120W 차량용 충전기
    188: "outdoor",  # 충전식 슬림 미니 손전등
    191: "power",    # 노혼 충전식 건전지 세트
    193: "car",      # 샤오미 미지아 차량용 청소기
    194: "living",   # 샤오미 미스트프리 가습기 3세대
    195: "tech",     # 샤오미 전동 드라이버 3세대
    196: "living",   # 샤오미 텀블러형 전기포트
    197: "living",   # 샤오미 온수 디스펜서 S1
    199: "living",   # 듀얼 마그네틱 충전 손난로
    201: "living",   # 샤오미 F400 구강세정기
    202: "outdoor",  # 네이처하이크 전기 가열 담요
    203: "living",   # 타임모어 블랙미러 베이직 3 저울
    204: "living",   # 가정용 고압 스팀청소기
    205: "car",      # 점프스타터 에어 컴프레서
    206: "tech",     # 스위치2 쿨링 도킹스테이션
    208: "power",    # 오리코 데스크톱 멀티탭
    209: "living",   # 디지털 온열 데스크 패드
    211: "tech",     # 유그린 HDMI 스위처
    214: "tech",     # 로지텍 MX 마스터 4 마우스
    215: "tech",     # Biwin MS100 마이크로SD 카드
    216: "tech",     # 유그린 카드형 스마트 트래커
    217: "outdoor",  # 울프박스 에어 블로어
    218: "tech",     # 23.8인치 포터블 터치 모니터
    219: "tech",     # 울란지 MA39 마그네틱 거치대
    220: "tech",     # 웍스 WX242 전동 드라이버
    221: "power",    # 유그린 100W 6포트 충전기
    227: "outdoor",  # 네이처하이크 모기 킬러 램프
    229: "car",      # 디지털 룸미러 블랙박스
    232: "av",       # XIKCU 사운드바
    233: "living",   # 샤오미 DC 공기 순환 선풍기
    234: "tech",     # 맥세이프 삼각대 마운트
    235: "outdoor",  # 수동 발전식 비상 라디오
    236: "living",   # 샤오미 H501 SE 드라이어
    237: "outdoor",  # 탄소섬유 낚싯대 릴 세트
    238: "tech",     # 침대 태블릿 관절 거치대
    239: "living",   # 충전식 다용도 미니 조명
    240: "tech",     # 핸들 거치형 노트북 스탠드
    241: "tech",     # 카라비너 스마트폰 스탠드
    242: "outdoor",  # RGB 충전식 캠핑 조명
    243: "outdoor",  # 충전식 고전압 모기 살충기
    244: "living",   # LED 전동 물총
    245: "outdoor",  # 신발 수납 대용량 백팩
    246: "living",   # 완전 접이식 무선 선풍기
    247: "living",   # 냉각 패드 접이식 휴대용 선풍기
    248: "living",   # 대용량 스테인리스 보온병
    249: "living",   # ㄱ자형 핸들 마사지건
    250: "car",      # 피온레이 카플레이 모니터
    252: "av",       # 스마트폰 고배율 망원 렌즈
    253: "outdoor",  # 배터리 교체형 경량 헤드램프
    255: "tech",     # 펜형 정밀 전동 드라이버 세트
    258: "outdoor",  # DUKA 헤드램프 키트
    259: "outdoor",  # FLEXTAIL 초소형 에어펌프
    260: "tech",     # 각도 조절 전동 드라이버 세트
    261: "power",    # 자동 전원 차단 충전 케이블
    # 2026-12-17 신규 50종(#262~#311)
    262: "mini-pc",
    263: "mini-pc",
    264: "mini-pc",
    265: "mini-pc",
    266: "mini-pc",
    267: "mini-pc",
    268: "mini-pc",
    269: "mini-pc",
    270: "mini-pc",
    271: "mini-pc",
    272: "mini-pc",
    273: "tech",
    274: "tech",
    275: "tech",
    276: "tech",
    277: "tech",
    278: "tech",
    279: "power",
    280: "power",
    281: "power",
    282: "power",
    283: "power",
    284: "power",
    285: "living",
    286: "living",
    287: "living",
    288: "living",
    289: "living",
    290: "living",
    291: "av",
    292: "av",
    293: "av",
    294: "av",
    295: "av",
    296: "av",
    297: "av",
    298: "car",
    299: "car",
    300: "car",
    301: "car",
    302: "car",
    303: "car",
    304: "car",
    305: "car",
    306: "car",
    307: "outdoor",
    308: "outdoor",
    309: "outdoor",
    310: "outdoor",
    311: "outdoor",
    # 2026-12-25 신규 3종(#312~#314)
    312: "mini-pc",  # 레노버 샤오신 태블릿 11 2025
    313: "outdoor",  # 크로스건 X6 Pro 터보 제트팬 (터보 블로어 계열 #108·#185·#217과 동일)
    314: "tech",     # 게임서 X5 라이트 모바일 게임패드
    # 2026-12-25 브랜드 8곳 확장 38종(#315~#352)
    315: "living",   # 샤오미 미지아 전동칫솔 프로
    316: "outdoor",  # 샤오미 미지아 에어펌프 2 (에어펌프 계열 #24·#155·#259와 동일)
    317: "living",   # 샤오미 미지아 헤어 클리퍼 2
    318: "living",   # 샤오미 미지아 S500 전기면도기
    319: "tech",     # 샤오미 라우터 BE3600 WiFi7
    320: "power",    # 유그린 140W 25000mAh 보조배터리
    321: "power",    # 유그린 100W GaN 충전기
    322: "car",      # 유그린 Qi2.2 25W 차량용 무선충전 거치대
    323: "power",    # 유그린 PD 20W 마그네틱 보조배터리 10000mAh
    324: "av",       # 유그린 4K 웹캠 8MP
    325: "power",    # 베이스어스 45W 미니 보조배터리 10000mAh
    326: "av",       # 베이스어스 EP10 NC ANC 이어버드
    327: "av",       # 베이스어스 BC1 이어클립 오픈형 이어폰
    328: "outdoor",  # 베이스어스 무선 자동차 공기펌프 (에어펌프 계열)
    329: "tech",     # 베이스어스 블루투스 무선 마우스
    330: "av",       # 레노버 XT53 게이밍 헤드셋
    331: "av",       # 레노버 LP40 Pro TWS 이어버드
    332: "av",       # 레노버 XT80 스포츠 무선 이어폰
    333: "av",       # 레노버 LP75 스포츠 무선 이어폰
    334: "av",       # 레노버 GM2 Pro TWS 이어버드
    335: "tech",     # 오리코 2.5인치 HDD/SSD 외장 케이스
    336: "tech",     # 오리코 M.2 NVMe SSD 인클로저 10Gbps
    337: "tech",     # 오리코 4포트 USB 3.2 허브
    338: "power",    # 오리코 케이블랩 65W GaN 여행용 멀티탭
    339: "tech",     # 오리코 USB 3.0 7포트 알루미늄 허브
    340: "av",       # 에디파이어 MP85 휴대용 블루투스 스피커
    341: "av",       # 에디파이어 W820NB Plus (2025) ANC 헤드폰
    342: "av",       # 에디파이어 W830NB ANC 헤드폰
    343: "av",       # 에디파이어 ES850NB ANC 헤드폰
    344: "av",       # 에디파이어 X2 Plus TWS 이어버드
    345: "outdoor",  # 네이처하이크 침낭 압축 가방
    346: "outdoor",  # 네이처하이크 캠핑 풍선 베개
    347: "outdoor",  # 네이처하이크 퀵 드라이 목욕 타월
    348: "outdoor",  # 네이처하이크 캠핑 에어 매트리스 R4.6
    349: "outdoor",  # 네이처하이크 XL01 접이식 캠핑 스툴
    350: "mini-pc",  # GMKtec M6 울트라 미니PC
    351: "mini-pc",  # GMKtec G3 Pro 미니PC
    352: "mini-pc",  # GMKtec K8 Plus 미니PC
    # 2026-12-25 차종별 용품 30종(#353~#382) — 전부 자동차·드라이브
    353: "car",  # YZ 모델 Y 주니퍼 TPE 바닥·트렁크 매트 세트
    354: "car",  # YZ 모델 Y·3 그래핀 루프 선쉐이드
    355: "car",  # Futhope 모델 Y 주니퍼·YL 모니터 강화유리 보호필름
    356: "car",  # YZ 모델 3·Y 센터 콘솔 암레스트 숨김 수납함
    357: "car",  # TEKSY 뉴 모델 Y 주니퍼 시트 하단 서랍형 수납함
    358: "car",  # YZ 모델 3·Y 뒷좌석 에어벤트 보호 커버
    359: "car",  # 테슬라 뉴 모델 Y·3 하이랜드 언더 스크린 히든 수납함
    360: "car",  # YZ 테슬라 마그네틱 에어벤트 휴대폰 거치대
    361: "car",  # YZ 모델 3·Y 사이드 도어 쓰레기통 2PCS
    362: "car",  # 테슬라 모델 3·Y·YL 4-in-1 글로브박스 USB 허브
    363: "car",  # Tesla Model Y 주니퍼 트렁크 사이드 수납함 TPE
    364: "car",  # TESY 신형 모델 Y 주니퍼 머드플랩 4PCS
    365: "car",  # 현대 그랜저 GN7 가죽 스마트키 케이스
    366: "car",  # 현대 아반떼 CN7 패들 시프트 연장 커버
    367: "car",  # 현대 쏘나타 DN8 센터 콘솔 스크린 TPU 보호필름
    368: "car",  # LUCKEASY 싼타페 MX5 무선 충전 패드
    369: "car",  # 현대 싼타페 MX5 실리콘 컵홀더 인서트
    370: "car",  # 현대 투싼 NX4 센터 콘솔 수납 트레이
    371: "car",  # 기아 쏘렌토 MQ4 센터 콘솔 수납함
    372: "car",  # 기아 쏘렌토 MQ4 무선 충전 실리콘 패드
    373: "car",  # 기아 스포티지 NQ5 콘솔 암레스트 트레이
    374: "car",  # 기아 스포티지 NQ5 히든 암레스트 박스
    375: "car",  # 기아 카니발 KA4 센터 콘솔 정리함
    376: "car",  # 기아 카니발 KA4 팔걸이 수납 트레이
    377: "car",  # 기아 셀토스 맞춤형 풀세트 트렁크 매트
    378: "car",  # Kia Ray LED 실내등 키트 10PCS
    379: "car",  # 칼린킷 5.0 Mini Ultra 3 무선 카플레이 어댑터 (전 차종)
    380: "car",  # 베이스어스 차량용 무선 진공청소기 (전 차종)
    381: "car",  # MJJC 스노우 폼 랜스 PRO 2.0 (전 차종)
    382: "car",  # 차량용 접이식 앞유리 선쉐이드 파라솔 (전 차종)
    # 2026-12-25 충전기·케이블 확장 20종(#383~#402) — 투키(Toocki) 브랜드가 car 규칙에 먼저 걸려 개별 지정
    383: "power",  # 투키 GaN 30W 여행용 충전기 KR 플러그
    384: "power",  # 베이스어스 45W GaN 충전기
    385: "power",  # 유그린 45W GaN 충전기 (X524)
    386: "power",  # 투키 67W GaN 접지형 충전기 KR 플러그 3C1A
    387: "power",  # 투키 67W GaN 디지털 디스플레이 충전기 KR 플러그
    388: "power",  # 베이스어스 67W GaN 듀얼 케이블 충전기
    389: "power",  # 베이스어스 140W GaN 충전기
    390: "power",  # 투키 140W GaN 5in1 데스크톱 충전기
    391: "power",  # 아소메텍 240W GaN 6in1 충전 스테이션
    392: "power",  # 유그린 100W 5A E-Marker C-to-C 케이블
    393: "power",  # 투키 240W PD3.1 디스플레이 C-to-C 케이블
    394: "power",  # beixi 240W 실리콘 LED 디스플레이 C-to-C 케이블
    395: "power",  # AUFU 180도 회전 마그네틱 240W 케이블
    396: "power",  # 에사거 ㄱ자형 100W C-to-C 케이블
    397: "power",  # 에사거 Qi2.2 25W 3in1 무선충전 스탠드
    398: "power",  # MagSafe 3in1 마그네틱 무선충전 스탠드
    399: "power",  # 무브스피드 M25Pro 140W 25000mAh 보조배터리
    400: "power",  # 유그린 165W 25000mAh 보조배터리
    401: "car",    # 벤션 165W 차량용 충전기 3포트
    402: "car",    # 베이스어스 4포트 리트랙터블 차량용 충전기
}

# 가격대 정렬용 어림값 (원). "20만원대 중반" → 250,000
BAND_OFFSET = {"초반": 20_000, "초중반": 35_000, "중반": 50_000, "중후반": 65_000, "후반": 80_000, "": 5_000}


def clean(text) -> str:
    if text is None:
        return ""
    s = str(text).replace("\r\n", "\n").replace("\r", "\n")
    s = unicodedata.normalize("NFC", s)
    return s.strip()


def one_line(text: str, limit: int = 64) -> str:
    """카드용 한 줄 소개. 이모지·해시태그·링크를 걷어내고 문장 단위로 자른다."""
    s = clean(text).split("\n")[0]
    s = re.sub(r"https?://\S+", "", s)
    s = re.sub(r"#\S+", "", s)
    s = re.sub(r"^[^\w가-힣(]+", "", s)          # 앞쪽 이모지 제거
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) <= limit:
        return s
    cut = s[:limit]
    m = re.search(r".*[.!?。](?=\s|$)", cut)
    if m and len(m.group(0)) > 18:
        return m.group(0).strip()
    return cut.rstrip() + "…"


def parse_price(raw):
    """(할인가문구, 상시가문구, 원화어림값) 반환"""
    if raw is None:
        return "", "", None
    if isinstance(raw, (int, float)):
        usd = float(raw)
        return f"${usd:,.2f}".replace(".00", ""), "", round(usd * USD_KRW)
    s = clean(raw)
    m = re.fullmatch(r"\$\s*([\d,]+(?:\.\d+)?)", s)
    if m:
        usd = float(m.group(1).replace(",", ""))
        return f"${usd:,.2f}".replace(".00", ""), "", round(usd * USD_KRW)

    # "1TB: 최대 할인가 9만원대 (상시가 15만원) / 2TB: ..." 같은 복수 옵션
    if "\n" not in s and " / " in s:
        parts = [p.strip() for p in s.split(" / ") if p.strip()]
        if len(parts) > 1:
            short = []
            for p in parts:
                opt, _, rest = p.partition(":")
                m2 = re.search(r"([\d.]+\s*(?:만원대[^()]*|TB|GB))", rest or p)
                label = (opt.strip() + " ") if rest else ""
                short.append(label + (m2.group(1).strip() if m2 else p))
            sale = " · ".join(short)
            return sale, "", approx_krw(parts[0])

    m = re.search(r"최대\s*할인가\s*([^()]+?)\s*(?:\((.*?)\))?\s*$", s)
    sale = m.group(1).strip() if m else s
    regular = ""
    if m and m.group(2):
        reg = m.group(2).strip()
        rm = re.search(r"상시가\s*([^)]+)", reg)
        regular = rm.group(1).strip() if rm else ""
    return sale, regular, approx_krw(sale)


def approx_krw(text: str):
    """'20만원대 중반' → 250000, '$79' → 환율 적용, 숫자 없으면 None"""
    t = text.replace(" ", "")
    m = re.search(r"(\d+(?:\.\d+)?)만원대(초중반|초반|중후반|중반|후반)?", t)
    if m:
        base = int(float(m.group(1)) * 10_000)
        return base + BAND_OFFSET.get(m.group(2) or "", 5_000)
    m = re.search(r"\$\s*([\d,]+(?:\.\d+)?)", t)
    if m:
        return round(float(m.group(1).replace(",", "")) * USD_KRW)
    return None


def pick_url(buy, video):
    buy, video = clean(buy), clean(video)
    for u in (video, buy):
        if u.startswith("https://s.click.aliexpress.com"):
            return u
    for u in (buy, video):
        if u.startswith("http"):
            return u
    return ""


def feature_of(sns: str, subtitle: str) -> str:
    """sns 워딩의 설명 줄 → 없으면 자막에서 후킹 질문이 아닌 설명 문장"""
    lines = [l.strip() for l in clean(sns).split("\n")]
    for i, l in enumerate(lines):
        if re.match(r"^\d{3}｜", l):
            rest = [x for x in lines[i + 1:] if x]
            if len(rest) >= 2:
                return one_line(rest[1])
            if rest:
                return one_line(rest[0])
            break

    sub = [x.strip() for x in clean(subtitle).split("\n") if x.strip()]
    for line in sub[1:5]:
        if line.endswith(("?", "까?")) or line.endswith("인데요."):
            continue
        if re.search(r"(에요|아요|해요|합니다|습니다|돼요|네요|죠|다)\.$", line) and 14 <= len(line) <= 80:
            return one_line(line)
    return one_line(sub[1] if len(sub) > 1 else (sub[0] if sub else ""))


def classify(idx: int, name: str) -> str:
    if idx in OVERRIDES:
        return OVERRIDES[idx]
    for cat, pattern in RULES:
        if re.search(pattern, name, re.IGNORECASE):
            return cat
    return DEFAULT_CAT


def image_map():
    """images.json + 실제 파일 존재 여부로 id → 카드 이미지 경로 매핑"""
    if not IMAGES.exists():
        return {}
    try:
        raw = json.loads(IMAGES.read_text(encoding="utf-8"))
    except Exception:
        return {}
    items = raw.get("images", raw) if isinstance(raw, dict) else {}
    out = {}
    for pid, val in items.items():
        rel = val.get("file") if isinstance(val, dict) else val
        if not rel:
            continue
        if (ROOT / rel).exists():
            out[str(pid)] = rel
    return out


def main() -> int:
    if not SHEET.exists():
        print(f"시트를 찾을 수 없습니다: {SHEET}", file=sys.stderr)
        return 1
    wb = openpyxl.load_workbook(SHEET, data_only=True)
    ws = wb.worksheets[0]
    rows = [r for r in ws.iter_rows(min_row=2, values_only=True) if r[2]]

    products = []
    for r in rows:
        idx = int(r[0])
        name = clean(r[2])
        sale, regular, krw = parse_price(r[4])
        products.append({
            "n": idx,
            "id": f"{idx:03d}",
            "name": name,
            "nameEn": clean(r[3]),
            "cat": classify(idx, name),
            "feature": feature_of(r[14], r[5]),
            "sale": sale,
            "regular": regular,
            "krw": krw,
            "url": pick_url(r[11], r[12]),
        })

    # 구글 시트(402행) 밖에서 추가한 상품 — data/extra_products.json 의 items 를 이어 붙인다.
    # (시트에 같은 번호가 나중에 추가되면 시트 행을 우선하고 중복 번호는 건너뛴다)
    extra_path = ROOT / "data" / "extra_products.json"
    if extra_path.exists():
        try:
            extra = json.loads(extra_path.read_text(encoding="utf-8"))
            have = {p["n"] for p in products}
            for row in extra.get("items") or []:
                try:
                    n = int(row.get("n"))
                except (TypeError, ValueError):
                    continue
                if n in have:
                    continue
                p = {
                    "n": n,
                    "id": f"{n:03d}",
                    "name": clean(row.get("name")),
                    "nameEn": clean(row.get("nameEn")),
                    "cat": row.get("cat") or DEFAULT_CAT,
                    "feature": one_line(row.get("feature") or ""),
                    "sale": clean(row.get("sale")),
                    "regular": clean(row.get("regular") or ""),
                    "krw": int(row["krw"]) if row.get("krw") not in (None, "") else None,
                    "url": clean(row.get("url")),
                }
                for k in ("rating", "orders", "reviews", "itemId", "statsSource", "priceCheckedAt", "img"):
                    if row.get(k) not in (None, ""):
                        p[k] = row[k]
                products.append(p)
                have.add(n)
        except Exception as e:  # 파일이 깨져도 기존 402개 빌드는 계속된다
            print(f"extra_products.json 을 읽지 못했습니다: {e}", file=sys.stderr)

    missing = [p["id"] for p in products if not p["url"]]
    products.sort(key=lambda p: p["n"])

    imgs = image_map()
    for p in products:
        if p["id"] in imgs:
            p["img"] = imgs[p["id"]]

    # 실측 통계(평점·판매량)는 시트에 없다 — 기존 products.json 값과 ali_stats.json 을 병합해 보존한다.
    # (매일 운영 루틴이 갱신하는 값이므로 절대 지우지 않는다)
    prev_stats: dict[str, dict] = {}
    try:
        prev = json.loads(OUT_PRODUCTS.read_text(encoding="utf-8"))
        for row in prev.get("products", []):
            keep = {k: row[k] for k in ("rating", "orders", "reviews", "itemId", "statsSource") if row.get(k) not in (None, "")}
            if keep:
                prev_stats[str(row.get("id"))] = keep
    except Exception:
        prev_stats = {}
    try:
        stats_file = WORKSPACE / "ali_stats.json"
        stats_raw = json.loads(stats_file.read_text(encoding="utf-8"))
        items = stats_raw.get("items") or stats_raw.get("stats")
        if items is None and all(isinstance(v, dict) for v in stats_raw.values()):
            items = stats_raw          # {"001": {"rating": ..., "orders": ...}, ...} 형태
        items = items or []
        if isinstance(items, dict):
            items = [dict(v, id=k) for k, v in items.items()]
        for row in items:
            pid = str(row.get("id") or row.get("num") or row.get("product") or "").zfill(3)
            keep = {k: row[k] for k in ("rating", "orders", "reviews") if row.get(k) not in (None, "")}
            if keep.get("rating") is not None:
                try:
                    keep["rating"] = round(float(keep["rating"]), 1)   # 문자열 "4.9"가 아니라 숫자로 저장 (JSON-LD 값 일치)
                except (TypeError, ValueError):
                    keep.pop("rating", None)
            if row.get("item") and row.get("item") not in (None, ""):
                keep["itemId"] = row["item"]
            if row.get("checkedAt"):
                keep["statsSource"] = f"aliexpress pdp {row['checkedAt']}"
            if pid and keep:
                prev_stats.setdefault(pid, {}).update(keep)
    except Exception:
        pass
    for p in products:
        for k, v in prev_stats.get(p["id"], {}).items():
            p.setdefault(k, v)
    with_img = sum(1 for p in products if p.get("img"))

    # 검증 배지·가격 확인일은 data/site_meta.json · data/product_details.json 이 단일 소스다.
    meta = {}
    verified: list[str] = []
    try:
        meta = json.loads((ROOT / "data" / "site_meta.json").read_text(encoding="utf-8"))
    except Exception:
        meta = {}
    try:
        details = json.loads((ROOT / "data" / "product_details.json").read_text(encoding="utf-8"))
    except Exception:
        details = {}
    verified = [str(x) for x in (details.get("verifiedInUse") or [])]
    for pid, item in (details.get("items") or {}).items():
        if (item or {}).get("verifiedInUse") and str(pid) not in verified:
            verified.append(str(pid))
    for p in products:
        p["verifiedInUse"] = p["id"] in verified

    # 실측 확인값(가격·링크·이름)은 시트에 없다 — data/product_overrides.json 값을 마지막에 덮어쓴다.
    # (알리 판매 페이지에서 직접 확인한 값이라 시트 동기화로 되돌아가면 안 된다. 파일이 없으면 그냥 넘어간다)
    try:
        overrides = json.loads((ROOT / "data" / "product_overrides.json").read_text(encoding="utf-8"))
        ov_items = overrides.get("items") or {}
        ov_checked = overrides.get("_checkedAt") or ""
    except Exception:
        ov_items, ov_checked = {}, ""
    for p in products:
        patch = ov_items.get(p["id"]) or {}
        for key, value in patch.items():
            if key in ("note",):
                continue
            if value is not None:
                p[key] = value
        if patch:
            p["statsSource"] = p.get("statsSource") or "aliexpress-pdp"
            # 제품별 확인일(priceCheckedAt)이 있으면 그 날짜를, 없으면 파일 전체 _checkedAt 을 쓴다.
            if patch.get("priceCheckedAt"):
                p["priceCheckedAt"] = patch["priceCheckedAt"]
            elif ov_checked:
                p["priceCheckedAt"] = ov_checked

    # 판매 불가(UNAVAILABLE — tools/price_level.py 단일 소스) 상태를 홈 카드 배지용으로 함께 내보낸다.
    try:
        import price_level as _pl  # noqa: E402
        for p in products:
            _info = _pl.unavailable_info(p["n"])
            if _info:
                p["unavailable"] = {
                    "status": _info["status"],
                    "date": _info["date"],
                    "badge": _pl.unavailable_badge(p["n"]),
                }
    except Exception as _e:  # pragma: no cover
        print("unavailable 배지 생략:", _e)

    OUT_PRODUCTS.parent.mkdir(parents=True, exist_ok=True)
    OUT_PRODUCTS.write_text(
        json.dumps({
            "generatedAt": __import__("datetime").date.today().isoformat(),
            "usdKrw": round(USD_KRW, 2),
            "rateNote": RATE_NOTE,
            "priceChecked": meta.get("priceChecked", ""),
            "meta": {
                "priceChecked": meta.get("priceChecked", ""),
                "priceCheckedNote": meta.get("priceCheckedNote", ""),
                "affiliateDisclosure": meta.get("affiliateDisclosure", ""),
                "verifiedInUse": verified,
                "productCount": len(products),
            },
            "categories": [{"id": c[0], "label": c[1], "color": c[2]} for c in CATEGORIES],
            "products": products,
        }, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    counts = {}
    for p in products:
        counts[p["cat"]] = counts.get(p["cat"], 0) + 1
    print(f"제품 {len(products)}개 → {OUT_PRODUCTS.relative_to(WORKSPACE)}")
    print(f"이미지 {with_img}개 / 아이콘 대체 {len(products) - with_img}개")
    for cid, label in CAT_LABEL.items():
        if cid != "all":
            print(f"  {label:<12} {counts.get(cid, 0):>3}")
    if missing:
        print("구매 링크 없음:", missing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

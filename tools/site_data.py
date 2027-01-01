#!/usr/bin/env python3
"""사이트의 단일 데이터 소스(SSOT) 접근 계층.

모든 페이지 빌더는 상품명·상품번호·가격·카테고리·이미지·알리 링크·총 제품 수를
여기서만 읽는다. 새 제품·가격을 코드에 직접 쓰지 않는다.

    data/products.json         제품 402개 (tools/build_products.py 생성) — 유일한 제품 원본
    data/temu_matches.json     알리 제품 id → 테무 매칭 상품(가격·제휴링크·평점·매칭 유형)
    data/site_meta.json        가격 확인일·제휴 고지·GA ID·IndexNow 키·동의 문구
    data/product_details.json  /p/{n}/ 확장 영역(추천 대상·장단점·옵션·확인사항) + 직접 사용 확인 목록
    data/videos.json           제품번호 → 공개된 유튜브 쇼츠
    data/codes.json            할인코드
    data/qna.json              공개 Q&A
"""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def load_json(name: str, default=None):
    path = DATA / name
    if not path.exists():
        if default is None:
            raise FileNotFoundError(f"data 파일이 없습니다: {path}")
        return default
    return json.loads(path.read_text(encoding="utf-8"))


PRODUCTS_RAW = load_json("products.json")
PRODUCTS: list[dict] = PRODUCTS_RAW["products"]
CATEGORIES: list[dict] = PRODUCTS_RAW.get("categories", [])
CATS: dict[str, str] = {c["id"]: c["label"] for c in CATEGORIES if c.get("id") != "all"}
CODES_DATA = load_json("codes.json", {"codes": []})
CODES: list[dict] = CODES_DATA.get("codes", [])
QNA_DATA = load_json("qna.json", {"items": []})
QNA_ITEMS: list[dict] = QNA_DATA.get("items", [])
META: dict = load_json("site_meta.json", {})
DETAILS: dict = load_json("product_details.json", {"items": {}, "verifiedInUse": []})
VIDEOS: dict = load_json("videos.json", {"videos": {}}).get("videos", {})
PRODUCT_NOTES_RAW: dict = load_json("product_notes.json", {"updated": "", "items": {}})
PRODUCT_NOTES: dict = PRODUCT_NOTES_RAW.get("items", {}) or {}
PRODUCT_NOTES_UPDATED: str = PRODUCT_NOTES_RAW.get("updated", "")
PRICE_HISTORY_RAW: dict = load_json("price_history.json", {"updated": "", "history": {}})
PRICE_HISTORY: dict = PRICE_HISTORY_RAW.get("history", {}) or {}
PRICE_HISTORY_UPDATED: str = PRICE_HISTORY_RAW.get("updated", "")
# 알리 vs 테무 2열 비교 카드 데이터 — data/temu_matches.json 이 유일한 테무 원본
TEMU_RAW: dict = load_json("temu_matches.json", {"items": []})
TEMU_ITEMS: list[dict] = TEMU_RAW.get("items", []) or []
TEMU_BY_ID: dict[int, dict] = {int(x["id"]): x for x in TEMU_ITEMS if x.get("id") is not None}
TEMU_CHECKED: str = TEMU_RAW.get("checkedAt", "")
TEMU_FREE_SHIPPING: int = int(TEMU_RAW.get("freeShippingKrw") or 0)

COUNT = len(PRODUCTS)
BY_N: dict[int, dict] = {p["n"]: p for p in PRODUCTS}
BY_ID: dict[str, dict] = {p["id"]: p for p in PRODUCTS}
BY_CAT: dict[str, list[dict]] = {}
for _p in PRODUCTS:
    BY_CAT.setdefault(_p["cat"], []).append(_p)

SITE = META.get("site", "https://jikguguide.com")
GA_ID = META.get("gaId", "G-YHLMG7GFSZ")
PRICE_CHECKED = META.get("priceChecked", "")
PRICE_NOTE = META.get("priceCheckedNote", "")
AFFILIATE_DISCLOSURE = META.get(
    "affiliateDisclosure", "알리익스프레스 및 테무(Temu) 어필리에이트 활동으로 일정액의 수수료를 제공받을 수 있습니다."
)
CONSENT = META.get("consent", {})

# 카테고리 공통 안내 — 상세 데이터가 없는 제품도 빈 화면 대신 '카테고리 기준 안내'를 보여 준다.
CAT_AUDIENCE = {
    "mini-pc": "본체 없이 데스크를 쓰거나 침대·소파에서 화면을 보고 싶은 분",
    "tech": "노트북·데스크 주변기기를 하나씩 갖추려는 분",
    "power": "충전기·보조배터리·케이블을 하나로 정리하려는 분",
    "living": "방 분위기와 생활 편의를 함께 챙기려는 분",
    "av": "영상 촬영·녹음 장비를 가볍게 시작하는 분",
    "outdoor": "차박·캠핑 장비를 알리에서 맞추는 분",
    "car": "차량용 전원·거치·녹화 장비를 찾는 분",
}
CAT_CHECKS = {
    "mini-pc": [
        "메모리·저장공간 옵션(8GB/256GB 등)에 따라 결제 금액이 크게 달라집니다",
        "윈도우 포함 여부와 정품 인증 방식을 옵션 설명에서 확인하세요",
        "어댑터 220V 지원과 플러그 형태를 확인하세요",
    ],
    "tech": [
        "연결하려는 기기의 포트 규격(USB-C 세대·DP Alt Mode 등)과 맞는지 확인하세요",
        "케이블이 포함인지 별도 구매인지 확인하세요",
        "노트북 충전까지 겸하는 제품은 PD 출력(W)을 확인하세요",
    ],
    "power": [
        "충전하려는 기기의 최대 입력(W)과 PD 규격을 확인하세요",
        "보조배터리는 기내 반입 기준(100Wh 이하 등)을 확인하세요",
        "플러그·케이블 포함 여부를 옵션에서 확인하세요",
    ],
    "living": [
        "220V 지원 여부와 어댑터 형태를 확인하세요",
        "조명 제품은 밝기·색온도·타이머 기능 지원 여부를 확인하세요",
        "설치 방식(부착·거치)과 크기를 실측해 보세요",
    ],
    "av": [
        "촬영 기기와의 마운트·나사 규격 호환을 확인하세요",
        "마이크·조명은 전원 방식(배터리·USB)을 확인하세요",
        "앱 연동이 필요한 제품은 한국어 지원 여부를 확인하세요",
    ],
    "outdoor": [
        "배터리 용량과 충전 방식(태양광·USB-C)을 확인하세요",
        "보조배터리·랜턴은 기내 반입 기준을 확인하세요",
        "방수·방진 등급(IP) 표기를 확인하세요",
    ],
    "car": [
        "차량 전원(12V/24V) 규격과 퓨즈 용량을 확인하세요",
        "거치 방식(흡착·클립)이 내 차 실내와 맞는지 확인하세요",
        "블랙박스·디스플레이는 한국어 지원과 녹화 규격을 확인하세요",
    ],
}
# 카메라·오디오(av) 카테고리는 이어폰·헤드폰·스피커 같은 오디오 제품과 카메라·조명·마이크가 섞여 있다.
# 오디오 제품에 "촬영 기기 마운트·나사 규격" 같은 카메라용 안내가 붙지 않도록 제품명으로 나눈다(2027-01-01).
AV_AUDIO_KEYS = ("이어폰", "헤드폰", "헤드셋", "이어버드", "이어클립", "이어 클립", "스피커", "사운드바",
                 "서브우퍼", "앰프", "넥밴드", "마이크", "오픈이어", "오픈핏")
AV_AUDIO_CHECKS = [
    "블루투스 버전·코덱(SBC·AAC·LDAC 등)과 멀티포인트 지원 여부를 확인하세요",
    "ANC·ENC 표기는 수치(dB)와 ANC 켬/끔 기준 재생 시간을 함께 확인하세요",
    "스피커·앰프는 입력(3.5mm·USB·광·블루투스)과 전원 어댑터(220V·플러그 형태)를 확인하세요",
]


def cat_checks_for(p: dict) -> list[str]:
    """제품 카테고리에 맞는 일반 확인사항 — av 중 오디오 제품은 카메라용 문구를 쓰지 않는다."""
    cat = p.get("cat", "")
    if cat == "av":
        nm = f"{p.get('name') or ''} {p.get('nameEn') or ''}"
        if any(k in nm for k in AV_AUDIO_KEYS):
            return AV_AUDIO_CHECKS
    return CAT_CHECKS.get(cat, [])


CAT_DEFAULT_CHECKS = [
    "가격 확인일 이후 옵션·세일·환율에 따라 결제 금액이 달라질 수 있습니다",
    "관부가세 면세 한도($150, 미국발 $200)를 넘으면 세금이 붙습니다 — 계산기로 확인하세요",
    "배송 기간과 반품 조건은 결제 화면의 안내를 따릅니다",
]


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def krw_text(p: dict) -> str:
    """카드·표에 쓰는 참고가 표기."""
    if p.get("krw"):
        return f"약 {p['krw']:,}원"
    return p.get("sale") or "가격 확인"


def sale_usd(sale: str) -> str:
    """'$79' / '$1,299' → '79' / '1299'"""
    digits = "".join(ch for ch in str(sale or "") if ch.isdigit() or ch == ".")
    return digits.rstrip(".")


def price_note_html(prefix: str = "가격 확인일", cls: str = "price-checked", day: str = "") -> str:
    """모든 가격 표기 옆/아래에 붙는 가격 확인일 한 줄. day 를 주면 그 제품의 개별 확인일을 쓴다."""
    checked = day or PRICE_CHECKED
    if not checked:
        return ""
    return (
        f'<p class="{cls}" title="{esc(PRICE_NOTE)}">'
        f'{esc(prefix)}: <time datetime="{esc(checked)}">{esc(checked)}</time>'
        f" · 알리 판매 페이지 기준</p>"
    )


def detail_for(p: dict) -> dict:
    """상세 확장 데이터 + 자동 채움. 없는 키는 products.json·카테고리 안내로 구성한다."""
    raw = (DETAILS.get("items") or {}).get(str(p.get("id")), {}) or {}
    cat = p.get("cat", "")
    cat_label = CATS.get(cat, "직구 제품")
    feature = (p.get("feature") or "").strip()
    audience_default = (
        f"{cat_label} 제품을 처음 고르는 분 — {CAT_AUDIENCE.get(cat, '용도에 맞는 제품을 찾는 분')}"
    )
    reason_default = feature or f"{cat_label} 카테고리에 등록된 제품입니다."
    pros_default: list[str] = []
    if p.get("krw"):
        pros_default.append(f"참고가 {p['krw']:,}원대 — {cat_label} 안에서 비교 가능한 가격")
    for sentence in [s.strip() for s in (feature or "").replace("예요.", "|").replace("해요.", "|").split("|")]:
        if sentence:
            pros_default.append(sentence.rstrip("."))
    if p.get("rating"):
        pros_default.append(f"알리 구매자 평점 {float(p['rating']):.1f} (실제 집계)")
    checks = list(raw.get("checks") or [])
    # 상세 데이터를 직접 채운 제품은 카테고리 일반 안내를 덧붙이지 않는다(중복·오해 방지)
    extra = CAT_DEFAULT_CHECKS if checks else cat_checks_for(p) + CAT_DEFAULT_CHECKS
    for c in extra:
        if c not in checks:
            checks.append(c)
    return {
        "audience": raw.get("audience") or audience_default,
        "reason": raw.get("reason") or reason_default,
        "pros": raw.get("pros") or pros_default,
        "cons": raw.get("cons") or [],
        "options": raw.get("options") or [],
        "checks": checks,
        "verified_in_use": bool(raw.get("verifiedInUse")) or str(p.get("id")) in set(
            str(x) for x in (DETAILS.get("verifiedInUse") or [])
        ),
        "filled": bool(raw),
    }


def verification_badge(p: dict) -> str:
    """검증 배지 — 직접 사용 확인 / 사양·영상 확인(기본)."""
    if detail_for(p)["verified_in_use"]:
        return (
            '<span class="vbadge vbadge--used" title="직구가이드가 직접 사용해 확인한 제품입니다">'
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5" fill="none" stroke="currentColor" '
            'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>직접 사용 확인</span>'
        )
    return (
        '<span class="vbadge vbadge--spec" title="제품 사양과 공개된 영상으로 확인한 정보입니다">'
        '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" '
        'stroke-width="2"/><path d="M12 8v.01M11 11h1v5h1" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round"/></svg>사양·영상 확인</span>'
    )


def buyer_notes(p: dict, limit: int | None = None) -> list[dict]:
    """구매 전 주의 배지 — data/product_notes.json 의 실측 확인 항목."""
    items = PRODUCT_NOTES.get(str(p.get("id")), []) or []
    items = sorted(items, key=lambda n: n.get("priority", 9))
    return items[:limit] if limit else items


def price_points(p: dict) -> list[dict]:
    """실측 가격 히스토리 — data/price_history.json 의 날짜별 실측가(오래된 순)."""
    pts = PRICE_HISTORY.get(str(p.get("id")), []) or []
    return sorted([x for x in pts if x.get("date") and x.get("krw")], key=lambda x: x["date"])


def temu_for(p: dict) -> dict | None:
    """알리 제품 p 의 테무 매칭 항목(가격·제휴링크가 있는 것만) — data/temu_matches.json."""
    n = p.get("n")
    if n is None:
        return None
    item = TEMU_BY_ID.get(int(n))
    if not item or not item.get("temuAffiliateUrl") or not item.get("temuPriceKrw"):
        return None
    return item


def videos_for(p: dict) -> list[dict]:
    pid = str(p.get("id"))
    raw = (DETAILS.get("items") or {}).get(pid, {}) or {}
    items = list(raw.get("videos") or []) + list(VIDEOS.get(pid) or [])
    seen, out = set(), []
    for v in items:
        url = (v or {}).get("url")
        if not url or url in seen:
            continue
        seen.add(url)
        out.append(v)
    return out


def compare_for(p: dict, k: int = 4) -> list[dict]:
    """비교 상품 — 상세 데이터에 지정된 번호 우선, 나머지는 같은 카테고리에서 채운다."""
    pid = str(p.get("id"))
    raw = (DETAILS.get("items") or {}).get(pid, {}) or {}
    out: list[dict] = []
    seen = {p["n"]}
    for n in raw.get("compare") or []:
        cand = BY_N.get(int(n))
        if cand and cand["n"] not in seen:
            seen.add(cand["n"])
            out.append(cand)
    for cand in BY_CAT.get(p.get("cat", ""), []):
        if len(out) >= k:
            break
        if cand["n"] in seen:
            continue
        seen.add(cand["n"])
        out.append(cand)
    return out[:k]


def count_text() -> str:
    return f"{COUNT}개"

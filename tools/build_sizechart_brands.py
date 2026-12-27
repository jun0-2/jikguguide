#!/usr/bin/env python3
"""브랜드별 사이즈표 SEO 랜딩 페이지 42개 생성 + /sizechart/ 허브 카드에 썸네일·상세 링크 반영.

    python3 tools/build_sizechart_brands.py              # 42개 페이지 생성 + 허브 갱신
    python3 tools/build_sizechart_brands.py --pages      # 페이지만
    python3 tools/build_sizechart_brands.py --hub        # 허브만

- 데이터 원본: work/sizechart-brands-20261225/brands_data.json
  (ChatGPT '해외직구 의류 사이즈 정리' 원문에서 추출한 공식 표만 사용 — 없는 수치는 만들지 않는다)
- 실사 이미지: site/assets/sizechart/{slug}.webp (800x533, Wikimedia Commons 공개 실사)
  출처·라이선스: work/sizechart-pages-20261225/image_credits.json
- 결과물: site/sizechart/{slug}/index.html 42개 + site/sizechart/index.html 카드 갱신
- 이 스크립트가 만드는 파일은 build_pages.py · build_tools.py · build_content.py 가 덮어쓰지 않는다.
  (styles.css 의 ?v= 해시는 build_content.py 가 전 페이지에 일괄 반영)
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                       # site/
WS = ROOT.parent                         # workspace
DATA_PATH = WS / "work" / "sizechart-brands-20261225" / "brands_data.json"
IMG_DIR = ROOT / "assets" / "sizechart"
HUB = ROOT / "sizechart" / "index.html"
WORK_BRANDS_SECTION = WS / "work" / "sizechart-brands-20261225" / "brands_section.html"
META = json.loads((ROOT / "data" / "site_meta.json").read_text(encoding="utf-8"))
SITE = META.get("site", "https://jikguguide.com").rstrip("/")
GA_ID = META.get("gaId", "G-YHLMG7GFSZ")
TODAY = "2026-12-25"
ADSENSE = "ca-pub-3271996001342132"
CREDITS: dict[str, dict] = {}
ARTIST_FIX = {"calvin-klein": "David Long"}

SIZE_CODES = {"XXS", "XS", "S", "M", "L", "XL", "XXL", "2XL", "3XL"}

NAV_ITEMS = [
    ("calculator", "관부가세 계산기"),
    ("tracking", "통관·배송조회"),
    ("sizechart", "사이즈표"),
    ("salecalendar", "세일 달력"),
    ("charger-match", "충전기 조합"),
    ("guide", "가이드"),
    ("qna", "Q&amp;A"),
    ("brands", "브랜드관"),
    ("curations", "비교표"),
    ("magazine", "매거진"),
]

MALE_REFS = [(90, "90 (XS)"), (95, "95 (S)"), (100, "100 (M)"), (105, "105 (L)"), (110, "110 (XL)"), (115, "115 (XXL)")]
FEMALE_REFS = [(90, "90 (XS)"), (95, "95 (S)"), (100, "100 (M)"), (105, "105 (L)"), (110, "110 (XL)")]


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def has_batchim(word: str) -> bool:
    w = word.strip()
    if not w:
        return False
    ch = w[-1]
    if "가" <= ch <= "힣":
        return (ord(ch) - 0xAC00) % 28 != 0
    return False


def josa(word: str, after_vowel: str, after_consonant: str) -> str:
    """받침 유무에 따라 조사를 고른다 (예: 폴로 랄프로렌은 / 나이키는)."""
    return after_consonant if has_batchim(word) else after_vowel


def load_credits() -> None:
    p = WS / "work" / "sizechart-pages-20261225" / "image_credits.json"
    if p.exists():
        for m in json.loads(p.read_text(encoding="utf-8")):
            CREDITS[m["slug"]] = m


# ---------------------------------------------------------------- 수치 파싱 helpers
RANGE_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*[~〜\-–]\s*(\d+(?:\.\d+)?)$")
SINGLE_RE = re.compile(r"^(\d+(?:\.\d+)?)$")


def parse_range(s: str):
    s = (s or "").strip().replace("cm", "").strip()
    if not s or s in ("—", "-", "–", ""):
        return None
    m = RANGE_RE.match(s)
    if m:
        return float(m.group(1)), float(m.group(2))
    m = SINGLE_RE.match(s)
    if m:
        v = float(m.group(1))
        return v, v
    return None


def fmt_n(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else str(v)


def fmt_range(lo: float, hi: float) -> str:
    return fmt_n(lo) if lo == hi else f"{fmt_n(lo)}~{fmt_n(hi)}"


def has_digit(s: str) -> bool:
    return bool(re.search(r"\d", s or ""))


def table_kind(t: dict) -> str:
    """body(권장 신체 치수) / product(제품 실측) / convert(표기 환산) / guide(라인 체크)."""
    title = t.get("title", "")
    sub = t.get("sub", "") or ""
    headers = t.get("headers", [])
    txt = f"{title} {sub} " + " ".join(headers)
    if any(k in txt for k in ("단면", "총장", "어깨너비", "화장")) or "실측" in f"{title} {sub}":
        return "product"
    if any(k in txt for k in ("권장", "가슴둘레", "허리둘레", "엉덩이둘레")):
        return "body"
    if any(has_digit(c) for row in t.get("rows", []) for c in row):
        return "convert"
    return "guide"


BADGE = {
    "body": "권장 신체 치수",
    "product": "제품 실측(단면)",
    "convert": "표기 환산",
    "guide": "라인별 체크",
}


def gender_of(title: str) -> str | None:
    m = "남성" in title
    f = "여성" in title
    if m and not f:
        return "male"
    if f and not m:
        return "female"
    return None


# ---------------------------------------------------------------- 표에서 M 사이즈 추출
def m_rows(t: dict) -> list[str]:
    headers = t.get("headers", [])
    rows = t.get("rows", [])
    out: list[str] = []
    if "M" in headers:
        i = headers.index("M")
        for row in rows:
            if i < len(row) and parse_range(row[i].replace("cm", "")) is not None:
                out.append(f"{row[0]} M: {row[i]}")
        return out
    for row in rows:
        cells = [c.strip() for c in row]
        if "M" not in cells:
            continue
        mi = cells.index("M")
        if mi == 0:
            pairs = [f"{headers[j]} {cells[j]}" for j in range(1, len(headers))
                     if j < len(cells) and cells[j] and cells[j] not in ("—", "-")]
            if pairs:
                out.append("M — " + " · ".join(pairs))
        else:
            pairs = [f"{headers[j]} {cells[j]}" for j in range(1, len(headers))
                     if j != mi and j < len(cells) and cells[j] and cells[j] not in ("—", "-")]
            out.append(f"{cells[0]}({headers[mi]} M) — " + " · ".join(pairs))
    return out


def m_chest_value(t: dict):
    """(이전 호환용) 표에서 가슴둘레 값을 뽑는다 — 아래 m_chest_for 로 대체."""
    return None


def m_chest_for(b: dict, gender: str):
    """브랜드 표에서 {gender} M 사이즈의 가슴둘레 값을 찾는다 → (value, title) 또는 None."""
    for t in b["tables"]:
        if table_kind(t) != "body":
            continue
        title = t["title"]
        if gender == "male" and ("여성" in title and "남성" not in title):
            continue
        if gender == "female" and ("남성" in title and "여성" not in title):
            continue
        headers = t.get("headers", [])
        rows = t.get("rows", [])
        if "M" in headers:
            i = headers.index("M")
            for row in rows:
                if i >= len(row):
                    continue
                r0 = row[0].strip()
                if r0.startswith("남성") or r0.startswith("여성"):
                    rg = "male" if r0.startswith("남성") else "female"
                    if rg == gender and parse_range(row[i]) is not None:
                        return row[i].strip(), title
                    continue
                if "가슴" in r0 and parse_range(row[i]) is not None:
                    g = gender_of(title)
                    if g is None or g == gender:
                        return row[i].strip(), title
        ci = next((j for j, h in enumerate(headers) if "가슴둘레" in h), None)
        if ci is not None:
            for row in rows:
                if ci >= len(row):
                    continue
                cells = [c.strip() for c in row]
                if "M" in cells and parse_range(row[ci]) is not None:
                    return row[ci].strip(), title
    return None


def male_m_chest(b: dict):
    return m_chest_for(b, "male")


def female_m_chest(b: dict):
    return m_chest_for(b, "female")


# ---------------------------------------------------------------- 한국 가슴둘레 → 추천 사이즈
def chest_maps(b: dict) -> list[dict]:
    """권장 가슴둘레 표에서 {gender, variant, ranges, title} 목록을 만든다.

    - 가로형: 헤더에 사이즈(XS~XXL)가 열로 있고, 행이 '권장 가슴둘레' 또는 '남성/여성'.
    - 세로형: 행이 사이즈이고 '가슴둘레'(또는 '글로벌 가슴둘레'·'아시아 가슴둘레') 열이 있음.
    """
    out: list[dict] = []
    for t in b["tables"]:
        if table_kind(t) != "body":
            continue
        headers = t.get("headers", [])
        rows = t.get("rows", [])
        title = t["title"]
        chest_cols = [i for i, h in enumerate(headers) if "가슴둘레" in h]
        if any(h in headers[1:] for h in SIZE_CODES):
            for row in rows:
                r0 = row[0].strip()
                is_gender_row = r0.startswith("남성") or r0.startswith("여성")
                if not (is_gender_row or "가슴" in r0):
                    continue
                rg = []
                for i, h in enumerate(headers):
                    if i == 0:
                        continue
                    rr = parse_range(row[i]) if i < len(row) else None
                    if rr:
                        rg.append((h, rr[0], rr[1]))
                if not rg:
                    continue
                g = ("male" if r0.startswith("남성") else "female") if is_gender_row else gender_of(title)
                out.append({"gender": g, "variant": "", "ranges": rg, "title": title})
        elif chest_cols:
            g = gender_of(title)
            for ci in chest_cols:
                variant = headers[ci].replace("가슴둘레", "").strip()
                rg = []
                for row in rows:
                    rr = parse_range(row[ci]) if ci < len(row) else None
                    if not rr:
                        continue
                    lab = row[0].strip()
                    if "국제 사이즈" in headers:
                        si = headers.index("국제 사이즈")
                        if si < len(row) and row[si].strip():
                            lab = f"{row[si].strip()}({lab})"
                    rg.append((lab, rr[0], rr[1]))
                if rg:
                    out.append({"gender": g, "variant": variant, "ranges": rg, "title": title})
    return out


def map_korean(ranges: list, refs: list) -> list[tuple]:
    rows = []
    for cm, label in refs:
        hit = None
        for size, lo, hi in ranges:
            if lo <= cm <= hi:
                hit = (size, lo, hi, True)
                break
        if hit is None:
            b = min(ranges, key=lambda x: min(abs(x[1] - cm), abs(x[2] - cm)))
            hit = (b[0], b[1], b[2], False)
        rows.append((label, hit[0], hit[1], hit[2], hit[3]))
    return rows


def boundary_notes(ranges: list) -> list[str]:
    notes = []
    for (s1, lo1, hi1), (s2, lo2, hi2) in zip(ranges, ranges[1:]):
        if abs(lo2 - hi1) < 1e-6:
            notes.append(f"{s1} 최대 {fmt_n(hi1)}cm와 {s2} 최소 {fmt_n(lo2)}cm가 {fmt_n(hi1)}cm에서 맞닿습니다 — "
                         f"경계값은 평소 핏 선호로 고르세요.")
        elif lo2 < hi1:
            notes.append(f"{s1}({fmt_range(lo1, hi1)}cm)와 {s2}({fmt_range(lo2, hi2)}cm)는 "
                         f"{fmt_n(lo2)}~{fmt_n(hi1)}cm 구간이 겹칩니다 — 평소 핏 선호로 고르세요.")
        elif lo2 > hi1 + 0.05:
            gap = f"{fmt_n(hi1)}~{fmt_n(lo2)}cm"
            notes.append(f"{s1} 최대 {fmt_n(hi1)}cm와 {s2} 최소 {fmt_n(lo2)}cm 사이 {gap}는 "
                         f"공식 구간에 없는 경계값입니다 — 상품 실측표를 확인하세요.")
    return notes


# ---------------------------------------------------------------- 사이즈 체계 요약
def size_system(b: dict) -> str:
    bits: list[str] = []
    for t in b["tables"]:
        if table_kind(t) != "convert" or "환산" in t["title"]:
            continue
        g = gender_of(t["title"])
        rows = t["rows"]
        headers = t.get("headers", [])
        firsts = [r[0].strip() for r in rows if r and r[0].strip() not in ("—", "-")]
        if len(rows) >= 2 and all(re.match(r"^[\dA-Za-z~\-+]+$", f) for f in firsts) and any(has_digit(f) for f in firsts):
            bits.append(f"{g_label(g)}{rows[0][0].strip()}~{rows[-1][0].strip()} 숫자")
            continue
        for row in rows:
            vals = [v.strip() for v in row[1:] if v and v.strip() not in ("—", "-")]
            if len(vals) >= 3 and has_digit(vals[0]):
                bits.append(f"{g_label(g)}{row[0].strip()} {vals[0]} … {vals[-1]}")
                break
    kinds = {table_kind(t) for t in b["tables"]}
    if "product" in kinds:
        bits.append("제품 실측(가슴단면·총장, cm)")
    elif "body" in kinds:
        bits.append("권장 신체 치수(cm)")
        if not any("XS" in " ".join(t.get("headers", [])) or "M" in t.get("headers", []) for t in b["tables"]):
            pass
        else:
            bits.append("XS~XXL 문자 표기")
    if not bits:
        bits.append("공식 표 참고")
    return " · ".join(dict.fromkeys(bits))


def g_label(g: str | None) -> str:
    return "남성 " if g == "male" else ("여성 " if g == "female" else "")


def convert_m_lines(b: dict) -> list[str]:
    out = []
    for t in b["tables"]:
        if table_kind(t) != "convert":
            continue
        if "M" in t.get("headers", []):
            i = t["headers"].index("M")
            for row in t["rows"]:
                if i < len(row) and row[i].strip() and row[i].strip() not in ("—", "-"):
                    out.append(f"{t['title']} 기준 M = {row[0].strip()} {row[i].strip()}")
                    break
    return out


# ---------------------------------------------------------------- 이미지
def img_info(slug: str, ko: str) -> dict:
    m = CREDITS.get(slug, {})
    return {
        "src": f"/assets/sizechart/{slug}.webp",
        "alt": f"{ko} 사이즈표 가이드 대표 이미지 — {m.get('alt', ko + ' 대표 실사')}",
        "artist": ARTIST_FIX.get(slug) or (m.get("artist") or "Wikimedia Commons"),
        "license": m.get("license") or "",
        "license_url": m.get("license_url") or "",
        "page": m.get("descriptionurl") or "",
        "kind": m.get("kind") or "brand",
    }


def figure_html(b: dict, slug: str) -> str:
    info = img_info(slug, b["ko"])
    lic = esc(info["license"])
    if info["license_url"]:
        lic = f'<a href="{esc(info["license_url"])}" target="_blank" rel="noopener nofollow license">{lic}</a>'
    page = (f' · <a href="{esc(info["page"])}" target="_blank" rel="noopener nofollow">Wikimedia Commons</a>'
            if info["page"] else "")
    note = (" · 브랜드 공식 제품 사진이 아닌 같은 카테고리·무드의 공개 실사(대체 사진)"
            if info["kind"] == "category" else " · 브랜드 제품·매장 공개 실사")
    return (
        '  <figure class="szp-hero">\n'
        f'    <img src="{info["src"]}" alt="{esc(info["alt"])}" width="800" height="533" loading="eager" fetchpriority="high" decoding="async">\n'
        f'    <figcaption>사진: {esc(info["artist"])} · {lic}{page}{note}</figcaption>\n'
        '  </figure>'
    )


# ---------------------------------------------------------------- FAQ
def faq_for(b: dict, kind: str) -> list[tuple[str, str]]:
    ko, en, country, target, cat = b["ko"], b["en"], b["country"], b["target"], b["category"]
    items_first = b["items"].split(",")[0].strip()
    faqs: list[tuple[str, str]] = []

    # 1) M 사이즈 수치
    cands = []
    for t in b["tables"]:
        k = table_kind(t)
        if k not in ("body", "product", "convert"):
            continue
        lines = m_rows(t)
        if not lines:
            continue
        line = lines[0]
        pref = 0 if "가슴" in line else 1
        if k == "body":
            pref -= 2
        elif k == "product":
            pref -= 1
        pref += 0 if any(x in t["title"] for x in ("상의", "재킷", "티셔츠", "트랙재킷", "패딩")) else 1
        cands.append((pref, t, line))
    cands.sort(key=lambda x: x[0])
    picked = []
    for _, t, line in cands:
        if len(picked) >= 2:
            break
        if picked and gender_of(t["title"]) == gender_of(picked[0][0]["title"]):
            continue
        picked.append((t, line))
    if not picked:
        picked = [(t, line) for _, t, line in cands[:2]]
    parts = [f"{t['title'].split(' — ')[0].strip()} {line}" for t, line in picked]

    if not picked:
        q1 = f"{ko} 사이즈표에서 M 사이즈는 가슴둘레 몇 cm인가요?"
        a1 = f"확인된 {ko} 공식 표에는 M 사이즈 수치가 없습니다. 위의 공식 표에서 국제 표기(XS~XXL)에 해당하는 {country} 숫자를 확인하세요."
    elif kind == "convert":
        q1 = f"{ko} 사이즈표에서 M은 몇 호(숫자)인가요?"
        a1 = ("공식 표기 기준 " + " / ".join(parts) + "입니다. "
              "확인된 공식 표에는 신체 가슴둘레 수치가 없으므로 상품 실측표(가슴단면×2)를 함께 확인하세요.")
    elif kind == "product":
        q1 = f"{ko} 사이즈표에서 M 사이즈 실측은 몇 cm인가요?"
        a1 = ("공식 제품 실측 기준 " + " / ".join(parts) + "입니다. "
              "신체 둘레가 아니라 완성된 옷의 실측이므로 가슴단면을 2배로 해서 내 가슴둘레와 비교하세요.")
    else:
        q1 = f"{ko} 사이즈표에서 M 사이즈는 가슴둘레 몇 cm인가요?"
        body_picked = any(table_kind(t) == "body" for t, _ in picked)
        conv_picked = any(table_kind(t) == "convert" for t, _ in picked)
        closing = []
        if body_picked:
            closing.append("cm 값은 브랜드가 안내한 권장 신체 치수 기준입니다.")
        if conv_picked:
            closing.append("숫자·문자 표기는 브랜드 표기 기준입니다.")
        a1 = "공식 표 기준 " + " / ".join(parts) + "입니다. " + " ".join(closing)
    faqs.append((q1, a1))

    # 2) 판매 지역 기준
    regions = []
    for t in b["tables"]:
        for m in re.finditer(r"\(([^)]+)\)", t["title"]):
            inner = m.group(1).strip()
            if any(k in inner for k in ("미국", "영국", "캐나다", "유럽", "일본", "호주", "EU", "US", "IT", "FR")) and inner not in regions:
                regions.append(inner)
    q2 = f"{ko} 사이즈표는 어느 나라 판매 기준인가요?"
    a2 = f"{ko}{josa(ko, '는', '은')} {country} {cat} 브랜드입니다."
    if regions:
        a2 += f" 이 페이지에서 확인된 공식 표의 지역 표기는 {' · '.join(regions)}입니다."
    a2 += " 같은 표기라도 판매 지역(미국·유럽·아시아·일본)에 따라 권장 치수가 다를 수 있으니 상품 페이지의 판매 지역 표기와 실측표를 함께 확인하세요."
    faqs.append((q2, a2))

    # 3) 핏·라인 선택
    q3 = f"{ko} {items_first} 사이즈는 어떻게 고르나요?"
    a3 = b["tip"].strip()
    prio = (b.get("priority") or "").strip()
    if prio:
        a3 += f" 먼저 확인할 포인트는 '{prio}'입니다."
    if b.get("cautions"):
        a3 += " 주의: " + " ".join(c.strip() for c in b["cautions"])
    faqs.append((q3, a3))

    # 4) 실측·관부가세
    q4 = f"{ko} 해외직구 전 실측표와 관부가세는 무엇을 확인해야 하나요?"
    if kind == "product":
        kind_desc = "신체 치수가 아닌 제품 실측(가슴단면·총장) 기준입니다"
    elif kind == "body":
        kind_desc = "브랜드 공식 권장 신체 치수 기준입니다"
    else:
        kind_desc = "가슴둘레 수치 없이 숫자 표기 환산 기준입니다"
    a4 = (f"{ko} {items_first} 등은 상품 상세의 실측(가슴단면·총장·어깨너비)을 위 공식 표와 비교해야 합니다. "
          f"이 페이지의 {ko} 표는 {kind_desc}. 직구는 반품·교환 비용과 기한을 먼저 확인하고, "
          "관부가세는 $150 이하(미국발 $200 이하) 목록통관 면세 한도 안이면 붙지 않으며 같은 날 같은 판매자 주문은 합산과세될 수 있습니다. 관부가세 계산기로 예상 세액을 확인하세요.")
    faqs.append((q4, a4))
    return faqs


# ---------------------------------------------------------------- 유사 브랜드
def nearby_brands(b: dict, brands: list[dict], limit: int = 5) -> list[dict]:
    others = [x for x in brands if x["id"] != b["id"]]
    same = [x for x in others if x["category"] == b["category"]]
    others_sorted = sorted(
        [x for x in others if x not in same],
        key=lambda x: (0 if x["country"] == b["country"] else 1,
                       0 if x["target"] == b["target"] else 1),
    )
    out = same + others_sorted
    return out[:limit]


def compare_rows(b: dict, brands: list[dict], limit: int = 6) -> list[tuple[dict, str]]:
    rows = []
    for x in brands:
        if x["category"] != b["category"]:
            continue
        mc = male_m_chest(x)
        if mc:
            rows.append((x, mc[0]))
    if len(rows) < 3:
        for x in brands:
            if x["category"] == b["category"] or any(r[0]["id"] == x["id"] for r in rows):
                continue
            mc = male_m_chest(x)
            if mc:
                rows.append((x, mc[0]))
            if len(rows) >= limit:
                break
    return rows[:limit]


# ---------------------------------------------------------------- 페이지 빌드
def page_title(b: dict) -> str:
    ko = b["ko"]
    has_m = any("남성" in t["title"] for t in b["tables"])
    has_f = any("여성" in t["title"] for t in b["tables"])
    if has_m and has_f:
        mid = "남성·여성·핏별"
    elif has_f and not has_m:
        mid = "여성 사이즈·핏"
    elif has_m and not has_f:
        mid = "남성 사이즈·핏"
    else:
        mid = "핏·표기 환산"
    t = f"{ko} 사이즈표 총정리 ({mid}) | 직구가이드"
    assert len(t) <= 60, (len(t), t)
    return t


def meta_desc(b: dict) -> str:
    ko = b["ko"]
    bits = []
    mm = male_m_chest(b)
    fm = female_m_chest(b)
    if mm:
        bits.append(f"남성 M 가슴 {mm[0]}")
    if fm:
        bits.append(f"여성 M 가슴 {fm[0]}")
    if not bits:
        cml = convert_m_lines(b)
        if cml:
            bits.append(cml[0].split(" 기준 ")[-1])
        else:
            bits.append(b.get("priority") or b["category"])
    head = f"{ko}({b['country']}) 공식 사이즈표 — " + ", ".join(bits)
    tail = ". 핏·라인별 차이와 실측·관부가세 직구 팁까지 정리."
    d = head + tail
    if len(d) > 160:
        d = d[:158] + "…"
    assert len(d) <= 160, (len(d), d)
    return d


def doc_nav_html(b: dict) -> str:
    links = []
    for slug, label in NAV_ITEMS:
        if slug == "sizechart":
            links.append(f'      <a class="doc-link is-active" href="../../sizechart/" aria-current="page">{label}</a>')
        else:
            links.append(f'      <a class="doc-link" href="../../{slug}/">{label}</a>')
    links.append('      <a class="doc-link" href="../../">제품 382개</a>')
    return (
        '<header class="doc-nav">\n  <div class="wrap doc-nav-in">\n'
        f'    <a class="doc-brand" href="../../"><img src="../../assets/logo.png" alt="직구가이드 로고 — {esc(b["ko"])} 사이즈표" width="28" height="28">직구가이드</a>\n'
        '    <nav class="doc-links" aria-label="직구 도구">\n'
        + "\n".join(links) + "\n    </nav>\n  </div>\n</header>"
    )


def table_block_html(t: dict, idx: int) -> str:
    kind = table_kind(t)
    headers = t.get("headers", [])
    rows = t.get("rows", [])
    txt = f"{t.get('title','')} {t.get('sub','') or ''} " + " ".join(headers)
    is_cm = "cm" in txt
    badges = f'<span class="szp-badges"><span class="szp-badge szp-badge--{kind}">{BADGE[kind]}</span>'
    if is_cm:
        badges += '<span class="szp-badge szp-badge--unit">cm</span>'
    badges += "</span>"
    sub = t.get("sub") or ""
    sub_html = f' <small>{esc(sub)}</small>' if sub else ""
    wide_cols = {i for i, h in enumerate(headers) if any(k in h for k in ("확인", "의미", "포인트"))}
    ths = "".join(f'<th scope="col">{esc(h)}</th>' for h in headers)
    body = []
    for row in rows:
        tds = []
        for i, c in enumerate(row):
            cls = []
            cell = c.strip()
            if i == 0 or (cell in SIZE_CODES):
                cls.append("szp-size")
            if parse_range(cell) is not None or re.search(r"^\d", cell):
                cls.append("num")
            if i in wide_cols:
                cls.append("szp-wrap")
            cl = f' class="{" ".join(cls)}"' if cls else ""
            tds.append(f"<td{cl}>{esc(c)}</td>")
        body.append("      <tr>" + "".join(tds) + "</tr>")
    return (
        f'    <div class="szp-table-block" id="table-{idx}">\n'
        f'      <h3 class="doc-h3">{esc(t.get("title",""))}{sub_html}{badges}</h3>\n'
        '      <div class="table-wrap">\n'
        '      <table class="doc-table szp-table">\n'
        f'        <thead><tr>{ths}</tr></thead>\n'
        '        <tbody>\n' + "\n".join(body) + "\n        </tbody>\n"
        '      </table>\n      </div>\n    </div>'
    )


def build_page(b: dict, brands: list[dict]) -> str:
    slug = b["id"]
    ko, en, country, target, cat = b["ko"], b["en"], b["country"], b["target"], b["category"]
    title = page_title(b)
    desc = meta_desc(b)
    url = f"{SITE}/sizechart/{slug}/"
    h1 = f"{ko} 사이즈표 총정리"
    kinds = {table_kind(t) for t in b["tables"]}
    primary_kind = "product" if "product" in kinds else ("body" if "body" in kinds else "convert")
    faqs = faq_for(b, primary_kind)
    img = img_info(slug, ko)

    # 요약 카드
    system = size_system(b)
    keym_items = []
    for t in b["tables"]:
        lines = m_rows(t)
        if not lines:
            continue
        keym_items.append(f'<li><b>{esc(t["title"])}</b> — <span class="szp-mval">{esc(lines[0])}</span></li>')
        if len(keym_items) >= 4:
            break
    if not keym_items:
        keym_items.append(f'<li><b>안내</b> — {esc(b["tip"])}</li>')

    # 표 섹션
    tables_html = "\n".join(table_block_html(t, i + 1) for i, t in enumerate(b["tables"]))

    # 체형·핏 가이드
    cmaps = chest_maps(b)
    male_map = next((c for c in cmaps if c["gender"] == "male"), None)
    female_map = next((c for c in cmaps if c["gender"] == "female"), None)
    fit_parts: list[str] = []
    fit_parts.append(f'    <h3 class="doc-h3">{ko} 핏 특성과 라인별 차이</h3>')
    fit_parts.append(f'    <p>{esc(b["tip"])}</p>')
    if (b.get("priority") or "").strip():
        fit_parts.append(f'    <p class="szp-priority"><b>먼저 확인</b> {esc(b["priority"])} — 이 브랜드는 이 부분을 기준으로 표를 구분해 봐야 합니다.</p>')
    if b.get("cautions"):
        lis = "".join(f"<li>{esc(c)}</li>" for c in b["cautions"])
        fit_parts.append(f'    <div class="note szp-note"><b>주의·체크포인트</b><ul>{lis}</ul></div>')

    chest_tables_html = []
    usable_maps = [c for c in cmaps if c["gender"] in ("male", "female")]
    if usable_maps:
        seen = set()
        for cmap in usable_maps:
            label = "남성" if cmap["gender"] == "male" else "여성"
            refs = MALE_REFS if cmap["gender"] == "male" else FEMALE_REFS
            key = (cmap["gender"], cmap["variant"])
            if key in seen:
                continue
            seen.add(key)
            var = f" — {cmap['variant']} 기준" if cmap["variant"] else ""
            rows_html = []
            for klabel, size, lo, hi, inside in map_korean(cmap["ranges"], refs):
                mark = "" if inside else " ≈"
                rows_html.append(
                    f'        <tr><td><b>{label}</b></td><td class="num">{esc(klabel)}</td>'
                    f'<td class="szp-size"><b>{esc(size)}</b>{mark}</td>'
                    f'<td class="num">{fmt_range(lo, hi)}</td></tr>'
                )
            chest_tables_html.append(
                f'    <h3 class="doc-h3">국내 가슴둘레 기준 {esc(ko)} 추천 사이즈{esc(var)}</h3>\n'
                '    <p class="doc-sub">공식 표의 권장 가슴둘레 구간에 국내 표기 가슴둘레(90~115cm · 이 사이트 사이즈 변환표의 한국 KR 표기 기준)를 대입한 참고값입니다. '
                '≈ 표시는 공식 구간에 정확히 들어가지 않아 가장 가까운 구간을 고른 값입니다.</p>\n'
                '    <div class="table-wrap"><table class="doc-table">\n'
                '      <thead><tr><th scope="col">구분</th><th scope="col">국내 가슴둘레</th><th scope="col">' + esc(ko) + ' 추천 사이즈</th><th scope="col">공식 권장 구간(cm)</th></tr></thead>\n'
                '      <tbody>\n' + "\n".join(rows_html) + "\n      </tbody>\n    </table></div>"
            )
        notes = []
        for cmap in usable_maps:
            for n in boundary_notes(cmap["ranges"]):
                if n not in notes:
                    notes.append(n)
        if notes:
            lis = "".join(f"<li>{esc(n)}</li>" for n in notes[:4])
            chest_tables_html.append(f'    <div class="note szp-note"><b>경계값 주의</b><ul>{lis}</ul></div>')
        waist_ts = [t for t in b["tables"] if table_kind(t) == "body"
                    and any("허리둘레" in h for h in t.get("headers", []))
                    and not any("가슴둘레" in h for h in t.get("headers", []))
                    and "가슴" not in t["title"]]
        if waist_ts:
            chest_tables_html.append(
                f'    <div class="note szp-note"><b>허리둘레 표 함께 보기</b> '
                f'위의 "{" · ".join(t["title"].split(" — ")[0] for t in waist_ts)}" 표는 가슴둘레가 아닌 허리·엉덩이둘레 기준입니다. '
                f'줄자로 잰 허리둘레가 들어가는 표기를 고르세요.</div>'
            )
    else:
        body_ts = [t for t in b["tables"] if table_kind(t) == "body"]
        cml = convert_m_lines(b)
        cml_html = "".join(f"<li>{esc(x)}</li>" for x in cml[:4])
        if body_ts:
            chest_tables_html.append(
                f'    <h3 class="doc-h3">허리둘레 기준으로 {esc(ko)} 사이즈 고르기</h3>\n'
                f'    <p class="doc-sub">확인된 {esc(ko)} 공식 표에는 가슴둘레 대신 허리둘레 등 신체 치수(cm)가 실려 있습니다. '
                f'위 공식 표에서 내 허리둘레가 들어가는 표기를 먼저 찾고, 경계 사이즈는 상품 실측표(가슴단면×2·허리단면)로 결정하세요.</p>'
                + (f'    <div class="note szp-note"><b>표기 대응</b><ul>{cml_html}</ul></div>' if cml_html else "")
            )
        else:
            chest_tables_html.append(
                f'    <h3 class="doc-h3">숫자 표기 환산으로 {esc(ko)} 사이즈 고르기</h3>\n'
                f'    <p class="doc-sub">확인된 {esc(ko)} 공식 표에는 신체 가슴둘레 수치가 없고 숫자 표기만 있습니다. '
                f'국제 표기(XS~XXL)에 해당하는 숫자를 먼저 찾고, 경계 사이즈는 상품 실측표(가슴단면×2)로 결정하세요.</p>'
                + (f'    <div class="note szp-note"><b>표기 대응</b><ul>{cml_html}</ul></div>' if cml_html else "")
            )

    if primary_kind == "product":
        steps = [
            f"{b['items']} 중 구매할 품목을 정하고, 위의 {ko} 제품 실측표에서 내 사이즈 줄을 찾습니다.",
            "완성된 옷의 가슴단면 실측을 2배로 해 가슴둘레와 비교하고, 총장·어깨너비·소매(화장)로 핏을 확인합니다.",
            "핏 라인(Regular·Comfort·Oversize·Relax 등)이 있으면 같은 사이즈라도 실측이 다르므로 라인별 수치를 비교합니다.",
            "상품 페이지의 실측표·소재 신축성을 확인하고, 판매 지역 표기와 반품·교환 조건을 확인한 뒤 결제합니다.",
        ]
    elif primary_kind == "body":
        steps = [
            f"{b['items']} 중 구매할 품목을 정하고, 위의 {ko} 공식 표에서 {target} 기준 표를 찾습니다.",
            "줄자로 잰 가슴둘레(또는 허리둘레)가 공식 권장 구간에 들어가는 사이즈를 고릅니다. 구간이 겹치면 평소 핏 선호로 결정합니다.",
            "상품 페이지의 실측표(가슴단면·총장·어깨너비)와 소재 신축성을 확인해 최종 사이즈를 정합니다.",
            "결제 전 판매 지역 표기, 반품·교환 조건, $150 면세 한도(미국발 $200)를 확인합니다.",
        ]
    else:
        steps = [
            f"{b['items']} 중 구매할 품목을 정하고, 위의 {ko} 표기 환산표를 찾습니다.",
            "국제 표기(XS~XXL)에 대응하는 브랜드 숫자(FR·IT·EU·US 등)를 확인합니다.",
            "상품 페이지의 실측표(가슴단면·총장·어깨너비)와 소재 신축성을 확인해 최종 사이즈를 정합니다.",
            "결제 전 판매 지역 표기, 반품·교환 조건, $150 면세 한도(미국발 $200)를 확인합니다.",
        ]
    steps_html = "".join(f"<li>{esc(s)}</li>" for s in steps)

    # 실측 체크 섹션
    n_body = sum(1 for t in b["tables"] if table_kind(t) == "body")
    n_prod = sum(1 for t in b["tables"] if table_kind(t) == "product")
    if n_prod and not n_body:
        body_note = f"이 페이지의 {ko} 표 {n_prod}개는 제품 실측(가슴단면·총장)입니다."
        prod_note = "가슴단면×2 = 가슴둘레. 같은 사이즈도 핏 라인(Regular·Comfort·Oversize·Relax 등)에 따라 단면이 다릅니다."
    elif n_body and not n_prod:
        body_note = f"이 페이지의 {ko} 표 중 {n_body}개가 권장 신체 치수(가슴둘레·허리둘레)입니다."
        prod_note = "공식 표가 신체 치수여도 실제 옷의 여유분은 제품마다 다르므로 상품 페이지의 가슴단면 실측을 함께 보세요."
    elif n_body and n_prod:
        body_note = f"이 페이지의 {ko} 표 중 {n_body}개는 권장 신체 치수, {n_prod}개는 제품 실측입니다."
        prod_note = "신체 치수 표와 제품 실측 표를 섞어 쓰지 말고, 실측은 가슴단면×2로 비교하세요."
    else:
        body_note = f"확인된 {ko} 공식 표에는 가슴둘레 수치가 없습니다(표기 환산만 확인)."
        prod_note = "숫자 표기만 있으므로 상품 페이지의 실측(가슴단면·총장)을 반드시 함께 확인하세요."
    region_note = f"{country} 기준 표입니다."
    for t in b["tables"]:
        m = re.search(r"\(([^)]+)\)", t["title"])
        if m and any(k in m.group(1) for k in ("미국", "영국", "캐나다", "유럽", "일본", "EU", "US", "IT", "FR")):
            region_note = f"확인된 표의 판매 지역: {m.group(1)} 기준."
            break

    check_html = (
        '  <section class="doc-card" id="check" aria-labelledby="szp-check-title">\n'
        '    <h2 class="doc-h2" id="szp-check-title">해외직구 실측 체크 &amp; 실패 방지 가이드</h2>\n'
        '    <p class="doc-sub">공식 표가 신체 치수든 제품 실측이든, 실제 도착한 옷의 크기는 상품 페이지 실측과 가장 가깝습니다.</p>\n'
        '    <div class="table-wrap"><table class="doc-table">\n'
        '      <thead><tr><th scope="col">구분</th><th scope="col">의미</th><th scope="col">' + esc(ko) + '에서 확인할 점</th></tr></thead>\n'
        '      <tbody>\n'
        '        <tr><td><b>권장 신체 치수</b></td><td class="szp-wrap">브랜드가 "내 몸의 가슴둘레가 이 구간이면 이 사이즈"라고 안내하는 수치</td><td class="szp-wrap">' + esc(body_note) + '</td></tr>\n'
        '        <tr><td><b>제품 실측(단면)</b></td><td class="szp-wrap">완성된 옷을 평평하게 놓고 잰 가슴단면·총장·어깨너비. 가슴단면×2 = 가슴둘레</td><td class="szp-wrap">' + esc(prod_note) + '</td></tr>\n'
        '        <tr><td><b>판매 지역</b></td><td class="szp-wrap">같은 브랜드도 미국·유럽·아시아·일본판의 권장 치수가 다름</td><td class="szp-wrap">' + esc(region_note) + '</td></tr>\n'
        '      </tbody>\n    </table></div>\n'
        '    <ul class="szp-checklist">\n'
        '      <li><b>가슴단면은 2배로</b> — 가슴단면 53cm는 가슴둘레 106cm입니다. 내 신체 가슴둘레와 같은 숫자로 착각하지 마세요.</li>\n'
        '      <li><b>여유분 고려</b> — 권장 신체 치수 그대로면 몸에 붙습니다. 아우터·니트는 안에 입을 옷 두께만큼 한 치수 여유를 두세요.</li>\n'
        '      <li><b>반품·교환</b> — 해외직구는 반품 배송비가 국내보다 큽니다. 주문 전 반품·교환 기한과 비용(무료반품 표시 여부)을 확인하세요.</li>\n'
        '      <li><b>관부가세</b> — $150 이하(미국발 $200 이하)는 목록통관 면세 한도입니다. 같은 날 같은 판매자 주문은 합산과세될 수 있으니 <a href="/calculator/">관부가세 계산기</a>로 확인하세요.</li>\n'
        '    </ul>\n'
        '  </section>'
    )

    # FAQ
    faq_html = "\n".join(
        f'      <details>\n        <summary>{esc(q)}</summary>\n        <p class="faq-a">{esc(a)}</p>\n      </details>'
        for q, a in faqs
    )

    # 내부 연결
    near = nearby_brands(b, brands)
    cmp_rows = compare_rows(b, brands)
    cmp_html = ""
    if cmp_rows:
        trs = []
        for x, val in cmp_rows:
            cur = ' class="is-hit"' if x["id"] == slug else ""
            trs.append(
                f'        <tr{cur}><td><a href="/sizechart/{x["id"]}/"><b>{esc(x["ko"])}</b></a></td>'
                f'<td class="num">{esc(val)}</td><td>{esc(x["category"])}</td></tr>'
            )
        cmp_html = (
            '    <h3 class="doc-h3">같은 ' + esc(cat) + ' 분야 남성 M 가슴둘레 비교</h3>\n'
            '    <p class="doc-sub">공식 표에 남성 M 권장 가슴둘레(cm)가 있는 브랜드만 모아 비교했습니다. 같은 M이라도 브랜드마다 수치가 다릅니다.</p>\n'
            '    <div class="table-wrap"><table class="doc-table">\n'
            '      <thead><tr><th scope="col">브랜드</th><th scope="col">M 가슴둘레(cm)</th><th scope="col">분야</th></tr></thead>\n'
            '      <tbody>\n' + "\n".join(trs) + "\n      </tbody>\n    </table></div>\n"
        )
    near_cards = []
    for x in near:
        xi = img_info(x["id"], x["ko"])
        mm = male_m_chest(x)
        fm = female_m_chest(x)
        meta_bits = []
        if mm:
            meta_bits.append(f"남성 M {mm[0]}")
        if fm:
            meta_bits.append(f"여성 M {fm[0]}")
        if not meta_bits:
            meta_bits.append(x["priority"] or f"{x['country']} · {x['target']}")
        near_cards.append(
            f'      <a class="szp-ncard" href="/sizechart/{x["id"]}/">\n'
            f'        <img src="{xi["src"]}" alt="{esc(x["ko"])} 사이즈표 가이드 썸네일" width="800" height="533" loading="lazy" decoding="async">\n'
            f'        <span><b>{esc(x["ko"])} 사이즈표</b><small>{esc(" · ".join(meta_bits))}</small></span>\n'
            f'      </a>'
        )

    nearby_html = (
        '  <section class="doc-card" id="nearby" aria-labelledby="szp-nearby-title">\n'
        f'    <h2 class="doc-h2" id="szp-nearby-title">함께 보면 좋은 {esc(cat)} 사이즈표 · 직구 도구</h2>\n'
        + cmp_html +
        '    <div class="szp-nearby">\n' + "\n".join(near_cards) + "\n    </div>\n"
        '    <p class="szp-hub-row"><a class="szp-hub-cta" href="/sizechart/">전체 42개 브랜드 사이즈표 허브로 가기 →</a></p>\n'
        '    <div class="szp-tools">\n'
        '      <a class="szp-tool" href="/calculator/"><b>관부가세 계산기</b><small>$150/$200 면세 한도와 예상 관세·부가세 계산</small></a>\n'
        '      <a class="szp-tool" href="/tracking/"><b>통관·배송 조회</b><small>운송장 번호로 유니패스·택배사 통관 단계 확인</small></a>\n'
        '      <a class="szp-tool" href="/salecalendar/"><b>알리 세일 달력</b><small>다음 세일 D-day와 진행 중 할인코드 확인</small></a>\n'
        '    </div>\n'
        '  </section>'
    )

    # JSON-LD
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": f"{url}#webpage",
                "url": url,
                "name": h1,
                "description": desc,
                "inLanguage": "ko-KR",
                "isPartOf": {"@id": f"{SITE}/#website"},
                "publisher": {"@id": f"{SITE}/#organization"},
                "breadcrumb": {"@id": f"{url}#breadcrumb"},
                "primaryImageOfPage": {
                    "@type": "ImageObject",
                    "url": f"{SITE}/assets/sizechart/{slug}.webp",
                    "width": 800,
                    "height": 533,
                },
                "dateModified": TODAY,
                "mainEntity": {"@id": f"{url}#faq"},
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{url}#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "직구가이드", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": "사이즈표", "item": f"{SITE}/sizechart/"},
                    {"@type": "ListItem", "position": 3, "name": f"{ko} 사이즈표", "item": url},
                ],
            },
            {
                "@type": "FAQPage",
                "@id": f"{url}#faq",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in faqs
                ],
            },
        ],
    }
    ld_json = json.dumps(ld, ensure_ascii=False, indent=2)

    keywords = f"{ko} 사이즈표, {ko} 사이즈, {en} 사이즈, {ko} {b['items'].split(',')[0].strip()}, 해외직구 {ko} 사이즈, {cat} 사이즈표"
    og_alt = img["alt"]
    lead = (f"{ko}({en}){josa(ko, '는', '은')} {country}의 {cat} 브랜드로, 대표 품목은 {b['items']}입니다. "
            f"공식 표 {len(b['tables'])}종을 원문 수치 그대로 정리하고, 국내 가슴둘레 기준 추천 사이즈와 직구 실측 체크포인트를 함께 담았습니다.")

    head = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="google-adsense-account" content="{ADSENSE}">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<meta name="theme-color" content="#E52528">
<meta name="keywords" content="{esc(keywords)}">
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA_ID}');
</script>
<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="{SITE}/rss.xml">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/assets/sizechart/{slug}.webp">
<meta property="og:image:type" content="image/webp">
<meta property="og:image:width" content="800">
<meta property="og:image:height" content="533">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta property="og:site_name" content="직구가이드">
<meta property="og:locale" content="ko_KR">
<meta property="article:modified_time" content="{TODAY}T09:00:00+09:00">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}/assets/sizechart/{slug}.webp">
<meta name="twitter:image:alt" content="{esc(og_alt)}">
<link rel="shortcut icon" href="/favicon.ico">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="stylesheet" href="../../styles.css">
<script type="application/ld+json">
{ld_json}
</script>
</head>"""

    body = f"""<body>
<a class="skip" href="#body">본문으로 바로가기</a>

{doc_nav_html(b)}

<main class="wrap doc-wrap szp" id="top">
  <nav class="doc-crumb" aria-label="경로">
    <a href="../../">홈</a> › <a href="../../sizechart/">사이즈표</a> › <span>{esc(ko)} 사이즈표</span>
  </nav>

  <div class="doc-head">
    <span class="doc-eyebrow"><i></i>{esc(cat)} · {esc(country)}</span>
    <h1 class="doc-title">{esc(h1)}</h1>
    <p class="doc-lead">{esc(lead)}</p>
  </div>

{figure_html(b, slug)}

  <section class="doc-card" id="body" aria-labelledby="szp-sum-title">
    <span class="doc-eyebrow"><i></i>AT A GLANCE</span>
    <h2 class="doc-h2" id="szp-sum-title">{esc(ko)} 사이즈 한눈에 보기</h2>
    <dl class="szp-facts">
      <div><dt>국가</dt><dd>{esc(country)}</dd></div>
      <div><dt>성별·대상</dt><dd>{esc(target)}</dd></div>
      <div><dt>분류</dt><dd>{esc(cat)}</dd></div>
      <div><dt>대표 품목</dt><dd>{esc(b['items'])}</dd></div>
      <div><dt>핵심 사이즈 체계</dt><dd>{esc(system)}</dd></div>
    </dl>
    <ul class="szp-keym">
      {''.join(keym_items)}
    </ul>
  </section>

  <!-- AdSense 예약 슬롯 · size-top (승인 전 숨김: .szp .ad-slot-reserve {{ display:none; height:0 }})
       승인 후: 빈 div 를 AdSense 반응형 ad-slot 코드(data-ad-client="{ADSENSE}")로 바꾸고 class 에 is-live 추가 -->
  <div class="ad-slot-reserve" data-ad-slot-name="size-top" data-ad-zone="sizechart-brand-top" aria-hidden="true"></div>

  <section class="doc-card" id="tables" aria-labelledby="szp-tables-title">
    <span class="doc-eyebrow"><i></i>OFFICIAL SIZE CHART</span>
    <h2 class="doc-h2" id="szp-tables-title">{esc(ko)} 공식 사이즈표 ({len(b['tables'])}종)</h2>
    <p class="doc-sub">배지로 <b>권장 신체 치수</b>와 <b>제품 실측(단면)</b>, <b>표기 환산</b>을 구분했습니다. 단위는 cm이며 인치로 제공된 값은 반올림했습니다. 표는 좁은 화면에서 가로로 밀어 볼 수 있습니다.</p>
{tables_html}
  </section>

  <section class="doc-card" id="fit" aria-labelledby="szp-fit-title">
    <span class="doc-eyebrow"><i></i>FIT GUIDE</span>
    <h2 class="doc-h2" id="szp-fit-title">{esc(ko)} 핏·사이즈 선택 가이드</h2>
{chr(10).join(fit_parts)}
{chr(10).join(chest_tables_html)}
    <h3 class="doc-h3">{esc(ko)} 사이즈 고르는 순서</h3>
    <ol class="szp-steps">{steps_html}</ol>
  </section>

  <!-- AdSense 예약 슬롯 · size-mid (승인 전 숨김) -->
  <div class="ad-slot-reserve" data-ad-slot-name="size-mid" data-ad-zone="sizechart-brand-mid" aria-hidden="true"></div>

{check_html}

  <section class="doc-card" id="faq" aria-labelledby="szp-faq-title">
    <span class="doc-eyebrow"><i></i>FAQ</span>
    <h2 class="doc-h2" id="szp-faq-title">{esc(ko)} 사이즈표 자주 묻는 질문</h2>
    <div class="faq">
{faq_html}
    </div>
  </section>

  <!-- AdSense 예약 슬롯 · size-bot (승인 전 숨김) -->
  <div class="ad-slot-reserve" data-ad-slot-name="size-bot" data-ad-zone="sizechart-brand-bot" aria-hidden="true"></div>

{nearby_html}

  <footer class="article-foot">
    ※ 이 사이즈표는 {esc(ko)} 공식 사이즈 안내를 정리한 <b>참고용</b> 자료입니다. 같은 사이즈라도 제품·핏·소재에 따라 차이가 있으므로 결제 전 상품 상세의 실측표를 확인하세요. 일부 링크(알리익스프레스·테무(Temu))를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다.<br>
    <a href="../../">직구가이드 홈</a> · <a href="../../sizechart/">사이즈표 전체</a> · <a href="../../calculator/">관부가세 계산기</a> · <a href="../../tracking/">통관·배송 조회</a> · <a href="../../salecalendar/">알리 세일 달력</a> · <a href="../../guide/customs-duty/">관부가세 가이드</a> · <a href="../../privacy/">개인정보 처리방침</a>
  </footer>
</main>

<div class="toast doc-toast" id="toast" role="status" aria-live="polite"></div>
<script src="../../share.js" defer></script>
</body>
</html>
"""
    return head + "\n" + body


# ---------------------------------------------------------------- 허브 카드 갱신
def update_hub(brands: list[dict]) -> tuple[int, int]:
    text = HUB.read_text(encoding="utf-8")
    orig = text
    added_thumb = added_link = 0
    for b in brands:
        slug = b["id"]
        pat = re.compile(r'(<article class="szb-card" id="brand-' + re.escape(slug) + r'"[^>]*>)(.*?)(</article>)', re.S)
        m = pat.search(text)
        if not m:
            print("  hub card not found:", slug)
            continue
        open_tag, inner, close_tag = m.group(1), m.group(2), m.group(3)
        new_inner = inner
        if 'class="szb-thumb"' not in new_inner:
            thumb = (
                f'\n      <a class="szb-thumb" href="/sizechart/{slug}/" tabindex="-1" aria-hidden="true">'
                f'<img src="/assets/sizechart/{slug}.webp" alt="{esc(b["ko"])} 사이즈표 가이드 대표 이미지" '
                f'width="800" height="533" loading="lazy" decoding="async"></a>'
            )
            new_inner = thumb + new_inner
            added_thumb += 1
        if 'class="szb-detail"' not in new_inner:
            link = (
                f'\n      <p class="szb-detail-row"><a class="szb-detail" href="/sizechart/{slug}/" '
                f'aria-label="{esc(b["ko"])} 상세 사이즈 가이드 보기">상세 사이즈 가이드 보기 →</a></p>'
            )
            new_inner = new_inner + link
            added_link += 1
        text = text[:m.start()] + open_tag + new_inner + close_tag + text[m.end():]
    if text != orig:
        HUB.write_text(text, encoding="utf-8")
        # work 쪽 brands_section.html 도 같은 내용으로 맞춰 둔다 (apply_sizechart.py 재적용 대비)
        if WORK_BRANDS_SECTION.exists():
            start = "<!-- SZB:START"
            end = "<!-- SZB:END -->"
            a = text.find(start)
            bpos = text.find(end)
            if a != -1 and bpos != -1:
                section = text[a:bpos + len(end)]
                WORK_BRANDS_SECTION.write_text(section + "\n", encoding="utf-8")
    return added_thumb, added_link


def main() -> int:
    args = set(sys.argv[1:])
    load_credits()
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    brands: list[dict] = data["brands"]
    missing_img = [b["id"] for b in brands if not (IMG_DIR / f"{b['id']}.webp").exists()]
    if missing_img:
        print("이미지 누락:", missing_img)

    if "--hub" not in args:
        for b in brands:
            slug = b["id"]
            outdir = ROOT / "sizechart" / slug
            outdir.mkdir(parents=True, exist_ok=True)
            page = build_page(b, brands)
            (outdir / "index.html").write_text(page, encoding="utf-8")
        print(f"브랜드 페이지 {len(brands)}개 생성: site/sizechart/{{slug}}/index.html")

    if "--pages" not in args:
        t, l = update_hub(brands)
        print(f"허브 카드 갱신: 썸네일 {t}개 · 상세 링크 {l}개 추가")
    return 0


if __name__ == "__main__":
    sys.exit(main())

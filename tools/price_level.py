#!/usr/bin/env python3
"""가격 단계 판정 — 실측 가격 히스토리(price_history.json)만 근거로 계산하는 단일 로직.

    from price_level import analyze_product, analyze_all, summarize

- /p/{n}/ 의 '가격 단계' 게이지와 /drops/ 목록이 모두 이 모듈의 결과만 쓴다.
- 판매자가 표시하는 정가·할인율은 쓰지 않는다. 직구가이드가 알리 판매 페이지에서
  직접 확인한 실측 판매가 기록만으로 '관측 범위 안에서의 위치'를 판정한다.
- 표현 원칙: '최저가' 단정 금지. '관측 최저 · 저렴한 단계 · 보통 단계 · 높은 단계 ·
  가격 변동 없음 · 관측 시작'만 사용한다.

판정 기준
  n < 2                        → 관측 시작 (기록이 2회 이상 쌓이면 단계 표시)
  n >= 2 & high == low         → 가격 변동 없음
  n >= 2 & high > low          → pos = (cur - low) / (high - low)
        pos <= 0.25             → 저렴한 단계 (cur == low 이면 '관측 최저' 보조 표기)
        0.25 < pos < 0.75       → 보통 단계
        pos >= 0.75             → 높은 단계
"""
from __future__ import annotations

import html

from site_data import PRICE_HISTORY, PRICE_HISTORY_UPDATED, PRODUCTS, detail_for

LOW_MAX = 0.25
HIGH_MIN = 0.75

LEVEL_LABEL = {
    "start": "관측 시작",
    "flat": "가격 변동 없음",
    "low": "저렴한 단계",
    "mid": "보통 단계",
    "high": "높은 단계",
}

LEVEL_DESC = {
    "start": "기록이 2회 이상 쌓이면 가격 단계를 표시해요",
    "flat": "관측 기간 내 모든 실측 기록이 같은 가격이에요",
    "low": "관측한 가격 중 낮은 편에 있어요",
    "mid": "관측 범위의 중간 정도예요",
    "high": "관측한 가격 중 높은 편이에요 — 급하지 않다면 조금 기다려 보세요",
}

# 이상 급락·판매 종료·교체 검토로 분류한 상품 — /drops/ 의 '지금 저렴한 단계' 우선 목록에서 제외한다.
EXCLUDED_FROM_DROPS = {5, 12, 16, 18, 22, 28, 29, 30, 34, 43, 106, 223, 221, 233, 268, 272, 277, 289, 304, 327, 142}

# 판매 종료·한국 배송 불가·제휴 비대상으로 알리 판매 페이지 실측에서 확인된 상품 (2026-12-26~29).
# 단일 소스: 제품 페이지 안내 배너·구매 CTA 대체·추천(관련 상품) 목록 제외·카드 상태 배지가 모두 이 값을 읽는다.
#   status: gone = 알리 판매 페이지가 사라짐(404) · kr = 한국 배송 불가 · affiliate = 알리 제휴 대상 아님
#   date   : 알리 페이지에서 그 상태를 확인한 날짜
# 재실측에서 다시 판매가 확인되면 해당 항목을 지우면 된다(빌드 시 자동 반영).
UNAVAILABLE: dict[int, dict] = {
    5: {"status": "gone", "date": "2026-12-30"},
    12: {"status": "affiliate", "date": "2026-12-30"},
    16: {"status": "gone", "date": "2026-12-30"},
    18: {"status": "gone", "date": "2026-12-30"},
    22: {"status": "affiliate", "date": "2026-12-30"},
    28: {"status": "gone", "date": "2026-12-30"},
    29: {"status": "gone", "date": "2026-12-30"},
    30: {"status": "gone", "date": "2026-12-30"},
    34: {"status": "kr", "date": "2026-12-31"},
    43: {"status": "kr", "date": "2026-12-31"},
    106: {"status": "kr", "date": "2027-01-02"},
    142: {"status": "gone", "date": "2026-12-29"},
    223: {"status": "affiliate", "date": "2026-12-26"},
    268: {"status": "affiliate", "date": "2026-12-27"},
    272: {"status": "kr", "date": "2026-12-28"},
    277: {"status": "gone", "date": "2026-12-28"},
    289: {"status": "gone", "date": "2026-12-28"},
    304: {"status": "gone", "date": "2026-12-29"},
    327: {"status": "gone", "date": "2026-12-29"},
}

UNAVAILABLE_BADGE = {"gone": "판매 종료", "kr": "한국 배송 불가", "affiliate": "제휴 대상 아님"}


def unavailable_info(n: int) -> dict | None:
    """판매 불가로 확인된 상품이면 {'status','date'} 를, 아니면 None."""
    return UNAVAILABLE.get(int(n))


def is_unavailable(n: int) -> bool:
    return int(n) in UNAVAILABLE


# 검색 색인 품질 게이트 (2026-12-30) — 판매 불가·자동 생성 얇은 페이지는 noindex, follow + sitemap 제외.
# 페이지는 삭제하지 않는다(방문자·내부 링크용으로 200 유지). build_pages.py(제품 메타 robots)와
# build_sitemap.py(사이트맵 수집)가 모두 이 함수 하나만 본다(단일 소스).
ROBOTS_INDEX = "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"
ROBOTS_NOINDEX = "noindex, follow"


def indexable_product(p: dict) -> bool:
    """색인 허용 = 판매 불가(UNAVAILABLE)가 아니고 detail_for(p)['filled'](product_details.json 상세 보강)에 해당.

    - price_level.UNAVAILABLE 전체(판매 종료·한국 배송 불가·제휴 비대상) → False → noindex, follow + sitemap 제외
    - 상세 보강 없는 자동 생성 페이지 → False → noindex, follow + sitemap 제외
    - 상세 보강된 제품 → True → index, follow + sitemap 유지
    """
    return (not is_unavailable(p["n"])) and bool(detail_for(p)["filled"])


def product_robots(p: dict) -> str:
    """제품 페이지 <meta name="robots"> content 값."""
    return ROBOTS_INDEX if indexable_product(p) else ROBOTS_NOINDEX


def unavailable_badge(n: int) -> str:
    info = unavailable_info(n)
    return UNAVAILABLE_BADGE.get(info["status"], "") if info else ""

# product 페이지 PAGE_CSS 와 /drops/ 페이지 <style> 에 함께 넣는 게이지 공통 CSS
GAUGE_CSS = """
  /* 가격 단계 게이지 (tools/price_level.py 공통) */
  .plv-badge{display:inline-flex;align-items:center;gap:4px;font-size:12px;font-weight:800;line-height:1.3;padding:4px 10px;border-radius:999px;border:1px solid transparent;white-space:nowrap;}
  .plv-badge--low{background:#ecfdf5;color:#047857;border-color:#a7f3d0;}
  .plv-badge--mid{background:#eff6ff;color:#1d4ed8;border-color:#bfdbfe;}
  .plv-badge--high{background:#fffbeb;color:#b45309;border-color:#fde68a;}
  .plv-badge--flat{background:#f3f4f6;color:#4b5563;border-color:#e5e7eb;}
  .plv-badge--start{background:#f3f4f6;color:#4b5563;border-color:#e5e7eb;}
  .plv-chip{display:inline-flex;align-items:center;font-size:12px;font-weight:800;line-height:1.3;padding:4px 9px;border-radius:999px;background:#065f46;color:#fff;white-space:nowrap;}
  .plv-gauge{margin-top:12px;}
  .plv-track{position:relative;height:10px;border-radius:999px;background:#e5e7eb;}
  .plv-gauge--low .plv-track,.plv-gauge--mid .plv-track,.plv-gauge--high .plv-track{background:linear-gradient(90deg,#34d399 0%,#34d399 25%,#cbd5e1 25%,#cbd5e1 75%,#f59e0b 75%,#f59e0b 100%);}
  .plv-marker{position:absolute;top:50%;width:16px;height:16px;border-radius:50%;background:#fff;border:3px solid #4b5563;transform:translate(-50%,-50%);box-shadow:0 1px 4px rgba(15,23,42,.25);box-sizing:border-box;}
  .plv-gauge--low .plv-marker{border-color:#059669;}
  .plv-gauge--mid .plv-marker{border-color:#2563eb;}
  .plv-gauge--high .plv-marker{border-color:#d97706;}
  .plv-axis{display:flex;justify-content:space-between;gap:8px;margin-top:6px;font-size:12px;font-weight:700;color:#5C6776;line-height:1.35;font-variant-numeric:tabular-nums;}
  .plv-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:12px 0 0;}
  .plv-stats div{margin:0;padding:8px 10px;border-radius:10px;background:#f9fafb;border:1px solid #eef0f3;min-width:0;}
  .plv-stats dt{margin:0;font-size:12px;font-weight:700;color:#6b7280;line-height:1.3;}
  .plv-stats dd{margin:2px 0 0;font-size:13.5px;font-weight:800;color:#111827;line-height:1.3;font-variant-numeric:tabular-nums;white-space:nowrap;}
  .plv-gauge--mini{margin-top:8px;}
  .plv-gauge--mini .plv-track{height:7px;}
  .plv-gauge--mini .plv-marker{width:12px;height:12px;border-width:2.5px;}
  .plv-gauge--mini .plv-axis{font-size:11.5px;margin-top:4px;}
  @media(max-width:400px){.plv-stats{gap:6px;}.plv-stats div{padding:7px 7px;}.plv-stats dd{font-size:12.5px;}}
"""


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def unavailable_notice_html(n: int) -> str:
    """제품 페이지 상단 안내(판매 종료·한국 배송 불가·제휴 비대상) — 사실만 적는다."""
    info = unavailable_info(n)
    if not info:
        return ""
    st, d = info["status"], info["date"]
    if st == "gone":
        head = "이 상품은 판매가 끝났어요"
        body = f"{d}에 알리 판매 페이지가 사라진 것을 확인했어요. 비슷한 제품을 골라뒀어요."
    elif st == "kr":
        head = "지금은 한국으로 배송되지 않아요"
        body = f"{d} 확인 기준이에요. 한국 배송이 되는 제품을 보여드릴게요."
    else:
        head = "이 상품은 알리 제휴 대상에서 빠졌어요"
        body = f"{d} 확인 기준이에요. 같은 카테고리의 다른 제품을 보여드릴게요."
    return (
        f'<div class="stock-notice stock-notice--{esc(st)}" role="note">'
        f'<strong>{esc(head)}</strong><span>{esc(body)}</span></div>'
    )


def won(v: int | float) -> str:
    return f"{int(v):,}원"


def analyze_points(pts: list[dict] | None) -> dict | None:
    """실측 포인트 목록(날짜·krw)을 정렬해 가격 단계를 계산한다. 기록이 없으면 None."""
    clean = sorted(
        [p for p in (pts or []) if p.get("date") and p.get("krw")],
        key=lambda x: str(x["date"]),
    )
    if not clean:
        return None
    vals = [int(p["krw"]) for p in clean]
    count = len(vals)
    cur = vals[-1]
    low, high = min(vals), max(vals)
    avg = int(round(sum(vals) / count))
    cur_date = str(clean[-1]["date"])
    first_date = str(clean[0]["date"])
    prev = vals[-2] if count >= 2 else None
    delta = (cur - prev) if prev is not None else 0
    delta_pct = (delta / prev * 100) if prev else 0.0

    if count < 2:
        level, pos = "start", None
        is_lowest = is_highest = False
    elif high == low:
        level, pos = "flat", None
        is_lowest = is_highest = False
    else:
        pos = (cur - low) / (high - low)
        if pos <= LOW_MAX:
            level = "low"
        elif pos < HIGH_MIN:
            level = "mid"
        else:
            level = "high"
        is_lowest = cur == low
        is_highest = cur == high

    drop_abs = high - cur
    drop_pct = (drop_abs / high * 100) if high else 0.0
    rise_abs = cur - low
    rise_pct = (rise_abs / low * 100) if low else 0.0
    marker = None if pos is None else round(3 + pos * 94, 1)

    return {
        "count": count,
        "cur": cur,
        "low": low,
        "high": high,
        "avg": avg,
        "level": level,
        "pos": pos,
        "marker": marker,
        "cur_date": cur_date,
        "first_date": first_date,
        "is_lowest": is_lowest,
        "is_highest": is_highest,
        "drop_abs": drop_abs,
        "drop_pct": drop_pct,
        "rise_abs": rise_abs,
        "rise_pct": rise_pct,
        "delta": delta,
        "delta_pct": delta_pct,
        "points": clean,
    }


def analyze_product(p: dict, points: list[dict] | None = None) -> dict | None:
    """제품 하나의 가격 단계 — 데이터가 price_history.json 한 곳에서만 온다."""
    if points is None:
        points = PRICE_HISTORY.get(str(p.get("id")), []) or []
    a = analyze_points(points)
    if a is None:
        return None
    a["pid"] = str(p.get("id"))
    a["num"] = p.get("n")
    a["name"] = p.get("name", "")
    a["cat"] = p.get("cat", "")
    a["product"] = p
    return a


def analyze_all(products: list[dict] | None = None) -> list[dict]:
    rows: list[dict] = []
    for p in (products if products is not None else PRODUCTS):
        a = analyze_product(p)
        if a:
            rows.append(a)
    return rows


def summarize(rows: list[dict]) -> dict:
    """실측 데이터로 정확히 집계된 숫자만 돌려준다."""
    counts = {k: 0 for k in ("start", "flat", "low", "mid", "high")}
    for r in rows:
        counts[r["level"]] = counts.get(r["level"], 0) + 1
    latest = max((r["cur_date"] for r in rows), default="")
    return {
        "total": len(rows),
        "observed": sum(1 for r in rows if r["count"] >= 2),
        "points": sum(r["count"] for r in rows),
        "latest": latest or PRICE_HISTORY_UPDATED,
        "lowest_now": sum(1 for r in rows if r["level"] == "low" and r["is_lowest"]),
        **counts,
    }


# ---------------------------------------------------------------------------
# HTML 조각 — /p/{n}/ 와 /drops/ 가 같은 마크업·CSS 를 쓴다
# ---------------------------------------------------------------------------

def badge_html(a: dict, chip: bool = True) -> str:
    lv = a["level"]
    out = f'<span class="plv-badge plv-badge--{lv}">{LEVEL_LABEL[lv]}</span>'
    if chip and lv == "low" and a["is_lowest"]:
        out += '<span class="plv-chip">관측 최저</span>'
    return out


def gauge_html(a: dict, mini: bool = False) -> str:
    lv = a["level"]
    cls = f"plv-gauge plv-gauge--{lv}" + (" plv-gauge--mini" if mini else "")
    if lv == "flat":
        pct = 50.0
        aria = f"가격 변동 없음 — 관측 기간 내 {won(a['low'])} 동일 (기록 {a['count']}회)"
        left_lbl = "관측 기간 내 동일 가격" if not mini else "동일 가격"
        right_lbl = won(a["low"])
    else:
        pct = a["marker"] or 0.0
        aria = (
            f"가격 위치 게이지: 관측 최저 {won(a['low'])}에서 관측 최고 {won(a['high'])} 사이, "
            f"최근 실측 {won(a['cur'])}은 {round((a['pos'] or 0) * 100)}% 위치 ({LEVEL_LABEL[lv]})"
        )
        left_lbl = f"관측 최저 {won(a['low'])}" if not mini else f"최저 {won(a['low'])}"
        right_lbl = f"관측 최고 {won(a['high'])}" if not mini else f"최고 {won(a['high'])}"
    return (
        f'<div class="{cls}" role="img" aria-label="{esc(aria)}">'
        f'<div class="plv-track"><span class="plv-marker" style="left:{pct}%"></span></div>'
        f'<div class="plv-axis" aria-hidden="true"><span>{esc(left_lbl)}</span><span>{esc(right_lbl)}</span></div>'
        f"</div>"
    )


def stats_html(a: dict) -> str:
    return (
        '<dl class="plv-stats">'
        f'<div><dt>관측 최저</dt><dd>{won(a["low"])}</dd></div>'
        f'<div><dt>평균</dt><dd>{won(a["avg"])}</dd></div>'
        f'<div><dt>관측 최고</dt><dd>{won(a["high"])}</dd></div>'
        f'<div><dt>기록</dt><dd>{a["count"]}회</dd></div>'
        "</dl>"
    )

#!/usr/bin/env python3
"""테무 첫구매 가이드(/guide/temu-first-buy/)의 "추천템" 섹션을 data/temu_matches.json 에서 만든다.

    python3 tools/build_guide_temu_section.py

- 단일 소스: data/temu_matches.json(테무 매칭 35종) + data/products.json(알리 실측가·제품명)
- 가이드 HTML 의 `<!-- TEMU-LIST:START -->` ~ `<!-- TEMU-LIST:END -->` 사이만 다시 쓴다(멱등).
- 모든 카드는 /p/{id}/ 내부 링크 — 테무 제휴 링크를 이 페이지에 직접 노출하지 않는다.
- 구성: ① 동일품(exact) 카드 강조  ② 대표 강조 4종(#392·#279·#387·#322) 카드  ③ 나머지 한 줄 목록.
  개수·가격 확인일 범위·동일품/유사품 수는 데이터에서 계산해 문구에 반영한다.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import alt_text  # noqa: E402
import thumbs  # noqa: E402

FEATURED = [392, 279, 387, 322]
GUIDE = ROOT / "guide" / "temu-first-buy" / "index.html"
START = "<!-- TEMU-LIST:START -->"
END = "<!-- TEMU-LIST:END -->"
PREFIX = "../../"


def esc(s: object) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def num(v: int) -> str:
    return f"{v:,}"


def is_exact(item: dict) -> bool:
    return str(item.get("matchType") or "").lower() == "exact"


def badge(match_type: str) -> str:
    return "동일품" if str(match_type or "").lower() == "exact" else "유사품"


def badge_html(item: dict) -> str:
    exact = is_exact(item)
    cls = "tf-badge tf-badge--exact" if exact else "tf-badge"
    return f'<span class="{cls}">{badge(item.get("matchType", "similar"))}</span>'


def diff_of(ali: int, temu: int) -> tuple[str, str]:
    """(class, 문구) — 원화 표시가 두 개를 비교."""
    diff = abs(ali - temu)
    if diff <= 100:
        return "same", f"사실상 같은 가격 (차이 {num(diff)}원)"
    loser = max(ali, temu)
    pct = round(diff / loser * 100)
    if temu < ali:
        return "temu", f"테무가 {num(diff)}원 저렴 (-{pct}%)"
    return "ali", f"알리가 {num(diff)}원 저렴 (-{pct}%)"


def temu_meta(item: dict) -> str:
    parts = ["테무"]
    if item.get("temuRating") is not None:
        parts.append(f"★ {item['temuRating']}")
    if item.get("temuReviews"):
        parts.append(f"리뷰 {num(int(item['temuReviews']))}")
    if item.get("temuSold"):
        parts.append(f"{item['temuSold']} 판매")
    return " · ".join(parts)


def featured_card(item: dict, p: dict) -> str:
    n = item["id"]
    img = thumbs.thumb_path(p.get("img") or "assets/logo.png", PREFIX)
    alt = alt_text.product_card_alt(p)
    cls, txt = diff_of(p["krw"], item["temuPriceKrw"])
    spec = item.get("specSummary") or ""
    exact = is_exact(item)
    card_cls = "tf-fcard tf-fcard--exact" if exact else "tf-fcard"
    return (
        f'        <a class="{card_cls}" href="{PREFIX}p/{n}/">\n'
        f'          <span class="tf-fhead">\n'
        f'            <img class="tf-fimg" src="{esc(img)}" alt="{esc(alt)}" width="56" height="56" loading="lazy" decoding="async">\n'
        f'            <span class="tf-fbody">\n'
        f'              {badge_html(item)}\n'
        f'              <b class="tf-fname">#{p["id"]} {esc(p["name"])}</b>\n'
        f'              <small class="tf-fmeta">{esc(temu_meta(item))}</small>\n'
        f'            </span>\n'
        f'          </span>\n'
        f'          <span class="tf-prow">\n'
        f'            <span class="tf-p tf-p--ali"><small>AliExpress</small><b>{num(p["krw"])}원</b></span>\n'
        f'            <span class="tf-arrow" aria-hidden="true">→</span>\n'
        f'            <span class="tf-p tf-p--temu"><small>TEMU · {badge(item.get("matchType", "similar"))}</small><b>{num(item["temuPriceKrw"])}원</b></span>\n'
        f'          </span>\n'
        f'          <span class="tf-diff tf-diff--{cls}">{esc(txt)}</span>\n'
        + (f'          <span class="tf-fspec">테무 스펙: {esc(spec)}</span>\n' if spec else "")
        + f'          <span class="tf-more">알리·테무 비교 상세 보기 →</span>\n'
        f'        </a>'
    )


def rest_row(item: dict, p: dict) -> str:
    n = item["id"]
    img = thumbs.thumb_path(p.get("img") or "assets/logo.png", PREFIX)
    alt = alt_text.product_card_alt(p)
    cls, txt = diff_of(p["krw"], item["temuPriceKrw"])
    return (
        f'        <a class="tf-row" href="{PREFIX}p/{n}/">\n'
        f'          <img class="tf-rimg" src="{esc(img)}" alt="{esc(alt)}" width="46" height="46" loading="lazy" decoding="async">\n'
        f'          <span class="tf-rbody">\n'
        f'            <b class="tf-rname">#{p["id"]} {esc(p["name"])}</b>\n'
        f'            <span class="tf-rprice">알리 <b>{num(p["krw"])}원</b> → 테무 <b class="tf-t">{num(item["temuPriceKrw"])}원</b></span>\n'
        f'            <span class="tf-rdiff tf-rdiff--{cls}">{esc(txt)}</span>\n'
        f'          </span>\n'
        f'          {badge_html(item)}\n'
        f'        </a>'
    )


def date_range(prices: list[dict]) -> str:
    dates = sorted({str(d.get("priceCheckedAt") or "") for d in prices if d.get("priceCheckedAt")})
    if not dates:
        return ""
    if len(dates) == 1:
        return dates[0]
    return f"{dates[0][5:]}~{dates[-1][5:]}"


def build() -> str:
    matches = json.loads((ROOT / "data" / "temu_matches.json").read_text(encoding="utf-8"))
    items = [it for it in matches.get("items", []) if it.get("temuAffiliateUrl") and it.get("temuPriceKrw")]
    by_id = {it["id"]: it for it in items}
    products = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))["products"]
    pby = {p["n"]: p for p in products}

    exact_ids = [it["id"] for it in items if is_exact(it) and it["id"] in pby]
    feat_ids = [n for n in FEATURED if n in by_id and n in pby and n not in exact_ids]
    rest_ids = [it["id"] for it in items if it["id"] not in exact_ids and it["id"] not in feat_ids and it["id"] in pby]
    total = len(exact_ids) + len(feat_ids) + len(rest_ids)
    similar_n = total - len(exact_ids)
    checked = matches.get("checkedAt", "")
    free_krw = num(int(matches.get("freeShippingKrw", 13000)))
    add_range = date_range([pby[i] for i in exact_ids + feat_ids + rest_ids])
    exact_names = "·".join(f'#{esc(pby[i]["id"])} {esc(pby[i]["name"])}' for i in exact_ids)

    lines: list[str] = [
        START,
        '      <div class="tf-list" data-temu-list>',
    ]
    if exact_ids:
        lines += [
            f'        <p class="tf-list-h"><b>동일품 {len(exact_ids)}종</b> — 테무에서도 같은 모델로 확인된 품목, 같은 모델 가격 비교</p>',
            '        <div class="tf-feat tf-feat--exact">',
            *[featured_card(by_id[n], pby[n]) for n in exact_ids],
            '        </div>',
        ]
    if feat_ids:
        lines += [
            f'        <p class="tf-list-h"><b>대표 비교 {len(feat_ids)}종</b> — 테무가 알리보다 저렴하게 표시된 품목</p>',
            '        <div class="tf-feat">',
            *[featured_card(by_id[n], pby[n]) for n in feat_ids],
            '        </div>',
        ]
    if rest_ids:
        lines += [
            f'        <p class="tf-list-h"><b>나머지 {len(rest_ids)}종</b> — 알리 가격이 더 낮은 품목도 함께 비교</p>',
            '        <div class="tf-rest">',
            *[rest_row(by_id[n], pby[n]) for n in rest_ids],
            '        </div>',
        ]
    lines += [
        f'        <p class="tf-foot-note">※ 알리 가격은 직구가이드 실측 기준(가격 확인일 제품별 {esc(add_range)}), 테무 가격은 {esc(checked)} 테무 제휴 카탈로그·검색 결과의 표시가입니다. '
        + (
            f'테무 매칭 상품 {total}종 중 같은 모델로 확인된 동일품 {len(exact_ids)}종({exact_names})을 제외한 {similar_n}종은 같은 모델이 아닌 유사 스펙·유사 상품이며, '
            if exact_ids
            else f'테무 매칭 상품 {total}종은 모두 같은 모델이 아닌 유사 스펙·유사 상품이며, '
        )
        + f'세일·쿠폰·옵션·배송비(테무 {free_krw}원↑ 무료)에 따라 달라질 수 있습니다. '
        f'테무 별점·리뷰·판매량은 확인일 기준이고, 별점이 표시되지 않은 품목은 확인일 현재 테무 별점이 집계되지 않은 상품입니다. '
        f'카드를 누르면 /p/{{번호}}/ 상세 페이지에서 알리·테무 버튼을 함께 볼 수 있습니다.</p>',
        '      </div>',
        END,
    ]
    return "\n".join(lines)


def main() -> int:
    if not GUIDE.exists():
        print(f"missing {GUIDE}")
        return 1
    text = GUIDE.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print("TEMU-LIST markers not found")
        return 1
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    fragment = build()
    new = head + fragment + tail
    if new != text:
        GUIDE.write_text(new, encoding="utf-8")
        print(f"updated {GUIDE.relative_to(ROOT)} ({len(fragment):,} chars)")
    else:
        print("no change")
    return 0


if __name__ == "__main__":
    sys.exit(main())

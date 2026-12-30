#!/usr/bin/env python3
"""계산기(/calculator/) 결과 아래 '이 금액대·조건 추천 제품 3개' 블록 생성·주입 (2026-12-29 2차 CTR 수술).

    python3 tools/build_calc_rec.py

- 데이터는 site/data/products.json 한 곳에서만 읽는다.
- 판매 불가·이상 10종(price_level.EXCLUDED_FROM_DROPS)은 추천에서 뺀다.
- 결과물은 calculator/index.html 의 <!-- tool-rec:start --> ~ <!-- tool-rec:end --> 사이에 들어간다.
  · SSR: 기본 추천 3개(많이 찾는 미니PC — #046·#262·#263)를 정적 HTML 로 미리 렌더 (JS 없이도 보임)
  · JS : 금액 입력 시 그 금액대(±범위)의 제품 3개로 갱신, 카드 클릭은 placement_group 'tool_rec'
- GA4: 카드의 article/pick-name/pick-img/buy 에 data-placement="tool_rec" · data-item-list-name="tool_rec".
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

from price_level import EXCLUDED_FROM_DROPS

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_PATH = ROOT / "data" / "products.json"
CALC_PATH = ROOT / "calculator" / "index.html"

DEFAULT_PICKS = [46, 262, 263]
START = "<!-- tool-rec:start -->"
END = "<!-- tool-rec:end -->"


def esc(s: object) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def orders_num(s: object) -> int:
    t = str(s or "").replace(",", "").replace("+", "").strip()
    try:
        return int(float(t))
    except ValueError:
        return 0


def load_products():
    raw = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))
    cats = {c["id"]: c["label"] for c in raw.get("categories", []) if c.get("id") != "all"}
    out = []
    for p in raw["products"]:
        if p["n"] in EXCLUDED_FROM_DROPS:
            continue
        img = str(p.get("img") or "")
        thumb = img.replace("assets/products/", "assets/products/t/").rsplit(".", 1)[0] + ".webp" if img else ""
        out.append({
            "n": p["n"], "id": p["id"], "name": p["name"], "cat": p["cat"],
            "catLabel": cats.get(p["cat"], p["cat"]),
            "sale": p.get("sale", ""), "krw": int(p.get("krw") or 0),
            "img": thumb, "priceCheckedAt": p.get("priceCheckedAt") or "",
            "rating": float(p.get("rating") or 0), "orders": p.get("orders", ""),
            "url": p.get("url", ""),
        })
    return out


def card_html(p: dict, note: str, up: str = "../") -> str:
    img = up + p["img"] if p["img"] else up + "assets/logo.png"
    price = f"약 {p['krw']:,}원" if p["krw"] else esc(p["sale"] or "가격 확인")
    usd = f'<span class="pick-usd">{esc(p["sale"])}</span>' if str(p["sale"]).startswith("$") else ""
    alt = f"{p['name']} ({p['catLabel']} · 알리 직구 추천)"
    return (
        f'<article class="pick-card" data-item-id="{esc(p["id"])}" data-item-name="{esc(p["name"])}" '
        f'data-item-category="{esc(p["catLabel"])}" data-item-list-name="tool_rec" data-placement="tool_rec">'
        f'<a class="pick-img" href="{up}p/{p["n"]}/"><img src="{esc(img)}" alt="{esc(alt)}" width="400" height="400" loading="lazy" decoding="async"></a>'
        f'<div class="pick-body">'
        f'<span class="pick-no">#{esc(p["id"])} · {esc(p["catLabel"])}</span>'
        f'<a class="pick-name" href="{up}p/{p["n"]}/">{esc(p["name"])}</a>'
        f'<p class="pick-note">{esc(note)}</p>'
        f'<p class="pick-price">{price}{usd}<span class="pick-date">가격 확인일 {esc(p["priceCheckedAt"])}</span></p>'
        f'<div class="pick-cta">'
        f'<a class="buy" href="{esc(p["url"])}" target="_blank" rel="nofollow sponsored noopener" data-placement="tool_rec">알리 현재가 확인</a>'
        f'<a href="{up}p/{p["n"]}/">상세</a>'
        f'</div></div></article>'
    )


def build_block(products: list[dict]) -> str:
    by_n = {p["n"]: p for p in products}
    picks = [by_n[n] for n in DEFAULT_PICKS if n in by_n]
    cards = "\n".join(
        card_html(p, f"주문 {p['orders']} · 평점 {p['rating']:g}" if p["rating"] else f"주문 {p['orders']}")
        for p in picks
    )
    # [n, id, name, cat, catLabel, sale, krw, img, priceCheckedAt, rating, orders, url]
    compact = [
        [p["n"], p["id"], p["name"], p["cat"], p["catLabel"], p["sale"], p["krw"], p["img"], p["priceCheckedAt"], p["rating"], p["orders"], p["url"]]
        for p in products
    ]
    data_json = json.dumps(compact, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    default_json = json.dumps(DEFAULT_PICKS)
    return f"""{START}
  <section class="doc-card tool-rec" id="tool-rec" aria-labelledby="tool-rec-title">
    <h2 class="doc-h2" id="tool-rec-title">이 금액대·조건 추천 제품 3개</h2>
    <p class="doc-sub" id="tool-rec-sub">많이 찾는 미니PC 3개예요. 금액을 입력하면 그 금액대 제품으로 바뀝니다.</p>
    <div class="pick-grid" id="tool-rec-grid">
{cards}
    </div>
    <p class="table-note">가격은 products.json 실측 참고가이고 카드의 가격 확인일 기준입니다. 판매가·옵션에 따라 달라질 수 있어요.</p>
  </section>
<script id="tool-rec-script">
(function () {{
  'use strict';
  var RAW = {data_json};
  var DEFAULT_IDS = {default_json};
  var CAT_GROUPS = {{
    ita: ['mini-pc', 'tech', 'power', 'av'],
    appliance: ['av', 'living', 'tech'],
    living: ['living', 'outdoor', 'car'],
    fashion: null
  }};
  var PRODUCTS = RAW.map(function (r) {{
    return {{ n: r[0], id: r[1], name: r[2], cat: r[3], catLabel: r[4], sale: r[5], krw: r[6], img: r[7],
      priceCheckedAt: r[8], rating: r[9], orders: r[10], url: r[11] }};
  }});
  var BY_N = {{}};
  PRODUCTS.forEach(function (p) {{ BY_N[p.n] = p; }});
  var duty = {{ krw: 0, cat: 'ita' }}, deal = {{ krw: 0 }}, active = 'duty';
  var nf = new Intl.NumberFormat('ko-KR');
  function $(id) {{ return document.getElementById(id); }}
  function won(n) {{ return nf.format(Math.round(n)) + '원'; }}
  function esc(s) {{
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {{
      return {{ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }}[c];
    }});
  }}
  function ordersNum(o) {{ var v = parseFloat(String(o || '').replace(/,/g, '')); return isFinite(v) ? v : 0; }}
  function cardHtml(p, note) {{
    var img = p.img ? ('../' + p.img) : '../assets/logo.png';
    var price = p.krw ? ('약 ' + Number(p.krw).toLocaleString('ko-KR') + '원') : esc(p.sale || '가격 확인');
    var usd = (p.sale && String(p.sale).charAt(0) === '$') ? '<span class="pick-usd">' + esc(p.sale) + '</span>' : '';
    var alt = p.name + ' (' + p.catLabel + ' · 알리 직구 추천)';
    return '<article class="pick-card" data-item-id="' + esc(p.id) + '" data-item-name="' + esc(p.name) +
      '" data-item-category="' + esc(p.catLabel) + '" data-item-list-name="tool_rec" data-placement="tool_rec">' +
      '<a class="pick-img" href="../p/' + p.n + '/"><im' + 'g src="' + esc(img) + '" alt="' + esc(alt) + '" width="400" height="400" loading="lazy" decoding="async"></a>' +
      '<div class="pick-body">' +
      '<span class="pick-no">#' + esc(p.id) + ' · ' + esc(p.catLabel) + '</span>' +
      '<a class="pick-name" href="../p/' + p.n + '/">' + esc(p.name) + '</a>' +
      '<p class="pick-note">' + esc(note) + '</p>' +
      '<p class="pick-price">' + price + usd + '<span class="pick-date">가격 확인일 ' + esc(p.priceCheckedAt) + '</span></p>' +
      '<div class="pick-cta">' +
      '<a class="buy" href="' + esc(p.url) + '" target="_blank" rel="nofollow sponsored noopener" data-placement="tool_rec">알리 현재가 확인</a>' +
      '<a href="../p/' + p.n + '/">상세</a>' +
      '</div></div></article>';
  }}
  function pickByBudget(budget, group) {{
    var pool = PRODUCTS;
    if (group && group.length) {{
      var g = PRODUCTS.filter(function (p) {{ return group.indexOf(p.cat) >= 0; }});
      if (g.length >= 3) pool = g;
    }}
    var lo = budget * 0.55, hi = budget * 1.25;
    var band = pool.filter(function (p) {{ return p.krw >= lo && p.krw <= hi; }});
    var cand;
    if (band.length >= 3) {{
      cand = band.slice();
    }} else {{
      cand = pool.slice().sort(function (a, b) {{
        return Math.abs(a.krw - budget) - Math.abs(b.krw - budget);
      }}).slice(0, 6);
    }}
    cand.sort(function (a, b) {{
      return (ordersNum(b.orders) - ordersNum(a.orders)) || (b.rating - a.rating) ||
        (Math.abs(a.krw - budget) - Math.abs(b.krw - budget));
    }});
    return cand.slice(0, 3);
  }}
  function budgetNote(p, budget) {{
    var d = p.krw - budget;
    if (Math.abs(d) < 1000) return '입력한 금액과 거의 같은 가격';
    return '입력한 금액보다 ' + (d > 0 ? '+' : '-') + won(Math.abs(d));
  }}
  function defaultPicks() {{
    return DEFAULT_IDS.map(function (n) {{ return BY_N[n]; }}).filter(Boolean).map(function (p) {{
      return {{ p: p, note: (p.orders ? ('주문 ' + p.orders) : '') + (p.rating ? (' · 평점 ' + p.rating) : '') }};
    }});
  }}
  function render() {{
    var grid = $('tool-rec-grid'), sub = $('tool-rec-sub');
    if (!grid) return;
    var st = active === 'deal' ? deal : duty;
    var picks, subText;
    if (st.krw > 0) {{
      var group = active === 'duty' ? (CAT_GROUPS[st.cat] || null) : null;
      picks = pickByBudget(st.krw, group).map(function (p) {{ return {{ p: p, note: budgetNote(p, st.krw) }}; }});
      subText = '입력하신 금액(약 ' + won(st.krw) + ')과 비슷한 가격대의 확인 가능한 제품 3개입니다. 세금·배송비를 뺀 상품 가격 기준이에요.';
    }} else {{
      picks = defaultPicks();
      subText = '많이 찾는 미니PC 3개예요. 금액을 입력하면 그 금액대 제품으로 바뀝니다.';
    }}
    grid.innerHTML = picks.map(function (x) {{ return cardHtml(x.p, x.note); }}).join('');
    if (sub) sub.textContent = subText;
  }}
  window.JGToolRec = {{
    update: function (tab, krw, cat) {{
      if (tab === 'deal') {{ deal.krw = krw || 0; }}
      else {{ duty.krw = krw || 0; duty.cat = cat || 'ita'; }}
      if (tab === active) render();
    }},
    setTab: function (tab) {{ active = tab === 'deal' ? 'deal' : 'duty'; render(); }}
  }};
  render();
}})();
</script>
{END}"""


def main() -> None:
    products = load_products()
    block = build_block(products)
    text = CALC_PATH.read_text(encoding="utf-8")
    if START in text and END in text:
        pre = text[: text.index(START)]
        post = text[text.index(END) + len(END):]
        new = pre + block + post
    else:
        anchor = '  <section class="doc-card" id="tax-examples">'
        if anchor not in text:
            anchor = '  <section class="doc-card">\n    <h2 class="doc-h2">합배송, 이렇게 하면 세금이 붙습니다</h2>'
        if anchor not in text:
            raise SystemExit("calculator/index.html: 삽입 위치를 찾지 못했습니다")
        new = text.replace(anchor, block + "\n\n" + anchor, 1)
    CALC_PATH.write_text(new, encoding="utf-8")
    print(f"calculator tool-rec block: {len(products)} products, {len(block):,} chars")


if __name__ == "__main__":
    main()

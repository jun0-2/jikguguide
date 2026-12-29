#!/usr/bin/env python3
"""GA4 이벤트 payload 단위 테스트 (quickjs).

    python3 tools/test_analytics.py

site/share.js 를 가짜 DOM(window·document·navigator·sessionStorage·gtag)에 올려
이벤트 이름과 파라미터가 실제로 어떻게 나가는지 확인한다.

검사하는 8종 이벤트
    view_item · select_item · affiliate_click · coupon_copy
    site_search · filter_use · share_click · calculator_use

모든 이벤트 payload 에 item_id · item_name · item_category · placement(또는 item_list_name) ·
traffic_source 가 함께 실리는지, traffic_source 가 referrer/UTM 으로 계산되는지,
UTM(utm_source · utm_medium · utm_campaign · utm_content)이 이벤트 파라미터로 함께 실리고
세션 안에서 다음 페이지까지 이어지는지 확인한다.
app.js·calculator 처럼 share.js 밖에서 이벤트를 보내는 곳은 소스에 필수 키가 있는지 정적으로 검사한다.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
SHARE_JS = (ROOT / "share.js").read_text(encoding="utf-8")

PRELUDE = r"""
var __cfg = JSON.parse(__CONFIG__);
var window = globalThis;
window.__events = [];

function __ev() {
  if (arguments[0] === 'set' && arguments[1] === 'user_properties') { window.__userProps = arguments[2] || {}; return; }
  if (arguments[0] !== 'event') return;
  window.__events.push({ name: arguments[1], params: arguments[2] || {} });
}

var __handlers = [];
var __store = {};

function URLSearchParams(qs) {
  this.map = {};
  var s = String(qs || '').replace(/^\?/, '');
  if (s) {
    var parts = s.split('&');
    for (var i = 0; i < parts.length; i++) {
      var kv = parts[i].split('=');
      if (kv[0]) this.map[decodeURIComponent(kv[0])] = decodeURIComponent(kv[1] || '');
    }
  }
}
URLSearchParams.prototype.get = function (k) {
  return Object.prototype.hasOwnProperty.call(this.map, k) ? this.map[k] : null;
};

function URL(u) {
  var m = String(u).match(/^([a-z]+):\/\/([^\/?#]+)([^?#]*)/i);
  this.protocol = m ? m[1] + ':' : '';
  this.hostname = m ? m[2].replace(/^www\./, '') : '';
  this.pathname = m ? m[3] : '';
}

function mkEl(attrs, closestMap) {
  attrs = attrs || {};
  closestMap = closestMap || {};
  return {
    attrs: attrs,
    getAttribute: function (n) {
      return Object.prototype.hasOwnProperty.call(attrs, n) ? attrs[n] : null;
    },
    hasAttribute: function (n) { return Object.prototype.hasOwnProperty.call(attrs, n); },
    closest: function (sel) {
      // 가장 단순한 규칙: 등록된 selector 문자열이 sel 안에 포함되면 그 요소를 돌려준다
      for (var key in closestMap) {
        if (Object.prototype.hasOwnProperty.call(closestMap, key) && sel.indexOf(key) !== -1) return closestMap[key];
      }
      return null;
    },
    querySelector: function () { return null; },
    querySelectorAll: function () { return []; },
    setAttribute: function () {},
    addEventListener: function () {},
    removeAttribute: function () {},
    focus: function () {},
    classList: { add: function () {}, remove: function () {}, toggle: function () {} },
    style: {},
    dataset: {},
    textContent: ''
  };
}

var document = {
  readyState: 'complete',
  referrer: __cfg.referrer || '',
  hidden: false,
  documentElement: { classList: { add: function () {} } },
  body: mkEl(__cfg.body || {}),
  addEventListener: function (type, fn, capture) { __handlers.push({ type: type, fn: fn, capture: !!capture }); },
  removeEventListener: function () {},
  querySelector: function () { return null; },
  querySelectorAll: function () { return []; },
  getElementById: function () { return null; },
  createElement: function () { return mkEl(); },
  execCommand: function () { return true; }
};
window.document = document;

var location = { href: __cfg.href || 'https://jikguguide.com/p/45/', search: __cfg.search || '', hostname: 'jikguguide.com' };
var navigator = { userAgent: __cfg.ua || 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', maxTouchPoints: 0,
  webdriver: !!__cfg.webdriver, languages: __cfg.languages || ['ko-KR', 'ko'] };
if (__cfg.screen === false) { var screen = { width: 0, height: 0 }; } else { var screen = { width: 1440, height: 900 }; }
var sessionStorage = {
  getItem: function (k) { return Object.prototype.hasOwnProperty.call(__store, k) ? __store[k] : null; },
  setItem: function (k, v) { __store[k] = String(v); },
  removeItem: function (k) { delete __store[k]; }
};
window.gtag = __ev;
window.matchMedia = function () { return { matches: false, addEventListener: function () {} }; };
window.addEventListener = function () {};
window.setInterval = function () { return 0; };
window.clearInterval = function () {};
window.setTimeout = function () { return 0; };
window.clearTimeout = function () {};
var console = { log: function () {}, warn: function () {}, error: function () {} };

function __dispatchClick(target) {
  for (var i = 0; i < __handlers.length; i++) {
    if (__handlers[i].type === 'click') {
      try { __handlers[i].fn({ target: target, preventDefault: function () {} }); } catch (e) {}
    }
  }
  return window.__events;
}
"""

# 시나리오별 실행 코드 — 마지막 식의 값이 파이썬으로 돌아온다.
SCENARIOS = {
    "traffic_direct": """
        JSON.stringify({ traffic: JGTrack.traffic() })
    """,
    "traffic_utm": """
        JSON.stringify({ traffic: JGTrack.traffic() })
    """,
    "traffic_utm_full": """
        JSON.stringify({ traffic: JGTrack.traffic(), utm: JGTrack.utm() })
    """,
    "utm_carry": """
        (function () {
          var first = JGTrack.traffic();
          var landingUtm = JGTrack.utm();
          location.search = '';
          document.referrer = '';
          window.__events = [];
          JGTrack.send('share_click', { method: 'copy_link', item_id: '047',
            item_name: '테스트', item_category: '미니PC·태블릿', item_list_name: 'share_bar' });
          return JSON.stringify({ traffic: first, landing_utm: landingUtm,
            carried_utm: JGTrack.utm(), events: window.__events });
        })()
    """,
    "traffic_referrer": """
        JSON.stringify({ traffic: JGTrack.traffic() })
    """,
    "page_view_item": """
        JSON.stringify(window.__events)
    """,
    "product_click": """
        (function () {
          var card = mkEl({'data-item-id': '046', 'data-item-name': 'GMKtec G3S 미니PC',
                           'data-item-category': '미니PC·태블릿', 'data-placement': 'home_grid'});
          var link = mkEl({'href': 'https://s.click.aliexpress.com/e/_abc123'});
          link.closest = function (sel) {
            if (sel.indexOf('a[href]') !== -1) return link;
            if (sel.indexOf('[data-item-id]') !== -1) return card;
            return null;
          };
          var target = mkEl({}, {'[data-item-id]': card, '.card-link': link, 'a[href': link});
          return JSON.stringify(__dispatchClick(target));
        })()
    """,
    "coupon_copy": """
        (function () {
          var chip = mkEl({'data-copy': 'QLEUU33', 'data-placement': 'product_coupon'}, {});
          var target = mkEl({}, {'[data-copy]': chip});
          return JSON.stringify(__dispatchClick(target));
        })()
    """,
    "temu_click": """
        (function () {
          var link = mkEl({'href': 'https://temu.to/k/g861icobwr1', 'data-item-id': '392',
                           'data-item-name': '유그린 100W 5A E-Marker C-to-C 케이블',
                           'data-item-category': '충전·전원', 'data-placement': 'compare_temu'});
          link.closest = function (sel) {
            if (sel.indexOf('a[href') !== -1) return link;
            if (sel.indexOf('[data-item-id]') !== -1) return link;
            return null;
          };
          var target = mkEl({}, {'a[href': link, '[data-item-id]': link});
          return JSON.stringify(__dispatchClick(target));
        })()
    """,
    "fab_click_ali": """
        (function () {
          var link = mkEl({'href': 'https://s.click.aliexpress.com/e/_c3bpsJok',
                           'data-placement': 'floating_fab', 'data-ga': 'floating_fab',
                           'data-platform': 'aliexpress'});
          link.closest = function (sel) {
            if (sel.indexOf('a[href') !== -1) return link;
            return null;
          };
          var target = mkEl({}, {'a[href': link});
          return JSON.stringify(__dispatchClick(target));
        })()
    """,
    "fab_click_temu": """
        (function () {
          var link = mkEl({'href': 'https://temu.to/m/uwo632re7e6',
                           'data-placement': 'floating_fab', 'data-ga': 'floating_fab',
                           'data-platform': 'temu'});
          link.closest = function (sel) {
            if (sel.indexOf('a[href') !== -1) return link;
            return null;
          };
          var target = mkEl({}, {'a[href': link});
          return JSON.stringify(__dispatchClick(target));
        })()
    """,
    "fab_click_temu_copy": """
        (function () {
          var link = mkEl({'href': 'https://temu.to/m/uwo632re7e6',
                           'data-placement': 'floating_fab', 'data-ga': 'floating_fab',
                           'data-platform': 'temu', 'data-copy-code': 'acd847434'});
          link.closest = function (sel) {
            if (sel.indexOf('a[href') !== -1) return link;
            return null;
          };
          var target = mkEl({}, {'a[href': link});
          return JSON.stringify(__dispatchClick(target));
        })()
    """,
    "share_click": """
        (function () {
          JGShare.track('copy_line', { type: 'product', id: '045', title: '#045 올도큐브 iPlay 80', url: 'https://jikguguide.com/p/45/' });
          return JSON.stringify(window.__events);
        })()
    """,
    "channel": """
        JSON.stringify({ channel: JGTrack.sourceChannel(), client: JGTrack.clientType(), bot: JGTrack.isLikelyBot() })
    """,
    "user_props": """
        JSON.stringify(window.__userProps || {})
    """,
    "hero_click": """
        (function () {
          var link = mkEl({'href': 'https://s.click.aliexpress.com/e/_hero001', 'data-item-id': '315',
                           'data-item-name': '샤오미 미지아 전동칫솔 프로', 'data-item-category': '생활·조명',
                           'data-placement': 'product_hero'});
          link.closest = function (sel) {
            if (sel.indexOf('a[href') !== -1) return link;
            if (sel.indexOf('[data-item-id]') !== -1) return link;
            return null;
          };
          var target = mkEl({}, {'a[href': link, '[data-item-id]': link});
          return JSON.stringify(__dispatchClick(target));
        })()
    """,
    "sticky_click": """
        (function () {
          var link = mkEl({'href': 'https://s.click.aliexpress.com/e/_sticky01', 'data-item-id': '315',
                           'data-item-name': '샤오미 미지아 전동칫솔 프로', 'data-item-category': '생활·조명',
                           'data-placement': 'sticky_bar'});
          link.closest = function (sel) {
            if (sel.indexOf('a[href') !== -1) return link;
            if (sel.indexOf('[data-item-id]') !== -1) return link;
            return null;
          };
          var target = mkEl({}, {'a[href': link, '[data-item-id]': link});
          return JSON.stringify(__dispatchClick(target));
        })()
    """,
    "card_click": """
        (function () {
          var link = mkEl({'href': 'https://s.click.aliexpress.com/e/_card0001', 'data-item-id': '066',
                           'data-item-name': '베이스어스 100W 충전기', 'data-item-category': '충전·전원',
                           'data-placement': 'card'});
          link.closest = function (sel) {
            if (sel.indexOf('a[href') !== -1) return link;
            if (sel.indexOf('[data-item-id]') !== -1) return link;
            return null;
          };
          var target = mkEl({}, {'a[href': link, '[data-item-id]': link});
          return JSON.stringify(__dispatchClick(target));
        })()
    """,
    "guide_table_click": """
        (function () {
          var link = mkEl({'href': 'https://s.click.aliexpress.com/e/_guide01', 'data-item-id': '279',
                           'data-item-name': '유그린 65W GaN 충전기', 'data-item-category': '충전·전원',
                           'data-placement': 'charger_catalog_cta'});
          link.closest = function (sel) {
            if (sel.indexOf('a[href') !== -1) return link;
            if (sel.indexOf('[data-item-id]') !== -1) return link;
            return null;
          };
          var target = mkEl({}, {'a[href': link, '[data-item-id]': link});
          return JSON.stringify(__dispatchClick(target));
        })()
    """,
}

CFG = {
    "direct": {"href": "https://jikguguide.com/", "search": "", "referrer": ""},
    "utm": {"href": "https://jikguguide.com/?utm_source=instagram&utm_medium=social",
            "search": "?utm_source=instagram&utm_medium=social", "referrer": ""},
    "utm_full": {"href": "https://jikguguide.com/p/47/?utm_source=youtube&utm_medium=shorts&utm_campaign=shorts-41&utm_content=desc",
                 "search": "?utm_source=youtube&utm_medium=shorts&utm_campaign=shorts-41&utm_content=desc",
                 "referrer": "",
                 "body": {
                     "data-jg-item-id": "047",
                     "data-jg-item-name": "테스트 상품",
                     "data-jg-item-category": "미니PC·태블릿",
                     "data-jg-placement": "product_page",
                 }},
    "referrer": {"href": "https://jikguguide.com/p/45/", "search": "",
                 "referrer": "https://www.google.com/search?q=jikguguide"},
    "product_page": {
        "href": "https://jikguguide.com/p/45/",
        "search": "",
        "referrer": "https://www.youtube.com/shorts/abc",
        "body": {
            "data-jg-item-id": "045",
            "data-jg-item-name": "올도큐브 iPlay 80 미니 프로",
            "data-jg-item-category": "미니PC·태블릿",
            "data-jg-placement": "product_page",
        },
    },
    "tistory_ref": {"href": "https://jikguguide.com/p/315/", "search": "",
                    "referrer": "https://juding.tistory.com/entry/charger-65w"},
    "utms_tistory": {"href": "https://jikguguide.com/p/315/?utm_source=tistory&utm_medium=blog&utm_campaign=charger",
                     "search": "?utm_source=tistory&utm_medium=blog&utm_campaign=charger", "referrer": ""},
    "utms_x": {"href": "https://jikguguide.com/p/315/?utm_source=x&utm_medium=social",
               "search": "?utm_source=x&utm_medium=social", "referrer": ""},
    "daum_ref": {"href": "https://jikguguide.com/p/315/", "search": "", "referrer": "https://m.search.daum.net/search?q=jikguguide"},
    "naver_ref": {"href": "https://jikguguide.com/p/315/", "search": "", "referrer": "https://m.blog.naver.com/rankingshortss/1"},
    "linktree_ref": {"href": "https://jikguguide.com/p/315/", "search": "", "referrer": "https://linktr.ee/jikguguide"},
    "bot": {"href": "https://jikguguide.com/p/315/", "search": "", "referrer": "https://www.google.com/search?q=x",
            "webdriver": True,
            "ua": "Mozilla/5.0 (X11; Linux x86_64) HeadlessChrome/131.0 Safari/537.36"},
    "crawler": {"href": "https://jikguguide.com/p/315/", "search": "", "referrer": "",
                "ua": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"},
    "human": {"href": "https://jikguguide.com/p/315/", "search": "", "referrer": "https://www.google.com/search?q=x",
              "webdriver": False,
              "ua": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"},
}

REQUIRED = ("item_id", "item_name", "item_category", "traffic_source")
PLACEMENT_KEYS = ("placement", "item_list_name")

failures: list[str] = []


def run(code: str, cfg: dict) -> dict:
    ctx = quickjs.Context()
    ctx.eval("var __CONFIG__ = " + json.dumps(json.dumps(cfg)) + ";")
    ctx.eval(PRELUDE)
    ctx.eval(SHARE_JS)
    return json.loads(ctx.eval(code))


def check(label: str, cond: bool, detail: str = "") -> None:
    if cond:
        print(f"  ✓ {label}")
    else:
        print(f"  ✗ {label} {detail}")
        failures.append(f"{label} {detail}")


def events(result, name):
    return [e["params"] for e in result if e["name"] == name]


print("GA4 payload 테스트 (share.js · quickjs)")

# 1) traffic_source 계산
r = run(SCENARIOS["traffic_direct"], CFG["direct"])
check("직접 유입 → direct", r["traffic"] == "direct", r)
r = run(SCENARIOS["traffic_utm"], CFG["utm"])
check("UTM → utm:instagram/social", r["traffic"] == "utm:instagram/social", r)
r = run(SCENARIOS["traffic_referrer"], CFG["referrer"])
check("referrer google → referrer:google", r["traffic"] == "referrer:google", r)

# 1-1) UTM campaign · content 까지 읽어 traffic_source 와 이벤트 파라미터에 싣는다
r = run(SCENARIOS["traffic_utm_full"], CFG["utm_full"])
check("UTM full → traffic_source 에 campaign · content 포함",
      r["traffic"] == "utm:youtube/shorts/shorts-41/desc", r)
check("UTM full → utm() 가 4개 값을 읽음",
      r["utm"].get("utm_source") == "youtube" and r["utm"].get("utm_medium") == "shorts"
      and r["utm"].get("utm_campaign") == "shorts-41" and r["utm"].get("utm_content") == "desc", r)

r = run(SCENARIOS["product_click"], CFG["utm_full"])
for name in ("select_item", "affiliate_click"):
    evs = events(r, name)
    check(f"{name} UTM 이벤트 파라미터", bool(evs) and evs[0].get("utm_source") == "youtube"
          and evs[0].get("utm_medium") == "shorts" and evs[0].get("utm_campaign") == "shorts-41"
          and evs[0].get("utm_content") == "desc"
          and evs[0].get("traffic_source") == "utm:youtube/shorts/shorts-41/desc", evs)

r = run(SCENARIOS["utm_carry"], CFG["utm_full"])
check("랜딩 이후 다른 페이지에서도 traffic 유지", r["traffic"] == "utm:youtube/shorts/shorts-41/desc", r)
check("랜딩 이후 다른 페이지에서도 utm_campaign · utm_content 유지",
      r["carried_utm"].get("utm_campaign") == "shorts-41" and r["carried_utm"].get("utm_content") == "desc", r)
if r["events"]:
    p = r["events"][0]["params"]
    check("2페이지 이벤트 payload 에 utm_campaign", p.get("utm_campaign") == "shorts-41", p)
    check("2페이지 이벤트 payload 에 utm_content", p.get("utm_content") == "desc", p)
else:
    check("2페이지 이벤트 발생", False, r)

# UTM 이 없는 referrer 유입에는 utm_* 키가 붙지 않는다
r = run(SCENARIOS["product_click"], CFG["product_page"])
if events(r, "select_item"):
    p = events(r, "select_item")[0]
    check("referrer 유입에는 utm_campaign 없음", "utm_campaign" not in p, p)

# 2) view_item (상품 페이지 진입)
r = run(SCENARIOS["page_view_item"], CFG["product_page"])
vi = events(r, "view_item")
check("view_item 1회 발생", len(vi) == 1, r)
if vi:
    p = vi[0]
    check("view_item item_id=045", p.get("item_id") == "045", p)
    check("view_item item_name", p.get("item_name") == "올도큐브 iPlay 80 미니 프로", p)
    check("view_item item_category", p.get("item_category") == "미니PC·태블릿", p)
    check("view_item placement=product_page", p.get("placement") == "product_page", p)
    check("view_item traffic_source", p.get("traffic_source") == "referrer:youtube", p)

# 3) select_item + affiliate_click (상품 카드 클릭)
r = run(SCENARIOS["product_click"], CFG["product_page"])
si = events(r, "select_item")
af = events(r, "affiliate_click")
check("select_item 발생", len(si) == 1, r)
check("affiliate_click 발생", len(af) == 1, r)
if si:
    p = si[0]
    check("select_item item_id=046", p.get("item_id") == "046", p)
    check("select_item placement=home_grid", p.get("placement") == "home_grid", p)
    check("select_item link_url", "s.click.aliexpress.com" in str(p.get("link_url")), p)
if af:
    p = af[0]
    check("affiliate_click item_id=046", p.get("item_id") == "046", p)
    check("affiliate_click affiliate_network=aliexpress", p.get("affiliate_network") == "aliexpress", p)
    check("affiliate_click traffic_source", p.get("traffic_source") == "referrer:youtube", p)

# 3-1) 테무 제휴 클릭 — affiliate_network · platform = temu, placement = compare_temu
r = run(SCENARIOS["temu_click"], CFG["product_page"])
af = events(r, "affiliate_click")
si = events(r, "select_item")
check("테무 클릭 → affiliate_click 발생", len(af) == 1, r)
check("테무 클릭 → select_item 발생", len(si) == 1, r)
if af:
    p = af[0]
    check("테무 클릭 affiliate_network=temu", p.get("affiliate_network") == "temu", p)
    check("테무 클릭 platform=temu", p.get("platform") == "temu", p)
    check("테무 클릭 placement=compare_temu", p.get("placement") == "compare_temu", p)
    check("테무 클릭 item_id=392", p.get("item_id") == "392", p)
    check("테무 클릭 link_url 에 temu.to", "temu.to/k/" in str(p.get("link_url")), p)
# 알리 클릭에는 platform=aliexpress 가 함께 실린다
r = run(SCENARIOS["product_click"], CFG["product_page"])
af_ali = events(r, "affiliate_click")
if af_ali:
    check("알리 클릭 platform=aliexpress", af_ali[0].get("platform") == "aliexpress", af_ali[0])

# 3-2) 우측 하단 플로팅 버튼(FAB) 클릭 — anchor 의 data-placement 를 읽어 placement=floating_fab
r = run(SCENARIOS["fab_click_ali"], CFG["direct"])
af = events(r, "affiliate_click")
check("FAB 알리 클릭 → affiliate_click 발생", len(af) == 1, r)
if af:
    p = af[0]
    check("FAB 알리 platform=aliexpress", p.get("platform") == "aliexpress", p)
    check("FAB 알리 placement=floating_fab", p.get("placement") == "floating_fab", p)
    check("FAB 알리 link_url 에 s.click.aliexpress.com", "s.click.aliexpress.com/e/_c3bpsJok" in str(p.get("link_url")), p)
check("FAB 알리 select_item 없음(상품이 아님)", len(events(r, "select_item")) == 0, r)

r = run(SCENARIOS["fab_click_temu"], CFG["direct"])
af = events(r, "affiliate_click")
check("FAB 테무 클릭 → affiliate_click 발생", len(af) == 1, r)
if af:
    p = af[0]
    check("FAB 테무 platform=temu", p.get("platform") == "temu", p)
    check("FAB 테무 placement=floating_fab", p.get("placement") == "floating_fab", p)
    check("FAB 테무 link_url 에 temu.to", "temu.to/m/uwo632re7e6" in str(p.get("link_url")), p)
check("FAB 테무 select_item 없음(상품이 아님)", len(events(r, "select_item")) == 0, r)

# 3-3) 테무 플로팅 버튼에 추천 코드(data-copy-code)가 붙으면 복사 결과도 affiliate_click 에 함께 실린다
#      (가짜 DOM 에는 클립보드·appendChild 가 없어 실패로 기록되지만, 예외로 이벤트가 끊기면 안 된다)
r = run(SCENARIOS["fab_click_temu_copy"], CFG["direct"])
af = events(r, "affiliate_click")
check("FAB 테무(코드 복사) affiliate_click 유지", len(af) == 1, r)
if af:
    p = af[0]
    check("FAB 테무(코드 복사) platform=temu", p.get("platform") == "temu", p)
    check("FAB 테무(코드 복사) placement=floating_fab", p.get("placement") == "floating_fab", p)
    check("FAB 테무(코드 복사) copy_code=acd847434", p.get("copy_code") == "acd847434", p)
    check("FAB 테무(코드 복사) copy_result 기록", p.get("copy_result") in ("sync", "clipboard_api", "failed"), p)

# 4) coupon_copy (할인코드 복사)
r = run(SCENARIOS["coupon_copy"], CFG["product_page"])
cc = events(r, "coupon_copy")
check("coupon_copy 발생", len(cc) == 1, r)
if cc:
    p = cc[0]
    check("coupon_copy coupon_code=QLEUU33", p.get("coupon_code") == "QLEUU33", p)
    check("coupon_copy placement", p.get("placement") == "product_coupon", p)

# 5) share_click
r = run(SCENARIOS["share_click"], CFG["product_page"])
sc = events(r, "share_click")
check("share_click 발생", len(sc) == 1, r)
if sc:
    p = sc[0]
    check("share_click method=copy_line", p.get("method") == "copy_line", p)
    check("share_click item_id=045", p.get("item_id") == "045", p)
    check("share_click placement=share_bar", p.get("placement") == "share_bar", p)

# 6) 모든 이벤트 공통 파라미터 점검
all_params = []
for code in ("page_view_item", "product_click", "share_click"):
    all_params += run(SCENARIOS[code], CFG["product_page"])
for e in all_params:
    name, p = e["name"], e["params"]
    if name in ("coupon_copy",):
        continue
    missing = [k for k in REQUIRED if not p.get(k)]
    check(f"{name} 필수 파라미터", not missing, f"missing={missing} payload={p}")
    check(f"{name} placement/item_list_name", any(p.get(k) for k in PLACEMENT_KEYS), p)

# 6-1) 2026-12-29 개편 ④ — source_channel (utm_source·referrer 기반 채널 분리)
r = run(SCENARIOS["channel"], CFG["direct"])
check("채널 direct → source_channel=direct · human", r["channel"] == "direct" and r["client"] == "human" and r["bot"] is False, r)
r = run(SCENARIOS["channel"], CFG["tistory_ref"])
check("referrer tistory → source_channel=tistory", r["channel"] == "tistory", r)
r = run(SCENARIOS["channel"], CFG["utms_tistory"])
check("utm_source=tistory → source_channel=tistory", r["channel"] == "tistory", r)
r = run(SCENARIOS["channel"], CFG["utms_x"])
check("utm_source=x → source_channel=x", r["channel"] == "x", r)
r = run(SCENARIOS["channel"], CFG["referrer"])
check("referrer google → source_channel=google", r["channel"] == "google", r)
r = run(SCENARIOS["channel"], CFG["daum_ref"])
check("referrer daum → source_channel=daum", r["channel"] == "daum", r)
r = run(SCENARIOS["channel"], CFG["naver_ref"])
check("referrer naver → source_channel=naver", r["channel"] == "naver", r)
r = run(SCENARIOS["channel"], CFG["linktree_ref"])
check("referrer linktree → source_channel=linktree", r["channel"] == "linktree", r)

# 6-2) 모든 affiliate_click 에 source_channel · placement_group · product_id · merchant 가 실린다
for label, scen, cfg, ch, pg, pid, merchant in (
    ("제품 히어로 CTA", "hero_click", "utms_tistory", "tistory", "product_hero", "315", "aliexpress"),
    ("모바일 하단 고정 바", "sticky_click", "tistory_ref", "tistory", "sticky_bar", "315", "aliexpress"),
    ("콘텐츠 카드 CTA", "card_click", "referrer", "google", "card", "066", "aliexpress"),
    ("가이드·카탈로그 표 CTA", "guide_table_click", "linktree_ref", "linktree", "guide_table", "279", "aliexpress"),
    ("플로팅 FAB(알리)", "fab_click_ali", "direct", "direct", "floating_fab", None, "aliexpress"),
    ("플로팅 FAB(테무)", "fab_click_temu", "direct", "direct", "floating_fab", None, "temu"),
    ("알리 vs 테무 표 CTA", "temu_click", "product_page", "youtube", "compare_table", "392", "temu"),
):
    r = run(SCENARIOS[scen], CFG[cfg])
    af = events(r, "affiliate_click")
    ok = bool(af)
    p = af[0] if af else {}
    check(f"affiliate_click[{label}] 발생", ok, r)
    if ok:
        check(f"affiliate_click[{label}] source_channel={ch}", p.get("source_channel") == ch, p)
        check(f"affiliate_click[{label}] placement_group={pg}", p.get("placement_group") == pg, p)
        check(f"affiliate_click[{label}] merchant={merchant}", p.get("merchant") == merchant and p.get("platform") == merchant, p)
        if pid:
            check(f"affiliate_click[{label}] product_id={pid}", p.get("product_id") == pid and p.get("item_id") == pid, p)

# 6-3) 봇·헤드리스 신호 → client_type=bot · is_likely_bot=true (human 은 반대)
r = run(SCENARIOS["hero_click"], CFG["bot"])
af = events(r, "affiliate_click")
check("headless/webdriver → client_type=bot", bool(af) and af[0].get("client_type") == "bot"
      and af[0].get("is_likely_bot") is True, af[:1])
r = run(SCENARIOS["channel"], CFG["crawler"])
check("크롤러 UA → client_type=bot", r["client"] == "bot" and r["bot"] is True, r)
r = run(SCENARIOS["hero_click"], CFG["human"])
af = events(r, "affiliate_click")
check("실사용 UA → client_type=human · is_likely_bot=false", bool(af) and af[0].get("client_type") == "human"
      and af[0].get("is_likely_bot") is False, af[:1])
check("view_item 에도 client_type · source_channel", all(
    "client_type" in p and "source_channel" in p
    for p in events(run(SCENARIOS["page_view_item"], CFG["product_page"]), "view_item")))

# 6-4) GA4 유저 속성 — client_type · is_likely_bot · source_channel
r = run(SCENARIOS["user_props"], CFG["bot"])
check("user_properties client_type=bot", r.get("client_type") == "bot" and r.get("is_likely_bot") is True, r)
r = run(SCENARIOS["user_props"], CFG["tistory_ref"])
check("user_properties source_channel=tistory", r.get("source_channel") == "tistory" and r.get("client_type") == "human", r)

# 7) share.js 밖에서 보내는 이벤트는 소스에 필수 키가 있어야 한다
APP = (ROOT / "app.js").read_text(encoding="utf-8")
CALC = (ROOT / "calculator" / "index.html").read_text(encoding="utf-8")


def has_event(src: str, name: str, keys: tuple[str, ...]) -> tuple[bool, str]:
    idx = src.find(f"'{name}'")
    if idx == -1:
        return False, "이벤트 없음"
    block = src[max(0, idx - 700): idx + 700]
    missing = [k for k in keys if k not in block]
    return (not missing), f"missing={missing}"


ok, why = has_event(APP, "site_search", ("search_term", "item_list_name", "placement"))
check("app.js site_search 파라미터", ok, why)
ok, why = has_event(APP, "filter_use", ("filter_type", "filter_value"))
check("app.js filter_use 파라미터", ok, why)
ok, why = has_event(APP, "coupon_copy", ("coupon_code", "placement"))
check("app.js coupon_copy 파라미터", ok, why)
ok, why = has_event(CALC, "calculator_use", ("calculator", "placement"))
check("calculator calculator_use 파라미터", ok, why)

print()
if failures:
    print(f"FAIL — {len(failures)}건 실패")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print("OK — 8종 이벤트 payload 검증 통과")

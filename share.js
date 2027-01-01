/* 직구가이드 — 공통 스크립트 (share.js)
   1) 할인코드 마감 카운트다운  [data-countdown] · 상단 배너 [data-promo-strip]
   2) 단톡방·커뮤니티 공유 버튼  [data-share] · 한 줄 복사 [data-share-line]
   홈(index) · 제품 페이지(/p/{n}/) · 도구 페이지가 함께 쓴다. */
(function () {
  'use strict';

  /* ====================================================================
     1. 세일 일정 (KST, 시간순)
     새 세일이 정해지면 여기에 한 줄만 추가하면 홈·제품 페이지의
     카운트다운이 그 일정으로 자동 전환된다. 시각은 반드시 +09:00 을 붙인다.
     ==================================================================== */
  var SALES = [
    {
      id: 'merry-winter',
      name: '메리 윈터 세일',
      tag: '12월 메리 윈터 세일',
      period: '12.15 ~ 12.18',
      strip: '최대 <em>60%</em> 할인',
      start: '2026-12-15T00:00:00+09:00',
      end: '2026-12-18T23:59:59+09:00'
    },
    {
      id: 'brand-day',
      name: '브랜드 데이',
      tag: '12월 브랜드 데이',
      period: '12.20 ~ 12.23',
      strip: 'Brand+ <em>특가</em>',
      start: '2026-12-20T00:00:00+09:00',
      end: '2026-12-23T23:59:59+09:00'
    },
    {
      id: 'payday',
      name: '알급날·페이데이',
      tag: '12월 알급날·페이데이',
      period: '12.24 ~ 12.28',
      strip: '월말 <em>특가</em>',
      start: '2026-12-24T00:00:00+09:00',
      end: '2026-12-28T23:59:59+09:00'
    },
    {
      /* 공식 확인: 알리 코리아 홈 배너 '세일 시작: 1월 1일 00:00' + 공식 할인코드 5종(KRNY40·23·16·09·04) (2026-12-30). 종료일은 초이스 데이 패턴(1/7) 기준 */
      id: 'choice-2027-01',
      name: '2027 새해 세일',
      tag: '2027 새해 세일',
      period: '1.1 ~ 1.7',
      strip: '새해 <em>특가</em> 최대 60%',
      start: '2027-01-01T00:00:00+09:00',
      end: '2027-01-07T23:59:59+09:00'
    }
  ];

  var SITE = 'https://jikguguide.com';

  /* ====================================================================
     0. GA4 이벤트 (JGTrack) — 사이트 공통
        view_item · select_item · affiliate_click · coupon_copy
        site_search · filter_use · share_click · calculator_use
     모든 이벤트에 item_id · item_name · item_category · placement(또는
     item_list_name) · traffic_source 를 함께 보낸다.
     ==================================================================== */
  var JGTrack = (function () {
    var TRAFFIC_KEY = 'jg-traffic';
    var UTM_KEY = 'jg-utm';
    var UTM_KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content'];
    var trafficCache = null;

    function qs(name) {
      try {
        return new URLSearchParams(location.search).get(name) || '';
      } catch (e) {
        return '';
      }
    }

    /* 이 페이지 주소에 붙은 UTM 값 (utm_source · utm_medium · utm_campaign · utm_content) */
    function utmFromUrl() {
      var out = {};
      for (var i = 0; i < UTM_KEYS.length; i++) {
        var v = qs(UTM_KEYS[i]);
        if (v) out[UTM_KEYS[i]] = v;
      }
      return out;
    }

    /* 세션 첫 진입의 UTM을 기억한다 — 랜딩 이후 다른 페이지에서 보내는 이벤트에도 캠페인·콘텐츠가 실린다 */
    function utm() {
      var stored = {};
      try { stored = JSON.parse(sessionStorage.getItem(UTM_KEY) || '{}') || {}; } catch (e) { stored = {}; }
      var now = utmFromUrl();
      var hasNow = false;
      for (var k in now) {
        if (Object.prototype.hasOwnProperty.call(now, k)) { stored[k] = now[k]; hasNow = true; }
      }
      if (hasNow) {
        try { sessionStorage.setItem(UTM_KEY, JSON.stringify(stored)); } catch (e) {}
      }
      return stored;
    }

    function computeTraffic() {
      var src = qs('utm_source');
      var med = qs('utm_medium');
      var cmp = qs('utm_campaign');
      var cnt = qs('utm_content');
      if (src) {
        return 'utm:' + src + (med ? '/' + med : '') + (cmp ? '/' + cmp : '') + (cnt ? '/' + cnt : '');
      }
      var ref = document.referrer || '';
      if (!ref) return 'direct';
      var host = '';
      try { host = new URL(ref).hostname.replace(/^www\./, ''); } catch (e) { host = ''; }
      if (!host) return 'direct';
      if (/^localhost$|^127\./.test(host) || host === location.hostname) return 'internal';
      if (/google\./.test(host)) return 'referrer:google';
      if (/naver\./.test(host)) return 'referrer:naver';
      if (/tistory\./.test(host)) return 'referrer:tistory';
      if (/youtube\.|youtu\.be/.test(host)) return 'referrer:youtube';
      if (/instagram\./.test(host)) return 'referrer:instagram';
      if (/facebook\.|fb\.me/.test(host)) return 'referrer:facebook';
      if (/(^|\.)x\.com$|twitter\.|t\.co$/.test(host)) return 'referrer:x';
      if (/daum\.|kakao|band\./.test(host)) return 'referrer:daum';
      if (/linktr\.ee/.test(host)) return 'referrer:linktree';
      return 'referrer:' + host;
    }

    /* 세션 첫 진입의 유입 경로를 유지한다(내부 이동으로 referrer 가 사라져도 같은 값). */
    function traffic() {
      if (trafficCache) return trafficCache;
      var stored = '';
      try { stored = sessionStorage.getItem(TRAFFIC_KEY) || ''; } catch (e) { stored = ''; }
      var now = computeTraffic();
      if (!stored || (now !== 'direct' && now !== 'internal')) {
        trafficCache = now;
        try { sessionStorage.setItem(TRAFFIC_KEY, now); } catch (e) {}
      } else {
        trafficCache = stored;
      }
      return trafficCache;
    }

    /* 2026-12-29 AI 팀 개편 ④ — 채널별 클릭 추적 분리
       source_channel: utm_source 우선, 없으면 referrer → youtube / tistory / naver / daum / google / linktree / x / direct */
    function sourceChannel() {
      var u = utm();
      var us = String(u.utm_source || '').toLowerCase().trim();
      if (us) {
        if (/youtube|youtu\.be|shorts/.test(us)) return 'youtube';
        if (/tistory/.test(us)) return 'tistory';
        if (/naver/.test(us)) return 'naver';
        if (/daum|kakao|band/.test(us)) return 'daum';
        if (/google|gsc/.test(us)) return 'google';
        if (/linktr|linktree/.test(us)) return 'linktree';
        if (/^x$|^twitter$/.test(us)) return 'x';
        if (/instagram/.test(us)) return 'instagram';
        if (/facebook|^fb$/.test(us)) return 'facebook';
        return us.replace(/[^a-z0-9_-]/g, '').slice(0, 24) || 'other';
      }
      var t = traffic();
      if (t === 'direct' || t === 'internal') return t;
      if (t.indexOf('referrer:') === 0) {
        var ref = t.slice(9);
        if (/^google|google\./.test(ref)) return 'google';
        if (/^naver|naver\./.test(ref)) return 'naver';
        if (/^tistory|tistory\./.test(ref)) return 'tistory';
        if (/^daum|^kakao|daum\.|kakao|band/.test(ref)) return 'daum';
        if (/^youtube|^youtu|youtube\.|youtu\.be/.test(ref)) return 'youtube';
        if (/^linktree|linktr\.ee/.test(ref)) return 'linktree';
        if (/^x$|(^|\.)x\.com$|^twitter|twitter\.|t\.co$/.test(ref)) return 'x';
        if (/^instagram|instagram\./.test(ref)) return 'instagram';
        if (/^facebook|facebook\.|fb\.me/.test(ref)) return 'facebook';
        return 'other';
      }
      return 'direct';
    }

    /* 봇·헤드리스 신호 — GA4 탐색에서 실사용자만 분리할 수 있게 client_type / is_likely_bot 로 남긴다.
       (webdriver, HeadlessChrome·Playwright·크롤러 UA, 비어 있는 languages, 0 크기 화면) */
    var BOT_UA = /HeadlessChrome|PhantomJS|SlimerJS|Playwright|Puppeteer|Electron\/.*Headless|bot\b|crawler|spider|slurp|bingpreview|googlebot|bingbot|yandexbot|baiduspider|duckduckbot|semrush|ahrefs|mj12|facebookexternalhit|embedly|pinterest|whatsapp|slackbot|telegrambot|discordbot|linespider|daumoa|yeti|uptimerobot|statuscake/i;
    function isLikelyBot() {
      try {
        if (navigator.webdriver === true) return true;
        var ua = String(navigator.userAgent || '');
        if (BOT_UA.test(ua)) return true;
        if (typeof navigator.languages !== 'undefined' && navigator.languages && navigator.languages.length === 0) return true;
        if (typeof screen !== 'undefined' && screen && (screen.width === 0 || screen.height === 0)) return true;
      } catch (e) {}
      return false;
    }
    function clientType() { return isLikelyBot() ? 'bot' : 'human'; }

    /* placement 를 분석용 표준 구분으로 묶는다 — product_hero / sticky_bar / card / floating_fab / guide_table / compare_table / coupon_box / drops */
    function placementGroup(raw) {
      var p = String(raw || '');
      if (!p) return '';
      if (/^tool_rec/.test(p)) return 'tool_rec';
      if (p === 'product_hero' || p === 'product_cta' || p === 'product_page') return 'product_hero';
      if (p === 'sticky_bar' || p === 'sticky_cta') return 'sticky_bar';
      if (p === 'floating_fab') return 'floating_fab';
      if (p === 'share_bar' || p === 'share_click') return 'share_bar';
      if (/compare/i.test(p)) return 'compare_table';
      if (/coupon|_code$/i.test(p)) return 'coupon_box';
      if (/^drops_/i.test(p)) return 'drops';
      if (/^content_card_cta$|^card$|^content_grid$|^home_|^card_/i.test(p)) return 'card';
      if (/^charger_|^temu_deals_|^guide_temu/i.test(p)) return 'guide_table';
      return p;
    }

    function pageItem() {
      var b = document.body;
      if (!b || !b.getAttribute) return null;
      var id = b.getAttribute('data-jg-item-id');
      if (!id) return null;
      return {
        item_id: id,
        item_name: b.getAttribute('data-jg-item-name') || '',
        item_category: b.getAttribute('data-jg-item-category') || '',
        placement: b.getAttribute('data-jg-placement') || 'product_page'
      };
    }

    /* 클릭 대상에서 상품 정보를 찾는다: data 속성 → /p/{n}/ 링크 → 페이지 상품 */
    function itemAt(el) {
      var out = {};
      var box = el && el.closest ? el.closest('[data-item-id]') : null;
      if (box) {
        out.item_id = box.getAttribute('data-item-id') || '';
        out.item_name = box.getAttribute('data-item-name') || '';
        out.item_category = box.getAttribute('data-item-category') || '';
        out.placement = box.getAttribute('data-placement') || box.getAttribute('data-jg-placement') || '';
        out.item_list_name = box.getAttribute('data-item-list-name') || box.getAttribute('data-list-name') || '';
      } else {
        var a = el && el.closest ? el.closest('a[href*="/p/"]') : null;
        var m = a ? String(a.getAttribute('href') || '').match(/\/p\/(\d+)\//) : null;
        if (m) out.item_id = m[1];
      }
      var page = pageItem();
      if (page) {
        for (var k in page) {
          if (!out[k]) out[k] = page[k];
        }
      }
      return out;
    }

    function normalize(params) {
      var out = {};
      for (var k in params) {
        if (!Object.prototype.hasOwnProperty.call(params, k)) continue;
        var v = params[k];
        if (v === undefined || v === null || v === '') continue;
        out[k] = v;
      }
      if (!out.traffic_source) out.traffic_source = traffic();
      var u = utm();
      for (var i = 0; i < UTM_KEYS.length; i++) {
        var uk = UTM_KEYS[i];
        if (!out[uk] && u[uk]) out[uk] = u[uk];
      }
      if (!out.placement && out.item_list_name) out.placement = out.item_list_name;
      if (out.placement && !out.placement_group) out.placement_group = placementGroup(out.placement);
      if (out.item_id && !out.product_id) out.product_id = String(out.item_id);
      if (!out.source_channel) out.source_channel = sourceChannel();
      if (!out.client_type) out.client_type = clientType();
      if (out.is_likely_bot === undefined) out.is_likely_bot = isLikelyBot();
      return out;
    }

    function send(name, params) {
      var payload = normalize(params || {});
      if (typeof window.gtag === 'function') window.gtag('event', name, payload);
      return payload;
    }

    /* 상품 링크 클릭 — select_item + (제휴 링크면) affiliate_click
       알리익스프레스(s.click·aliexpress.com) · 테무(temu.to·temu.com) 모두 제휴 클릭으로 보낸다.
       affiliate_network · platform 으로 어느 플랫폼 클릭인지 구분한다(aliexpress / temu). */
    function productClick(el, placement, extra) {
      var p = itemAt(el);
      if (placement) p.placement = placement;
      var a = el && el.closest ? el.closest('a[href]') : null;
      var href = a ? a.getAttribute('href') || '' : '';
      p.link_url = href;
      if (p.item_id || p.item_name) send('select_item', p);
      var network = '';
      if (/s\.click\.aliexpress\.com|aliexpress\.com/.test(href)) network = 'aliexpress';
      else if (/temu\.to\/|temu\.com/.test(href)) network = 'temu';
      if (network) {
        p.affiliate_network = network;
        p.platform = network;
        p.merchant = network;
        if (p.item_id) p.product_id = String(p.item_id);
        p.source_channel = sourceChannel();
        if (p.placement && !p.placement_group) p.placement_group = placementGroup(p.placement);
        if (extra) {
          for (var k in extra) {
            if (Object.prototype.hasOwnProperty.call(extra, k) && extra[k] !== undefined && extra[k] !== null && extra[k] !== '') p[k] = extra[k];
          }
        }
        send('affiliate_click', p);
      }
      return p;
    }

    return {
      traffic: traffic,
      utm: utm,
      sourceChannel: sourceChannel,
      isLikelyBot: isLikelyBot,
      clientType: clientType,
      placementGroup: placementGroup,
      itemAt: itemAt,
      pageItem: pageItem,
      normalize: normalize,
      send: send,
      productClick: productClick
    };
  })();

  window.JGTrack = JGTrack;

  function ts(iso) { return Date.parse(iso); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  /* 지금이 어느 세일 구간인지: live(진행 중) · soon(다음 세일 전) · none(일정 모두 지남) */
  function phaseAt(now) {
    var i, s;
    for (i = 0; i < SALES.length; i++) {
      s = SALES[i];
      if (now >= ts(s.start) && now <= ts(s.end)) {
        return { state: 'live', sale: s, target: ts(s.end) };
      }
    }
    for (i = 0; i < SALES.length; i++) {
      s = SALES[i];
      if (now < ts(s.start)) return { state: 'soon', sale: s, target: ts(s.start) };
    }
    return { state: 'none', sale: null, target: 0 };
  }

  function split(ms) {
    var t = Math.max(0, Math.floor(ms / 1000));
    return {
      d: Math.floor(t / 86400),
      h: Math.floor((t % 86400) / 3600),
      m: Math.floor((t % 3600) / 60),
      s: t % 60
    };
  }

  function labelOf(ph) {
    if (!ph.sale) return '다음 세일 일정 준비 중';
    return ph.sale.name + (ph.state === 'live' ? ' 마감까지' : ' 오픈까지');
  }

  function timeText(p, withDay) {
    var out = [];
    if (withDay && p.d > 0) out.push(p.d + '일');
    out.push(pad(p.h) + '시간', pad(p.m) + '분', pad(p.s) + '초');
    return out.join(' ');
  }

  /* 상단 배너용 짧은 표기 — 하루 이상 남으면 '3일 05:12:33' */
  function stripText(p) {
    if (p.d > 0) return p.d + '일 ' + pad(p.h) + ':' + pad(p.m) + ':' + pad(p.s);
    return timeText(p, false);
  }

  /* ---------------- 배지형 카운트다운 [data-countdown] ---------------- */
  function unitHTML(key, val, suffix) {
    return '<span class="cd-u"><b data-cd="' + key + '">' + val + '</b>' + suffix + '</span>';
  }

  function paintBadge(el, ph, p) {
    if (ph.state === 'none') {
      el.innerHTML =
        '<span class="cd-label">다음 세일 일정 준비 중</span>' +
        '<span class="cd-note">새 일정은 유튜브·블로그에서 가장 먼저 공개돼요</span>';
      return;
    }
    var html =
      '<span class="cd-ico" aria-hidden="true">🔥</span>' +
      '<span class="cd-label">' + esc(labelOf(ph)) + '</span>' +
      '<span class="cd-time">';
    if (p.d > 0) html += unitHTML('d', p.d, '일');
    html += unitHTML('h', pad(p.h), '시간');
    html += unitHTML('m', pad(p.m), '분');
    html += unitHTML('s', pad(p.s), '초');
    html += '<span class="cd-left">남음</span></span>';
    el.innerHTML = html;
  }

  /* ---------------- 상단 프로모션 배너 [data-promo-strip] ---------------- */
  function mmdd(iso) { return iso.slice(5, 10).replace('-', '/'); }
  function rangeShort(sale) {
    return mmdd(sale.start) + '~' + sale.end.slice(8, 10);
  }

  function paintStrip(el, ph, p) {
    var tag = el.querySelector('.ps-tag');
    var txt = el.querySelector('.ps-txt');
    var cta = el.querySelector('.ps-cta');
    var arrow = cta ? cta.querySelector('svg') : null;

    if (tag) {
      var bolt = tag.querySelector('svg');
      tag.textContent = '';
      if (bolt) tag.appendChild(bolt);
      tag.appendChild(document.createTextNode(ph.sale ? ph.sale.tag : '알리 세일 일정'));
    }

    if (txt) {
      if (ph.state === 'live') {
        txt.innerHTML = '<b>~' + mmdd(ph.sale.end) + '</b> ' + ph.sale.strip +
          ' · 마감까지 <span class="ps-cd-num" data-cd-strip>' + stripText(p) + '</span>';
      } else if (ph.state === 'soon') {
        txt.innerHTML = '<b>' + esc(rangeShort(ph.sale)) + '</b> ' + ph.sale.strip +
          ' · 오픈까지 <span class="ps-cd-num" data-cd-strip>' + stripText(p) + '</span>';
      } else {
        txt.innerHTML = '<b>매일 19:00</b> 새 특가 영상 · 알리 세일 일정은 영상·블로그에서 가장 먼저';
      }
    }

    if (cta) {
      var label = ph.state === 'live' ? '할인코드 받기' : '일정 보기';
      cta.textContent = '';
      cta.appendChild(document.createTextNode(label + ' '));
      if (arrow) cta.appendChild(arrow);
    }

    el.setAttribute(
      'aria-label',
      ph.sale
        ? ph.sale.name + ' ' + ph.sale.period + ' — 일정·할인코드·제품 모아보기'
        : '직구가이드 — 알리익스프레스 특가·할인코드 모아보기'
    );
  }

  /* ---------------- 프로모션 링크의 [진행 중]/[예정] 표시 ---------------- */
  function paintSaleStatus(el) {
    if (el.__base == null) el.__base = el.textContent.replace(/^\s*\[[^\]]*\]\s*/, '');
    var id = el.getAttribute('data-sale-status');
    var now = Date.now();
    var state = '종료';
    for (var i = 0; i < SALES.length; i++) {
      if (SALES[i].id !== id) continue;
      if (now < ts(SALES[i].start)) state = '예정';
      else if (now <= ts(SALES[i].end)) state = '진행 중';
      else state = '종료';
    }
    el.textContent = '[' + state + '] ' + el.__base;
  }

  /* 프로모션 카드 제목 — [진행 중]/[예정] 이 바뀌면 제목도 따라간다 */
  function paintHeadline(el, ph) {
    if (ph.state === 'none' || !ph.sale) {
      el.textContent = '12월 세일 일정 · 다음 세일 준비 중';
      return;
    }
    el.textContent = ph.sale.name + (ph.state === 'live' ? ' 진행 중' : ' 오픈 예정') +
      ' (' + ph.sale.period + ')';
  }

  /* ---------------- 렌더 루프 ---------------- */
  var badgeEls = [];
  var stripEl = null;
  var statusEls = [];
  var headlineEls = [];

  function tick() {
    if (document.hidden) return;
    var now = Date.now();
    var ph = phaseAt(now);
    var p = split(ph.target - now);
    var key = ph.state + ':' + (ph.sale ? ph.sale.id : '');

    for (var i = 0; i < badgeEls.length; i++) {
      var el = badgeEls[i];
      var needDay = p.d > 0 && ph.state !== 'none';
      var changed = el.__key !== key || (!!el.querySelector('[data-cd="d"]') !== needDay);
      if (changed) {
        paintBadge(el, ph, p);
        el.__key = key;
        continue;
      }
      var h = el.querySelector('[data-cd="h"]');
      var m = el.querySelector('[data-cd="m"]');
      var s = el.querySelector('[data-cd="s"]');
      var d = el.querySelector('[data-cd="d"]');
      if (d) d.textContent = String(p.d);
      if (h) h.textContent = pad(p.h);
      if (m) m.textContent = pad(p.m);
      if (s) s.textContent = pad(p.s);
    }

    if (stripEl) {
      var stripNum = stripEl.querySelector('[data-cd-strip]');
      // 일정이 모두 지난 상태에서는 표시할 숫자가 없어 다시 그리지 않는다
      if (stripEl.__key !== key || (!stripNum && ph.state !== 'none')) {
        paintStrip(stripEl, ph, p);
        stripEl.__key = key;
      } else if (stripNum) {
        // 일정이 모두 지난 뒤에는 paintStrip 이 카운트다운 요소를 만들지 않으므로 null 을 피한다
        stripNum.textContent = stripText(p);
      }
    }

    for (var j = 0; j < statusEls.length; j++) {
      if (statusEls[j].__key !== key) {
        paintSaleStatus(statusEls[j]);
        statusEls[j].__key = key;
      }
    }

    for (var k = 0; k < headlineEls.length; k++) {
      if (headlineEls[k].__key !== key) {
        paintHeadline(headlineEls[k], ph);
        headlineEls[k].__key = key;
      }
    }
  }

  /* ====================================================================
     2. 공유 — 모바일 navigator.share / 데스크톱·미지원 클립보드 복사
     ==================================================================== */
  var toastTimer = 0;

  function toastEl() {
    var el = document.getElementById('toast');
    if (el) return el;
    el = document.createElement('div');
    el.className = 'toast';
    el.id = 'jg-share-toast';
    el.setAttribute('role', 'status');
    el.setAttribute('aria-live', 'polite');
    document.body.appendChild(el);
    return el;
  }

  function toast(msg) {
    var el = toastEl();
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove('show'); }, 2600);
  }

  function copyText(text) {
    return new Promise(function (resolve) {
      var legacy = function () {
        var ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.top = '-1000px';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
        document.body.removeChild(ta);
        resolve(ok);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { resolve(true); }, legacy);
      } else {
        legacy();
      }
    });
  }

  function payloadOf(btn) {
    var url = btn.getAttribute('data-share-url');
    if (!url) url = location.href.split('#')[0];
    return {
      title: btn.getAttribute('data-share-title') || document.title,
      text: btn.getAttribute('data-share-text') || '',
      url: url,
      type: btn.getAttribute('data-share-type') || 'page',
      id: btn.getAttribute('data-share-id') || ''
    };
  }

  function nativeShareOK() {
    if (!navigator.share || typeof navigator.share !== 'function') return false;
    var ua = navigator.userAgent || '';
    if (/Android|iPhone|iPad|iPod|Mobile|SamsungBrowser/i.test(ua)) return true;
    // iPadOS 13+ 는 Macintosh 로 보고된다
    if (navigator.maxTouchPoints > 1 && /Macintosh/.test(ua)) return true;
    return !!(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
  }

  /* 공유 클릭 — share_click (method: navigator_share / copy_link / copy_line) */
  function track(method, d, extra) {
    var page = JGTrack.itemAt(document.body) || {};
    var params = {
      method: method,
      content_type: d.type || 'page',
      item_id: d.id || page.item_id || '',
      item_name: String(d.title || page.item_name || '').slice(0, 90),
      item_category: page.item_category || '',
      item_list_name: page.item_list_name || '',
      link_url: d.url,
      placement: 'share_bar'
    };
    if (extra) {
      for (var k in extra) {
        if (Object.prototype.hasOwnProperty.call(extra, k)) params[k] = extra[k];
      }
    }
    JGTrack.send('share_click', params);
  }

  var COPY_TOAST = '링크가 복사됐어요! 단톡방·커뮤니티에 붙여넣기 하세요';

  function copyAndToast(d) {
    copyText(d.title + '\n' + d.text + '\n' + d.url).then(function (ok) {
      if (!ok) {
        toast('자동 복사가 막혔어요. 주소창의 링크를 복사해 주세요');
        return;
      }
      track('copy_link', d);
      toast(COPY_TOAST);
    });
  }

  function doShare(btn) {
    var d = payloadOf(btn);
    if (nativeShareOK()) {
      try {
        navigator.share({ title: d.title, text: d.text, url: d.url }).then(function () {
          track('navigator_share', d);
        }, function (err) {
          if (err && err.name === 'AbortError') return; // 사용자가 공유를 취소
          copyAndToast(d);
        });
      } catch (e) {
        copyAndToast(d);
      }
      return;
    }
    copyAndToast(d);
  }

  function doCopyLine(btn) {
    var line = btn.getAttribute('data-share-line') || '';
    if (!line) return;
    var d = payloadOf(btn);
    copyText(line).then(function (ok) {
      if (!ok) {
        toast('자동 복사가 막혔어요. 길게 눌러 복사해 주세요');
        return;
      }
      track('copy_line', d);
      toast(COPY_TOAST);
    });
  }

  /* ====================================================================
     우측 하단 테무 플로팅 버튼 — 클릭할 때 추천 코드를 자동 복사
     · preventDefault 하지 않는다: 새 창 이동은 기본 동작 그대로
     · 클릭 제스처 안에서 동기 execCommand 복사 → iOS Safari 포함 최대한 확실히
     · 안내는 하단 미니 토스트(.jg-fab-toast)로 2.4초간
     ==================================================================== */
  var fabToastTimer = 0;

  function fabToastEl() {
    var el = document.getElementById('jg-fab-toast');
    if (el) return el;
    el = document.createElement('div');
    el.className = 'jg-fab-toast';
    el.id = 'jg-fab-toast';
    el.setAttribute('role', 'status');
    el.setAttribute('aria-live', 'polite');
    document.body.appendChild(el);
    return el;
  }

  function fabToast(msg) {
    try {
      var el = fabToastEl();
      el.textContent = msg;
      if (document.querySelector && document.querySelector('.jg-fab--bar')) el.classList.add('jg-fab-toast--bar');
      el.classList.add('show');
      clearTimeout(fabToastTimer);
      fabToastTimer = setTimeout(function () { el.classList.remove('show'); }, 2400);
    } catch (e) {}
  }

  /* 클릭 제스처 안에서 동기로 실행하는 복사(execCommand) — iOS Safari 등에서도 사용자 제스처 유지 */
  function copyTextSync(text) {
    var ok = false;
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.top = '-1000px';
      ta.style.left = '-1000px';
      ta.style.opacity = '0';
      ta.style.fontSize = '16px';
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      try { ta.setSelectionRange(0, text.length); } catch (e) {}
      try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      document.body.removeChild(ta);
    } catch (e) { ok = false; }
    return ok;
  }

  /* 테무 플로팅 버튼 클릭 → 추천 코드 복사. GA4 affiliate_click 에 함께 실을 파라미터를 돌려준다. */
  function copyFabCode(el) {
    var code = '';
    try { code = el.getAttribute('data-copy-code') || ''; } catch (e) { code = ''; }
    if (!code) return null;
    var syncOK = copyTextSync(code);
    var hasAsync = !!(navigator.clipboard && navigator.clipboard.writeText);
    var copiedMsg = '추천 코드 ' + code + ' 복사됨 · 테무 앱에서 붙여넣기';
    var fallbackMsg = '추천 코드: ' + code;
    if (syncOK) {
      if (hasAsync) { try { navigator.clipboard.writeText(code).then(function () {}, function () {}); } catch (e) {} }
      fabToast(copiedMsg);
      return { copy_code: code, copy_result: 'sync' };
    }
    if (hasAsync) {
      fabToast(copiedMsg);
      try {
        navigator.clipboard.writeText(code).then(function () {}, function () { fabToast(fallbackMsg); });
      } catch (e) { fabToast(fallbackMsg); }
      return { copy_code: code, copy_result: 'clipboard_api' };
    }
    fabToast(fallbackMsg);
    return { copy_code: code, copy_result: 'failed' };
  }

  /* ====================================================================
     3. GA4 이벤트 위임 — 상품 클릭·제휴 클릭·쿠폰 복사
     ==================================================================== */
  function trackDelegatedClicks() {
    document.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;

      /* 쿠폰 복사 */
      var cp = t.closest('[data-copy]');
      if (cp) {
        var code = cp.getAttribute('data-copy') || '';
        var done = function () {
          var label = cp.querySelector('span');
          if (label) label.textContent = '복사됨!';
          toast(code ? '할인코드 ' + code + ' 복사했어요' : '복사했어요');
        };
        copyText(code).then(function (ok) { if (ok) done(); });
        var cpParams = JGTrack.itemAt(cp);
        cpParams.coupon_code = code;
        cpParams.placement = cp.getAttribute('data-placement') || cpParams.placement || 'coupon_box';
        var cpPlatform = cp.getAttribute('data-platform');
        if (cpPlatform) cpParams.platform = cpPlatform;
        JGTrack.send('coupon_copy', cpParams);
        return;
      }

      /* 제품 카드·상품 링크 클릭 */
      var product = t.closest('[data-jg-select], .card-link, .rel-card, .rec-card, .hp-item, .show-cta, .buy, .pick-name, .pick-img, .qna-link');
      if (product) {
        var placement = product.getAttribute('data-placement') || product.getAttribute('data-jg-placement') || '';
        var a = product.closest('a[href]') || product;
        var href = a.getAttribute('href') || '';
        if (/\/p\/\d+\//.test(href) || /s\.click\.aliexpress\.com|aliexpress\.com/.test(href)) {
          JGTrack.productClick(product, placement);
        }
        return;
      }

      /* 그 밖의 제휴 링크(본문·표 안의 구매 버튼 — 알리익스프레스·테무 포함)
         우측 하단 플로팅 버튼처럼 anchor 자체에 data-placement 가 있으면 그것을 placement 로 싣는다. */
      var aff = t.closest('a[href*="s.click.aliexpress.com"], a[href*="aliexpress.com"], a[href*="temu.to/"], a[href*="temu.com/"]');
      if (aff) {
        var extra = null;
        if (aff.getAttribute && aff.getAttribute('data-copy-code')) extra = copyFabCode(aff);
        JGTrack.productClick(aff, aff.getAttribute('data-placement') || aff.getAttribute('data-ga') || '', extra);
      }
    }, true);
  }

  /* 카드 노출 — view_item (한 카드당 1회, 최대 32개) */
  function watchImpressions(root) {
    var scope = root && root.querySelectorAll ? root : document;
    var nodes = Array.prototype.slice.call(scope.querySelectorAll('[data-jg-view]'));
    if (!nodes.length) return;
    var cap = 32;
    var fire = function (el) {
      if (el.__jgSeen) return;
      el.__jgSeen = true;
      if (window.__jgViewCount >= cap) return;
      window.__jgViewCount = (window.__jgViewCount || 0) + 1;
      var p = JGTrack.itemAt(el);
      p.placement = el.getAttribute('data-placement') || p.placement || 'home_grid';
      p.item_list_name = el.getAttribute('data-item-list-name') || el.getAttribute('data-list-name') || p.item_list_name || 'home_grid';
      JGTrack.send('view_item', p);
    };
    if (!('IntersectionObserver' in window)) {
      nodes.slice(0, 8).forEach(fire);
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        io.unobserve(en.target);
        fire(en.target);
      });
    }, { rootMargin: '0px 0px -10% 0px', threshold: 0.35 });
    nodes.forEach(function (n) { io.observe(n); });
  }

  /* 상품 상세 페이지 — 진입 시 view_item 1회 */
  function trackPageViewItem() {
    var page = JGTrack.pageItem();
    if (!page) return;
    JGTrack.send('view_item', page);
  }

  /* ---------------- UI 보조 (2026-12-24) ----------------
     · 문서형 페이지 내비: 스크롤 시 그림자, 모바일에서 현재 페이지 링크가 가운데로 오도록
     · .reveal 안전망: 화면 안에 들어왔는데 IntersectionObserver 가 놓친 섹션이 영영 숨지 않게 */
  function initUiPolish() {
    try {
      var docNav = document.querySelector('.doc-nav');
      if (docNav) {
        var onScroll = function () { docNav.classList.toggle('scrolled', (window.pageYOffset || 0) > 4); };
        window.addEventListener('scroll', onScroll, { passive: true });
        onScroll();
        var active = docNav.querySelector('.doc-link.is-active');
        var links = docNav.querySelector('.doc-links');
        if (active && links && links.scrollWidth > links.clientWidth + 4 && links.getBoundingClientRect) {
          var lr = links.getBoundingClientRect();
          var ar = active.getBoundingClientRect();
          // 현재 페이지 링크가 화면 밖일 때만 가운데로 (첫 링크가 잘리지 않게)
          if (ar.left < lr.left + 8 || ar.right > lr.right - 8) {
            var rel = ar.left - lr.left + links.scrollLeft;
            var max = links.scrollWidth - links.clientWidth;
            links.scrollLeft = Math.max(0, Math.min(max, rel - (links.clientWidth - ar.width) / 2));
          }
        }
        // 가로로 스크롤된 상태면 왼쪽 페이드(로고 옆에서 링크가 잘려 보이는 것 완화) — 2027-01-01 저녁 점검
        if (links && links.classList) {
          var syncLeftFade = function () { links.classList.toggle('has-left-fade', links.scrollLeft > 4); };
          links.addEventListener('scroll', syncLeftFade, { passive: true });
          syncLeftFade();
        }
      }
      var revealFallback = function () {
        var vh = window.innerHeight || document.documentElement.clientHeight || 800;
        var els = document.querySelectorAll('.reveal:not(.is-visible)');
        for (var i = 0; i < els.length; i++) {
          var r = els[i].getBoundingClientRect();
          if (r.height && r.top < vh && r.bottom > 0) els[i].classList.add('is-visible');
        }
      };
      window.setTimeout(revealFallback, 900);
      window.addEventListener('scroll', function () {
        window.clearTimeout(revealFallback._t);
        revealFallback._t = window.setTimeout(revealFallback, 140);
      }, { passive: true });
    } catch (e) {}
  }

  /* ---------------- 시작 ---------------- */
  function boot() {
    /* GA4 유저 속성 — 실사용자/봇 구분과 대표 유입 채널 (탐색에서 필터·세그먼트로 사용) */
    try {
      if (typeof window.gtag === 'function') {
        window.gtag('set', 'user_properties', {
          client_type: JGTrack.clientType(),
          is_likely_bot: JGTrack.isLikelyBot(),
          source_channel: JGTrack.sourceChannel()
        });
      }
    } catch (e) {}
    badgeEls = Array.prototype.slice.call(document.querySelectorAll('[data-countdown]'));
    stripEl = document.querySelector('[data-promo-strip]');
    statusEls = Array.prototype.slice.call(document.querySelectorAll('[data-sale-status]'));
    headlineEls = Array.prototype.slice.call(document.querySelectorAll('[data-sale-headline]'));

    trackDelegatedClicks();
    watchImpressions();
    trackPageViewItem();
    initUiPolish();

    document.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      var share = t.closest('[data-share]');
      if (share) {
        e.preventDefault();
        doShare(share);
        return;
      }
      var line = t.closest('[data-share-line]');
      if (line) {
        e.preventDefault();
        doCopyLine(line);
      }
    });

    if (badgeEls.length || stripEl || statusEls.length || headlineEls.length) {
      tick();
      setInterval(tick, 1000);
      document.addEventListener('visibilitychange', function () {
        if (!document.hidden) tick();
      });
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  // 다른 스크립트(홈 app.js)가 공유·카드 노출 추적을 쓸 때 여는 최소 창구
  window.JGShare = {
    toast: toast,
    site: SITE,
    copyText: copyText,
    observeImpressions: watchImpressions,
    track: track,
    productClick: function (el, placement, extra) { return JGTrack.productClick(el, placement, extra); }
  };
})();

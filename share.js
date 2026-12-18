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
      name: '페이데이',
      tag: '12월 페이데이',
      period: '12.25 ~ 12.28',
      strip: '월말 <em>특가</em>',
      start: '2026-12-25T00:00:00+09:00',
      end: '2026-12-28T23:59:59+09:00'
    }
  ];

  var SITE = 'https://jikguguide.com';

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
        ? '12월 알리 세일 — ' + ph.sale.name + ' ' + ph.sale.period + ' · 할인코드와 제품 모아보기'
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
      } else {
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

  function track(method, d, extra) {
    if (typeof window.gtag !== 'function') return;
    var opts = {
      method: method,
      content_type: d.type,
      item_id: d.id,
      item_name: String(d.title).slice(0, 90),
      link_url: d.url
    };
    if (extra) {
      for (var k in extra) {
        if (Object.prototype.hasOwnProperty.call(extra, k)) opts[k] = extra[k];
      }
    }
    window.gtag('event', 'share', opts);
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

  /* ---------------- 시작 ---------------- */
  function boot() {
    badgeEls = Array.prototype.slice.call(document.querySelectorAll('[data-countdown]'));
    stripEl = document.querySelector('[data-promo-strip]');
    statusEls = Array.prototype.slice.call(document.querySelectorAll('[data-sale-status]'));
    headlineEls = Array.prototype.slice.call(document.querySelectorAll('[data-sale-headline]'));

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

  // 다른 스크립트(홈 app.js)가 할인코드 목록으로 공유 문구를 채울 때 쓰는 최소 창구
  window.JGShare = { toast: toast, site: SITE };
})();

/* 직구가이드 딜 허브 — app.js
   데이터: data/products.json (tools/build_products.py 로 시트에서 생성)
   할인코드: data/codes.json (없거나 비어 있으면 '코드 준비 중' 안내) */
(() => {
  'use strict';

  const PAGE = 48;               // 한 번에 그리는 카드 수
  const $ = (sel, el = document) => el.querySelector(sel);
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------------- 스크롤 등장(리빌) ---------------- */
  let revealIO = null;

  function setupReveal() {
    const els = document.querySelectorAll('.reveal:not(.is-visible)');
    if (reduceMotion || !('IntersectionObserver' in window)) {
      els.forEach((el) => el.classList.add('is-visible'));
      return;
    }
    revealIO = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (!en.isIntersecting) return;
        en.target.classList.add('is-visible');
        revealIO.unobserve(en.target);
      });
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0 });
    els.forEach((el) => revealIO.observe(el));
  }

  function revealCards(container) {
    container.querySelectorAll('.card:not(.reveal)').forEach((el, i) => {
      el.classList.add('reveal');
      el.style.setProperty('--d', `${Math.min(i, 8) * 40}ms`);
      if (revealIO) revealIO.observe(el);
      else el.classList.add('is-visible');
    });
  }

  const state = {
    all: [],
    view: [],
    cat: 'all',
    q: '',
    sort: 'default',
    shown: 0,
    cats: [],
    codes: [],
    altKeywords: null,
    notes: {},
  };

  /* ---------------- 카테고리 아이콘 (인라인 SVG) ---------------- */
  const ICONS = {
    'mini-pc': '<rect x="2.5" y="4.5" width="19" height="12.5" rx="2.2"/><path d="M9 20.5h6M12 17v3.5"/>',
    tech: '<rect x="7" y="7" width="10" height="10" rx="2"/><path d="M10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4"/>',
    power: '<path d="M13 2.5 4.5 13.5h6L9.5 21.5 19 10h-6.5l.5-7.5Z"/>',
    living: '<path d="M9 17.5h6M10 20.5h4M12 2.5a6 6 0 0 0-3.6 10.8c.5.4.8 1 .8 1.6v.6h5.6v-.6c0-.6.3-1.2.8-1.6A6 6 0 0 0 12 2.5Z"/>',
    av: '<rect x="2.5" y="6.5" width="13" height="11" rx="2.2"/><path d="m15.5 11 6-3.2v8.4l-6-3.2z"/>',
    outdoor: '<path d="M12 4 2.5 20h19L12 4Z"/><path d="M12 11 7.5 20h9L12 11Z"/>',
    car: '<path d="M3 15.5v3h2.5v-2h13v2H21v-3l-2-5.5H5l-2 5.5Z"/><path d="M6.5 12.8h11"/><circle cx="7" cy="15" r=".6"/><circle cx="17" cy="15" r=".6"/>',
  };

  /* ---------------- 유틸 ---------------- */
  const hexToRgb = (hex) => {
    const h = hex.replace('#', '');
    const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h, 16);
    return `${(n >> 16) & 255},${(n >> 8) & 255},${n & 255}`;
  };

  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  const norm = (s) => String(s).toLowerCase().replace(/[\s·・.,()\-_/]/g, '');

  /* ---------------- 이미지 alt (네이버 연관검색어 결합) ---------------- */
  function keywordFor(p) {
    const data = state.altKeywords;
    if (data) {
      for (const r of data.subtypes || []) {
        if (r.cat && r.cat !== p.cat) continue;
        try {
          if (new RegExp(r.pattern).test(p.name || '')) return r.keyword;
        } catch (e) { /* 패턴 오류는 건너뛴다 */ }
      }
      const c = (data.categories || {})[p.cat];
      if (c && c.keyword) return c.keyword;
    }
    const cat = state.cats.find((x) => x.id === p.cat);
    return (cat && cat.label) || '알리 직구';
  }

  const cardAlt = (p) => `${p.name} (${keywordFor(p)} · 알리 직구 추천)`;

  const ones = ['', '일', '이', '삼', '사', '오', '육', '칠', '팔', '구'];

  function krwText(n) {
    if (!n) return '';
    if (n < 10000) return `약 ${n.toLocaleString('ko-KR')}원`;
    const man = Math.floor(n / 10000);
    const rest = Math.round((n % 10000) / 1000);
    let manTxt;
    if (man >= 10000) {
      const eok = Math.floor(man / 10000);
      manTxt = `${eok}억 ${man % 10000}만`;
    } else {
      manTxt = `${man}만`;
    }
    return `약 ${manTxt}${rest ? ` ${rest}천` : ''}원`.replace(/\s+/g, ' ');
  }

  const isUsd = (p) => /^\$/.test(p.sale || '');

  function throttle(fn, ms) {
    let t = 0;
    return (...args) => {
      const now = Date.now();
      if (now - t >= ms) { t = now; fn(...args); }
    };
  }

  /* 입력이 멈춘 뒤 한 번만 실행 (마지막 글자까지 반영) */
  function debounce(fn, ms) {
    let timer = 0;
    const run = (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), ms);
    };
    run.cancel = () => clearTimeout(timer);
    return run;
  }

  /* 카드용 경량 썸네일 (assets/products/t/{번호}.webp, tools/build_thumbs.py 생성) */
  function thumbSrc(img) {
    if (!img) return img;
    return String(img).replace('assets/products/', 'assets/products/t/').replace(/\.jpg$/i, '.webp');
  }

  /* ---------------- 데이터 ---------------- */
  async function loadData() {
    const res = await fetch('data/products.json', { cache: 'no-cache' });
    if (!res.ok) throw new Error(`products.json ${res.status}`);
    const data = await res.json();
    state.all = data.products || [];
    state.cats = data.categories || [];
    const fine = $('#fineprint');
    if (fine && data.usdKrw) {
      fine.textContent += ` 달러 표기는 ${data.rateNote} 환율 ${data.usdKrw.toLocaleString('ko-KR')}원으로 환산한 참고 금액입니다.`;
    }
    state.priceChecked = (data.meta && data.meta.priceChecked) || data.priceChecked || '';
    if (fine && state.priceChecked && fine.textContent.indexOf('가격 확인일') === -1) {
      fine.textContent += ` 가격 확인일: ${state.priceChecked}.`;
    }
    // 보조 데이터는 서로 기다리지 않고 병렬로 읽는다
    const [kwRes, ntRes] = await Promise.all([
      fetch('data/naver_keywords.json', { cache: 'no-cache' }).catch(() => null),
      fetch('data/product_notes.json', { cache: 'no-cache' }).catch(() => null),
    ]);
    try {
      state.altKeywords = kwRes && kwRes.ok ? await kwRes.json() : null;
    } catch (e) {
      state.altKeywords = null;
    }
    try {
      const nd = ntRes && ntRes.ok ? await ntRes.json() : null;
      state.notes = (nd && nd.items) || {};
    } catch (e) {
      state.notes = {};
    }
  }

  async function loadCodes() {
    try {
      const res = await fetch('data/codes.json', { cache: 'no-cache' });
      if (!res.ok) return [];
      const data = await res.json();
      // 만료 판정은 KST 기준 — UTC 로 하면 자정~오전 9시 사이 만료 코드가 남는다
      const today = kstDate();
      return (data.codes || []).filter((c) => c && c.code && (!c.from || c.from <= today) && (!c.until || c.until >= today));
    } catch (e) {
      return [];
    }
  }

  /* ---------------- 칩 ---------------- */
  function buildChips() {
    const box = $('#chips');
    const counts = { all: state.all.length };
    for (const p of state.all) counts[p.cat] = (counts[p.cat] || 0) + 1;
    box.innerHTML = state.cats
      .filter((c) => c.id === 'all' || counts[c.id])
      .map((c) => {
        const n = counts[c.id] || 0;
        const sel = c.id === state.cat;
        return `<button type="button" class="chip" role="tab" aria-selected="${sel}" data-cat="${c.id}" tabindex="${sel ? 0 : -1}">
          ${esc(c.label)}<span class="cnt">${n}</span></button>`;
      })
      .join('');
  }

  /* ---------------- 필터·정렬 ---------------- */
  function apply() {
    const q = norm(state.q);
    const cat = state.cat;
    let list = state.all.filter((p) => {
      if (cat !== 'all' && p.cat !== cat) return false;
      if (!q) return true;
      if (q.replace(/\D/g, '') && norm(p.id).includes(q.replace(/\D/g, '')) && /^\d{1,3}$/.test(q.replace(/\D/g, ''))) return true;
      return norm(p.name).includes(q) || norm(p.nameEn).includes(q) || norm(p.feature).includes(q);
    });

    const sort = state.sort;
    if (sort === 'price-asc' || sort === 'price-desc') {
      list = list.slice().sort((a, b) => {
        const av = a.krw ?? Infinity;
        const bv = b.krw ?? Infinity;
        if (av === bv) return a.n - b.n;
        return sort === 'price-asc' ? av - bv : (bv === Infinity ? -1 : av === Infinity ? 1 : bv - av);
      });
    } else if (sort === 'name') {
      list = list.slice().sort((a, b) => a.name.localeCompare(b.name, 'ko'));
    }

    state.view = list;
    state.shown = 0;
    render(true);
    updateResult();
  }

  function updateResult() {
    const el = $('#result');
    const n = state.view.length;
    if (state.q) {
      el.innerHTML = `<b>‘<span class="kw">${esc(state.q)}</span>’</b> 검색 결과 <b>${n}</b>개`;
    } else if (state.cat !== 'all') {
      const label = (state.cats.find((c) => c.id === state.cat) || {}).label || '';
      el.innerHTML = `<b>${esc(label)}</b> <b>${n}</b>개`;
    } else {
      el.innerHTML = `전체 <b>${state.all.length}</b>개 제품`;
    }
  }

  /* ---------------- 카드 ---------------- */
  function rateBadge(p, cls = 'card-rate') {
    const rating = Number(p.rating);
    const hasRating = Number.isFinite(rating) && rating > 0;
    const hasOrders = !!(p.orders && String(p.orders).trim());
    if (!hasRating && !hasOrders) return '';
    const parts = [];
    if (hasRating) {
      parts.push(`<span class="cr-star"><svg viewBox="0 0 24 24" aria-hidden="true" width="10" height="10"><path d="m12 2.6 2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.5 6.1 20.6l1.2-6.5L2.5 9.5l6.6-.9L12 2.6Z" fill="currentColor"/></svg>${rating.toFixed(1)}</span>`);
    }
    if (hasOrders) parts.push(`<span class="cr-sold">${esc(p.orders)} 판매</span>`);
    return `<div class="${cls}" title="알리익스프레스 상품 페이지에서 확인한 실제 평점·판매량입니다">${parts.join('<span class="cr-dot" aria-hidden="true">·</span>')}</div>`;
  }

  function noteBadges(p, limit) {
    const list = (state.notes && state.notes[p.id]) || [];
    if (!list.length) return '';
    const sorted = list.slice().sort((a, b) => (a.priority || 9) - (b.priority || 9)).slice(0, limit || 2);
    return `<div class="card-notes">${sorted.map((n) => `<span class="wbadge wbadge--${esc(n.type || 'plug')}" title="${esc(n.detail || n.label || '')}">${esc(n.label || '')}</span>`).join('')}</div>`;
  }

  function cardHTML(p) {
    const cat = state.cats.find((c) => c.id === p.cat) || { label: '', color: '#6B7280' };
    const rgb = hexToRgb(cat.color);
    const icon = ICONS[p.cat] || ICONS.tech;
    const usd = isUsd(p);
    const krw = p.krw ? krwText(p.krw) : '';
    const reg = p.regular ? `<s class="reg">${esc(p.regular)}</s>` : '';
    const priceExtra = usd && krw ? `<div class="card-krw">${krw}</div>` : '';
    return `<article class="card" data-item-id="${esc(p.id)}" data-item-name="${esc(p.name)}" data-item-category="${esc(cat.label)}" data-item-list-name="home_grid" data-placement="home_grid" data-jg-view>
      <a class="card-link" href="${esc(p.url)}" target="_blank" rel="nofollow sponsored noopener"
         data-placement="home_grid"
         aria-label="${esc(p.name)} — 알리익스프레스에서 현재 판매가 확인 (새 창)">
        <div class="thumb${p.img ? ' has-img' : ''}" data-n="${esc(p.id)}" style="--cr:${rgb}">
          ${p.img
            ? `<img class="thumb-img" src="${esc(thumbSrc(p.img))}" alt="${esc(cardAlt(p))}" width="400" height="400" loading="lazy" decoding="async" onerror="this.parentNode.classList.remove('has-img');this.remove()">`
            : ''}
          <span class="num">${esc(p.id)}</span>
          <span class="thumb-ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">${icon}</svg></span>
          <span class="cat">${esc(cat.label)}</span>
        </div>
        <div class="card-body">
          <h3 class="card-name">${esc(p.name)}</h3>
          ${p.unavailable ? `<div class="card-notes"><span class="wbadge wbadge--un" title="알리 판매 페이지에서 ${esc(p.unavailable.date || '')} 확인">${esc(p.unavailable.badge || '')}</span></div>` : ''}
          ${noteBadges(p, 2)}
          <p class="card-feat">${esc(p.feature || '')}</p>
          ${rateBadge(p)}
          <div class="card-price">
            <span class="sale${usd ? ' usd' : ''}">${esc(p.sale || '가격 확인')}</span>
            ${reg}
          </div>
          ${priceExtra}
          <span class="card-vb">${p.verifiedInUse ? '직접 사용 확인' : '사양·영상 확인'}</span>
          <span class="card-cta">알리 현재가 확인
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>
          </span>
        </div>
      </a>
    </article>`;
  }

  function render(reset) {
    const grid = $('#grid');
    if (reset) {
      grid.innerHTML = '';
      state.shown = 0;
    }
    const slice = state.view.slice(state.shown, state.shown + PAGE);
    if (slice.length) {
      grid.insertAdjacentHTML('beforeend', slice.map(cardHTML).join(''));
      state.shown += slice.length;
    }
    revealCards(grid);
    if (window.JGShare && window.JGShare.observeImpressions) window.JGShare.observeImpressions(grid);
    const empty = $('#empty');
    empty.hidden = state.view.length !== 0;
    grid.hidden = state.view.length === 0;
  }

  function more() {
    if (state.shown >= state.view.length) return;
    render(false);
  }

  /* ---------------- 히어로 추천 패널 ---------------- */
  const HERO_PICKS = [90, 82, 27];
  const HERO_DEALS = { 90: '49% 할인', 82: '50% 할인', 27: '42% 할인' };

  function renderHeroPanel() {
    const box = $('#hp-list');
    if (!box) return;
    const items = HERO_PICKS.map((n) => state.all.find((p) => p.n === n)).filter(Boolean);
    if (!items.length) {
      const panel = $('#hero-panel');
      if (panel) panel.remove();
      return;
    }
    box.innerHTML = items
      .map((p) => {
        const price = [p.sale, p.krw ? krwText(p.krw) : '', HERO_DEALS[p.n] || ''].filter(Boolean).join(' · ');
        return `<a class="hp-item" href="${esc(p.url)}" target="_blank" rel="nofollow sponsored noopener" data-name="${esc(p.name)}">
          <span class="hp-thumb">${p.img ? `<img src="${esc(thumbSrc(p.img))}" alt="${esc(cardAlt(p))}" width="46" height="46" loading="lazy" decoding="async">` : ''}</span>
          <span class="hp-body"><span class="hp-name">${esc(p.name)}</span><span class="hp-price">${esc(price)}</span></span>
          <svg class="hp-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>
        </a>`;
      })
      .join('');
  }

  /* ---------------- 할인코드 ---------------- */
  /* 할인코드 공유 문구는 실제로 노출 중인 코드로 채운다 (만료된 코드가 문구에 남지 않도록) */
  function syncCouponShare() {
    const shareBtn = $('#coupon-share');
    const lineBtn = $('#coupon-share-line');
    const codes = state.codes;
    if (!codes.length) return;
    const until = codes[0].until ? ` (${codes[0].until}까지)` : '';
    const summary = codes.map((c) => `${c.code}${c.label ? ` ${c.label}` : ''}`).join(' · ');
    if (shareBtn) shareBtn.dataset.shareText = `지금 쓸 수 있는 알리익스프레스 선착순 할인코드 ${codes.length}개 — ${summary}${until}. 결제 전에 붙여 넣으면 끝.`;
    if (lineBtn) {
      lineBtn.dataset.shareLine = `[직구가이드] 알리 할인코드 ${codes.map((c) => c.code).join('·')}${until} — 결제 전에 붙여 넣으세요 👉 https://jikguguide.com/#promo`;
      lineBtn.dataset.shareText = lineBtn.dataset.shareLine;
    }
  }

  function renderCodes() {
    syncCouponShare();
    const body = $('#coupon-body');
    if (!state.codes.length) {
      body.innerHTML = `<div class="coupon-empty">
        <p class="coupon-lead"><b>현재 적용할 수 있는 공통 코드 없음</b> — 2027 새해 세일(1/1 00:00 시작) 공식 코드 5종(KRNY40·23·16·09·04)은 1월 1일부터 이 영역에 자동으로 표시됩니다.<br>확인된 코드만 올립니다.</p>
        <ol class="steps">
          <li><span class="n">1</span><span><b>유튜브 새 영상</b> 설명란에서 코드를 가장 먼저 공개합니다</span></li>
          <li><span class="n">2</span><span><b>네이버 블로그</b>에 제품별 구매 가이드와 함께 정리합니다</span></li>
          <li><span class="n">3</span><span>만료된 코드는 바로 지웁니다 — <b>안 되는 코드는 걸지 않아요</b></span></li>
        </ol>
      </div>`;
      return;
    }
    body.innerHTML = `<div class="code-list">${state.codes
      .map(
        (c) => `<div class="code-item">
          <span class="ci-txt">
            <code>${esc(c.code)}</code>
            <small>${esc(c.label || '')}${c.until ? ` · ${esc(c.until)}까지` : ''}</small>
          </span>
          <button type="button" class="copy-btn" data-code="${esc(c.code)}">복사</button>
        </div>`
      )
      .join('')}</div>`;
  }

  /* ---------------- 날짜 게이팅 (data-from / data-until) ---------------- */
  /* 2027 새해 세일 결제 혜택(네이버페이)처럼 시작일 전에는 숨겨야 하는 항목을 KST 날짜로 보이거나 숨긴다 */
  function gateDated() {
    const today = kstDate();
    document.querySelectorAll('[data-from], [data-until]').forEach((el) => {
      const from = el.dataset.from || '';
      const until = el.dataset.until || '';
      const show = (!from || from <= today) && (!until || until >= today);
      el.hidden = !show;
      el.style.display = show ? '' : 'none';
    });
  }

  /* ---------------- 토스트 ---------------- */
  let toastTimer = 0;
  function toast(msg) {
    const el = $('#toast');
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('show'), 1800);
  }

  async function copyCode(btn) {
    const code = btn.dataset.code;
    if (window.JGTrack) {
      const params = JGTrack.itemAt(btn);
      params.coupon_code = code || '';
      params.placement = btn.dataset.placement || 'coupon_box';
      JGTrack.send('coupon_copy', params);
    }
    try {
      await navigator.clipboard.writeText(code);
    } catch (e) {
      const ta = document.createElement('textarea');
      ta.value = code;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); } catch (_) {}
      ta.remove();
    }
    btn.classList.add('done');
    btn.textContent = '복사됨';
    toast(`할인코드 ${code} 복사했어요`);
    setTimeout(() => { btn.classList.remove('done'); btn.textContent = '복사'; }, 1800);
  }

  /* ---------------- 이벤트 ---------------- */
  /* 입력이 멈추고 800ms 뒤 한 번만 site_search 를 보낸다(글자마다 보내지 않게) */
  let searchTimer = 0;
  let lastSent = '';
  function trackSearch(method) {
    const term = state.q;
    if (!term || term === lastSent) return;
    clearTimeout(searchTimer);
    const fire = () => {
      lastSent = term;
      if (!window.JGTrack) return;
      JGTrack.send('site_search', {
        search_term: term,
        method: method,
        results: state.view.length,
        item_list_name: 'home_grid',
        placement: 'search_box'
      });
    };
    if (method === 'submit') fire();
    else searchTimer = setTimeout(fire, 800);
  }

  function bind() {
    const search = $('#search');
    const clear = $('#search-clear');

    /* 상단 바 검색·카테고리 필은 카탈로그(#products) 위에 있으므로,
       결과가 화면 밖일 때만 결과 그리드로 부드럽게 이동시킨다 */
    const goProducts = () => {
      const target = $('#products');
      if (!target) return;
      if (target.getBoundingClientRect().top > window.innerHeight * 0.55) {
        target.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
      }
    };

    const applySearch = () => {
      const next = search.value.trim();
      if (next === state.q) return;
      state.q = next;
      clear.hidden = !state.q;
      apply();
      trackSearch('input');
    };
    const onSearch = debounce(applySearch, 140);
    search.addEventListener('input', onSearch);
    search.addEventListener('search', onSearch);
    search.addEventListener('change', () => trackSearch('submit'));
    search.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { onSearch.cancel(); applySearch(); trackSearch('submit'); goProducts(); }
    });
    if (search.form) {
      search.form.addEventListener('submit', (e) => {
        e.preventDefault();
        onSearch.cancel();
        applySearch();
        trackSearch('submit');
        goProducts();
      });
    }

    clear.addEventListener('click', () => {
      onSearch.cancel();
      search.value = '';
      state.q = '';
      clear.hidden = true;
      apply();
      search.focus();
    });

    $('#chips').addEventListener('click', (e) => {
      const btn = e.target.closest('.chip');
      if (!btn) return;
      state.cat = btn.dataset.cat;
      document.querySelectorAll('.chip').forEach((c) => {
        const on = c === btn;
        c.setAttribute('aria-selected', String(on));
        c.tabIndex = on ? 0 : -1;
      });
      btn.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' });
      apply();
      goProducts();
      if (window.JGTrack) {
        JGTrack.send('filter_use', {
          filter_type: 'category',
          filter_value: btn.dataset.cat || 'all',
          item_list_name: 'home_grid',
          placement: 'category_chip'
        });
      }
    });

    $('#chips').addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      const chips = [...document.querySelectorAll('.chip')];
      const i = chips.indexOf(document.activeElement);
      if (i < 0) return;
      e.preventDefault();
      const next = chips[(i + (e.key === 'ArrowRight' ? 1 : chips.length - 1)) % chips.length];
      next.focus();
      next.click();
    });

    $('#sort').addEventListener('change', (e) => {
      state.sort = e.target.value;
      apply();
      if (window.JGTrack) {
        JGTrack.send('filter_use', {
          filter_type: 'sort',
          filter_value: e.target.value,
          item_list_name: 'home_grid',
          placement: 'sort_select'
        });
      }
    });

    $('#empty-reset').addEventListener('click', () => {
      onSearch.cancel();
      search.value = '';
      state.q = '';
      state.cat = 'all';
      clear.hidden = true;
      document.querySelectorAll('.chip').forEach((c) => {
        c.setAttribute('aria-selected', String(c.dataset.cat === 'all'));
      });
      apply();
    });

    document.addEventListener('click', (e) => {
      const btn = e.target.closest('.copy-btn');
      if (btn) copyCode(btn);
    });

    // 스크롤 시 상단바 그림자 + 맨 위로 버튼 + 진행 바
    const topbar = $('#topbar');
    const toTop = $('#to-top');
    const progress = $('#scroll-progress');
    toTop.hidden = false;
    let rafPending = false;
    const onScrollNow = () => {
      rafPending = false;
      const y = window.scrollY;
      topbar.classList.toggle('scrolled', y > 6);
      toTop.classList.toggle('show', y > 900);
      if (progress) {
        const max = document.documentElement.scrollHeight - window.innerHeight;
        progress.style.transform = `scaleX(${max > 0 ? Math.min(1, Math.max(0, y / max)) : 0})`;
      }
    };
    const onScroll = () => {
      if (rafPending) return;
      rafPending = true;
      requestAnimationFrame(onScrollNow);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll, { passive: true });
    onScrollNow();

    // 인기 키워드 퀵 태그 · 실시간 인기 검색어 → 바로 검색·이동
    document.querySelectorAll('.quick-tag, .tk-kw').forEach((btn) => {
      btn.addEventListener('click', () => {
        const q = btn.dataset.q || '';
        const cat = btn.dataset.cat || 'all';
        search.value = q;
        state.q = q;
        state.cat = cat;
        clear.hidden = !q;
        document.querySelectorAll('.chip').forEach((c) => {
          const on = c.dataset.cat === cat;
          c.setAttribute('aria-selected', String(on));
          c.tabIndex = on ? 0 : -1;
        });
        apply();
        const target = $('#products');
        if (target) target.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
        if (window.JGTrack) {
          JGTrack.send('filter_use', {
            filter_type: 'quick_tag',
            filter_value: q || cat,
            item_list_name: 'home_grid',
            placement: 'quick_tag'
          });
        }
      });
    });

    $('#to-top').addEventListener('click', () => {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });

    // 무한 스크롤
    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver((entries) => {
        if (entries.some((en) => en.isIntersecting)) more();
      }, { rootMargin: '600px 0px' });
      io.observe($('#sentinel'));
    } else {
      window.addEventListener('scroll', throttle(() => {
        if (window.innerHeight + window.scrollY > document.body.offsetHeight - 800) more();
      }, 200), { passive: true });
    }
  }

  /* ---------------- 실제 방문자 카운터 --------------
     abacus.jasoncameron.dev (공개 카운터, CORS 허용) — 화면에는 오늘 방문자만 표시하고
     누적 방문은 집계만 백그라운드로 유지. 값이 없거나 실패하면 가짜 숫자 없이 영역을 숨김 */
  const VISIT_NS = 'jikguguide';
  const VISIT_TIMEOUT = 7000;

  function kstDayKey() {
    const d = new Date(Date.now() + 9 * 60 * 60 * 1000);
    return d.toISOString().slice(0, 10).replace(/-/g, '');
  }

  /* KST 기준 오늘 날짜 (YYYY-MM-DD) */
  const kstDate = () => new Date(Date.now() + 9 * 60 * 60 * 1000).toISOString().slice(0, 10);

  async function abacus(kind, key) {
    const ctrl = typeof AbortController === 'function' ? new AbortController() : null;
    const timer = ctrl ? setTimeout(() => ctrl.abort(), VISIT_TIMEOUT) : 0;
    try {
      const res = await fetch(`https://abacus.jasoncameron.dev/${kind}/${VISIT_NS}/${key}`, {
        cache: 'no-store',
        signal: ctrl ? ctrl.signal : undefined,
      });
      if (!res.ok) return null;
      const data = await res.json();
      const v = Number(data && data.value);
      return Number.isFinite(v) && v > 0 ? v : null;
    } catch (err) {
      return null;
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  function countUp(el, to) {
    if (!el) return;
    if (reduceMotion || to < 2) {
      el.textContent = to.toLocaleString('ko-KR');
      return;
    }
    const dur = 900;
    const t0 = performance.now();
    const step = (now) => {
      const k = Math.min(1, (now - t0) / dur);
      const eased = 1 - Math.pow(1 - k, 3);
      el.textContent = Math.round(to * eased).toLocaleString('ko-KR');
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  async function initVisitors() {
    // 홈에서 방문자 표시(#visitor-live)를 숨긴 뒤에도 방문 집계(abacus)는 화면 표시 없이 백그라운드로 유지한다.
    const box = $('#visitor-live');
    const day = kstDayKey();
    const SKEY = 'jgv-day';
    let seen = null;
    try { seen = sessionStorage.getItem(SKEY); } catch (e) {}
    const firstInSession = seen !== day;
    const mode = firstInSession ? 'hit' : 'get';   // 세션당 1회만 집계, 새로고침은 조회
    const [total, today] = await Promise.all([
      abacus(mode, 'visits'),              // 누적 방문: 화면에 표시하지 않고 집계만 유지
      abacus(mode, 'visits-' + day),
    ]);
    if (firstInSession && (total || today)) {
      try { sessionStorage.setItem(SKEY, day); } catch (e) {}
    }
    if (!box) return;        // 표시 요소가 없으면 집계만 하고 끝 (DOM 표시 없음)
    if (!today) {
      box.hidden = true;   // 오늘 방문자 집계 실패 → 숨김 (가짜 숫자 금지)
      return;
    }
    countUp($('#vl-today'), today);
    box.hidden = false;
  }

  /* ---------------- 롤링 쇼케이스 (좌측 메인 배너) ---------------- */
  function initShowcase() {
    const root = document.getElementById('show-main');
    if (!root) return;
    const slides = [...root.querySelectorAll('.show-slide')];
    if (!slides.length) return;
    const curEl = document.getElementById('show-cur');
    const totalEl = document.getElementById('show-total');
    const dotsBox = document.getElementById('show-dots');
    const prevBtn = document.getElementById('show-prev');
    const nextBtn = document.getElementById('show-next');
    const toggleBtn = document.getElementById('show-toggle');
    const INTERVAL = 5200;
    let idx = 0;
    let timer = 0;
    let playing = !reduceMotion;
    let hovering = false;
    let focused = false;

    if (totalEl) totalEl.textContent = String(slides.length);
    if (dotsBox) {
      dotsBox.innerHTML = slides
        .map((_, i) => `<button type="button" class="show-dot" aria-label="${i + 1}번째 슬라이드"${i === 0 ? ' aria-current="true"' : ''}></button>`)
        .join('');
    }
    const dots = dotsBox ? [...dotsBox.children] : [];

    function paint() {
      slides.forEach((s, k) => {
        const on = k === idx;
        s.classList.toggle('is-active', on);
        s.setAttribute('aria-hidden', String(!on));
        if ('inert' in s) s.inert = !on;
        s.querySelectorAll('a, button').forEach((el) => { el.tabIndex = on ? 0 : -1; });
      });
      dots.forEach((d, k) => {
        if (k === idx) d.setAttribute('aria-current', 'true');
        else d.removeAttribute('aria-current');
      });
      if (curEl) curEl.textContent = String(idx + 1);
    }

    function stop() {
      if (timer) clearInterval(timer);
      timer = 0;
    }

    function start() {
      stop();
      if (!playing || hovering || focused || document.hidden) return;
      timer = setInterval(() => {
        idx = (idx + 1) % slides.length;
        paint();
      }, INTERVAL);
    }

    function go(n, user) {
      idx = (n + slides.length) % slides.length;
      paint();
      if (user) start();
    }

    function syncToggle() {
      if (!toggleBtn) return;
      toggleBtn.setAttribute('aria-pressed', String(!playing));
      toggleBtn.setAttribute('aria-label', playing ? '자동 재생 일시정지' : '자동 재생 시작');
    }

    if (prevBtn) prevBtn.addEventListener('click', () => go(idx - 1, true));
    if (nextBtn) nextBtn.addEventListener('click', () => go(idx + 1, true));
    if (dotsBox) {
      dotsBox.addEventListener('click', (e) => {
        const b = e.target.closest('.show-dot');
        if (b) go(dots.indexOf(b), true);
      });
    }
    if (toggleBtn) {
      toggleBtn.addEventListener('click', () => {
        playing = !playing;
        syncToggle();
        if (playing) start();
        else stop();
      });
    }

    // 슬라이드 안쪽(CTA 등)에 포커스가 있을 때만 멈춘다 — 재생/다음 버튼에 포커스가 남아도 계속 넘어가도록.
    const isSlideFocus = (el) => !!(el && el.closest && el.closest('.show-slide'));
    root.addEventListener('mouseenter', () => { hovering = true; stop(); });
    root.addEventListener('mouseleave', () => { hovering = false; start(); });
    root.addEventListener('focusin', (e) => {
      if (!isSlideFocus(e.target)) return;
      focused = true;
      stop();
    });
    root.addEventListener('focusout', (e) => {
      if (focused && !isSlideFocus(e.relatedTarget)) { focused = false; start(); }
    });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) stop();
      else start();
    });

    // 터치 스와이프
    let sx = 0;
    let sy = 0;
    root.addEventListener('touchstart', (e) => {
      const t = e.changedTouches[0];
      sx = t.clientX;
      sy = t.clientY;
    }, { passive: true });
    root.addEventListener('touchend', (e) => {
      const t = e.changedTouches[0];
      const dx = t.clientX - sx;
      const dy = t.clientY - sy;
      if (Math.abs(dx) > 42 && Math.abs(dx) > Math.abs(dy) * 1.4) go(idx + (dx < 0 ? 1 : -1), true);
    }, { passive: true });

    syncToggle();
    paint();
    start();
  }

  /* ---------------- 오늘의 추천 특가 (우측 3카드 캐러셀) ---------------- */
  /* 12월 세일 기간 할인 브랜드·제품을 앞 페이지에 배치 */
  const REC_PICKS = [27, 61, 76, 50, 63, 55, 71, 64, 224, 95, 207, 189];
  const REC_DEALS = {
    27: '42% 할인', 61: '6% 할인', 76: '22% 할인', 50: '미니PC 추천',
    63: '인기 추천', 55: '핫딜 23%', 71: '기프트 시즌', 64: '54% 할인',
  };

  function recCardHTML(p) {
    const krw = p.krw ? krwText(p.krw) : '';
    return `<a class="rec-card" href="${esc(p.url)}" target="_blank" rel="nofollow sponsored noopener" data-name="${esc(p.name)}" aria-label="${esc(p.name)} — 알리익스프레스 현재 판매가 확인 (새 창)">
      <span class="rec-thumb">
        ${p.img ? `<img src="${esc(thumbSrc(p.img))}" alt="${esc(cardAlt(p))}" width="400" height="400" loading="lazy" decoding="async">` : ''}
        <span class="rec-badge">${esc(REC_DEALS[p.n] || '인기 추천')}</span>
      </span>
      <span class="rec-body">
        <span class="rec-name">${esc(p.name)}</span>
        ${noteBadges(p, 1)}
        ${rateBadge(p, 'rec-rate')}
        <span class="rec-price"><span class="rp-sale">${esc(p.sale || '가격 확인')}</span>${krw ? `<span class="rp-krw">${krw}</span>` : ''}</span>
      </span>
    </a>`;
  }

  function renderRec() {
    const track = document.getElementById('rec-track');
    if (!track) return;
    const items = REC_PICKS.map((n) => state.all.find((p) => p.n === n)).filter(Boolean);
    if (!items.length) {
      const side = track.closest('.show-side');
      if (side) side.hidden = true;
      return;
    }
    const pages = [];
    for (let i = 0; i < items.length; i += 3) pages.push(items.slice(i, i + 3));
    track.innerHTML = pages
      .map((pg, pi) => `<div class="rec-page" role="group" aria-roledescription="slide" aria-label="${pi + 1} / ${pages.length} 페이지">${pg.map(recCardHTML).join('')}</div>`)
      .join('');
    const pageEls = [...track.children];
    const curEl = document.getElementById('rec-cur');
    const totalEl = document.getElementById('rec-total');
    const prev = document.getElementById('rec-prev');
    const next = document.getElementById('rec-next');
    let page = 0;

    function paint() {
      track.style.transform = `translateX(${-page * 100}%)`;
      pageEls.forEach((pg, i) => {
        const on = i === page;
        pg.setAttribute('aria-hidden', String(!on));
        if ('inert' in pg) pg.inert = !on;
        pg.querySelectorAll('a, button').forEach((el) => { el.tabIndex = on ? 0 : -1; });
      });
      if (curEl) curEl.textContent = String(page + 1);
      if (totalEl) totalEl.textContent = String(pages.length);
    }

    function go(d) {
      page = (page + d + pages.length) % pages.length;
      paint();
    }

    if (prev) prev.addEventListener('click', () => go(-1));
    if (next) next.addEventListener('click', () => go(1));
    if (pages.length < 2) {
      if (prev) prev.hidden = true;
      if (next) next.hidden = true;
    }
    paint();
  }

  /* ---------------- 실시간 인기 검색어 롤링 티커 ---------------- */
  function initTicker() {
    const track = document.getElementById('tk-track');
    if (!track) return;
    const pages = [...track.children];
    if (pages.length < 2) return;
    const bar = track.closest('.ticker-bar');
    let i = 0;
    let timer = 0;
    let paused = reduceMotion;

    function paint() {
      const h = pages[0].getBoundingClientRect().height || 38;
      track.style.transform = `translateY(${-i * h}px)`;
      pages.forEach((pg, k) => {
        const on = k === i;
        pg.setAttribute('aria-hidden', String(!on));
        if ('inert' in pg) pg.inert = !on;
        pg.querySelectorAll('button').forEach((b) => { b.tabIndex = on ? 0 : -1; });
      });
    }

    function stop() {
      if (timer) clearInterval(timer);
      timer = 0;
    }

    function start() {
      stop();
      if (paused || document.hidden) return;
      timer = setInterval(() => {
        i = (i + 1) % pages.length;
        paint();
      }, 3600);
    }

    if (bar) {
      bar.addEventListener('mouseenter', () => { paused = true; stop(); });
      bar.addEventListener('mouseleave', () => { paused = reduceMotion; start(); });
      bar.addEventListener('focusin', () => { paused = true; stop(); });
      bar.addEventListener('focusout', (e) => {
        if (!bar.contains(e.relatedTarget)) { paused = reduceMotion; start(); }
      });
    }
    window.addEventListener('resize', paint, { passive: true });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) stop();
      else start();
    });
    paint();
    start();
  }

  /* ---------------- 시작 ---------------- */
  async function init() {
    initShowcase();
    initTicker();
    try {
      // 제품 데이터와 할인코드는 서로 기다리지 않고 동시에 읽는다
      const [, codes] = await Promise.all([loadData(), loadCodes()]);
      state.codes = codes;
    } catch (err) {
      const fileHint = location.protocol === 'file:'
        ? '지금은 파일로 열려 있어 제품 목록(JSON)을 읽을 수 없어요. <code>python3 -m http.server</code>로 열거나 배포된 주소로 접속해 주세요.'
        : '잠시 후 새로고침해 주세요.';
      $('#result').innerHTML = `제품 데이터를 불러오지 못했어요. ${fileHint}`;
      console.error(err);
      return;
    }
    renderHeroPanel();
    renderRec();
    renderCodes();
    gateDated();
    buildChips();
    bind();
    setupReveal();
    apply();
    initVisitors();
  }

  document.addEventListener('DOMContentLoaded', init);
})();

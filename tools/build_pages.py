#!/usr/bin/env python3
"""직구가이드 정적 페이지 생성기.

    python3 tools/build_pages.py

- /p/{n}/   제품 상세 페이지 (products.json + product_details.json + videos.json)
- /c/{cat}/ 카테고리 허브
- /qna/     문의·Q&A (개인정보 수집 동의 포함)
- /privacy/ 개인정보 처리방침
- /rss.xml  RSS 2.0 피드
- /sitemap.xml  실제 파일 해시가 바뀐 URL 만 lastmod 갱신(data/sitemap_state.json)

상품 수·가격 확인일은 tools/site_data.py 한 곳에서만 가져온다.
"""
import html
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from site_data import (AFFILIATE_DISCLOSURE, BY_CAT, BY_N, CATS, CODES, CONSENT, COUNT, DETAILS, GA_ID, PRICE_CHECKED,
                       PRICE_HISTORY_UPDATED, PRICE_NOTE, PRODUCT_NOTES_UPDATED, PRODUCTS, QNA_DATA, QNA_ITEMS, SITE,
                       TEMU_CHECKED, TEMU_FREE_SHIPPING, buyer_notes, compare_for, detail_for, esc, krw_text,
                       price_note_html, price_points, sale_usd, temu_for, verification_badge, videos_for)
import alt_text
import cat_hub
import price_level
import related
import thumbs

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_PATH = ROOT / "data" / "products.json"
CODES_PATH = ROOT / "data" / "codes.json"
QNA_PATH = ROOT / "data" / "qna.json"
FORM_ACTION = "https://docs.google.com/forms/d/e/1FAIpQLSd4XE8Lvcp1Ds2sIzU2bOXLHFE2T3GQefHIA2XMUX6eyck4ig/formResponse"
# Google AdSense 소유권 확인용 메타 태그 (자동광고 스크립트는 넣지 않는다)
ADSENSE_ACCOUNT = "ca-pub-3271996001342132"

# 생성 페이지 공통: 스크롤 등장(.reveal) + 모션 최소화 대응
UI_JS = """<script>
(function () {
  document.documentElement.classList.add('js');
  var els = document.querySelectorAll('.reveal');
  if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) {
    els.forEach(function (e) { e.classList.add('is-visible'); });
    return;
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (!en.isIntersecting) return;
      en.target.classList.add('is-visible');
      io.unobserve(en.target);
    });
  }, { rootMargin: '0px 0px -6% 0px', threshold: 0 });
  els.forEach(function (e) { io.observe(e); });
})();
</script>"""

PAGE_CSS = """
  .seo-wrap{max-width:960px;margin:0 auto;padding:18px 16px 56px;}
  .seo-nav{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 16px;border-bottom:1px solid var(--line,#e5e7eb);background:var(--surface,#fff);}
  .seo-brand{font-weight:800;font-size:17px;color:var(--ink,#111827);text-decoration:none;display:inline-flex;align-items:center;gap:8px;}
  .seo-brand img{width:24px;height:24px;border-radius:6px;}
  .seo-back{font-size:13px;font-weight:600;color:#B81C1F;text-decoration:none;}
  .crumb{display:flex;flex-wrap:wrap;gap:6px;font-size:12.5px;color:#6b7280;margin-bottom:16px;}
  .crumb a{color:#6b7280;text-decoration:none;}
  .crumb a:hover{text-decoration:underline;}
  .prod-hero{display:grid;grid-template-columns:1fr;gap:20px;background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:18px;box-shadow:0 2px 10px rgba(0,0,0,.04);}
  @media(min-width:680px){.prod-hero{grid-template-columns:320px 1fr;padding:24px;}}
  .prod-img{width:100%;aspect-ratio:1/1;border-radius:12px;overflow:hidden;background:#f3f4f6;display:flex;align-items:center;justify-content:center;}
  .prod-img img{width:100%;height:100%;object-fit:cover;display:block;}
  .prod-badge{display:inline-block;font-size:12px;font-weight:700;padding:4px 10px;border-radius:999px;background:#fef2f2;color:#B81C1F;margin-bottom:10px;}
  .prod-title{margin:0 0 6px;font-size:22px;line-height:1.3;font-weight:800;color:#111827;}
  .prod-en{margin:0 0 12px;font-size:13px;color:#6b7280;}
  .prod-feat{margin:0 0 16px;font-size:15px;line-height:1.55;color:#374151;}
  .prod-price-box{display:flex;align-items:baseline;gap:10px;margin-bottom:16px;padding:12px 14px;background:#f9fafb;border-radius:10px;}
  .prod-price-krw{font-size:22px;font-weight:800;color:#E52528;}
  .prod-price-usd{font-size:14px;font-weight:600;color:#6b7280;}
  .prod-rate{display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin:-8px 0 16px;font-size:13px;font-weight:700;color:#6b7280;}
  .prod-rate .pr-star{display:inline-flex;align-items:center;gap:4px;padding:3px 9px;border-radius:6px;background:#fff7e6;color:#7A5200;font-weight:800;font-variant-numeric:tabular-nums;}
  .prod-rate .pr-sold{color:#374151;font-variant-numeric:tabular-nums;}
  .prod-rate .pr-note{font-weight:600;font-size:12px;color:#5C6776;}
  .cta-buy{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;padding:14px 18px;border-radius:12px;background:#E52528;color:#fff;font-size:16px;font-weight:800;text-decoration:none;box-shadow:0 4px 14px rgba(229,37,40,.25);}
  .cta-buy:hover{background:#c81e21;}
  .coupon-box{margin-top:16px;border:1px dashed #fca5a5;background:#fff5f5;border-radius:12px;padding:12px 14px;}
  .coupon-head{font-size:12.5px;font-weight:700;color:#b91c1c;margin-bottom:8px;}
  .coupon-box .cd-badge{width:100%;margin-bottom:10px;}
  .coupon-note{margin:0;font-size:12px;line-height:1.55;color:#9f1719;}
  .coupon-grid{display:flex;flex-wrap:wrap;gap:8px;}
  .coupon-chip{border:1px solid #fecaca;background:#fff;border-radius:8px;padding:6px 10px;font-size:12px;cursor:pointer;display:inline-flex;align-items:center;gap:6px;color:#111827;}
  .coupon-chip code{font-weight:800;color:#B81C1F;}
  .sec-title{margin:28px 0 12px;font-size:17px;font-weight:800;color:#111827;}
  .rel-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;}
  @media(min-width:680px){.rel-grid{grid-template-columns:repeat(4,minmax(0,1fr));}}
  .rel-card{display:flex;flex-direction:column;background:#fff;border:1px solid #e5e7eb;border-radius:12px;overflow:hidden;text-decoration:none;color:inherit;}
  .rel-card img{width:100%;aspect-ratio:1/1;object-fit:cover;background:#f3f4f6;}
  .rel-body{padding:10px;}
  .rel-name{font-size:13px;font-weight:700;line-height:1.35;margin:0 0 4px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;}
  .rel-price{font-size:12.5px;font-weight:700;color:#B81C1F;}
  .seo-foot{margin-top:36px;padding-top:18px;border-top:1px solid #e5e7eb;font-size:12px;color:#6b7280;line-height:1.6;}
  .cat-chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:18px;}
  .cat-chip{padding:7px 12px;border-radius:999px;border:1px solid #e5e7eb;background:#fff;font-size:12.5px;font-weight:600;color:#374151;text-decoration:none;}
  .cat-chip.active{background:#111827;color:#fff;border-color:#111827;}
  .cta-duty{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:10px;padding:11px 16px;border-radius:12px;border:1px solid #e5e7eb;background:#fff;color:#111827;font-size:13.5px;font-weight:700;text-decoration:none;}
  .cta-duty:hover{border-color:#E52528;color:#E52528;}
  .tool-links{display:flex;flex-wrap:wrap;gap:6px 12px;margin-top:8px;}
  .tool-links a{color:#374151;text-decoration:underline;text-underline-offset:3px;}
  .tool-links a:hover{color:#B81C1F;}
  .prod-hero{transition:box-shadow .35s cubic-bezier(0.22,1,0.36,1);}
  .prod-hero:hover{box-shadow:0 22px 48px -34px rgba(20,22,27,.45);}
  .rel-card{transition:transform .35s cubic-bezier(0.22,1,0.36,1),box-shadow .35s cubic-bezier(0.22,1,0.36,1),border-color .25s ease;}
  .rel-card:hover{transform:translateY(-4px);box-shadow:0 18px 36px -26px rgba(20,22,27,.5);border-color:#dde0e6;}
  .rel-card img{transition:transform .4s cubic-bezier(0.22,1,0.36,1);}
  .rel-card:hover img{transform:scale(1.04);}
  .cta-buy,.cta-duty{transition:transform .25s cubic-bezier(0.22,1,0.36,1),background-color .2s ease,box-shadow .3s ease,color .2s ease;}
  .cta-buy:hover{transform:translateY(-2px);box-shadow:0 14px 28px -14px rgba(229,37,40,.8);}
  .cta-duty:hover{transform:translateY(-2px);}
  .cat-chip{transition:background-color .2s ease,color .2s ease,border-color .2s ease,transform .2s cubic-bezier(0.22,1,0.36,1);}
  .cat-chip:hover{transform:translateY(-1px);border-color:#cfd4dc;}
  .qna-card{transition:box-shadow .35s cubic-bezier(0.22,1,0.36,1),transform .35s cubic-bezier(0.22,1,0.36,1);}
  .qna-card:hover{transform:translateY(-3px);box-shadow:0 18px 36px -28px rgba(20,22,27,.45);}
  .coupon-chip{transition:background-color .2s ease,border-color .2s ease,transform .2s ease;}
  .coupon-chip:hover{transform:translateY(-1px);border-color:#E52528;}
  /* 검증 배지 */
  .vbadge{display:inline-flex;align-items:center;gap:4px;font-size:12px;font-weight:700;padding:3px 8px;border-radius:999px;vertical-align:middle;}
  .vbadge svg{width:11px;height:11px;flex:0 0 auto;}
  .vbadge--spec{background:#f3f4f6;color:#4b5563;border:1px solid #e5e7eb;}
  .vbadge--used{background:#ecfdf5;color:#047857;border:1px solid #a7f3d0;}
  .hero-badges{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-bottom:10px;}
  /* 가격 확인일 */
  .price-checked{margin:6px 0 0;font-size:12px;font-weight:600;color:#5C6776;}
  .price-checked time{font-variant-numeric:tabular-nums;}
  .price-checked + .prod-rate{margin-top:6px;}
  /* 상단 제휴 고지·판매 불가 안내(2026-12-29) */
  .aff-top{margin:4px 0 10px;font-size:12px;line-height:1.45;color:#6b7280;}
  .stock-notice{display:flex;flex-direction:column;gap:4px;margin:0 0 10px;padding:12px 14px;border-radius:12px;border:1px solid #fde68a;background:#fffbeb;color:#7c2d12;}
  .stock-notice strong{font-size:15px;font-weight:800;line-height:1.35;}
  .stock-notice span{font-size:13px;line-height:1.5;color:#78350f;}
  .stock-notice--kr,.stock-notice--affiliate{border-color:#fecaca;background:#fef2f2;color:#7f1d1d;}
  .stock-notice--kr span,.stock-notice--affiliate span{color:#7f1d1d;}
  .cta-alt{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;padding:14px 18px;border-radius:12px;background:#111827;color:#fff;font-size:15.5px;font-weight:800;text-decoration:none;}
  .cta-alt:hover{background:#1f2937;}
  .sticky-buy .sb-btn--alt{background:#111827 !important;}
  .rel-status{display:inline-flex;align-items:center;align-self:flex-start;font-size:11.5px;font-weight:800;line-height:1.3;padding:2px 8px;border-radius:999px;background:#fef2f2;color:#b91c1c;border:1px solid #fecaca;margin:0 0 4px;}
  /* 상세 영역 */
  .detail-sec{margin-top:8px;}
  .dgrid{display:grid;grid-template-columns:1fr;gap:12px;}
  @media(min-width:680px){.dgrid{grid-template-columns:1fr 1fr;}}
  .dblock{background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:16px 18px;margin-top:12px;}
  .dblock h3{margin:0 0 8px;font-size:14.5px;font-weight:800;color:#111827;display:flex;align-items:center;gap:6px;}
  .dblock p{margin:0;font-size:14px;line-height:1.65;color:#374151;}
  .dblock ul{margin:0;padding-left:18px;font-size:13.5px;line-height:1.7;color:#374151;}
  .dblock li+li{margin-top:4px;}
  .dblock--pros{border-left:3px solid #10b981;}
  .dblock--cons{border-left:3px solid #f59e0b;}
  .dempty{margin:0;font-size:13px;color:#5C6776;}
  .dtable{width:100%;border-collapse:collapse;font-size:13px;}
  .dtable th,.dtable td{text-align:left;padding:7px 8px;border-bottom:1px solid #f1f2f4;}
  .dtable th{color:#6b7280;font-weight:700;white-space:nowrap;}
  .dcheck{list-style:none;padding-left:0;}
  .dcheck li{position:relative;padding-left:20px;}
  .dcheck li::before{content:"✓";position:absolute;left:0;top:0;color:#E52528;font-weight:800;}
  .vid-grid{display:grid;grid-template-columns:1fr;gap:10px;}
  @media(min-width:680px){.vid-grid{grid-template-columns:1fr 1fr;}}
  .vid-item{display:flex;align-items:center;gap:10px;padding:11px 13px;border:1px solid #e5e7eb;border-radius:12px;background:#fff;text-decoration:none;color:inherit;}
  .vid-item:hover{border-color:#fca5a5;}
  .vid-play{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:50%;background:#E52528;color:#fff;flex:0 0 auto;}
  .vid-play svg{width:14px;height:14px;}
  .vid-title{font-size:13px;font-weight:700;line-height:1.4;}
  .vid-sub{display:block;font-size:12px;color:#5C6776;font-weight:600;margin-top:2px;}
  .cmp-table{width:100%;border-collapse:collapse;font-size:13px;background:#fff;border:1px solid #e5e7eb;border-radius:12px;overflow:hidden;}
  .cmp-table th{background:#f9fafb;font-size:12px;color:#6b7280;text-align:left;padding:9px 10px;white-space:nowrap;}
  .cmp-table td{padding:10px;border-top:1px solid #f1f2f4;vertical-align:middle;}
  .cmp-table .cmp-cur{background:#fff5f5;font-weight:800;color:#b91c1c;}
  .cmp-name{font-weight:700;color:#111827;text-decoration:none;}
  .cmp-name:hover{color:#B81C1F;}
  .cmp-price{font-weight:800;color:#B81C1F;white-space:nowrap;}
  /* 모바일 하단 고정 CTA */
  .sticky-buy{display:none;}
  @media(max-width:768px){
    .sticky-buy{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:60;flex-direction:column;gap:6px;
      padding:8px 12px calc(8px + env(safe-area-inset-bottom));background:rgba(255,255,255,.97);
      border-top:1px solid #e5e7eb;box-shadow:0 -6px 20px -14px rgba(20,22,27,.5);backdrop-filter:blur(8px);}
    .sticky-buy .sb-note{margin:0;font-size:12px;line-height:1.3;color:#6b7280;text-align:center;}
    .sticky-buy .sb-btn{display:flex;align-items:center;justify-content:center;gap:6px;padding:13px 16px;border-radius:12px;
      background:#E52528;color:#fff;font-size:15px;font-weight:800;text-decoration:none;}
    .sticky-buy .sb-price{font-weight:700;font-size:12.5px;color:#fff;opacity:.92;}
    body{padding-bottom:104px;}
  }
  /* 문의 폼 개인정보 동의 */
  .privacy-box{margin-top:6px;border:1px solid #e5e7eb;background:#f9fafb;border-radius:12px;padding:13px 15px;}
  .privacy-box h3{margin:0 0 8px;font-size:13px;font-weight:800;color:#111827;}
  .privacy-box dl{margin:0;font-size:12.5px;line-height:1.6;color:#4b5563;}
  .privacy-box dt{font-weight:800;color:#374151;margin-top:6px;}
  .privacy-box dd{margin:0;}
  .consent-row{display:flex;align-items:flex-start;gap:9px;margin-top:12px;font-size:13px;font-weight:700;color:#111827;}
  .consent-row input{width:18px;height:18px;margin:1px 0 0;flex:0 0 auto;accent-color:#E52528;}
  .consent-row a{color:#B81C1F;text-decoration:underline;text-underline-offset:2px;}
  .consent-warn{display:none;margin:6px 0 0;font-size:12.5px;font-weight:700;color:#b91c1c;}
  .consent-warn.show{display:block;}
  /* 구매 전 주의 배지 */
  .wbadge{display:inline-flex;align-items:center;gap:4px;font-size:12px;font-weight:800;line-height:1.25;padding:3px 8px;border-radius:999px;border:1px solid transparent;white-space:nowrap;}
  .wbadge--stock{background:#fee2e2;color:#b91c1c;border-color:#fecaca;}
  .wbadge--shipfee{background:#fff7ed;color:#c2410c;border-color:#fed7aa;}
  .wbadge--plug{background:#eef2ff;color:#4338ca;border-color:#c7d2fe;}
  .wbadge--barebone{background:#f5f3ff;color:#6d28d9;border-color:#ddd6fe;}
  .wbadge--delay{background:#fef3c7;color:#92400e;border-color:#fde68a;}
  .wbadge--agg{background:#f3f4f6;color:#4b5563;border-color:#e5e7eb;}
  .rel-notes{display:flex;flex-wrap:wrap;gap:4px;margin:0 0 6px;}
  .rel-notes .wbadge{font-size:12px;padding:2px 6px;white-space:normal;overflow:visible;text-overflow:clip;line-height:1.3;}
  /* 실측 가격 히스토리 */
  .ph-card{margin-top:14px;background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:16px 18px;}
  .ph-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;}
  .ph-card .sec-title{margin:0;}
  .ph-delta{display:inline-flex;align-items:center;font-size:12px;font-weight:800;padding:4px 10px;border-radius:999px;border:1px solid transparent;font-variant-numeric:tabular-nums;}
  .ph-delta--down{background:#ecfdf5;color:#047857;border-color:#a7f3d0;}
  .ph-delta--up{background:#fef2f2;color:#b91c1c;border-color:#fecaca;}
  .ph-delta--flat{background:#f3f4f6;color:#4b5563;border-color:#e5e7eb;}
  .ph-chart{position:relative;margin-top:10px;height:84px;}
  .ph-svg{display:block;width:100%;height:84px;overflow:visible;}
  .ph-line{fill:none;stroke:#E52528;stroke-width:2.2;stroke-linejoin:round;stroke-linecap:round;vector-effect:non-scaling-stroke;}
  .ph-dot{position:absolute;width:9px;height:9px;border-radius:50%;background:#fff;border:2px solid #E52528;box-sizing:border-box;transform:translate(-50%,-50%);}
  .ph-dot--last{width:13px;height:13px;background:#E52528;}
  .ph-dates{display:flex;justify-content:space-between;gap:8px;margin-top:5px;font-size:12px;font-weight:600;color:#5C6776;line-height:1.2;font-variant-numeric:tabular-nums;}
  .ph-single{margin:10px 0 0;font-size:13px;font-weight:700;color:#374151;line-height:1.55;}
  .ph-foot{margin:8px 0 0;font-size:12px;font-weight:600;color:#5C6776;line-height:1.5;}
  /* 주문 전 핵심 확인 1줄 (2026-12-29 AI 팀 개편 ③) */
  .precheck{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 12px;}
  .pc-item{display:inline-flex;align-items:center;gap:4px;padding:5px 9px;border-radius:8px;border:1px solid #e5e7eb;background:#f9fafb;font-size:12.5px;font-weight:700;line-height:1.45;color:#374151;}
  .pc-item.pc-duty{background:#ecfdf5;border-color:#a7f3d0;color:#047857;}
  .pc-item.pc-duty--over{background:#fff7ed;border-color:#fed7aa;color:#c2410c;}
  .pc-item.pc-warn{background:#eef2ff;border-color:#c7d2fe;color:#3730a3;}
  /* 모바일(390px) 첫 화면 재설계 — 이미지 컴팩트 + 평점 → 가격 → 주의 → CTA 한 화면 */
  @media(max-width:679px){
    .seo-nav{padding:8px 12px;}
    .seo-brand{font-size:16px;}
    .seo-back{font-size:12px;}
    .seo-wrap{padding:10px 12px 56px;}
    .crumb{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:11.5px;margin-bottom:4px;}
    .aff-top{margin:2px 0 6px;font-size:11px;line-height:1.35;}
    .prod-hero{padding:12px;gap:10px;border-radius:14px;}
    .prod-img{height:200px;max-height:220px;aspect-ratio:auto;background:#fff;border:1px solid #f1f2f4;}
    .prod-img img{width:100%;height:200px;max-height:220px;object-fit:contain;}
    .prod-hero>div>.hero-badges{margin-bottom:6px;gap:4px;}
    .hero-badges .prod-badge{margin-bottom:0;font-size:11.5px;padding:3px 8px;}
    .hero-badges .vbadge{font-size:11px;padding:2px 7px;}
    .hero-badges .wbadge{display:none;}
    /* 우측 하단 제휴 FAB(44px + 12px 여백)와 첫 화면 CTA 가 겹치지 않게 오른쪽 여백 확보 */
    .prod-hero .cta-buy,.prod-hero .cta-duty,.prod-hero .cta-alt{width:auto;margin-right:56px;}
    .prod-title{font-size:18px;line-height:1.32;margin:0 0 2px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;}
    .prod-en{display:none;}
    .prod-feat{font-size:13px;line-height:1.5;margin:0 0 6px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;}
    .prod-rate{margin:0 0 8px;font-size:12.5px;}
    .prod-price-box{flex-wrap:wrap;row-gap:4px;margin-bottom:4px;padding:9px 12px;}
    .prod-price-krw{font-size:20px;}
    .price-checked{margin:4px 0 0;font-size:11.5px;}
    .precheck{margin:7px 0 9px;gap:5px;}
    .pc-item{font-size:12px;padding:4px 8px;}
    .cta-buy{padding:13px 14px;font-size:15px;}
    .cta-alt{padding:13px 14px;font-size:15px;}
    .cta-duty{margin-top:6px;padding:9px 12px;font-size:13px;}
    .share-bar{margin-top:8px;}
    .coupon-box{margin-top:10px;}
  }
"""

# 가격 단계 게이지 — 공통 CSS(price_level) + 상품 페이지 전용 카드
PAGE_CSS = PAGE_CSS + price_level.GAUGE_CSS + cat_hub.HUB_CSS + """
  .plv-card{margin-top:14px;background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:16px 18px;}
  .plv-head{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;}
  .plv-card .sec-title{margin:0;}
  .plv-desc{margin:8px 0 0;font-size:13px;font-weight:700;line-height:1.55;color:#374151;}
  .plv-note{margin:10px 0 0;font-size:12px;font-weight:600;line-height:1.6;color:#5C6776;}
  .plv-note a{color:#B81C1F;font-weight:700;text-decoration:underline;text-underline-offset:2px;}
  .plv-start-line{margin:14px 2px 0;font-size:12.5px;font-weight:700;line-height:1.55;color:#4b5563;}
  .plv-start-line b{display:inline-block;margin-right:4px;padding:2px 8px;border-radius:999px;background:#f3f4f6;border:1px solid #e5e7eb;color:#4b5563;font-size:12px;font-weight:800;}
"""

# 사이트 카테고리 → Google Product Taxonomy(영문 표준 경로)
CAT_TO_GPC = {
    "mini-pc": "Electronics > Computers > Desktop Computers",
    "tech": "Electronics",
    "power": "Electronics > Electronics Accessories > Power",
    "living": "Home & Garden > Lighting",
    "av": "Electronics > Audio",
    "outdoor": "Sporting Goods > Outdoor Recreation",
    "car": "Vehicles & Parts",
}
GPC_CODESET = "https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt"

# 생활·조명(living)은 이름·특징 키워드로 Google Product Taxonomy 를 세분한다.
# 경로는 모두 Google Product Taxonomy(en-US)에 실제로 있는 노드다.
LIVING_GPC_DEFAULT = "Home & Garden > Household Supplies"
LIVING_GPC_RULES = [
    (r"프로젝터|빔 ?프로젝터", "Electronics > Video > Projectors"),
    (r"물총|장난감|돋보기", "Home & Garden > Household Supplies"),
    (r"칫솔|구강세정기|면도기|클리퍼|트리머|드라이어|마사지|제모|코털", "Health & Beauty > Personal Care"),
    (r"에어프라이어|전기포트|커피|저울|그라인더|텀블러|보온병|정수기|디스펜서|주방|믹서|블렌더", "Home & Garden > Kitchen & Dining"),
    # 가전 규칙을 조명보다 먼저 본다 — "LED 디스플레이 선풍기"처럼 LED 표기가 있어도 가전이 우선
    (r"다리미|청소기|가습기|제습기|선풍기|공기청정기|스팀|건조기|침구", "Home & Garden > Household Appliances"),
    (r"무드등|조명|램프|랜턴|스탠드|LED|캔들|야간등|(?<!그린)라이트", "Home & Garden > Lighting"),
]


def gpc_category(p: dict) -> str:
    """제품 하나의 Google Product Taxonomy 경로. living 은 키워드로 세분한다."""
    if p.get("cat") != "living":
        return CAT_TO_GPC.get(p.get("cat"), "Electronics")
    text = f"{p.get('name', '')} {p.get('nameEn', '')} {p.get('feature', '')}"
    for pattern, path in LIVING_GPC_RULES:
        if re.search(pattern, text):
            return path
    return LIVING_GPC_DEFAULT


DESC_MAX = 158


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", (text or "").strip()) if s]


def product_desc(p: dict, krw_str: str) -> str:
    """메타 description — 158자 이내로 핵심 문구와 가격 요약이 자연스럽게 들어가게 조정한다.

    앞에서부터 가장 정보가 많은 조합(영문명 포함·전체 특징·할인코드 안내)을 고르고,
    넘치면 영문명 → 둘째 문장 → 할인코드 안내 순으로 덜어 낸다.
    """
    name = p["name"]
    en = (p.get("nameEn") or "").strip()
    feat = (p.get("feature") or "").strip()
    if not feat:
        feat = f"{CATS.get(p.get('cat'), '테크·가젯')} 직구 추천 제품"
    heads = [f"{name} ({en})" if en else name, name]
    sents = _sentences(feat) or [feat]
    feats = [feat] + ([sents[0]] if len(sents) > 1 else [])
    checked = p.get("priceCheckedAt") or PRICE_CHECKED
    price = f"참고가 {krw_str} (가격 확인일 {checked})."
    cta = " 알리 할인코드와 현재 판매가 확인."
    tails = [price + cta, price]
    for head in heads:
        for f in feats:
            for tail in tails:
                s = f"{head} — {f} {tail}"
                # 검증은 HTML 속성에 들어간 뒤(&amp; 등 엔티티 포함) 길이로 한다
                if len(esc(s)) <= DESC_MAX:
                    return s
    # 마지막 수단: 첫 문장을 낱말 경계에서 줄여 …로 마무리
    f, head = sents[0], name
    for tail in tails:
        budget = DESC_MAX - len(esc(f"{head} — ")) - 1 - len(esc(tail)) - 1
        if budget < 12:
            continue
        ft = f[:budget].rstrip()
        if len(ft) < len(f):
            cut = max(ft.rfind(" "), ft.rfind(","), ft.rfind("·"))
            if cut > budget * 0.5:
                ft = ft[:cut].rstrip()
            ft = ft.rstrip(",·、") + "…"
        s = f"{head} — {ft} {tail}"
        if len(esc(s)) <= DESC_MAX:
            return s
    return f"{name} — {price}"[:DESC_MAX]


def product_title(p: dict) -> str:
    """제품 페이지 <title> — 60자 이내. 검색자가 찾는 말(가격·평점·구매 전 체크)을 쓴다.

    기존 '알리 직구 현재가·핵심 요약'은 검색 의도와 먼 반복 꼬리말이었다(2026-12-29 AI 팀 감사).
    긴 제품명은 꼬리말을 짧게 바꾸거나 낱말 경계에서 줄이고, 그래도 길면 #번호를 뺀다.
    """
    name = p["name"]
    pid = p["id"]
    for suffix in (
        " 알리 가격·평점·구매 전 체크 | 직구가이드 #",
        " 알리 가격·평점 | 직구가이드 #",
        " 알리 가격 | 직구가이드 #",
        " 가격·평점 | 직구가이드 #",
    ):
        t = f"{name}{suffix}{pid}"
        if len(t) <= 60:
            return t
    tail = f" | 직구가이드 #{pid}"
    budget = 60 - len(tail)
    nm = name[:budget].rstrip()
    cut = nm.rfind(" ")
    if cut > budget * 0.5:
        nm = nm[:cut].rstrip()
    return nm + tail

# 제품명(국문·영문)에서 브랜드를 판별하는 규칙. 앞에 있는 규칙이 우선한다.
BRAND_PATTERNS = [
    # 국문 표기 브랜드
    (r"레노버", "Lenovo"),
    (r"샤오미|미지아", "Xiaomi"),
    (r"베이스어스", "Baseus"),
    (r"유그린", "UGREEN"),
    (r"오리코", "ORICO"),
    (r"네이처하이크", "Naturehike"),
    (r"에디파이어", "Edifier"),
    (r"하기비스", "Hagibis"),
    (r"어썸테크|어썸텍", "Awesometech"),
    (r"에사거|에사저", "Essager"),
    (r"GUHUAVMI", "GUHUAVMI"),
    (r"UPSIREN", "UPSIREN"),
    (r"\bVGR\b", "VGR"),
    (r"\bKZ\b", "KZ"),
    (r"\bXK\b", "XK"),
    (r"유원트", "uwant"),
    (r"앤커", "Anker"),
    (r"앤버닉", "Anbernic"),
    (r"아야네오", "AYANEO"),
    (r"레트로이드", "Retroid"),
    (r"오토캐스트", "Ottocast"),
    (r"울란지", "Ulanzi"),
    (r"울프박스", "Wolfbox"),
    (r"이튼울프", "ETENWOLF"),
    (r"타임모어", "TIMEMORE"),
    (r"로지텍", "Logitech"),
    (r"샥즈", "Shokz"),
    (r"코닥", "Kodak"),
    (r"파나소닉", "Panasonic"),
    (r"빅미", "Bigme"),
    (r"조너", "JONR"),
    (r"투키", "Tooky"),
    (r"벤션", "Vention"),
    (r"올도큐브", "ALLDOCUBE"),
    (r"블랙뷰", "Blackview"),
    (r"웍스", "WORX"),
    (r"노혼", "NOHON"),
    (r"피온레이", "Pionray"),
    (r"오니쿠마", "ONIKUMA"),
    (r"좀비캣", "ZOMBIES CAT"),
    (r"라우니", "ROUNY"),
    (r"이닉", "inic"),
    (r"이놀", "Innol"),
    (r"삼성", "Samsung"),
    (r"무브스피드", "Movespeed"),
    (r"크로스건", "CROSSGUN"),
    (r"게임서", "GameSir"),
    # 영문 표기 브랜드
    (r"\bLenovo\b", "Lenovo"),
    (r"\bXiaomi\b|\bRedmi\b|\bMijia\b", "Xiaomi"),
    (r"\bBaseus\b", "Baseus"),
    (r"\bUGREEN\b", "UGREEN"),
    (r"\bOrico\b", "ORICO"),
    (r"\bGMKtec\b", "GMKtec"),
    (r"\bFIREBAT\b", "FIREBAT"),
    (r"\bBlackview\b", "Blackview"),
    (r"\bLDNIO\b", "LDNIO"),
    (r"\bXPPen\b", "XPPen"),
    (r"\bAlldocube\b", "ALLDOCUBE"),
    (r"\bKingSpec\b", "KingSpec"),
    (r"\bNetac\b", "Netac"),
    (r"\bAnker\b", "Anker"),
    (r"\bEdifier\b", "Edifier"),
    (r"\bNaturehike\b", "Naturehike"),
    (r"\bQCY\b", "QCY"),
    (r"\bHTC\b", "HTC"),
    (r"\bAmazfit\b", "Amazfit"),
    (r"\bAMD\b", "AMD"),
    (r"\bKodak\b", "Kodak"),
    (r"\bPanasonic\b", "Panasonic"),
    (r"\bTooky\b", "Tooky"),
    (r"\bUlanzi\b", "Ulanzi"),
    (r"\bFLEXTAIL\b", "FLEXTAIL"),
    (r"\bWolfbox\b", "Wolfbox"),
    (r"\bUperfect\b", "Uperfect"),
    (r"\b70mai\b", "70mai"),
    (r"\bAkko\b", "Akko"),
    (r"\bAttack\s*Shark\b", "Attack Shark"),
    (r"\b8BitDo\b", "8BitDo"),
    (r"\bAULA\b", "AULA"),
    (r"\bRetroid\b", "Retroid"),
    (r"\bEWA\b", "EWA"),
    (r"\bMCHOSE\b", "MCHOSE"),
    (r"\bDOCO\b", "DOCO"),
    (r"\bAYANEO\b", "AYANEO"),
    (r"\bZeuslap\b", "Zeuslap"),
    (r"\bHiBy\b", "HiBy"),
    (r"\bMonster\b", "Monster"),
    (r"\bALIENTEK\b", "ALIENTEK"),
    (r"\bSkull\b", "Skull & Co."),
    (r"\bETENWOLF\b", "ETENWOLF"),
    (r"\bDeli\b", "Deli"),
    (r"\bThundeal\b", "Thundeal"),
    (r"\bJoyroom\b", "Joyroom"),
    (r"\bDivoom\b", "Divoom"),
    (r"\bGodox\b", "Godox"),
    (r"\bVGN\b", "VGN"),
    (r"\bTelesin\b", "Telesin"),
    (r"\bMovespeed\b", "Movespeed"),
    (r"\bBiwin\b", "Biwin"),
    (r"\bXIKCU\b", "XIKCU"),
    (r"\bDUKA\b", "DUKA"),
    (r"\bMLLSE\b", "MLLSE"),
    (r"\bPipo\b", "Pipo"),
    (r"\bGenMachine\b", "GenMachine"),
    (r"\bCHUWI\b", "CHUWI"),
    (r"\bCubot\b", "Cubot"),
    (r"\bKingKong\b|\bKingkong\b", "Kingkong"),
    (r"\bPRITOM\b", "PRITOM"),
    (r"\bROUNY\b", "ROUNY"),
    (r"\bInnol\b", "Innol"),
    (r"\binic\b", "inic"),
    (r"\bSJCAM\b", "SJCAM"),
    (r"\bOurlife\b", "Ourlife"),
    (r"\bDrift\b", "Drift"),
    (r"\bJIUYIN\b", "JIUYIN"),
    (r"\bDaveluck\b", "Daveluck"),
    (r"\bNaviFly\b", "NaviFly"),
    (r"\bHippcron\b", "Hippcron"),
    (r"\bTARKA\b", "TARKA"),
    (r"\bDotwise\b", "Dotwise"),
    (r"\bWidesea\b", "Widesea"),
    (r"\bHagibis\b", "Hagibis"),
    (r"\bEssager\b", "Essager"),
    (r"\bCMF\b", "CMF"),
    (r"\bZeblaze\b", "Zeblaze"),
    (r"\bBunnyfly\b", "Bunnyfly"),
    (r"\bQOOVI\b", "QOOVI"),
    (r"\bElight\b", "Elight"),
    (r"\bMagcubic\b", "Magcubic"),
    (r"\bVention\b", "Vention"),
    (r"\bWUBEN\b", "WUBEN"),
    (r"\bDDPAI\b", "DDPAI"),
    (r"\bOttocast\b", "Ottocast"),
    (r"\bAnbernic\b", "Anbernic"),
    (r"\bCROSSGUN\b", "CROSSGUN"),
    (r"\bGameSir\b", "GameSir"),
]

# 브랜드 표기가 없는 무브랜드/공용 제품에서 영문명 첫 단어를 브랜드로 오인하지 않기 위한 목록
GENERIC_BRAND_WORDS = {
    "mini", "fhd", "vacuum", "universal", "laptop", "wireless", "multi-function", "magnetic",
    "solar", "portable", "2.8-inch", "11.3-inch", "2500w", "72w", "card-style", "anti-loss",
    "carplay", "10-outlet", "ultra-mini", "ai", "e", "gt3", "brushless", "60000mah",
    "two-button", "multi-purpose", "cordless", "550w", "aluminum", "59-key", "auto", "cw15",
    "mac", "6-inch", "liquid-cooled", "cube", "high-capacity", "genuine-recognized",
    "sata-to-usb", "bluetooth", "digital", "nfc", "1.8-inch", "4.3-inch", "gaming", "140w",
    "ceiling", "cylindrical", "all-in-one", "foldable", "5-in-1", "power", "dual-head", "cup",
    "smart", "240w", "i3", "ryzen", "usb-c", "65w", "10l", "6.5l", "5k", "1080p",
    "10.26\"", "6.5\"", "orientation", "i9-10980hk", "i9", "led", "rgb", "pc", "usb",
    "iphone", "n150", "usb-c", "gan", "dock", "din", "ssd", "pro", "lcd", "qi2", "mah",
    "in-1", "wifi",
}


def product_brand(p: dict) -> str:
    """제품명에서 브랜드를 판별한다. 판별 불가한 공용 제품은 'Unbranded'."""
    text = f"{p.get('name', '')} {p.get('nameEn', '')}"
    for pattern, brand in BRAND_PATTERNS:
        if re.search(pattern, text):
            return brand
    # 매핑에 없는 신규 제품: 영문명 첫 단어가 브랜드처럼 보일 때만(약어·카멜표기·모델숫자 포함) 추출
    for word in re.findall(r"[A-Za-z][A-Za-z0-9&+.\-]*", p.get("nameEn") or ""):
        clean = word.strip(".-")
        if len(clean) < 4 or clean.lower() in GENERIC_BRAND_WORDS:
            continue
        brandish = (
            bool(re.search(r"[a-z][A-Z]", clean))
            or clean.isupper()
            or (bool(re.search(r"\d", clean)) and bool(re.search(r"[A-Za-z]", clean)))
        )
        if brandish:
            return clean
    return "Unbranded"


# 사이트 카테고리 → 관부가세 계산기 품목 구분
# 카테고리 페이지 검색 타이틀·설명 — 검색자가 쓰는 말(브랜드·가격대·비교)을 앞에 둔다(2026-12-29 AI 팀 감사).
CAT_SEO = {
    "mini-pc": ("알리 미니PC 추천 2027 – CPU·관세·실구매가 비교 (2026년 12월 실측가) | 직구가이드",
                "알리 미니PC·태블릿 {n}종을 CPU·관세·실구매가로 비교했어요. $150 넘으면 관세 0%·부가세 10% — 관세 포함 실구매가 계산법, 전원·윈도우 확인까지. (2026년 12월 실측가 · 최신 가격 확인일 {d})"),
    "power": ("알리 GaN 충전기 추천 (65W·100W·140W) | 포트·플러그·KC 인증 비교 | 직구가이드",
              "알리 GaN 충전기·보조배터리 {n}종을 65W·100W·140W 출력과 포트·플러그(KR/EU/US)·KC 표기별로 비교했어요. 충전기 조합기로 내 기기에 맞는 제품을 바로 찾아보세요. (최신 가격 확인일 {d})"),
    "car": ("알리 자동차용품 추천 {n}종 | 테슬라·현대·기아 차종별 | 직구가이드",
            "테슬라 모델3·모델Y, 현대·기아 인기 차종별 알리익스프레스 자동차용품 {n}종을 실측 가격과 함께 정리했어요. 차종별 가이드로 호환성과 구매 전 확인사항을 살펴보세요. (최신 가격 확인일 {d})"),
    "tech": ("알리 테크·가젯 추천 {n}종 | 가성비 전자제품 비교 | 직구가이드",
             "알리익스프레스 인기 테크·가젯 {n}종을 실측 가격과 주요 스펙으로 비교했어요. 용도별 추천 제품과 구매 전 확인사항을 정리했습니다. (최신 가격 확인일 {d})"),
    "living": ("알리 생활·조명 추천 {n}종 | 가성비 살림템 비교 | 직구가이드",
               "알리익스프레스 생활용품·조명 {n}종을 가격과 기능별로 비교했어요. 실용적인 직구 제품과 구매 시 주의사항을 확인하세요. (최신 가격 확인일 {d})"),
    "outdoor": ("알리 캠핑·아웃도어 추천 {n}종 | 랜턴·장비 비교 | 직구가이드",
                "캠핑 랜턴과 아웃도어 장비 등 알리익스프레스 캠핑·아웃도어 {n}종을 가격과 용도별로 비교했어요. 구매 전 확인사항을 함께 정리했습니다. (최신 가격 확인일 {d})"),
    "av": ("알리 카메라·오디오 추천 {n}종 | 이어폰·스피커·웹캠 비교 | 직구가이드",
           "알리익스프레스 이어폰·헤드폰·스피커·웹캠·카메라 장비 {n}종을 가격과 스펙별로 비교했어요. 용도에 맞는 제품과 직구 시 주의사항을 확인하세요. (최신 가격 확인일 {d})"),
}

CAT_TO_DUTY = {
    "mini-pc": "ita",
    "tech": "ita",
    "power": "ita",
    "living": "living",
    "av": "appliance",
    "outdoor": "living",
    "car": "living",
}


def sale_usd(sale: str) -> str:
    """'$79' / '$1,299' → '79' / '1299'"""
    digits = "".join(ch for ch in str(sale or "") if ch.isdigit() or ch == ".")
    return digits.rstrip(".")


def ga_snippet() -> str:
    return f"""<meta name="google-adsense-account" content="{ADSENSE_ACCOUNT}">
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA_ID}');
</script>"""


def esc(s: object) -> str:
    return html.escape(str(s or ""), quote=True)


NOTE_CLASS = {
    "stock": "wbadge--stock",
    "shipfee": "wbadge--shipfee",
    "plug": "wbadge--plug",
    "barebone": "wbadge--barebone",
    "delay": "wbadge--delay",
    "review-agg": "wbadge--agg",
    "cert": "wbadge--delay",
    "option": "wbadge--barebone",   # 옵션가·구성 확인 (2026-12-25 신규)
}


def note_badge_html(n: dict) -> str:
    cls = NOTE_CLASS.get(n.get("type", ""), "wbadge--plug")
    tip = n.get("detail") or n.get("label") or ""
    if n.get("checkedAt"):
        tip = f"{tip} ({n['checkedAt']} 확인)".strip()
    return (
        f'<span class="wbadge {cls}" title="{esc(tip)}">'
        f'{esc(n.get("label") or "")}</span>'
    )


def notes_row_html(p: dict, limit: int | None = None) -> str:
    notes = buyer_notes(p, limit)
    if not notes:
        return ""
    return "".join(note_badge_html(n) for n in notes)


PRECHECK_NOTE_TYPES = ("stock", "plug", "cert", "option", "barebone", "shipfee")


def precheck_html(p: dict, cat_id: str, sale: str, un_info: dict | None = None) -> str:
    """모바일 첫 화면용 '주문 전 핵심 확인' 1줄 (2026-12-29 AI 팀 개편 ③).

    - 면세 한도($150, 자가사용 기준) 안팎 여부와, 실측 확인 메모 중 가장 중요한 주의 1개
      (플러그·KC·옵션·베어본·재고)만 표시한다. 판매 불가 상품은 안내 배너가 우선이라 생략.
    """
    if un_info:
        return ""
    items: list[str] = []
    usd = None
    raw = sale_usd(sale or "")
    try:
        usd = float(raw) if raw else None
    except ValueError:
        usd = None
    if usd is not None and usd > 0:
        if usd <= 150:
            items.append('<span class="pc-item pc-duty">✓ 단품 주문 시 면세 한도($150) 이내 · 자가사용 기준</span>')
        else:
            items.append(
                f'<span class="pc-item pc-duty pc-duty--over">! ${usd:,.0f} — 면세 한도($150) 초과, 관부가세가 붙을 수 있어요</span>'
            )
    note = next((n for n in buyer_notes(p) if n.get("type") in PRECHECK_NOTE_TYPES), None)
    if note:
        label = note.get("label") or ""
        items.append(
            f'<span class="pc-item pc-warn" title="{esc(note.get("detail") or label)}">! {esc(label)}</span>'
        )
    elif cat_id in ("mini-pc", "tech", "av", "power", "living"):
        items.append('<span class="pc-item pc-warn">! 플러그·KC 인증 표기는 결제 전에 확인하세요</span>')
    if not items:
        return ""
    return '<div class="precheck" aria-label="주문 전 핵심 확인">' + "".join(items) + "</div>"


def price_history_html(p: dict) -> str:
    """실측 가격 히스토리 — 순수 SVG 미니 그래프(2회 이상) 또는 기록 시작 안내(1회)."""
    pts = price_points(p)
    if not pts:
        return ""
    pid = esc(p["id"])
    if len(pts) < 2:
        pt = pts[0]
        return f'''<section class="ph-card reveal" id="price-history" aria-labelledby="ph-title-{pid}">
  <h2 class="sec-title" id="ph-title-{pid}">실측 가격 히스토리</h2>
  <p class="ph-single">실측 기준가 기록 시작({esc(pt["date"])}) · 순환 점검으로 추이 누적 중</p>
  <p class="ph-foot">기준가 약 {int(pt["krw"]):,}원 · 매일 30개씩 순환 점검하며 실측 기록을 쌓습니다.</p>
</section>'''

    # 날짜 순(오래된 → 최신)
    vals = [int(x["krw"]) for x in pts]
    last, prev = vals[-1], vals[-2]
    diff = last - prev
    pct = (diff / prev * 100) if prev else 0.0
    if diff < 0:
        dcls, dtxt = "ph-delta--down", f"직전 기록 대비 ▼ {abs(diff):,}원 ({pct:.1f}%)"
    elif diff > 0:
        dcls, dtxt = "ph-delta--up", f"직전 기록 대비 ▲ {diff:,}원 (+{pct:.1f}%)"
    else:
        dcls, dtxt = "ph-delta--flat", f"직전 기록과 동일 (0원, 0.0%)"

    # SVG 좌표 — 가로로 늘어나는 선·면적은 preserveAspectRatio="none" SVG로 그리고,
    # 점은 HTML 원(찌그러짐 없음)·날짜 라벨은 SVG 밖 HTML flexbox로 표시한다.
    W, H = 340.0, 84.0
    PADX, PADT, PADB = 10.0, 12.0, 14.0
    from datetime import date as _date
    ords = [_date.fromisoformat(x["date"]).toordinal() for x in pts]
    span = max(ords) - min(ords)
    lo, hi = min(vals), max(vals)
    vspan = max(hi - lo, 1)
    inner_w = W - PADX * 2
    inner_h = H - PADT - PADB
    coords = []
    for i, (o, v) in enumerate(zip(ords, vals)):
        x = PADX + (inner_w * ((o - min(ords)) / span) if span else (inner_w * (i / (len(pts) - 1))))
        # 값이 모두 같으면 가운데 수평선
        if hi == lo:
            y = PADT + inner_h / 2
        else:
            y = PADT + inner_h * (1 - (v - lo) / vspan)
        coords.append((round(x, 1), round(y, 1), v, pts[i]["date"]))
    line_pts = " ".join(f"{x},{y}" for x, y, _, _ in coords)
    area = (f"{coords[0][0]},{H - PADB + 2} " + line_pts + f" {coords[-1][0]},{H - PADB + 2}")
    dots = "".join(
        f'<span class="ph-dot{" ph-dot--last" if i == len(coords) - 1 else ""}" '
        f'style="left:{x / W * 100:.2f}%;top:{y / H * 100:.2f}%" '
        f'title="{esc(d)} · {v:,}원"></span>'
        for i, (x, y, v, d) in enumerate(coords)
    )
    first_d, last_d = pts[0]["date"], pts[-1]["date"]
    aria = f"실측 가격 추이 그래프: {first_d} {vals[0]:,}원 → {last_d} {vals[-1]:,}원({len(pts)}회 기록, 직전 기록 대비 {diff:+,}원)"
    return f'''<section class="ph-card reveal" id="price-history" aria-labelledby="ph-title-{pid}">
  <div class="ph-head">
    <h2 class="sec-title" id="ph-title-{pid}">실측 가격 히스토리</h2>
    <span class="ph-delta {dcls}">{esc(dtxt)}</span>
  </div>
  <div class="ph-chart" role="img" aria-label="{esc(aria)}">
    <svg class="ph-svg" viewBox="0 0 {W:.0f} {H:.0f}" aria-hidden="true" focusable="false" preserveAspectRatio="none">
      <polygon points="{area}" fill="#fee2e2" opacity="0.55"></polygon>
      <polyline class="ph-line" points="{line_pts}"></polyline>
    </svg>
    {dots}
  </div>
  <div class="ph-dates" aria-hidden="true"><span>{esc(first_d)}</span><span>{esc(last_d)}</span></div>
  <p class="ph-foot">실측 기록 {len(pts)}회 · 최근 {esc(last_d)} 기준 {last:,}원 · 알리 판매 페이지에서 직접 확인한 판매가입니다(옵션·세일·환율에 따라 달라질 수 있음).</p>
</section>'''


def price_level_html(p: dict) -> str:
    """가격 단계 게이지 — 실측 가격 히스토리(price_history.json)만으로 판정한다.

    n < 2 이면 과도한 박스 없이 1줄 정직 안내만. n >= 2 이면 게이지 + 단계 배지 + 4칸 요약.
    """
    a = price_level.analyze_product(p)
    if not a:
        return ""
    pid = esc(p["id"])
    if a["level"] == "start":
        return (
            f'<p class="plv-start-line reveal" id="price-level">'
            f'<b>관측 시작</b> · 기록 {a["count"]}회 — 다음 실측부터 가격 단계를 보여드려요</p>'
        )
    desc = price_level.LEVEL_DESC[a["level"]]
    return f'''<section class="plv-card reveal" id="price-level" aria-labelledby="plv-title-{pid}">
  <div class="plv-head">
    <h2 class="sec-title" id="plv-title-{pid}">가격 단계</h2>
    {price_level.badge_html(a)}
  </div>
  <p class="plv-desc">{esc(desc)}</p>
  {price_level.gauge_html(a)}
  {price_level.stats_html(a)}
  <p class="plv-note">최근 실측 {esc(a["cur_date"])} · 직구가이드가 알리 판매 페이지에서 직접 확인한 실측 가격 {a["count"]}회 기록만으로 계산한 위치입니다. 옵션·세일·환율에 따라 달라질 수 있어요. <a href="../../drops/">전체 가격 단계·하락 목록 →</a></p>
</section>'''


def rel_card_html(x: dict, up: str = "../") -> str:
    """제품 카드(관련 상품·카테고리 목록 공용) — 검증 배지·가격 확인일을 포함한다."""
    price = krw_text(x)
    notes = notes_row_html(x, 2)
    notes_html = f'<div class="rel-notes">{notes}</div>' if notes else ""
    un_badge = price_level.unavailable_badge(x["n"])
    un_html = f'<div class="rel-status rel-status--un">{esc(un_badge)}</div>' if un_badge else ""
    return (
        f'<a class="rel-card" href="{up}{x["n"]}/" data-item-id="{esc(x["id"])}" '
        f'data-item-name="{esc(x["name"])}" data-item-category="{esc(CATS.get(x["cat"], ""))}" '
        f'data-price="{int(x.get("krw") or 0)}" data-jg-select>'
        f'<img src="{esc(thumbs.thumb_path(x.get("img") or "assets/logo.png", "../../"))}" alt="{esc(alt_text.product_card_alt(x))}" width="400" height="400" loading="lazy" decoding="async">'
        f'<div class="rel-body"><div class="rel-name">#{esc(x["id"])} {esc(x["name"])}</div>'
        f'{un_html}'
        f'{notes_html}'
        f'<div class="rel-price">{esc(price)}</div>'
        f'<div class="rel-vb">{verification_badge(x)}</div></div></a>'
    )


def detail_sections(p: dict) -> str:
    """제품 상세 확장 영역 — 데이터가 없어도 카테고리 공통 안내로 채워진다."""
    d = detail_for(p)
    pros = "".join(f"<li>{esc(x)}</li>" for x in d["pros"])
    cons = "".join(f"<li>{esc(x)}</li>" for x in d["cons"])
    checks = "".join(f"<li>{esc(x)}</li>" for x in d["checks"])
    if d["options"]:
        rows = "".join(
            f'<tr><th>{esc(o.get("name", ""))}</th><td>{esc(o.get("note", ""))}</td></tr>'
            for o in d["options"]
        )
        options_html = f'<table class="dtable"><tbody>{rows}</tbody></table>'
    else:
        options_html = '<p class="dempty">옵션 구성과 금액 차이는 결제 화면에서 확인하세요.</p>'
    # 단점 데이터가 없으면 빈칸 대신 '단점' 블록 자체를 숨긴다 — 418개 중 366개가 "정리된 단점 정보가 없어요"
    # 문구를 노출해 검토하지 않았다는 인상만 주었다(2026-12-29 AI 팀 감사). 장점만 단독 카드로 보여 준다.
    if cons:
        merit_html = (
            '<div class="dgrid">\n'
            f'      <div class="dblock dblock--pros"><h3>장점</h3><ul>{pros}</ul></div>\n'
            f'      <div class="dblock dblock--cons"><h3>단점 · 아쉬운 점</h3><ul>{cons}</ul></div>\n'
            '    </div>'
        )
    else:
        merit_html = f'<div class="dblock dblock--pros"><h3>장점</h3><ul>{pros}</ul></div>'
    return f"""
  <section class="detail-sec reveal" id="detail">
    <h2 class="sec-title">이 제품, 어떤 분께 맞을까</h2>
    <div class="dgrid">
      <div class="dblock"><h3>추천 대상</h3><p>{esc(d["audience"])}</p></div>
      <div class="dblock"><h3>추천 이유</h3><p>{esc(d["reason"])}</p></div>
    </div>
    {merit_html}
    <div class="dblock"><h3>옵션 차이</h3>{options_html}</div>
    <div class="dblock"><h3>구매 전 확인사항</h3><ul class="dcheck">{checks}</ul></div>
  </section>"""


def videos_section(p: dict) -> str:
    vids = videos_for(p)
    if not vids:
        return ""
    items = "".join(
        f'<a class="vid-item" href="{esc(v["url"])}" target="_blank" rel="noopener">'
        f'<span class="vid-play"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5-11-6.5Z" fill="currentColor"/></svg></span>'
        f'<span class="vid-title">{esc(v.get("title") or "관련 영상")}'
        f'<span class="vid-sub">유튜브 직구가이드 · {esc(v.get("kind") or "영상")}</span></span></a>'
        for v in vids
    )
    return f'<section class="reveal" id="videos"><h2 class="sec-title">관련 영상</h2><div class="vid-grid">{items}</div></section>'


def temu_compare_html(p: dict, cat_label: str) -> str:
    """알리 vs 테무 2열 가격 비교 카드 — data/temu_matches.json 에 매칭이 있는 제품만.

    테무 가격·링크·평점은 data/temu_matches.json, 알리 가격·링크·평점은 products.json 한 곳에서만 읽는다.
    유사품(similar)은 동일 제품으로 오해하지 않도록 매칭 상품명과 스펙 요약을 반드시 함께 표시한다.
    """
    t = temu_for(p)
    if not t:
        return ""
    pid = str(p["id"])
    name = p["name"]
    ali_price = f"{int(p['krw']):,}원" if p.get("krw") else (p.get("sale") or "가격 확인")
    ali_checked = p.get("priceCheckedAt") or PRICE_CHECKED
    ali_sub = f'할인 적용 기준 · <span class="tcmp-nowrap">확인일 {esc(ali_checked)}</span>'
    ali_rate_parts: list[str] = []
    try:
        ali_rating = float(p.get("rating"))
    except (TypeError, ValueError):
        ali_rating = 0.0
    if ali_rating > 0:
        ali_rate_parts.append(f'<span class="tcmp-star" aria-hidden="true">★</span> {ali_rating:.1f}')
    orders_txt = str(p.get("orders") or "").strip()
    if orders_txt:
        ali_rate_parts.append(f"{esc(orders_txt)} 판매")
    ali_rate = " · ".join(ali_rate_parts) if ali_rate_parts else "알리 판매 페이지 집계"

    exact = str(t.get("matchType") or "").lower() == "exact"
    flag = "동일품" if exact else "유사품"
    temu_sub = f"{flag} · 신규혜택 별도"
    temu_rate_parts: list[str] = []
    if t.get("temuRating") is not None:
        try:
            temu_rate_parts.append(f'<span class="tcmp-star" aria-hidden="true">★</span> {float(t["temuRating"]):.1f}')
        except (TypeError, ValueError):
            pass
    if t.get("temuReviews"):
        try:
            temu_rate_parts.append(f"리뷰 {int(t['temuReviews']):,}")
        except (TypeError, ValueError):
            pass
    if t.get("temuSold"):
        temu_rate_parts.append(f"{esc(str(t['temuSold']))} 판매")
    temu_rate = " · ".join(temu_rate_parts) if temu_rate_parts else "테무 평점 미확인"

    title_txt = (t.get("temuTitle") or "").strip()
    spec_txt = (t.get("specSummary") or "").strip()
    if exact:
        honest = "※ 동일 제품으로 확인된 상품과의 가격 비교입니다."
        honest_cls = "tcmp-honest tcmp-honest--exact"
        match_label = "테무 매칭 상품(동일품)"
    else:
        honest = "※ 동일 제품이 아닌 유사 스펙 제품 비교입니다 — 아래 테무 상품은 이 제품과 같은 모델이 아닙니다."
        honest_cls = "tcmp-honest"
        match_label = "테무 매칭 상품(유사품)"
    checked = t.get("checkedAt") or TEMU_CHECKED
    free_note = f"테무 {TEMU_FREE_SHIPPING:,}원↑ 무료" if TEMU_FREE_SHIPPING else "테무 무료배송 조건 별도"
    note = f"확인일 {esc(checked)} · 세일·쿠폰·옵션·배송비({esc(free_note)})에 따라 변동될 수 있습니다."
    spec_html = f'<p class="tcmp-spec"><span class="tcmp-k">스펙 요약</span>{esc(spec_txt)}</p>' if spec_txt else ""
    short_title = title_txt if len(title_txt) <= 46 else title_txt[:45].rstrip() + "…"
    return f'''<section class="tcmp reveal" id="ali-vs-temu" aria-labelledby="tcmp-title-{esc(pid)}">
  <h2 class="sec-title tcmp-title" id="tcmp-title-{esc(pid)}">알리 vs 테무 가격 비교</h2>
  <div class="tcmp-box">
    <div class="tcmp-grid">
      <div class="tcmp-col tcmp-col--ali">
        <p class="tcmp-platform">AliExpress</p>
        <p class="tcmp-price">{esc(ali_price)}</p>
        <p class="tcmp-sub">{ali_sub}</p>
        <p class="tcmp-rate">{ali_rate}</p>
        <a class="tcmp-btn tcmp-btn--ali" href="{esc(p['url'])}" target="_blank" rel="sponsored noopener noreferrer"
           data-item-id="{esc(pid)}" data-item-name="{esc(name)}" data-item-category="{esc(cat_label)}" data-placement="compare_ali"
           aria-label="알리익스프레스에서 {esc(name)} 가격 확인 (새 창)">알리 가격 확인</a>
      </div>
      <div class="tcmp-col tcmp-col--temu">
        <p class="tcmp-platform">TEMU</p>
        <p class="tcmp-price">{int(t['temuPriceKrw']):,}원</p>
        <p class="tcmp-sub">{esc(temu_sub)}</p>
        <p class="tcmp-rate">{temu_rate}</p>
        <a class="tcmp-btn tcmp-btn--temu" href="{esc(t['temuAffiliateUrl'])}" target="_blank" rel="sponsored noopener noreferrer"
           data-item-id="{esc(pid)}" data-item-name="{esc(name)}" data-item-category="{esc(cat_label)}" data-placement="compare_temu"
           aria-label="테무에서 {esc(flag)} {esc(short_title)} 가격 확인 (새 창)">테무 가격 확인</a>
      </div>
    </div>
    <div class="tcmp-foot">
      <p class="{honest_cls}">{honest}</p>
      <p class="tcmp-match"><span class="tcmp-k">{match_label}</span>{esc(title_txt)}</p>
      {spec_html}
      <p class="tcmp-note">{note}</p>
    </div>
  </div>
</section>
  '''


def compare_section(p: dict) -> str:
    peers = compare_for(p, 4)
    if not peers:
        return ""
    rows = "".join(
        f'<tr><td><a class="cmp-name" href="../{x["n"]}/" data-item-id="{esc(x["id"])}" '
        f'data-item-name="{esc(x["name"])}" data-item-category="{esc(CATS.get(x["cat"], ""))}" data-jg-select>'
        f'#{esc(x["id"])} {esc(x["name"])}</a></td>'
        f'<td class="cmp-price">{esc(krw_text(x))}</td>'
        f'<td>{esc(CATS.get(x["cat"], ""))}</td>'
        f'<td>{esc(x.get("sale") or "")}</td></tr>'
        for x in peers
    )
    cur = (
        f'<tr class="cmp-cur"><td>#{esc(p["id"])} {esc(p["name"])} <b>(이 제품)</b></td>'
        f'<td class="cmp-price">{esc(krw_text(p))}</td>'
        f'<td>{esc(CATS.get(p["cat"], ""))}</td><td>{esc(p.get("sale") or "")}</td></tr>'
    )
    note = price_note_html(cls="price-checked")
    return f'''<section class="reveal" id="compare"><h2 class="sec-title">비교 상품</h2>
    <table class="cmp-table"><thead><tr><th>제품</th><th>참고가</th><th>카테고리</th><th>가격 표기</th></tr></thead>
    <tbody>{cur}{rows}</tbody></table>{note}</section>'''


def main() -> None:
    # 상품 데이터는 tools/site_data.py 한 곳에서만 읽는다 (단일 소스)
    products = PRODUCTS
    cats = {c["id"]: c for c in json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))["categories"] if c["id"] != "all"}
    today = datetime.now().strftime("%Y-%m-%d")
    active_codes = [c for c in CODES if (not c.get("from") or c["from"] <= today) and (not c.get("until") or c["until"] >= today)]
    total = COUNT

    by_cat = defaultdict(list)
    for p in products:
        by_cat[p["cat"]].append(p)

    ref_issues: list[str] = []   # Q&A·링크 참조 검사에서 발견한 불일치 기록

    # 1. Generate 311 individual product pages: site/p/{n}/index.html
    p_dir = ROOT / "p"
    p_dir.mkdir(parents=True, exist_ok=True)
    coupon_html_items = "".join(
        f'<button type="button" class="coupon-chip" data-copy="{esc(c["code"])}" '
        f'data-placement="product_coupon"><code>{esc(c["code"])}</code> · {esc(c.get("label") or c.get("benefit") or "")} <span>복사</span></button>'
        for c in active_codes[:4]
    )

    # 세일 마감 카운트다운 — 할인코드 박스 안에 같은 배지를 넣는다 (share.js 가 1초마다 갱신)
    countdown_html = (
        '<div class="cd-badge cd-badge--sm" data-countdown aria-live="off" role="timer">'
        '<span class="cd-label">마감까지 남은 시간 계산 중…</span></div>'
    )
    coupon_box_html = (
        '<div class="coupon-box">'
        '<div class="coupon-head">세일 마감 카운트다운 · 이달의 선착순 할인코드</div>'
        f'{countdown_html}'
        + (
            f'<div class="coupon-grid">{coupon_html_items}</div>'
            if coupon_html_items
            else '<p class="coupon-note">확인된 코드는 다음 세일 오픈과 함께 공개됩니다 — 새 코드는 유튜브·블로그에서 가장 먼저 나와요.</p>'
        )
        + '</div>'
    )

    for p in products:
        n = p["n"]
        pid = p["id"]
        cat_id = p["cat"]
        cat_label = cats.get(cat_id, {}).get("label", "테크·가젯")
        name = p["name"]
        name_en = p.get("nameEn", "")
        feat = p.get("feature", "")
        sale = p.get("sale", "")
        krw = p.get("krw")
        krw_str = f"약 {krw:,}원" if krw else (sale or "현재 판매가 확인")
        img_rel = f"../../{p['img']}" if p.get("img") else "../../assets/logo.png"
        img_abs = f"https://jikguguide.com/{p['img']}" if p.get("img") else "https://jikguguide.com/assets/logo.png"
        img_w, img_h = 900, 900
        if p.get("img"):
            try:
                from PIL import Image as _PILImage
                with _PILImage.open(ROOT / p["img"]) as _im:
                    img_w, img_h = _im.size
            except Exception:
                pass
        canonical = f"https://jikguguide.com/p/{n}/"
        page_logo_alt = alt_text.logo_alt(f"{name} 알리익스프레스 직구 페이지")
        # 알리 상품 페이지에서 실제 확인한 평점·판매량만 표기 (확인 안 된 제품은 비워 둠)
        try:
            rating_val = float(p.get("rating"))
        except (TypeError, ValueError):
            rating_val = 0.0
        orders_txt = str(p.get("orders") or "").strip()
        pr_parts = []
        if rating_val > 0:
            pr_parts.append(
                '<span class="pr-star"><svg viewBox="0 0 24 24" width="12" height="12" aria-hidden="true"><path d="m12 2.6 2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.5 6.1 20.6l1.2-6.5L2.5 9.5l6.6-.9L12 2.6Z" fill="currentColor"/></svg>'
                f"{rating_val:.1f}</span>"
            )
        if rating_val > 0 and orders_txt:
            pr_parts.append('<span class="pr-note">·</span>')
        if orders_txt:
            pr_parts.append(f'<span class="pr-sold">{esc(orders_txt)} 판매</span>')
        prod_rate_html = (
            '<div class="prod-rate">' + "".join(pr_parts) + '<span class="pr-note">알리익스프레스 실제 집계</span></div>'
            if pr_parts
            else ""
        )
        desc = product_desc(p, krw_str)
        page_title = product_title(p)
        # 단톡방·커뮤니티 공유용 문구
        share_line = f"[직구가이드] {name} — {krw_str} 특가 & 할인코드 모아보기 👉 {canonical}"
        share_text = f"{krw_str} · {feat}"
        if len(share_text) > 130:
            share_text = share_text[:129].rstrip() + "…"
        share_html = (
            '<div class="share-bar share-bar--prod">'
            f'<button type="button" class="share-btn share-btn--primary" data-share data-share-type="product" data-share-id="{esc(pid)}" '
            f'data-share-title="{esc(name)} | 직구가이드 #{esc(pid)}" data-share-text="{esc(share_text)}" data-share-url="{canonical}">'
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 10.6 6.8-3.9M8.6 13.4l6.8 3.9"/></svg>'
            '공유하기</button>'
            f'<button type="button" class="share-btn" data-share-line="{esc(share_line)}" data-share-type="product" data-share-id="{esc(pid)}" '
            f'data-share-title="{esc(name)}" data-share-url="{canonical}">'
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>'
            '카톡·단톡방 한 줄 복사</button>'
            '</div>'
        )

        un_info = price_level.unavailable_info(n)
        # 검색 색인 품질 게이트(price_level.indexable_product 단일 소스): 판매 불가·상세 보강 없는 자동 생성 페이지는 noindex, follow.
        # 페이지는 그대로 200으로 남기고(방문자·내부 링크용) 검색 색인과 사이트맵에서만 뺀다.
        prod_robots = price_level.product_robots(p)
        plv_a = price_level.analyze_product(p)
        plv_inline = price_level.badge_html(plv_a, chip=False) if plv_a and plv_a["level"] != "start" else ""
        precheck_line = precheck_html(p, cat_id, sale, un_info)
        checked_date = p.get("priceCheckedAt") or PRICE_CHECKED
        siblings = [x for x in by_cat[cat_id] if x["n"] != n and not price_level.is_unavailable(x["n"])][:4]
        rel_cards = "".join(rel_card_html(x) for x in siblings)
        detail_html = detail_sections(p)
        videos_html = videos_section(p)
        compare_html = compare_section(p)
        relate_html = related.related_hub_for_product(cat_id, product_brand(p), "../../", p)
        if un_info:
            # 판매 종료·한국 배송 불가·제휴 비대상 — 제휴 버튼을 없애고 안내 + 대체 상품으로 보낸다(2026-12-29 AI 팀 감사).
            # 안내 배너는 가격 상자보다 위(첫 화면)에, 대체 상품 버튼은 원래 CTA 자리에 둔다.
            un_top_html = price_level.unavailable_notice_html(n)
            cta_html = '<a class="cta-alt" href="#rel-alt">대신 살 만한 제품 보기 ↓</a>'
            sticky_html = (
                '<div class="sticky-buy" data-sticky-alt="1" role="complementary" aria-label="대체 상품 보기">'
                f'<p class="sb-note">{esc(AFFILIATE_DISCLOSURE)}</p>'
                '<a class="sb-btn sb-btn--alt" href="#rel-alt">대신 살 만한 제품 보기</a></div>'
            )
            foot_price = f"가격은 마지막 확인일({esc(checked_date)}) 기준 참고가이며, 옵션·세일·환율에 따라 결제 금액이 달라집니다."
        else:
            un_top_html = ""
            cta_html = (
                f'<a class="cta-buy" href="{esc(p["url"])}" target="_blank" rel="nofollow sponsored noopener"'
                f' data-item-id="{esc(pid)}" data-item-name="{esc(name)}" data-item-category="{esc(cat_label)}" data-placement="product_hero">'
                '알리익스프레스에서 현재 판매가 확인 →'
                '</a>'
                + (f'<a class="cta-duty" href="../../calculator/?price={sale_usd(sale)}&currency=USD&cat={CAT_TO_DUTY.get(cat_id, "living")}&n={n}">이 제품 관부가세 계산하기 →</a>' if sale_usd(sale) else '')
            )
            sticky_html = (
                '<div class="sticky-buy" role="complementary" aria-label="알리 현재가 확인">'
                f'<p class="sb-note">{esc(AFFILIATE_DISCLOSURE)}</p>'
                f'<a class="sb-btn" href="{esc(p["url"])}" target="_blank" rel="nofollow sponsored noopener" '
                f'data-item-id="{esc(pid)}" data-item-name="{esc(name)}" data-item-category="{esc(cat_label)}" data-placement="sticky_bar">'
                f'알리 현재가 확인 <span class="sb-price">{esc(krw_str)}</span></a></div>'
            )
            foot_price = f"가격은 {esc(checked_date)}에 알리익스프레스 판매 페이지에서 확인한 참고가이며, 옵션·세일·환율에 따라 결제 금액이 달라집니다."

        gpc_path = gpc_category(p)
        ld_json = json.dumps(
            {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "Product",
                        "name": name,
                        "alternateName": name_en,
                        "description": feat,
                        "image": img_abs,
                        "sku": f"JG-{pid}",
                        "brand": {"@type": "Brand", "name": product_brand(p)},
                        "category": [
                            {
                                "@type": "CategoryCode",
                                "inCodeSet": GPC_CODESET,
                                "codeValue": gpc_path,
                            }
                        ],
                        **(
                            {
                                "aggregateRating": {
                                    "@type": "AggregateRating",
                                    "ratingValue": f"{rating_val:.1f}",
                                    "bestRating": "5",
                                    **(
                                        {"reviewCount": int(p["reviews"])}
                                        if str(p.get("reviews", "")).isdigit()
                                        else {}
                                    ),
                                }
                            }
                            if rating_val > 0
                            else {}
                        ),
                    },
                    {
                        "@type": "BreadcrumbList",
                        "itemListElement": [
                            {"@type": "ListItem", "position": 1, "name": "직구가이드", "item": "https://jikguguide.com/"},
                            {"@type": "ListItem", "position": 2, "name": cat_label, "item": f"https://jikguguide.com/c/{cat_id}/"},
                            {"@type": "ListItem", "position": 3, "name": name, "item": canonical},
                        ],
                    },
                ],
            },
            ensure_ascii=False,
        )

        page_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(page_title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#E52528">
<meta name="robots" content="{prod_robots}">
<script>document.documentElement.classList.add('js');</script>
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="https://jikguguide.com/rss.xml">
<meta property="og:type" content="product">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="{esc(name)} | 직구가이드 #{esc(pid)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(img_abs)}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="{img_w}">
<meta property="og:image:height" content="{img_h}">
<meta property="og:image:alt" content="{esc(name)} | 직구가이드 #{esc(pid)}">
<meta property="og:site_name" content="직구가이드">
<meta property="og:locale" content="ko_KR">
<meta property="product:price:amount" content="{esc(sale_usd(sale))}">
<meta property="product:price:currency" content="USD">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(name)} | 직구가이드 #{esc(pid)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(img_abs)}">
<meta name="twitter:image:alt" content="{esc(name)} | 직구가이드 #{esc(pid)}">
<link rel="shortcut icon" href="/favicon.ico">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="stylesheet" href="../../styles.css">
{ga_snippet()}
<script type="application/ld+json">{ld_json}</script>
<style>{PAGE_CSS}</style>
</head>
<body data-jg-item-id="{esc(pid)}" data-jg-item-name="{esc(name)}" data-jg-item-category="{esc(cat_label)}" data-jg-placement="product_page">
<a class="skip" href="#main">본문으로 바로가기</a>
<header class="seo-nav">
  <a class="seo-brand" href="../../"><img src="../../assets/logo.png" alt="{esc(page_logo_alt)}" width="24" height="24">직구가이드</a>
  <a class="seo-back" href="../../">전체 {total}개 보기 →</a>
</header>
<main id="main" class="seo-wrap">
  <nav class="crumb" aria-label="경로">
    <a href="../../">홈</a> ›
    <a href="../../c/{esc(cat_id)}/">{esc(cat_label)}</a> ›
    <span>#{esc(pid)} {esc(name)}</span>
  </nav>
  <p class="aff-top">광고 · 이 페이지의 링크로 구매하면 직구가이드가 수수료를 받습니다</p>

  <section class="prod-hero reveal">
    <div class="prod-img">
      <img src="{esc(img_rel)}" alt="{esc(alt_text.product_main_alt(p))}" width="{img_w}" height="{img_h}" decoding="async" fetchpriority="high">
    </div>
    <div>
      <div class="hero-badges">
        <span class="prod-badge">#{esc(pid)} · {esc(cat_label)}</span>
        {verification_badge(p)}
        {notes_row_html(p)}
      </div>
      <h1 class="prod-title">{esc(name)}</h1>
      <p class="prod-en">{esc(name_en)}</p>
      <p class="prod-feat">{esc(feat)}</p>
      {un_top_html}
      {prod_rate_html}
      <div class="prod-price-box">
        <span class="prod-price-krw">{esc(krw_str)}</span>
        {f'<span class="prod-price-usd">({esc(sale)})</span>' if sale else ''}
        {plv_inline}
      </div>
      {price_note_html(prefix=('마지막 가격 확인일' if un_info else '가격 확인일'), day=p.get("priceCheckedAt") or "")}
      {precheck_line}
      {cta_html}
      {share_html}
      {coupon_box_html}
    </div>
  </section>

  {temu_compare_html(p, cat_label)}{price_level_html(p)}{price_history_html(p)}
  {detail_html}
  {videos_html}
  {compare_html}
  {relate_html}

  <h2 class="sec-title reveal" id="rel-alt">같은 '{esc(cat_label)}' 추천 제품</h2>
  <section class="rel-grid reveal">{rel_cards}</section>

  <div class="dblock" style="margin-top:22px;">
    <h3>검증 표기 안내</h3>
    <p style="font-size:12.5px;line-height:1.7;color:#4b5563;">
      <span class="vbadge vbadge--used">직접 사용 확인</span> 직구가이드가 제품을 직접 사용해 확인한 내용입니다 ·
      <span class="vbadge vbadge--spec">사양·영상 확인</span> 제조사 사양과 공개된 영상으로 확인한 정보입니다.
      {foot_price}
    </p>
  </div>

  <footer class="seo-foot">
    ※ {esc(AFFILIATE_DISCLOSURE)} 실제 판매가·옵션·배송비는 결제 시점의 각 플랫폼(알리익스프레스·테무) 화면에서 확인해 주세요.<br>
    <a href="../../">직구가이드 홈</a> · <a href="../../c/{esc(cat_id)}/">{esc(cat_label)} 전체 보기</a> · <a href="../../qna/">제품 추천·문의 Q&amp;A</a> · <a href="../../privacy/">개인정보 처리방침</a> · <a href="https://www.youtube.com/@%EC%A7%81%EA%B5%AC%EA%B0%80%EC%9D%B4%EB%93%9C?sub_confirmation=1" target="_blank" rel="noopener">유튜브 직구가이드</a>
    <div class="tool-links">
      직구 도구: <a href="../../calculator/">관부가세 계산기</a> <a href="../../tracking/">통관·배송 조회</a> <a href="../../sizechart/">사이즈 변환표</a> <a href="../../salecalendar/">세일 달력</a> <a href="../../drops/">가격 단계</a> <a href="../../charger-match/">충전기 조합</a> <a href="../../guide/">직구 초보 가이드</a>
    </div>
    <div class="tool-links">
      콘텐츠: <a href="../../brands/">브랜드관</a> <a href="../../curations/">예산·용도별 비교표</a> <a href="../../magazine/">테크 매거진</a>
    </div>
  </footer>
<script src="../../share.js" defer></script>
{UI_JS}
</main>
{sticky_html}
</body>
</html>
"""
        item_dir = p_dir / str(n)
        item_dir.mkdir(parents=True, exist_ok=True)
        (item_dir / "index.html").write_text(page_html, encoding="utf-8")

    # 2. Generate 7 category SEO pages: site/c/{cat_id}/index.html
    c_dir = ROOT / "c"
    c_dir.mkdir(parents=True, exist_ok=True)
    for cat_id, cat_info in cats.items():
        cat_label = cat_info["label"]
        items = by_cat[cat_id]
        max_checked = max((x.get("priceCheckedAt") or "" for x in items), default="") or PRICE_CHECKED
        canonical = f"https://jikguguide.com/c/{cat_id}/"
        cat_logo_alt = alt_text.logo_alt(alt_text.category_logo_topic(cat_id, cat_label))
        seo_title_t, seo_desc_t = CAT_SEO.get(
            cat_id,
            ("알리익스프레스 {cat_label} 추천 모음 ({n}종) | 직구가이드",
             "직구가이드가 직접 뜯어보고 엄선한 알리익스프레스 {cat_label} 추천 제품 {n}종 모음. 현재 판매가 확인 링크와 할인코드를 한눈에 확인하세요. (최신 가격 확인일 {d})"),
        )
        cat_page_title = seo_title_t.format(n=len(items), cat_label=cat_label)
        desc = seo_desc_t.format(n=len(items), cat_label=cat_label, d=max_checked)
        cat_related_html = related.related_hub(f"/c/{cat_id}/", "../../", heading="이 카테고리와 함께 보면 좋은 가이드·비교표")
        cat_hub_html = cat_hub.hub_html(cat_id, items, "../../")
        cat_faq_html = cat_hub.faq_block(cat_id)
        cat_check_html = cat_hub.check_section(cat_id, "../../")
        cat_cross_html = cat_hub.cross_section(cat_id, "../../")
        chips_html = "".join(
            f'<a class="cat-chip{" active" if cid == cat_id else ""}" href="../{esc(cid)}/">{esc(cinfo["label"])} ({len(by_cat[cid])})</a>'
            for cid, cinfo in cats.items()
        )
        # /c/{cat}/ 페이지는 루트에서 2단계 깊이(/c/{cat}/) → 상품 상세 /p/{n}/ 로 가는 상대경로는 ../../p/
        # (../p/ 로 두면 /c/p/{n}/ 이 되어 404. 썸네일은 rel_card_html 안에서 ../../ 고정)
        cards_html = "".join(rel_card_html(x, "../../p/") for x in items)
        cat_graph = [
            {
                "@type": "CollectionPage",
                "name": f"알리익스프레스 {cat_label} 추천 모음",
                "description": desc,
                "url": canonical,
                "numberOfItems": len(items),
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "직구가이드", "item": "https://jikguguide.com/"},
                    {"@type": "ListItem", "position": 2, "name": cat_label, "item": canonical},
                ],
            },
        ]
        cat_faq_ld = cat_hub.faq_jsonld(cat_id, canonical)
        if cat_faq_ld:
            cat_graph.append(cat_faq_ld)
        ld_json = json.dumps({"@context": "https://schema.org", "@graph": cat_graph}, ensure_ascii=False)
        cat_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(cat_page_title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#E52528">
<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<script>document.documentElement.classList.add('js');</script>
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="https://jikguguide.com/rss.xml">
<meta property="og:type" content="website">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="알리 {esc(cat_label)} 추천 {len(items)}종 | 직구가이드">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="https://jikguguide.com/assets/og-home.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기">
<meta property="og:site_name" content="직구가이드">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="알리 {esc(cat_label)} 추천 {len(items)}종 | 직구가이드">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="https://jikguguide.com/assets/og-home.jpg">
<meta name="twitter:image:alt" content="직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기">
<link rel="shortcut icon" href="/favicon.ico">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="stylesheet" href="../../styles.css">
{ga_snippet()}
<script type="application/ld+json">{ld_json}</script>
<style>{PAGE_CSS}</style>
</head>
<body>
<a class="skip" href="#main">본문으로 바로가기</a>
<header class="seo-nav">
  <a class="seo-brand" href="../../"><img src="../../assets/logo.png" alt="{esc(cat_logo_alt)}" width="24" height="24">직구가이드</a>
  <a class="seo-back" href="../../">전체 검색으로 →</a>
</header>
<main id="main" class="seo-wrap">
  <nav class="crumb" aria-label="경로">
    <a href="../../">홈</a> › <span>{esc(cat_label)}</span>
  </nav>
  <h1 class="prod-title" style="margin-bottom:8px;">알리익스프레스 {esc(cat_label)} 추천 {len(items)}종</h1>
  <p class="prod-feat">{esc(desc)}</p>
  {price_note_html(prefix='최신 가격 확인일', day=max_checked)}
  <div class="cat-chips">{chips_html}</div>
{cat_hub_html}{cat_check_html}  <section class="rel-grid reveal">{cards_html}</section>
{cat_faq_html}{cat_cross_html}  {cat_related_html}
  <footer class="seo-foot">
    ※ 이 페이지의 알리익스프레스·테무(Temu) 제휴 링크를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다.<br>
    <a href="../../">직구가이드 홈으로 돌아가기</a> · <a href="../../qna/">제품 추천·문의 Q&amp;A</a> · <a href="../../privacy/">개인정보 처리방침</a>
    <div class="tool-links">
      직구 도구: <a href="../../calculator/">관부가세 계산기</a> <a href="../../tracking/">통관·배송 조회</a> <a href="../../sizechart/">사이즈 변환표</a> <a href="../../salecalendar/">세일 달력</a> <a href="../../drops/">가격 단계</a> <a href="../../charger-match/">충전기 조합</a> <a href="../../guide/">직구 초보 가이드</a>
    </div>
    <div class="tool-links">
      콘텐츠: <a href="../../brands/">브랜드관</a> <a href="../../curations/">예산·용도별 비교표</a> <a href="../../magazine/">테크 매거진</a>
    </div>
  </footer>
{cat_hub.FILTER_JS}
<script src="../../share.js" defer></script>
{UI_JS}
</main>
</body>
</html>
"""
        cat_out = c_dir / cat_id
        cat_out.mkdir(parents=True, exist_ok=True)
        (cat_out / "index.html").write_text(cat_html, encoding="utf-8")

    # 3. Generate Q&A & Contact page: site/qna/index.html
    qna_data = json.loads(QNA_PATH.read_text(encoding="utf-8")) if QNA_PATH.exists() else {"items": []}
    qna_items = qna_data.get("items", [])
    qna_cats = []
    for qi in qna_items:
        c = qi.get("category", "기타")
        if c not in qna_cats:
            qna_cats.append(c)

    qna_cards_html = []
    faq_entities = []
    for qi in qna_items:
        q_cat = qi.get("category", "기타")
        q_txt = qi.get("question", "")
        a_txt = qi.get("answer", "")
        q_date = qi.get("date", today)
        link_parts = []
        for lk in qi.get("links", []):
            href = str(lk.get("href", ""))
            label = lk.get("label", "")
            # /p/{n}/ 링크의 이름표는 products.json 의 실제 제품명으로 맞춘다 (번호-이름 불일치 방지)
            m = re.match(r"^/p/(\d+)/$", href)
            if m:
                prod = BY_N.get(int(m.group(1)))
                if prod:
                    fixed = f'#{prod["id"]} {prod["name"]}'
                    if label and label.replace("#", "").split(" ")[0].lstrip("0") != prod["id"].lstrip("0"):
                        ref_issues.append(
                            f"Q&A {qi.get('id')}: 링크 이름표 '{label}' → #{prod['id']} {prod['name']} (자동 교정)"
                        )
                    label = fixed
                else:
                    ref_issues.append(f"Q&A {qi.get('id')}: 존재하지 않는 제품 링크 {href}")
            link_parts.append(
                f'<a class="qna-link" href="{esc(href)}" data-item-id="{esc(m.group(1) if m else "")}"'
                + (' target="_blank" rel="noopener"' if href.startswith("http") else "")
                + f'>{esc(label)} →</a>'
            )
        links_html = "".join(link_parts)
        # 답변 안 미니 상품 카드 — 연결된 /p/{n}/ 링크 중 앞의 2개는 실물 사진 카드로도 보여 준다
        prod_cards = []
        seen_pn: set[int] = set()
        for lk in qi.get("links", []):
            mm = re.match(r"^/p/(\d+)/$", str(lk.get("href", "")))
            if not mm:
                continue
            pn = int(mm.group(1))
            if pn in BY_N and pn not in seen_pn and len(prod_cards) < 2:
                seen_pn.add(pn)
                prod_cards.append(related.qna_product_card(pn, "../"))
        prods_html = f'<div class="qna-prods">{"".join(prod_cards)}</div>' if prod_cards else ""
        cat_img, cat_alt = related.QNA_CATEGORY_IMG.get(q_cat, ("", ""))
        cat_img = qi.get("image") or cat_img
        cat_alt = qi.get("imageAlt") or cat_alt
        cat_img_html = (
            f'<img class="qna-cat-img" src="../{esc(cat_img)}" alt="{esc(cat_alt)}" width="38" height="38" loading="lazy" decoding="async">'
            if cat_img else ""
        )
        qna_cards_html.append(
            f'<article class="qna-card" id="{esc(qi.get("id", ""))}" data-cat="{esc(q_cat)}">'
            f'<div class="qna-meta"><span class="qna-meta-left">{cat_img_html}<span class="qna-cat">{esc(q_cat)}</span></span><time datetime="{esc(q_date)}">{esc(q_date)}</time></div>'
            f'<h3 class="qna-q">Q. {esc(q_txt)}</h3>'
            f'<p class="qna-a">{esc(a_txt)}</p>'
            + prods_html
            + (f'<div class="qna-links">{links_html}</div>' if links_html else "")
            + "</article>"
        )
        faq_entities.append(
            {
                "@type": "Question",
                "name": q_txt,
                "acceptedAnswer": {"@type": "Answer", "text": a_txt},
            }
        )

    qna_cat_chips = '<button type="button" class="cat-chip active" data-filter="all">전체</button>' + "".join(
        f'<button type="button" class="cat-chip" data-filter="{esc(c)}">{esc(c)}</button>' for c in qna_cats
    )
    related_qna_html = related.related_hub("/qna/", "../", heading="함께 보면 좋은 도구·가이드")
    qna_count = len(qna_items)
    qna_cat_count = len(qna_cats)
    qna_updated = qna_data.get("updated", today)

    qna_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "ContactPage",
                    "@id": "https://jikguguide.com/qna/#contact",
                    "url": "https://jikguguide.com/qna/",
                    "name": "직구가이드 제품 추천 요청 · 구매 문의 · 협업 제안 & Q&A",
                    "description": "알리익스프레스 제품 추천 요청, 할인코드·직구 문의, 브랜드 협업 제안을 남기고 자주 묻는 질문과 추천 답변을 확인하는 소통 창구입니다.",
                    "inLanguage": "ko-KR",
                },
                {
                    "@type": "FAQPage",
                    "@id": "https://jikguguide.com/qna/#faq",
                    "mainEntity": faq_entities,
                },
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "직구가이드", "item": "https://jikguguide.com/"},
                        {"@type": "ListItem", "position": 2, "name": "문의 · Q&A", "item": "https://jikguguide.com/qna/"},
                    ],
                },
            ],
        },
        ensure_ascii=False,
    )

    qna_css = PAGE_CSS + """
  .qna-hero{background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:20px;margin-bottom:22px;box-shadow:0 2px 10px rgba(0,0,0,.04);}
  @media(min-width:680px){.qna-hero{padding:26px;}}
  .qna-form{display:grid;gap:14px;margin-top:16px;}
  .qna-field label{display:block;font-size:13px;font-weight:700;color:#111827;margin-bottom:6px;}
  .qna-field input,.qna-field textarea,.qna-field select{width:100%;box-sizing:border-box;padding:11px 12px;border:1px solid #d1d5db;border-radius:10px;font-size:14px;font-family:inherit;background:#fff;color:#111827;}
  .qna-field input:focus,.qna-field textarea:focus{outline:none;border-color:#E52528;box-shadow:0 0 0 3px rgba(229,37,40,.12);}
  .qna-types{display:flex;flex-wrap:wrap;gap:8px;}
  .qna-type-btn{position:relative;}
  .qna-type-btn input{position:absolute;opacity:0;pointer-events:none;}
  .qna-type-btn span{display:inline-block;padding:8px 13px;border-radius:999px;border:1px solid #d1d5db;background:#fff;font-size:13px;font-weight:600;color:#374151;cursor:pointer;}
  .qna-type-btn input:checked + span{background:#E52528;border-color:#E52528;color:#fff;}
  .qna-submit{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:13px 20px;border:0;border-radius:12px;background:#E52528;color:#fff;font-size:15px;font-weight:800;cursor:pointer;box-shadow:0 4px 14px rgba(229,37,40,.22);}
  .qna-submit:hover{background:#c81e21;}
  .qna-submit:disabled{opacity:.65;cursor:wait;}
  .qna-done{display:none;margin-top:14px;padding:14px 16px;border-radius:12px;background:#ecfdf5;border:1px solid #a7f3d0;color:#065f46;font-size:14px;line-height:1.5;}
  .qna-done.show{display:block;}
  .qna-alt{font-size:12px;color:#6b7280;margin-top:4px;}
  .qna-alt a{color:#B81C1F;font-weight:600;}
  .qna-list{display:grid;gap:14px;}
  .qna-card{background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:18px;box-shadow:0 1px 6px rgba(0,0,0,.03);}
  .qna-meta{display:flex;align-items:center;justify-content:space-between;font-size:12px;color:#6b7280;margin-bottom:8px;}
  .qna-cat{display:inline-block;padding:3px 9px;border-radius:999px;background:#fef2f2;color:#B81C1F;font-weight:700;}
  .qna-q{margin:0 0 8px;font-size:16px;line-height:1.4;font-weight:800;color:#111827;}
  .qna-a{margin:0;font-size:14.5px;line-height:1.65;color:#374151;}
  .qna-links{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px;}
  .qna-link{display:inline-flex;align-items:center;padding:6px 11px;border-radius:8px;background:#f3f4f6;color:#111827;font-size:12.5px;font-weight:700;text-decoration:none;}
  .qna-link:hover{background:#fee2e2;color:#b91c1c;}
  .qna-updated{margin:-6px 0 14px;font-size:12px;font-weight:600;color:#5C6776;}
  .qna-tools{margin-bottom:16px;}
  .qna-tools .cat-chips{margin-bottom:10px;}
  .qna-search{position:relative;margin-bottom:12px;}
  .qna-search input{width:100%;box-sizing:border-box;padding:12px 70px 12px 40px;border:1px solid #d1d5db;border-radius:12px;font-size:14.5px;font-family:inherit;background:#fff;color:#111827;}
  .qna-search input::-webkit-search-cancel-button{display:none;}
  .qna-search input:focus{outline:none;border-color:#E52528;box-shadow:0 0 0 3px rgba(229,37,40,.12);}
  .qna-search svg{position:absolute;left:13px;top:50%;transform:translateY(-50%);width:16px;height:16px;color:#5C6776;pointer-events:none;}
  .qna-search-clear{position:absolute;right:8px;top:50%;transform:translateY(-50%);border:0;background:#f3f4f6;color:#374151;font-size:12px;font-weight:700;border-radius:8px;padding:7px 10px;cursor:pointer;}
  .qna-search-clear:hover{background:#fee2e2;color:#b91c1c;}
  .qna-result{margin:0;font-size:12.5px;font-weight:600;color:#6b7280;}
  .qna-empty{display:none;padding:22px 16px;text-align:center;font-size:14px;color:#6b7280;background:#f9fafb;border:1px dashed #d1d5db;border-radius:12px;}
  .qna-empty.show{display:block;}
  .qna-card:target{border-color:#E52528;box-shadow:0 0 0 3px rgba(229,37,40,.12);}
"""

    qna_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>알리 직구 Q&amp;A — 관세·통관·할인코드·배송 자주 묻는 질문 | 직구가이드</title>
<meta name="description" content="알리익스프레스 직구 자주 묻는 질문 {qna_count}건 — 면세 한도·관세 계산기, 개인통관고유부호, 향수 면세, 전파인증, 천원마트·Choice 무료배송, DCC 차단, 무료반품·분쟁, 통관조회, 해외 사이즈와 제품 추천 요청·문의 폼을 한 페이지에 정리했습니다.">
<meta name="theme-color" content="#E52528">
<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<script>document.documentElement.classList.add('js');</script>
<link rel="canonical" href="https://jikguguide.com/qna/">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="https://jikguguide.com/rss.xml">
<meta property="og:type" content="website">
<meta property="og:url" content="https://jikguguide.com/qna/">
<meta property="og:title" content="알리 직구 Q&amp;A · 제품 추천·문의·협업 &amp; 자주 묻는 질문 | 직구가이드">
<meta property="og:description" content="면세 한도·개인통관고유부호·전파인증·무료배송·DCC·무료반품·통관조회·사이즈까지, 알리 직구 자주 묻는 질문 {qna_count}건과 제품 추천 요청·협업 제안 폼.">
<meta property="og:image" content="https://jikguguide.com/assets/og-home.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기">
<meta property="og:site_name" content="직구가이드">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="알리 직구 Q&amp;A · 제품 추천·문의·협업 &amp; 자주 묻는 질문 | 직구가이드">
<meta name="twitter:description" content="면세 한도·개인통관고유부호·전파인증·무료배송·DCC·무료반품·통관조회·사이즈까지, 알리 직구 자주 묻는 질문 {qna_count}건과 제품 추천 요청·협업 제안 폼.">
<meta name="twitter:image" content="https://jikguguide.com/assets/og-home.jpg">
<meta name="twitter:image:alt" content="직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기">
<link rel="shortcut icon" href="/favicon.ico">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="stylesheet" href="../styles.css">
{ga_snippet()}
<script type="application/ld+json">{qna_ld}</script>
<style>{qna_css}</style>
</head>
<body>
<a class="skip" href="#main">본문으로 바로가기</a>
<header class="seo-nav">
  <a class="seo-brand" href="../"><img src="../assets/logo.png" alt="{esc(alt_text.logo_alt(alt_text.hub_topic('qna')))}" width="24" height="24">직구가이드</a>
  <a class="seo-back" href="../">전체 {total}개 보기 →</a>
</header>
<main id="main" class="seo-wrap">
  <nav class="crumb" aria-label="경로">
    <a href="../">홈</a> › <span>문의 · Q&amp;A</span>
  </nav>

  <section class="qna-hero reveal" id="inquiry-form">
    <span class="prod-badge">소통 창구 · 24시간 접수</span>
    <h1 class="prod-title">제품 추천 요청 · 구매 문의 · 협업 제안</h1>
    <p class="prod-feat" style="margin-bottom:0;">찾으시는 알리 직구 제품 추천, 할인코드 문의, 브랜드·채널 협업 제안을 남겨 주세요. 추천 요청과 자주 묻는 질문은 아래 공개 Q&amp;A에도 답변과 함께 올라갑니다.</p>

    <form class="qna-form" id="jg-form">
      <div class="qna-field">
        <label>문의 유형 *</label>
        <div class="qna-types">
          <label class="qna-type-btn"><input type="radio" name="entry.1644073507" value="제품 추천 요청" checked><span>제품 추천 요청</span></label>
          <label class="qna-type-btn"><input type="radio" name="entry.1644073507" value="할인코드 · 구매 문의"><span>할인코드 · 구매 문의</span></label>
          <label class="qna-type-btn"><input type="radio" name="entry.1644073507" value="협업 · 광고 제안"><span>협업 · 광고 제안</span></label>
          <label class="qna-type-btn"><input type="radio" name="entry.1644073507" value="기타 의견"><span>기타 의견</span></label>
        </div>
      </div>

      <div class="qna-field">
        <label for="f-name">닉네임 또는 회사/브랜드명 *</label>
        <input id="f-name" name="entry.1918502009" type="text" required placeholder="예: 테크좋아 / OO브랜드 담당자">
      </div>

      <div class="qna-field">
        <label for="f-contact">답변 받으실 이메일 또는 연락처 (선택)</label>
        <input id="f-contact" name="entry.543306448" type="text" placeholder="협업 제안이나 개별 회신이 필요하면 남겨 주세요">
      </div>

      <div class="qna-field">
        <label for="f-body">문의 / 추천 요청 / 협업 제안 내용 *</label>
        <textarea id="f-body" name="entry.481053989" rows="4" required placeholder="원하시는 예산, 용도, 제품 번호(예: #044) 등을 함께 적어주시면 더 정확하게 답변해 드릴 수 있어요."></textarea>
      </div>

      <div class="privacy-box" id="privacy-consent">
        <h3>개인정보 수집·이용 안내</h3>
        <dl>
          <dt>수집 목적</dt><dd>{esc(CONSENT.get("purpose", ""))}</dd>
          <dt>수집 항목</dt><dd>{esc(CONSENT.get("items", ""))}</dd>
          <dt>보유·이용 기간</dt><dd>{esc(CONSENT.get("retention", ""))}</dd>
          <dt>동의 거부 권리 및 불이익</dt><dd>{esc(CONSENT.get("refusal", ""))}</dd>
        </dl>
        <label class="consent-row">
          <input type="checkbox" id="f-consent" name="entry.consent" value="동의" required>
          <span>위 개인정보 수집·이용에 동의합니다. (필수) <a href="../privacy/" target="_blank" rel="noopener">개인정보 처리방침 전체 보기 →</a></span>
        </label>
        <p class="consent-warn" id="f-consent-warn">개인정보 수집·이용 동의에 체크해야 문의를 보낼 수 있습니다.</p>
      </div>

      <button type="submit" class="qna-submit" id="f-submit">문의 보내기</button>
      <div class="qna-done" id="f-done" role="status">
        <b>접수가 완료되었습니다!</b><br>
        남겨 주신 내용은 직구가이드 담당자가 확인 후 답변드리며, 많은 분께 도움이 되는 추천 질문은 아래 Q&amp;A에도 반영됩니다.
      </div>
      <p class="qna-alt">폼 전송이 잘 안 되나요? <a href="{esc(qna_data.get('formUrl', ''))}" target="_blank" rel="noopener">구글 폼에서 직접 작성하기 →</a></p>
    </form>
  </section>

  <h2 class="sec-title">자주 묻는 질문 &amp; 추천 Q&amp;A ({qna_count}건)</h2>
  <p class="qna-updated">최종 업데이트 {esc(qna_updated)} · 카테고리 {qna_cat_count}개 · 가격은 항목에 적힌 가격 확인일 기준입니다.</p>
  <div class="qna-tools">
    <div class="qna-search">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-3.2-3.2"></path></svg>
      <label class="sr-only" for="qna-search">Q&amp;A 검색</label>
      <input id="qna-search" type="search" inputmode="search" placeholder="Q&amp;A 검색 — 예: 향수, 천원마트, 무료반품, 사이즈" autocomplete="off">
      <button type="button" class="qna-search-clear" id="qna-search-clear" hidden>지우기</button>
    </div>
    <div class="cat-chips" id="qna-chips">{qna_cat_chips}</div>
    <p class="qna-result" id="qna-result" aria-live="polite"></p>
  </div>
  <section class="qna-list reveal" id="qna-list">{''.join(qna_cards_html)}<div class="qna-empty" id="qna-empty">검색 조건에 맞는 Q&amp;A가 없습니다. 다른 검색어를 입력하거나 ‘전체’를 눌러 주세요.</div></section>

  {related_qna_html}

  <footer class="seo-foot">
    ※ 이 페이지의 알리익스프레스·테무(Temu) 추천 링크를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다.<br>
    <a href="../">직구가이드 홈</a> · <a href="../c/mini-pc/">미니PC·태블릿</a> · <a href="../privacy/">개인정보 처리방침</a> · <a href="https://www.youtube.com/@%EC%A7%81%EA%B5%AC%EA%B0%80%EC%9D%B4%EB%93%9C?sub_confirmation=1" target="_blank" rel="noopener">유튜브 @직구가이드</a>
    <div class="tool-links">
      직구 도구: <a href="../calculator/">관부가세 계산기</a> <a href="../tracking/">통관·배송 조회</a> <a href="../sizechart/">사이즈 변환표</a> <a href="../salecalendar/">세일 달력</a> <a href="../drops/">가격 단계</a> <a href="../charger-match/">충전기 조합</a> <a href="../guide/">직구 초보 가이드</a>
    </div>
    <div class="tool-links">
      콘텐츠: <a href="../brands/">브랜드관</a> <a href="../curations/">예산·용도별 비교표</a> <a href="../magazine/">테크 매거진</a>
    </div>
  </footer>
</main>
<script>
(function () {{
  var form = document.getElementById('jg-form');
  var btn = document.getElementById('f-submit');
  var done = document.getElementById('f-done');
  var consent = document.getElementById('f-consent');
  var warn = document.getElementById('f-consent-warn');
  if (form) {{
    if (consent) {{
      consent.addEventListener('change', function () {{
        if (consent.checked) warn.classList.remove('show');
      }});
    }}
    form.addEventListener('submit', function (e) {{
      e.preventDefault();
      if (consent && !consent.checked) {{
        warn.classList.add('show');
        consent.focus();
        return;
      }}
      btn.disabled = true;
      btn.textContent = '전송 중...';
      var fd = new FormData(form);
      var qType = fd.get('entry.1644073507') || '기타';
      fetch('{FORM_ACTION}', {{ method: 'POST', mode: 'no-cors', body: fd }})
        .then(function () {{
          if (typeof gtag === 'function') gtag('event', 'submit_inquiry', {{ inquiry_type: qType }});
          form.reset();
          done.classList.add('show');
        }})
        .catch(function () {{
          done.classList.add('show');
        }})
        .finally(function () {{
          btn.disabled = false;
          btn.textContent = '문의 보내기';
        }});
    }});
  }}
  var chips = document.getElementById('qna-chips');
  var qSearch = document.getElementById('qna-search');
  var qClear = document.getElementById('qna-search-clear');
  var qResult = document.getElementById('qna-result');
  var qEmpty = document.getElementById('qna-empty');
  var qCards = Array.prototype.slice.call(document.querySelectorAll('#qna-list .qna-card'));
  var qCat = 'all';
  var qTimer = null;
  function qApply(logSearch) {{
    var q = qSearch ? qSearch.value.trim().toLowerCase() : '';
    var shown = 0;
    qCards.forEach(function (card) {{
      var text = (card.textContent || '').toLowerCase();
      var okCat = (qCat === 'all' || card.dataset.cat === qCat);
      var okQ = (!q || text.indexOf(q) !== -1);
      var on = okCat && okQ;
      card.style.display = on ? '' : 'none';
      if (on) shown++;
    }});
    if (qClear) qClear.hidden = !q;
    if (qResult) qResult.textContent = (q || qCat !== 'all')
      ? ('조건에 맞는 Q&A ' + shown + '건 / 전체 ' + qCards.length + '건')
      : ('전체 ' + qCards.length + '건 · 궁금한 단어로 검색하거나 카테고리를 골라 보세요.');
    if (qEmpty) qEmpty.classList.toggle('show', shown === 0);
    if (logSearch && q && window.JGTrack) {{
      JGTrack.send('filter_use', {{ filter_type: 'qna_search', filter_value: q.slice(0, 60), placement: 'qna_search' }});
    }}
  }}
  if (chips) {{
    chips.addEventListener('click', function (e) {{
      var b = e.target.closest('button[data-filter]');
      if (!b) return;
      chips.querySelectorAll('button').forEach(function (x) {{ x.classList.remove('active'); }});
      b.classList.add('active');
      qCat = b.dataset.filter;
      qApply(false);
      if (window.JGTrack) {{
        JGTrack.send('filter_use', {{ filter_type: 'qna_category', filter_value: qCat, placement: 'qna_chip' }});
      }}
    }});
  }}
  if (qSearch) {{
    qSearch.addEventListener('input', function () {{
      qApply(false);
      clearTimeout(qTimer);
      qTimer = setTimeout(function () {{ qApply(true); }}, 500);
    }});
    qSearch.addEventListener('keydown', function (e) {{
      if (e.key === 'Enter') {{ e.preventDefault(); qApply(true); }}
    }});
  }}
  if (qClear) {{
    qClear.addEventListener('click', function () {{
      qSearch.value = '';
      qApply(false);
      qSearch.focus();
    }});
  }}
  qApply(false);
}})();
</script>
<script src="../share.js" defer></script>
{UI_JS}
</body>
</html>
"""
    qna_dir = ROOT / "qna"
    qna_dir.mkdir(parents=True, exist_ok=True)
    (qna_dir / "index.html").write_text(qna_html, encoding="utf-8")

    try:
        import seo_extras

        seo_extras.write_404(products, cats)
        seo_extras.sync_home_fallback(products, cats)
        print("Generated /404.html · home static fallback synced")
    except Exception as exc:
        print(f"seo extras skipped: {exc}")

    print(f"제품 페이지 {len(products)}개, 카테고리 페이지 {len(cats)}개 생성")

    # 4. Q&A·브랜드관·비교표·매거진·개인정보 처리방침·RSS
    try:
        import build_content

        build_content.rebuild(verbose=False)
        print("Rebuilt /brands/, /curations/, /magazine/ content pages.")
    except Exception as exc:  # 콘텐츠 생성 실패가 제품 페이지 배포를 막지 않게
        print(f"content rebuild skipped: {exc}")

    try:
        import build_tools

        build_tools.main()
    except Exception as exc:
        print(f"tools rebuild skipped: {exc}")

    try:
        import build_seo_files

        build_seo_files.main()
    except Exception as exc:
        print(f"llms rebuild skipped: {exc}")

    try:
        import build_privacy

        build_privacy.build()
        print("Generated /privacy/")
    except Exception as exc:
        print(f"privacy page skipped: {exc}")

    try:
        import build_about

        build_about.build()
        print("Generated /about/")
    except Exception as exc:
        print(f"about page skipped: {exc}")

    try:
        import build_feed

        out = build_feed.build()
        print(f"Generated {out.name} ({out.stat().st_size:,} bytes)")
    except Exception as exc:
        print(f"rss skipped: {exc}")

    # IndexNow 소유 확인 키 파일 (사이트 루트 {key}.txt)
    try:
        from site_data import META as SITE_META

        key = (SITE_META.get("indexNow") or {}).get("key")
        if key:
            (ROOT / f"{key}.txt").write_text(key, encoding="utf-8")
            print(f"Generated {key}.txt (IndexNow key)")
    except Exception as exc:
        print(f"indexnow key skipped: {exc}")

    # 4.5 실측 가격 단계·하락 코너(/drops/) — price_history.json 이 바뀌면 build_pages 만 돌려도 항상 최신으로 갱신
    try:
        import build_drops

        build_drops.main()
    except Exception as exc:
        print(f"drops skipped: {exc}")

    # 5. 마지막 정리: 제품 수 표기 통일 · '최저가' 표현 교체 · RSS/share.js/개인정보 링크 삽입
    try:
        import finalize_output

        finalize_output.run()
    except Exception as exc:
        print(f"finalize skipped: {exc}")

    # 6. sitemap.xml — 실제 파일 해시가 바뀐 URL 만 lastmod 갱신 (data/sitemap_state.json)
    try:
        import build_sitemap

        total_urls, changed = build_sitemap.write(today)
        print(f"sitemap.xml: {total_urls} URLs, {len(changed)} changed")
    except Exception as exc:
        print(f"sitemap skipped: {exc}")

    if ref_issues:
        print(f"참조 불일치 {len(ref_issues)}건:")
        for issue in ref_issues:
            print("  -", issue)
        (ROOT / "data" / "ref_issues.txt").write_text("\n".join(ref_issues) + "\n", encoding="utf-8")
    else:
        stale = ROOT / "data" / "ref_issues.txt"
        if stale.exists():
            stale.unlink()
        print("참조 불일치 없음 (Q&A·/p/ 링크의 제품명·번호 일치)")


if __name__ == "__main__":
    main()

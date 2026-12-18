#!/usr/bin/env python3
"""Generate 311 individual product SEO pages (/p/{n}/), 7 category pages (/c/{cat}/), and sitemap.xml."""
import html
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_PATH = ROOT / "data" / "products.json"
CODES_PATH = ROOT / "data" / "codes.json"
QNA_PATH = ROOT / "data" / "qna.json"
GA_ID = "G-YHLMG7GFSZ"
FORM_ACTION = "https://docs.google.com/forms/d/e/1FAIpQLSd4XE8Lvcp1Ds2sIzU2bOXLHFE2T3GQefHIA2XMUX6eyck4ig/formResponse"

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
  }, { rootMargin: '0px 0px -6% 0px', threshold: 0.06 });
  els.forEach(function (e) { io.observe(e); });
})();
</script>"""

PAGE_CSS = """
  .seo-wrap{max-width:960px;margin:0 auto;padding:18px 16px 56px;}
  .seo-nav{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 16px;border-bottom:1px solid var(--line,#e5e7eb);background:var(--surface,#fff);}
  .seo-brand{font-weight:800;font-size:17px;color:var(--ink,#111827);text-decoration:none;display:inline-flex;align-items:center;gap:8px;}
  .seo-brand img{width:24px;height:24px;border-radius:6px;}
  .seo-back{font-size:13px;font-weight:600;color:#E52528;text-decoration:none;}
  .crumb{display:flex;flex-wrap:wrap;gap:6px;font-size:12.5px;color:#6b7280;margin-bottom:16px;}
  .crumb a{color:#6b7280;text-decoration:none;}
  .crumb a:hover{text-decoration:underline;}
  .prod-hero{display:grid;grid-template-columns:1fr;gap:20px;background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:18px;box-shadow:0 2px 10px rgba(0,0,0,.04);}
  @media(min-width:680px){.prod-hero{grid-template-columns:320px 1fr;padding:24px;}}
  .prod-img{width:100%;aspect-ratio:1/1;border-radius:12px;overflow:hidden;background:#f3f4f6;display:flex;align-items:center;justify-content:center;}
  .prod-img img{width:100%;height:100%;object-fit:cover;display:block;}
  .prod-badge{display:inline-block;font-size:11.5px;font-weight:700;padding:4px 10px;border-radius:999px;background:#fef2f2;color:#E52528;margin-bottom:10px;}
  .prod-title{margin:0 0 6px;font-size:22px;line-height:1.3;font-weight:800;color:#111827;}
  .prod-en{margin:0 0 12px;font-size:13px;color:#6b7280;}
  .prod-feat{margin:0 0 16px;font-size:15px;line-height:1.55;color:#374151;}
  .prod-price-box{display:flex;align-items:baseline;gap:10px;margin-bottom:16px;padding:12px 14px;background:#f9fafb;border-radius:10px;}
  .prod-price-krw{font-size:22px;font-weight:800;color:#E52528;}
  .prod-price-usd{font-size:14px;font-weight:600;color:#6b7280;}
  .prod-rate{display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin:-8px 0 16px;font-size:13px;font-weight:700;color:#6b7280;}
  .prod-rate .pr-star{display:inline-flex;align-items:center;gap:4px;padding:3px 9px;border-radius:6px;background:#fff7e6;color:#996a00;font-weight:800;font-variant-numeric:tabular-nums;}
  .prod-rate .pr-sold{color:#374151;font-variant-numeric:tabular-nums;}
  .prod-rate .pr-note{font-weight:600;font-size:11.5px;color:#9ca3af;}
  .cta-buy{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;padding:14px 18px;border-radius:12px;background:#E52528;color:#fff;font-size:16px;font-weight:800;text-decoration:none;box-shadow:0 4px 14px rgba(229,37,40,.25);}
  .cta-buy:hover{background:#c81e21;}
  .coupon-box{margin-top:16px;border:1px dashed #fca5a5;background:#fff5f5;border-radius:12px;padding:12px 14px;}
  .coupon-head{font-size:12.5px;font-weight:700;color:#b91c1c;margin-bottom:8px;}
  .coupon-box .cd-badge{width:100%;margin-bottom:10px;}
  .coupon-note{margin:0;font-size:11.5px;line-height:1.55;color:#9f1719;}
  .coupon-grid{display:flex;flex-wrap:wrap;gap:8px;}
  .coupon-chip{border:1px solid #fecaca;background:#fff;border-radius:8px;padding:6px 10px;font-size:12px;cursor:pointer;display:inline-flex;align-items:center;gap:6px;color:#111827;}
  .coupon-chip code{font-weight:800;color:#E52528;}
  .sec-title{margin:28px 0 12px;font-size:17px;font-weight:800;color:#111827;}
  .rel-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;}
  @media(min-width:680px){.rel-grid{grid-template-columns:repeat(4,minmax(0,1fr));}}
  .rel-card{display:flex;flex-direction:column;background:#fff;border:1px solid #e5e7eb;border-radius:12px;overflow:hidden;text-decoration:none;color:inherit;}
  .rel-card img{width:100%;aspect-ratio:1/1;object-fit:cover;background:#f3f4f6;}
  .rel-body{padding:10px;}
  .rel-name{font-size:13px;font-weight:700;line-height:1.35;margin:0 0 4px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;}
  .rel-price{font-size:12.5px;font-weight:700;color:#E52528;}
  .seo-foot{margin-top:36px;padding-top:18px;border-top:1px solid #e5e7eb;font-size:12px;color:#6b7280;line-height:1.6;}
  .cat-chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:18px;}
  .cat-chip{padding:7px 12px;border-radius:999px;border:1px solid #e5e7eb;background:#fff;font-size:12.5px;font-weight:600;color:#374151;text-decoration:none;}
  .cat-chip.active{background:#111827;color:#fff;border-color:#111827;}
  .cta-duty{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:10px;padding:11px 16px;border-radius:12px;border:1px solid #e5e7eb;background:#fff;color:#111827;font-size:13.5px;font-weight:700;text-decoration:none;}
  .cta-duty:hover{border-color:#E52528;color:#E52528;}
  .tool-links{display:flex;flex-wrap:wrap;gap:6px 12px;margin-top:8px;}
  .tool-links a{color:#374151;text-decoration:underline;text-underline-offset:3px;}
  .tool-links a:hover{color:#E52528;}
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
    (r"에사거", "Essager"),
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
    return f"""<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA_ID}');
</script>"""


def esc(s: object) -> str:
    return html.escape(str(s or ""), quote=True)


def main() -> None:
    raw = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))
    products = raw["products"]
    cats = {c["id"]: c for c in raw["categories"] if c["id"] != "all"}
    codes_data = json.loads(CODES_PATH.read_text(encoding="utf-8"))
    today = datetime.now().strftime("%Y-%m-%d")
    active_codes = [c for c in codes_data.get("codes", []) if not c.get("until") or c["until"] >= today]

    by_cat = defaultdict(list)
    for p in products:
        by_cat[p["cat"]].append(p)

    # 1. Generate 311 individual product pages: site/p/{n}/index.html
    p_dir = ROOT / "p"
    p_dir.mkdir(parents=True, exist_ok=True)
    coupon_html_items = "".join(
        f'<button type="button" class="coupon-chip" data-copy="{esc(c["code"])}" '
        f'onclick="navigator.clipboard&&navigator.clipboard.writeText(this.dataset.copy);this.querySelector(\'span\').textContent=\'복사됨!\';if(typeof gtag===\'function\')gtag(\'event\',\'copy_coupon\',{{coupon_code:this.dataset.copy}});">'
        f'<code>{esc(c["code"])}</code> · {esc(c.get("label") or c.get("benefit") or "")} <span>복사</span></button>'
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
        krw_str = f"약 {krw:,}원" if krw else (sale or "최저가 확인")
        img_rel = f"../../{p['img']}" if p.get("img") else "../../assets/logo.png"
        img_abs = f"https://jikguguide.com/{p['img']}" if p.get("img") else "https://jikguguide.com/assets/logo.png"
        canonical = f"https://jikguguide.com/p/{n}/"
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
        desc = f"{name} ({name_en}) — {feat} 참고가 {krw_str}. 알리익스프레스 할인코드와 최저가 확인 링크를 한눈에 확인하세요."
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

        siblings = [x for x in by_cat[cat_id] if x["n"] != n][:4]
        rel_cards = "".join(
            f'<a class="rel-card" href="../{x["n"]}/">'
            f'<img src="../../{esc(x.get("img") or "assets/logo.png")}" alt="{esc(x["name"])}" loading="lazy">'
            f'<div class="rel-body"><div class="rel-name">#{esc(x["id"])} {esc(x["name"])}</div>'
            f'<div class="rel-price">{("약 " + format(x["krw"], ",") + "원") if x.get("krw") else esc(x.get("sale",""))}</div></div></a>'
            for x in siblings
        )

        gpc_path = CAT_TO_GPC.get(cat_id, "Electronics")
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
                        "offers": {
                            "@type": "Offer",
                            "url": p["url"],
                            "priceCurrency": "KRW",
                            "price": krw if krw else 0,
                            "availability": "https://schema.org/InStock",
                            "itemCondition": "https://schema.org/NewCondition",
                            # 알리익스프레스 한국 배송 기준: 무료배송(0원), 배송 통화는 Offer와 동일하게 KRW
                            "shippingDetails": {
                                "@type": "OfferShippingDetails",
                                "shippingRate": {
                                    "@type": "MonetaryAmount",
                                    "value": 0,
                                    "currency": "KRW",
                                },
                                "shippingDestination": {
                                    "@type": "DefinedRegion",
                                    "addressCountry": "KR",
                                },
                                "deliveryTime": {
                                    "@type": "ShippingDeliveryTime",
                                    "handlingTime": {
                                        "@type": "QuantitativeValue",
                                        "minValue": 1,
                                        "maxValue": 3,
                                        "unitCode": "DAY",
                                    },
                                    "transitTime": {
                                        "@type": "QuantitativeValue",
                                        "minValue": 7,
                                        "maxValue": 15,
                                        "unitCode": "DAY",
                                    },
                                },
                            },
                            "hasMerchantReturnPolicy": {
                                "@type": "MerchantReturnPolicy",
                                "applicableCountry": "KR",
                                "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
                                "merchantReturnDays": 15,
                                "returnMethod": "https://schema.org/ReturnByMail",
                                "returnFees": "https://schema.org/ReturnFeesCustomerResponsibility",
                            },
                        },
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
<title>{esc(name)} 알리 직구 최저가·핵심 요약 | 직구가이드 #{esc(pid)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#E52528">
<script>document.documentElement.classList.add('js');</script>
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="product">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="{esc(name)} | 직구가이드 #{esc(pid)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(img_abs)}">
<meta property="og:site_name" content="직구가이드">
<link rel="icon" href="../../assets/favicon.png">
<link rel="stylesheet" href="../../styles.css">
{ga_snippet()}
<script type="application/ld+json">{ld_json}</script>
<style>{PAGE_CSS}</style>
</head>
<body>
<header class="seo-nav">
  <a class="seo-brand" href="../../"><img src="../../assets/logo.png" alt="직구가이드">직구가이드</a>
  <a class="seo-back" href="../../">전체 311개 보기 →</a>
</header>
<main class="seo-wrap">
  <nav class="crumb" aria-label="경로">
    <a href="../../">홈</a> ›
    <a href="../../c/{esc(cat_id)}/">{esc(cat_label)}</a> ›
    <span>#{esc(pid)} {esc(name)}</span>
  </nav>

  <section class="prod-hero reveal">
    <div class="prod-img">
      <img src="{esc(img_rel)}" alt="{esc(name)}">
    </div>
    <div>
      <span class="prod-badge">#{esc(pid)} · {esc(cat_label)}</span>
      <h1 class="prod-title">{esc(name)}</h1>
      <p class="prod-en">{esc(name_en)}</p>
      <p class="prod-feat">{esc(feat)}</p>
      <div class="prod-price-box">
        <span class="prod-price-krw">{esc(krw_str)}</span>
        {f'<span class="prod-price-usd">({esc(sale)})</span>' if sale else ''}
      </div>
      {prod_rate_html}
      <a class="cta-buy" href="{esc(p['url'])}" target="_blank" rel="nofollow sponsored noopener"
         onclick="if(typeof gtag==='function')gtag('event','select_product',{{product_name:'{esc(name)}',link_url:this.href}});">
        알리익스프레스 최저가 보기 →
      </a>
      {f'<a class="cta-duty" href="../../calculator/?price={sale_usd(sale)}&currency=USD&cat={CAT_TO_DUTY.get(cat_id, "living")}">이 제품 관부가세 계산하기 →</a>' if sale_usd(sale) else ''}
      {share_html}
      {coupon_box_html}
    </div>
  </section>

  <h2 class="sec-title reveal">같은 '{esc(cat_label)}' 추천 제품</h2>
  <section class="rel-grid reveal">{rel_cards}</section>

  <footer class="seo-foot">
    ※ 이 페이지의 링크를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다. 실제 판매가·옵션·배송비는 결제 시점의 알리익스프레스 화면에서 확인해 주세요.<br>
    <a href="../../">직구가이드 홈</a> · <a href="../../c/{esc(cat_id)}/">{esc(cat_label)} 전체 보기</a> · <a href="../../qna/">제품 추천·문의 Q&amp;A</a> · <a href="https://www.youtube.com/@%EC%A7%81%EA%B5%AC%EA%B0%80%EC%9D%B4%EB%93%9C?sub_confirmation=1" target="_blank" rel="noopener">유튜브 직구가이드</a>
    <div class="tool-links">
      직구 도구: <a href="../../calculator/">관부가세 계산기</a> <a href="../../tracking/">통관·배송 조회</a> <a href="../../sizechart/">사이즈 변환표</a> <a href="../../guide/">직구 초보 가이드</a>
    </div>
    <div class="tool-links">
      콘텐츠: <a href="../../brands/">브랜드관</a> <a href="../../curations/">예산·용도별 비교표</a> <a href="../../magazine/">테크 매거진</a>
    </div>
  </footer>
<script src="../../share.js" defer></script>
{UI_JS}
</main>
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
        canonical = f"https://jikguguide.com/c/{cat_id}/"
        desc = f"직구가이드가 직접 뜯어보고 엄선한 알리익스프레스 {cat_label} 추천 제품 {len(items)}종 모음. 최저가 확인 링크와 할인코드를 한눈에 확인하세요."
        chips_html = "".join(
            f'<a class="cat-chip{" active" if cid == cat_id else ""}" href="../{esc(cid)}/">{esc(cinfo["label"])} ({len(by_cat[cid])})</a>'
            for cid, cinfo in cats.items()
        )
        cards_html = "".join(
            f'<a class="rel-card" href="../../p/{x["n"]}/">'
            f'<img src="../../{esc(x.get("img") or "assets/logo.png")}" alt="{esc(x["name"])}" loading="lazy">'
            f'<div class="rel-body"><div class="rel-name">#{esc(x["id"])} {esc(x["name"])}</div>'
            f'<div class="rel-price">{("약 " + format(x["krw"], ",") + "원") if x.get("krw") else esc(x.get("sale",""))}</div></div></a>'
            for x in items
        )
        ld_json = json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "CollectionPage",
                "name": f"알리익스프레스 {cat_label} 추천 모음",
                "description": desc,
                "url": canonical,
                "numberOfItems": len(items),
            },
            ensure_ascii=False,
        )
        cat_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>알리익스프레스 {esc(cat_label)} 추천 모음 ({len(items)}종) | 직구가이드</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#E52528">
<script>document.documentElement.classList.add('js');</script>
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="알리 {esc(cat_label)} 추천 {len(items)}종 | 직구가이드">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="https://jikguguide.com/assets/logo.png">
<link rel="icon" href="../../assets/favicon.png">
<link rel="stylesheet" href="../../styles.css">
{ga_snippet()}
<script type="application/ld+json">{ld_json}</script>
<style>{PAGE_CSS}</style>
</head>
<body>
<header class="seo-nav">
  <a class="seo-brand" href="../../"><img src="../../assets/logo.png" alt="직구가이드">직구가이드</a>
  <a class="seo-back" href="../../">전체 검색으로 →</a>
</header>
<main class="seo-wrap">
  <nav class="crumb" aria-label="경로">
    <a href="../../">홈</a> › <span>{esc(cat_label)}</span>
  </nav>
  <h1 class="prod-title" style="margin-bottom:8px;">알리익스프레스 {esc(cat_label)} 추천 {len(items)}종</h1>
  <p class="prod-feat">{esc(desc)}</p>
  <div class="cat-chips">{chips_html}</div>
  <section class="rel-grid reveal">{cards_html}</section>
  <footer class="seo-foot">
    ※ 이 페이지의 링크를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다.<br>
    <a href="../../">직구가이드 홈으로 돌아가기</a> · <a href="../../qna/">제품 추천·문의 Q&amp;A</a>
    <div class="tool-links">
      직구 도구: <a href="../../calculator/">관부가세 계산기</a> <a href="../../tracking/">통관·배송 조회</a> <a href="../../sizechart/">사이즈 변환표</a> <a href="../../guide/">직구 초보 가이드</a>
    </div>
    <div class="tool-links">
      콘텐츠: <a href="../../brands/">브랜드관</a> <a href="../../curations/">예산·용도별 비교표</a> <a href="../../magazine/">테크 매거진</a>
    </div>
  </footer>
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
        links_html = "".join(
            f'<a class="qna-link" href="{esc(lk["href"])}"'
            + (' target="_blank" rel="noopener"' if str(lk["href"]).startswith("http") else "")
            + f'>{esc(lk["label"])} →</a>'
            for lk in qi.get("links", [])
        )
        qna_cards_html.append(
            f'<article class="qna-card" data-cat="{esc(q_cat)}">'
            f'<div class="qna-meta"><span class="qna-cat">{esc(q_cat)}</span><time datetime="{esc(q_date)}">{esc(q_date)}</time></div>'
            f'<h3 class="qna-q">Q. {esc(q_txt)}</h3>'
            f'<p class="qna-a">{esc(a_txt)}</p>'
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
  .qna-alt a{color:#E52528;font-weight:600;}
  .qna-list{display:grid;gap:14px;}
  .qna-card{background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:18px;box-shadow:0 1px 6px rgba(0,0,0,.03);}
  .qna-meta{display:flex;align-items:center;justify-content:space-between;font-size:12px;color:#6b7280;margin-bottom:8px;}
  .qna-cat{display:inline-block;padding:3px 9px;border-radius:999px;background:#fef2f2;color:#E52528;font-weight:700;}
  .qna-q{margin:0 0 8px;font-size:16px;line-height:1.4;font-weight:800;color:#111827;}
  .qna-a{margin:0;font-size:14.5px;line-height:1.65;color:#374151;}
  .qna-links{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px;}
  .qna-link{display:inline-flex;align-items:center;padding:6px 11px;border-radius:8px;background:#f3f4f6;color:#111827;font-size:12.5px;font-weight:700;text-decoration:none;}
  .qna-link:hover{background:#fee2e2;color:#b91c1c;}
"""

    qna_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>직구가이드 문의 · 제품 추천 요청 · 협업 제안 &amp; Q&amp;A</title>
<meta name="description" content="알리익스프레스 가성비 제품 추천 요청, 할인코드·직구 문의, 브랜드 협업 제안을 남기고 자주 묻는 질문과 추천 답변을 확인하세요.">
<meta name="theme-color" content="#E52528">
<script>document.documentElement.classList.add('js');</script>
<link rel="canonical" href="https://jikguguide.com/qna/">
<meta property="og:type" content="website">
<meta property="og:url" content="https://jikguguide.com/qna/">
<meta property="og:title" content="직구가이드 문의 · 추천 요청 · 협업 제안 &amp; Q&amp;A">
<meta property="og:description" content="원하는 제품 추천 요청이나 협업 제안을 바로 남기실 수 있습니다.">
<meta property="og:image" content="https://jikguguide.com/assets/logo.png">
<link rel="icon" href="../assets/favicon.png">
<link rel="stylesheet" href="../styles.css">
{ga_snippet()}
<script type="application/ld+json">{qna_ld}</script>
<style>{qna_css}</style>
</head>
<body>
<header class="seo-nav">
  <a class="seo-brand" href="../"><img src="../assets/logo.png" alt="직구가이드">직구가이드</a>
  <a class="seo-back" href="../">전체 311개 보기 →</a>
</header>
<main class="seo-wrap">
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

      <button type="submit" class="qna-submit" id="f-submit">문의 보내기</button>
      <div class="qna-done" id="f-done" role="status">
        <b>접수가 완료되었습니다!</b><br>
        남겨 주신 내용은 직구가이드 담당자가 확인 후 답변드리며, 많은 분께 도움이 되는 추천 질문은 아래 Q&amp;A에도 반영됩니다.
      </div>
      <p class="qna-alt">폼 전송이 잘 안 되나요? <a href="{esc(qna_data.get('formUrl', ''))}" target="_blank" rel="noopener">구글 폼에서 직접 작성하기 →</a></p>
    </form>
  </section>

  <h2 class="sec-title">자주 묻는 질문 &amp; 추천 Q&amp;A ({len(qna_items)}건)</h2>
  <div class="cat-chips" id="qna-chips">{qna_cat_chips}</div>
  <section class="qna-list reveal" id="qna-list">{''.join(qna_cards_html)}</section>

  <footer class="seo-foot">
    ※ 이 페이지의 추천 링크를 통해 구매 시 일정액의 수수료를 제공받을 수 있습니다.<br>
    <a href="../">직구가이드 홈</a> · <a href="../c/mini-pc/">미니PC·태블릿</a> · <a href="https://www.youtube.com/@%EC%A7%81%EA%B5%AC%EA%B0%80%EC%9D%B4%EB%93%9C?sub_confirmation=1" target="_blank" rel="noopener">유튜브 @직구가이드</a>
    <div class="tool-links">
      직구 도구: <a href="../calculator/">관부가세 계산기</a> <a href="../tracking/">통관·배송 조회</a> <a href="../sizechart/">사이즈 변환표</a> <a href="../guide/">직구 초보 가이드</a>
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
  if (form) {{
    form.addEventListener('submit', function (e) {{
      e.preventDefault();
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
  if (chips) {{
    chips.addEventListener('click', function (e) {{
      var b = e.target.closest('button[data-filter]');
      if (!b) return;
      chips.querySelectorAll('button').forEach(function (x) {{ x.classList.remove('active'); }});
      b.classList.add('active');
      var f = b.dataset.filter;
      document.querySelectorAll('#qna-list .qna-card').forEach(function (card) {{
        card.style.display = (f === 'all' || card.dataset.cat === f) ? '' : 'none';
      }});
    }});
  }}
}})();
</script>
{UI_JS}
</body>
</html>
"""
    qna_dir = ROOT / "qna"
    qna_dir.mkdir(parents=True, exist_ok=True)
    (qna_dir / "index.html").write_text(qna_html, encoding="utf-8")

    # 4. Rebuild sitemap.xml with all 295 URLs
    urls = [
        ("https://jikguguide.com/", "daily", "1.0"),
        ("https://jikguguide.com/calculator/", "weekly", "0.9"),
        ("https://jikguguide.com/tracking/", "weekly", "0.9"),
        ("https://jikguguide.com/sizechart/", "weekly", "0.9"),
        ("https://jikguguide.com/guide/", "weekly", "0.9"),
        ("https://jikguguide.com/guide/first-aliexpress/", "monthly", "0.8"),
        ("https://jikguguide.com/guide/customs-duty/", "monthly", "0.8"),
        ("https://jikguguide.com/guide/personal-customs-code/", "monthly", "0.8"),
        ("https://jikguguide.com/guide/mini-pc-tech-checklist/", "monthly", "0.8"),
        ("https://jikguguide.com/guide/coupon-refund-tips/", "monthly", "0.8"),
        # 브랜드관
        ("https://jikguguide.com/brands/", "weekly", "0.9"),
        ("https://jikguguide.com/brands/xiaomi/", "weekly", "0.8"),
        ("https://jikguguide.com/brands/baseus/", "weekly", "0.8"),
        ("https://jikguguide.com/brands/lenovo/", "weekly", "0.8"),
        ("https://jikguguide.com/brands/ugreen/", "weekly", "0.8"),
        ("https://jikguguide.com/brands/orico/", "weekly", "0.8"),
        # 예산·용도별 비교표
        ("https://jikguguide.com/curations/", "weekly", "0.9"),
        ("https://jikguguide.com/curations/budget-mini-pc/", "weekly", "0.8"),
        ("https://jikguguide.com/curations/desk-setup-gadgets/", "weekly", "0.8"),
        ("https://jikguguide.com/curations/camping-car-essentials/", "weekly", "0.8"),
        # 매거진
        ("https://jikguguide.com/magazine/", "weekly", "0.9"),
        ("https://jikguguide.com/magazine/mini-pc-n100-n150-ryzen/", "weekly", "0.8"),
        ("https://jikguguide.com/magazine/december-aliexpress-sale-strategy/", "weekly", "0.8"),
        ("https://jikguguide.com/magazine/gan-charger-pd31-guide/", "weekly", "0.8"),
        ("https://jikguguide.com/qna/", "daily", "0.9"),
        ("https://jikguguide.com/llms.txt", "daily", "0.7"),
        ("https://jikguguide.com/llms-full.txt", "daily", "0.7"),
    ]
    for cid in cats:
        urls.append((f"https://jikguguide.com/c/{cid}/", "weekly", "0.9"))
    for p in products:
        urls.append((f"https://jikguguide.com/p/{p['n']}/", "weekly", "0.8"))

    sitemap_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, freq, prio in urls:
        sitemap_lines.append(
            f"  <url><loc>{loc}</loc><lastmod>{today}</lastmod><changefreq>{freq}</changefreq><priority>{prio}</priority></url>"
        )
    sitemap_lines.append("</urlset>\n")
    (ROOT / "sitemap.xml").write_text("\n".join(sitemap_lines), encoding="utf-8")

    print(f"Generated {len(products)} product pages, {len(cats)} category pages, and sitemap.xml ({len(urls)} URLs).")

    # 5. 콘텐츠 허브(브랜드관·비교표·매거진) 재생성 + styles.css 캐시 버전 갱신
    #    제품 데이터가 바뀌면 브랜드 페이지의 제품 목록·개수도 같이 따라간다.
    try:
        import build_content

        build_content.rebuild(verbose=False)
        print("Rebuilt /brands/, /curations/, /magazine/ content pages.")
    except Exception as exc:  # 콘텐츠 생성 실패가 제품 페이지 배포를 막지 않게
        print(f"content rebuild skipped: {exc}")


if __name__ == "__main__":
    main()

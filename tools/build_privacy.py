#!/usr/bin/env python3
"""개인정보 처리방침 페이지(/privacy/) 생성.

    python3 tools/build_privacy.py

문의 폼(/qna/)의 개인정보 수집·이용 동의 문구와 같은 data/site_meta.json 의 consent 값을 쓴다.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

from site_data import AFFILIATE_DISCLOSURE, CONSENT, COUNT, GA_ID, META, PRICE_CHECKED, SITE, TEMU_CHECKED, esc
import alt_text

ROOT = Path(__file__).resolve().parent.parent
TODAY = datetime.now().strftime("%Y-%m-%d")

SECTIONS = [
    ("1. 총칙", [
        "직구가이드(이하 '사이트', <a href=\"https://jikguguide.com/\">jikguguide.com</a>)는 이용자의 개인정보를 소중히 여기며, "
        "「개인정보 보호법」 등 관련 법령을 지키기 위해 다음과 같이 개인정보 처리방침을 정하고 공개합니다.",
        "이 방침은 사이트가 제공하는 모든 페이지(제품 정보 페이지, Q&A/문의 폼, 관부가세 계산기·통관 조회·사이즈 변환표 등 도구, RSS)에 적용됩니다.",
    ]),
    ("2. 수집하는 개인정보 항목과 수집 방법", [
        "사이트는 회원가입 없이 이용할 수 있으며, <strong>문의 폼을 보낼 때만</strong> 아래 정보를 받습니다.",
        f"- 필수: {esc(CONSENT.get('items', '').split('(필수)')[0].strip())}",
        f"- 선택: 답변 받으실 이메일 또는 연락처",
        "- 수집 방법: 사이트의 문의 폼(Google Forms 전송) — 이용자가 직접 입력",
        "그 밖에 접속 과정에서 IP 주소, 브라우저·기기 정보, 방문 페이지, 유입 경로가 자동으로 생성되어 수집될 수 있습니다(아래 7항).",
    ]),
    ("3. 개인정보의 처리 목적", [
        f"- {esc(CONSENT.get('purpose', ''))}",
        "- 문의·추천 요청에 대한 답변과 회신",
        "- 협업·광고 제안 검토 및 회신",
        "- 자주 묻는 질문을 작성자 식별 정보 없이 공개 Q&A로 정리",
        "위 목적 이외의 용도로는 이용하지 않으며, 목적이 바뀌면 사전에 동의를 받습니다.",
    ]),
    ("4. 보유 및 이용 기간", [
        f"- {esc(CONSENT.get('retention', ''))}",
        "- 전자적 파일 형태로 보관하며, 보유 기간이 지나거나 목적을 달성하면 복구할 수 없는 방법으로 파기합니다.",
        "- 관계 법령에서 보존 기간을 정한 경우에는 해당 기간 동안 보관합니다.",
    ]),
    ("5. 동의를 거부할 권리와 불이익", [
        f"- {esc(CONSENT.get('refusal', ''))}",
        "- 선택 항목(이메일·연락처)은 입력하지 않아도 문의를 보낼 수 있습니다. 다만 회신이 필요한 문의는 연락처가 없으면 답변이 어렵습니다.",
    ]),
    ("6. 개인정보의 제3자 제공", [
        "사이트는 이용자의 개인정보를 제3자에게 제공하지 않습니다.",
        "법령에 따라 수사기관 등이 요구하는 경우에는 정해진 절차에 따라 제공할 수 있습니다.",
    ]),
    ("7. 처리 위탁 및 국외 이전, 쿠키·자동 수집 정보", [
        "- <strong>문의 폼 전송</strong>: Google LLC의 Google Forms를 통해 접수됩니다(미국 소재, 전송 항목: 문의 유형, 닉네임·회사명, 연락처, 문의 내용).",
        f"- <strong>접속 통계</strong>: Google Analytics 4(GA4, 측정 ID {GA_ID})를 사용해 방문·클릭·검색 이벤트를 수집합니다. "
        "이 과정에서 쿠키와 익명화된 식별자가 사용되며, 개인을 직접 식별하는 정보는 전송하지 않습니다.",
        "- <strong>방문자 수</strong>: 자체 집계가 아닌 공개 카운터(abacus.jasoncameron.dev)로 일별·누적 방문 수만 셉니다.",
        "- 이용자는 브라우저 설정에서 쿠키 저장을 거부할 수 있습니다. 다만 이 경우 일부 기능(방문 통계 등)이 제한될 수 있습니다.",
        "- Google의 데이터 처리 방식은 <a href=\"https://policies.google.com/privacy?hl=ko\" target=\"_blank\" rel=\"noopener\">Google 개인정보처리방침</a>에서 확인할 수 있습니다.",
    ]),
    ("8. 정보주체의 권리와 행사 방법", [
        "이용자는 언제든지 자신의 개인정보에 대한 열람·정정·삭제·처리정지를 요구할 수 있습니다.",
        "사이트의 문의 폼(<a href=\"../qna/\">/qna/</a>)으로 요청하시면 본인 확인 후 지체 없이 처리합니다.",
        "공개 Q&A에 이미 반영된 내용은 작성자 식별 정보를 제외한 상태로 게시되며, 삭제를 요청하면 해당 게시물을 정리합니다.",
    ]),
    ("9. 파기 절차 및 방법", [
        "보유 기간이 끝나거나 목적이 달성된 개인정보는 지체 없이 파기합니다.",
        "전자적 파일은 복구할 수 없는 방법으로 삭제하고, 종이 문서가 있는 경우 분쇄하거나 소각합니다.",
    ]),
    ("10. 안전성 확보 조치", [
        "문의 내용은 접근 권한이 있는 담당자만 확인하며, 전송 구간은 HTTPS로 암호화됩니다.",
        "개인정보가 포함된 자료는 목적에 필요한 최소한만 보관합니다.",
    ]),
    ("11. 제휴(어필리에이트) 고지", [
        f"{esc(AFFILIATE_DISCLOSURE)}",
        "사이트의 알리익스프레스 제품 가격은 알리익스프레스 판매 페이지에서 확인한 참고가이고 "
        f"(가격 확인일 {esc(PRICE_CHECKED)}), 일부 제품 상세 페이지에는 테무(Temu)의 유사·동일 스펙 상품 표시가를 함께 비교해 안내합니다 "
        f"(테무 가격 확인일 {esc(TEMU_CHECKED)} 기준, 유사품은 동일 모델이 아님을 함께 표시).",
        "가격은 옵션·세일·쿠폰·환율·배송비(테무 무료배송 최소 주문 13,000원, 판매자 배송 상품 제외)에 따라 달라지므로 "
        "실제 결제 금액은 결제 화면에서 확인해 주세요.",
        f"등록 제품은 {COUNT}개이며, 가격·사양의 최종 확인은 결제 화면에서 해 주세요.",
    ]),
    ("12. 개인정보 보호 문의처", [
        "개인정보 처리에 관한 문의·불만·권리 행사는 사이트 문의 폼(<a href=\"../qna/\">jikguguide.com/qna/</a>)으로 접수해 주세요.",
        "접수된 문의는 확인 후 회신드립니다.",
    ]),
    ("13. 방침의 변경과 시행", [
        f"이 방침은 {esc(META.get('consent', {}).get('version', TODAY))}부터 적용됩니다.",
        "내용이 바뀌면 이 페이지에 변경 사항과 시행일을 게시합니다.",
    ]),
]


def build() -> Path:
    body = []
    for title, paras in SECTIONS:
        items = "".join(
            f"<p>{p}</p>" if not p.startswith("- ") else f"<li>{p[2:]}</li>" for p in paras
        )
        # 연속된 li 를 ul 로 묶는다
        html_parts: list[str] = []
        buf: list[str] = []
        for p in paras:
            if p.startswith("- "):
                buf.append(f"<li>{p[2:]}</li>")
            else:
                if buf:
                    html_parts.append("<ul>" + "".join(buf) + "</ul>")
                    buf = []
                html_parts.append(f"<p>{p}</p>")
        if buf:
            html_parts.append("<ul>" + "".join(buf) + "</ul>")
        body.append(f'<section class="doc-card"><h2 class="doc-h2">{title}</h2>{"".join(html_parts)}</section>')

    ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "WebPage",
                    "@id": f"{SITE}/privacy/",
                    "url": f"{SITE}/privacy/",
                    "name": "개인정보 처리방침 | 직구가이드",
                    "inLanguage": "ko-KR",
                    "dateModified": META.get("consent", {}).get("version", TODAY),
                    "isPartOf": {"@id": f"{SITE}/#website%20"},
                },
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "직구가이드", "item": f"{SITE}/"},
                        {"@type": "ListItem", "position": 2, "name": "개인정보 처리방침", "item": f"{SITE}/privacy/"},
                    ],
                },
            ],
        },
        ensure_ascii=False,
    )

    page = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>개인정보 처리방침 | 직구가이드</title>
<meta name="description" content="직구가이드(jikguguide.com)의 개인정보 수집 항목·목적·보유기간·동의 거부 권리, 쿠키와 접속 통계, 제휴 고지 및 문의처를 안내합니다.">
<meta name="theme-color" content="#E52528">
<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<script>document.documentElement.classList.add('js');</script>
<link rel="canonical" href="https://jikguguide.com/privacy/">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="https://jikguguide.com/rss.xml">
<meta property="og:type" content="website">
<meta property="og:url" content="https://jikguguide.com/privacy/">
<meta property="og:title" content="개인정보 처리방침 | 직구가이드">
<meta property="og:description" content="직구가이드(jikguguide.com)의 개인정보 수집 항목·목적·보유기간·동의 거부 권리, 쿠키와 접속 통계, 제휴 고지 및 문의처를 안내합니다.">
<meta property="og:image" content="https://jikguguide.com/assets/og-home.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기">
<meta property="og:site_name" content="직구가이드">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="개인정보 처리방침 | 직구가이드">
<meta name="twitter:description" content="직구가이드(jikguguide.com)의 개인정보 수집 항목·목적·보유기간·동의 거부 권리, 쿠키와 접속 통계, 제휴 고지 및 문의처를 안내합니다.">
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
<meta name="google-adsense-account" content="ca-pub-3271996001342132">
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA_ID}');
</script>
<script type="application/ld+json">{ld}</script>
<style>
  .seo-nav{{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 16px;border-bottom:1px solid var(--line,#e5e7eb);background:var(--surface,#fff);}}
  .seo-brand{{font-weight:800;font-size:17px;color:var(--ink,#111827);text-decoration:none;display:inline-flex;align-items:center;gap:8px;}}
  .seo-brand img{{width:24px;height:24px;border-radius:6px;}}
  .seo-back{{font-size:13px;font-weight:600;color:#B81C1F;text-decoration:none;}}
  @media(max-width:679px){{.seo-nav{{padding:8px 12px;}}.seo-brand{{font-size:16px;}}.seo-back{{font-size:12px;}}}}
  .doc-wrap{{max-width:860px;margin:0 auto;padding:20px 16px 60px;}}
  .doc-card{{background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:20px 22px;margin-top:14px;}}
  .doc-h2{{margin:0 0 12px;font-size:16px;font-weight:800;color:#111827;}}
  .doc-card p{{margin:0 0 10px;font-size:14px;line-height:1.7;color:#374151;}}
  .doc-card ul{{margin:0 0 10px;padding-left:18px;font-size:14px;line-height:1.7;color:#374151;}}
  .doc-card a{{color:#E52528;font-weight:700;text-decoration:underline;text-underline-offset:2px;}}
</style>
</head>
<body>
<header class="seo-nav">
  <a class="seo-brand" href="../"><img src="../assets/logo.png" alt="{esc(alt_text.logo_alt(alt_text.hub_topic('privacy')))}">직구가이드</a>
  <a class="seo-back" href="../">홈으로 →</a>
</header>
<main class="doc-wrap">
  <h1 class="prod-title">개인정보 처리방침</h1>
  <p class="prod-feat">시행일 {esc(META.get('consent', {}).get('version', TODAY))} · 직구가이드(jikguguide.com)</p>
  {"".join(body)}
  <footer class="seo-foot" style="margin-top:26px;padding-top:18px;border-top:1px solid #e5e7eb;font-size:12px;color:#6b7280;line-height:1.6;">
    <a href="../">직구가이드 홈</a> · <a href="../qna/">문의 · Q&amp;A</a> · <a href="../guide/">직구 초보 가이드</a> · <a href="../calculator/">관부가세 계산기</a> · <a href="../about/">소개·검증 기준</a>
    <p style="margin-top:8px;">※ {esc(AFFILIATE_DISCLOSURE)}</p>
  </footer>
</main>
<script src="../share.js" defer></script>
</body>
</html>
"""
    out = ROOT / "privacy" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return out


def main() -> None:
    out = build()
    print(f"Generated {out.relative_to(ROOT)} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    sys.exit(main())

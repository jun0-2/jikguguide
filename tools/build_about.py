#!/usr/bin/env python3
"""사이트 소개·운영 원칙 페이지(/about/) 생성.

    python3 tools/build_about.py

애드센스 '가치가 별로 없는 콘텐츠' 대응 — 운영 주체·가격 확인 원칙·실측 검증 절차·
제휴 독립성·정정 절차·운영 정보를 한 페이지로 정리한다(E-E-A-T).

- 수치는 배포 시점 데이터에서 동적으로 읽는다(제품 수·실측 가격 기록 횟수·가이드 편수·상세 보강 수).
- 확인된 사실만 적는다. 허위 경력·팀원·가짜 후기·미확인 인증 금지.
  '직접 사용 확인'(detail_for(p)['verified_in_use']) 배지는 실제로 있는 제품 수만 표기한다.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

from site_data import (AFFILIATE_DISCLOSURE, CATS, CODES, COUNT, GA_ID, PRICE_HISTORY, PRODUCTS, SITE,
                       detail_for, esc)
import alt_text

ROOT = Path(__file__).resolve().parent.parent
TODAY = datetime.now().strftime("%Y-%m-%d")

TITLE = "직구가이드 소개 — 가격 확인·검증 기준과 운영 원칙 | 직구가이드"
OG_TITLE = "직구가이드 소개 — 가격 확인·검증 기준과 운영 원칙"
DESC = "직구가이드가 알리익스프레스·테무 제품의 가격·옵션·재고를 확인하는 방법, 제품 소개 기준, 제휴 링크와 광고 고지, 정정 요청 방법을 안내합니다."
OG_ALT = f"직구가이드 — 알리익스프레스 검증 추천제품 {COUNT}개·할인코드·관부가세 계산기"
ADSENSE_ACCOUNT = "ca-pub-3271996001342132"
CANONICAL = f"{SITE}/about/"


def _count_pages(sub: str) -> int:
    d = ROOT / sub
    if not d.exists():
        return 0
    return sum(1 for x in d.iterdir() if x.is_dir() and (x / "index.html").exists())


GUIDE_N = _count_pages("guide")
CURATIONS_N = _count_pages("curations")
MAGAZINE_N = _count_pages("magazine")
CAT_N = len(CATS)

_HIST_PTS = [pt for pts in PRICE_HISTORY.values() for pt in pts if pt.get("date") and pt.get("krw")]
HIST_TOTAL = len(_HIST_PTS)
HIST_MULTI = sum(1 for pts in PRICE_HISTORY.values() if len([x for x in pts if x.get("date") and x.get("krw")]) >= 2)
HIST_FIRST = min((x["date"] for x in _HIST_PTS), default="")
HIST_LAST = max((x["date"] for x in _HIST_PTS), default="")

FILLED_N = sum(1 for p in PRODUCTS if detail_for(p)["filled"])
VERIFIED_IN_USE_N = sum(1 for p in PRODUCTS if detail_for(p)["verified_in_use"])

_CODE_NAMES = "·".join(c["code"] for c in CODES)
_CODE_FROM = min((c.get("from") or "") for c in CODES) if CODES else ""

# 자주 묻는 질문 — 본문과 FAQPage JSON-LD 가 같은 문자열을 쓰도록 한 곳에 둔다.
_VERIFIED_FAQ = (
    "아니요. 대부분 알리익스프레스 판매 페이지에서 확인한 가격·옵션·재고와 제조사 공개 사양·공개 영상으로 정리한 정보입니다. "
    "직접 사용해 확인한 제품에만 '직접 사용 확인' 배지를 따로 붙이며, "
    + (
        f"{TODAY} 기준으로 해당 제품은 없습니다."
        if VERIFIED_IN_USE_N == 0
        else f"{TODAY} 기준으로 {VERIFIED_IN_USE_N}개 제품에 붙어 있습니다."
    )
)
FAQ = [
    ("직구가이드 제품 페이지는 직접 써본 후기인가요?", _VERIFIED_FAQ),
    (
        "사이트에 적힌 가격과 알리 결제 화면 금액이 달라요.",
        "사이트의 가격은 '가격 확인일'에 알리 판매 페이지에서 확인한 참고가입니다. 확인일 이후 세일·쿠폰·환율·옵션·배송비가 바뀌면 결제 금액이 달라질 수 있습니다. 결제 화면에 표시되는 최종 금액이 기준입니다.",
    ),
    (
        "제휴 수수료가 추천 순위나 가격 표기를 바꾸나요?",
        "아니요. 수수료는 제품 선정·순위·가격 표기에 영향을 주지 않습니다. 자세한 내용은 이 페이지의 '편집 독립성' 항목과 개인정보 처리방침의 제휴 고지를 참고해 주세요.",
    ),
    (
        "사이트 내용에서 틀린 부분을 발견했어요.",
        "문의·Q&A 페이지의 구글 폼으로 페이지 주소(또는 제품 번호), 다른 내용, 확인하신 날짜·화면을 알려 주세요. 확인 후 수정하고 가격 확인일을 갱신합니다.",
    ),
]

PAGE_CSS = """
  .seo-nav{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 16px;border-bottom:1px solid var(--line,#e5e7eb);background:var(--surface,#fff);}
  .seo-brand{font-weight:800;font-size:17px;color:var(--ink,#111827);text-decoration:none;display:inline-flex;align-items:center;gap:8px;}
  .seo-brand img{width:24px;height:24px;border-radius:6px;}
  .seo-back{font-size:13px;font-weight:600;color:#B81C1F;text-decoration:none;}
  .doc-wrap{max-width:860px;margin:0 auto;padding:20px 16px 60px;}
  .doc-card{background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:20px 22px;margin-top:14px;}
  .doc-h2{margin:0 0 12px;font-size:18px;font-weight:800;color:#111827;line-height:1.4;}
  .doc-h3{margin:18px 0 8px;font-size:15px;font-weight:800;color:#111827;line-height:1.5;}
  .doc-card p{margin:0 0 10px;font-size:14px;line-height:1.75;color:#374151;}
  .doc-card ul,.doc-card ol{margin:0 0 10px;padding-left:18px;font-size:14px;line-height:1.75;color:#374151;}
  .doc-card li{margin:0 0 4px;}
  .doc-card a{color:#E52528;font-weight:700;text-decoration:underline;text-underline-offset:2px;}
  .doc-card code{font-size:12.5px;background:#f3f4f6;border-radius:5px;padding:1px 5px;color:#374151;}
  .about-lead{font-size:15.5px!important;color:#111827!important;}
  .doc-table{width:100%;border-collapse:collapse;margin:6px 0 12px;font-size:13px;line-height:1.55;color:#374151;}
  .doc-table th,.doc-table td{border:1px solid #e5e7eb;padding:8px 9px;text-align:left;vertical-align:top;}
  .doc-table th{background:#f9fafb;font-weight:800;color:#111827;white-space:nowrap;}
  .doc-table td:first-child{white-space:nowrap;}
  .about-faq{margin:0 0 12px;}
  .about-faq dt{font-size:14px;font-weight:800;color:#111827;line-height:1.55;margin:0 0 4px;}
  .about-faq dd{margin:0 0 14px;font-size:14px;line-height:1.75;color:#374151;}
  .vbadge{display:inline-flex;align-items:center;font-size:11.5px;font-weight:800;line-height:1.3;padding:2px 8px;border-radius:999px;border:1px solid transparent;white-space:nowrap;}
  .vbadge--spec{background:#eff6ff;color:#1d4ed8;border-color:#bfdbfe;}
  .vbadge--used{background:#ecfdf5;color:#047857;border-color:#a7f3d0;}
  @media(max-width:520px){.doc-table td:first-child{white-space:normal;}}
  @media(max-width:679px){.seo-nav{padding:8px 12px;}.seo-brand{font-size:16px;}.seo-back{font-size:12px;}}
"""


def build() -> Path:
    codes_line = ""
    if CODES:
        codes_line = (
            f"<li><strong>할인코드·세일 일정</strong>: 알리익스프레스 코리아 공식 홈 배너와 세일 페이지에서 확인된 할인코드만 세일 일정에 맞춰 공개합니다. "
            f"{esc(TODAY)} 기준 2027 새해 세일(2027-01-01 00:00 시작) 공식 할인코드 <strong>{len(CODES)}종</strong>"
            f"(<code>{esc(_CODE_NAMES)}</code>, {esc(_CODE_FROM)}부터 적용 · 종료일 공식 미표기)을 확인했습니다. "
            f"공식 출처에서 확인되지 않은 제3자 코드는 올리지 않습니다.</li>"
        )

    verified_sentence = (
        f"<strong>{esc(TODAY)} 기준으로 이 배지가 붙은 제품은 없습니다.</strong> 모든 제품은 <code>사양·영상 확인</code> 배지로 표시합니다."
        if VERIFIED_IN_USE_N == 0
        else f"<strong>{esc(TODAY)} 기준으로 이 배지가 붙은 제품은 {VERIFIED_IN_USE_N}개입니다.</strong> 나머지 제품은 <code>사양·영상 확인</code> 배지로 표시합니다."
    )

    faq_html = "".join(
        f'<dt>Q. {esc(q)}</dt><dd>{esc(a)}</dd>' for q, a in FAQ
    )

    body = f"""
  <nav class="crumb" aria-label="경로">
    <a href="../">홈</a> › <span>직구가이드 소개</span>
  </nav>

  <h1 class="prod-title">직구가이드 소개</h1>
  <p class="prod-feat">알리익스프레스·테무에서 살 만한 직구 제품을 고를 때, 결제 전에 확인해야 할 가격과 조건을 직접 확인해 정리합니다.</p>

  <section class="doc-card">
    <p class="about-lead">직구가이드(<a href="https://jikguguide.com/">jikguguide.com</a>)는 알리익스프레스·테무 직구 정보를 정리하는 개인 운영 사이트입니다. "싸다"는 말만 앞세우지 않고, <strong>언제 확인한 가격인지</strong>, <strong>어떤 옵션과 조건이 붙는지</strong>, <strong>판매가 끝나지는 않았는지</strong>를 함께 보여주는 데 목적이 있습니다.</p>
  </section>

  <section class="doc-card">
    <h2 class="doc-h2">1. 직구가이드가 하는 일</h2>
    <ul>
      <li><strong>제품 카탈로그</strong>: 알리익스프레스에서 판매 중인 테크·생활·차량용품 <strong>{COUNT}개</strong>({CAT_N}개 카테고리, {esc(TODAY)} 기준)를 번호(<code>#001</code>~<code>#{COUNT:03d}</code>)로 정리했습니다. 각 제품 페이지에서 판매 페이지에서 확인한 참고가, 가격 확인일, 실측 가격 기록, 구매 전 확인사항을 볼 수 있습니다.</li>
      <li><strong>직구 초보 가이드·비교표</strong>: 관부가세·통관·개인통관고유부호·전파인증·할인코드·차량용품처럼 실제로 막히는 지점을 <a href="../guide/">가이드 {GUIDE_N}편</a>, <a href="../curations/">예산·용도별 비교표 {CURATIONS_N}편</a>, <a href="../magazine/">테크 매거진 {MAGAZINE_N}편</a>으로 정리합니다.</li>
      <li><strong>계산기·조회 도구</strong>: <a href="../calculator/">관부가세 계산기</a>, <a href="../tracking/">통관·배송 조회</a>, <a href="../sizechart/">사이즈 변환표</a>, <a href="../salecalendar/">알리 세일 달력</a>, <a href="../drops/">실측 가격 단계</a>, <a href="../charger-match/">충전기·케이블 조합기</a>를 무료로 제공합니다.</li>
      <li><strong>유튜브·블로그 연동</strong>: 유튜브 <code>@직구가이드</code>와 네이버 블로그에서 소개한 제품도 같은 제품 번호와 페이지로 연결됩니다. 영상에서 본 제품을 검색창에 번호로 입력하면 해당 제품 페이지로 바로 갈 수 있습니다.</li>
      {codes_line}
    </ul>
  </section>

  <section class="doc-card">
    <h2 class="doc-h2">2. 가격·스펙은 이렇게 확인합니다</h2>

    <h3 class="doc-h3">① 판매 페이지 직접 확인과 가격 확인일</h3>
    <p>모든 가격은 직구가이드가 알리익스프레스 판매 페이지에서 직접 확인한 <strong>참고가</strong>입니다. 모든 가격 옆에는 <code>가격 확인일: YYYY-MM-DD · 알리 판매 페이지 기준</code>을 표시합니다. 확인일 이후에는 옵션·세일·쿠폰·환율·배송비에 따라 결제 금액이 달라질 수 있으므로, 최종 금액은 결제 화면에서 확인하도록 안내합니다.</p>

    <h3 class="doc-h3">② 하루 약 30개씩 순환 점검과 실측 가격 기록</h3>
    <p>제품 {COUNT}개를 하루 약 30개씩 돌아가며 다시 확인하고, 확인한 판매가를 날짜별로 기록합니다. {esc(HIST_FIRST)}에 첫 기록을 시작해 <strong>{esc(HIST_LAST)} 기준 {HIST_TOTAL}회</strong>의 실측 기록이 쌓였고, {COUNT}개 중 {HIST_MULTI}개 제품은 두 번 이상 확인했습니다. 기록이 바뀐 제품은 가격 확인일과 가격을 갱신합니다.</p>

    <h3 class="doc-h3">③ "최저가" 대신 가격 단계로 표시</h3>
    <p>가격이 싼지 비싼지는 <strong>직구가이드가 직접 기록한 실측 가격만으로</strong> 판단합니다. 판매자가 적어 둔 정가나 할인율은 기준으로 쓰지 않습니다.</p>
    <table class="doc-table">
      <thead><tr><th>실측 기록</th><th>표시</th><th>기준</th></tr></thead>
      <tbody>
        <tr><td>1회</td><td><strong>관측 시작</strong></td><td>아직 비교할 기록이 없어 가격 단계를 표시하지 않음</td></tr>
        <tr><td>2회 이상, 모든 기록 동일</td><td><strong>가격 변동 없음</strong></td><td>관측 기간 내 같은 가격</td></tr>
        <tr><td>2회 이상, 가격 변동 있음</td><td><strong>저렴한 단계</strong></td><td>관측 최저~관측 최고 구간에서 현재 위치가 하위 25% 이하 (관측 최저와 같으면 <code>관측 최저</code> 표시)</td></tr>
        <tr><td>2회 이상, 가격 변동 있음</td><td><strong>보통 단계</strong></td><td>현재 위치가 25% 초과 ~ 75% 미만</td></tr>
        <tr><td>2회 이상, 가격 변동 있음</td><td><strong>높은 단계</strong></td><td>현재 위치가 75% 이상</td></tr>
      </tbody>
    </table>
    <p>어느 경우에도 <strong>"최저가"라고 단정하지 않습니다.</strong> 관측한 범위 안에서의 위치만 <code>관측 최저</code>, <code>저렴한 단계</code>, <code>보통 단계</code>, <code>높은 단계</code>로 표시합니다. 기록이 1회뿐이면 단계를 매기지 않고 <code>관측 시작</code>으로 둡니다.</p>

    <h3 class="doc-h3">④ "검증" 표기의 의미</h3>
    <p>직구가이드의 제품 표기는 두 가지 배지로 나뉩니다.</p>
    <ul>
      <li><span class="vbadge vbadge--spec">사양·영상 확인</span>(기본): 제조사 공개 사양과 공개된 영상, 판매 페이지의 옵션·재고 정보를 확인해 정리한 정보입니다.</li>
      <li><span class="vbadge vbadge--used">직접 사용 확인</span>: 직구가이드가 제품을 직접 사용해 확인한 내용이 있을 때만 붙입니다. {verified_sentence}</li>
    </ul>
    <p>직구가이드의 "검증"은 <strong>모든 제품을 직접 구매해 써봤다는 뜻이 아닙니다.</strong> 판매 페이지에서 가격·옵션·재고·배송 조건을 직접 확인하고, 제조사 공개 사양과 영상을 대조해 정리했다는 뜻입니다.</p>
    <p>평점·리뷰 수·판매량은 알리익스프레스 판매 페이지에 공개된 집계값을 그대로 옮깁니다. 직구가이드가 새로 만든 후기·별점·판매량은 없습니다.</p>

    <h3 class="doc-h3">⑤ 구매 전에 확인하는 함정 체크</h3>
    <p>제품 페이지의 <code>구매 전 확인사항</code>과 상단 배지는 아래 항목을 확인하도록 안내합니다.</p>
    <ul>
      <li><strong>전원·플러그·인증</strong>: 220V 지원 여부와 플러그 규격, KC 인증 표기 여부(전자기기는 자가사용 기준 전파인증 면제 범위 포함)</li>
      <li><strong>옵션 함정</strong>: 메모리·저장공간·베어본(본체만)·케이블 포함 여부·플러그 종류처럼 결제 금액을 크게 바꾸는 옵션</li>
      <li><strong>재고·배송비</strong>: 재고 임박, 배송비 별도, 한국 배송 가능 여부</li>
      <li><strong>관부가세</strong>: 면세 한도($150, 미국발 $200 / 자가사용 전자기기는 $150)와 합산과세 기준 — <a href="../calculator/">관부가세 계산기</a>로 예상 세액 확인</li>
    </ul>
    <p>제품별로 판매 페이지에서 확인한 주의사항이 있으면 페이지 상단에 배지로 표시하고, 자세한 내용은 확인일에 맞춰 갱신합니다.</p>

    <h3 class="doc-h3">⑥ 판매 불가·품절 상품의 투명 고지</h3>
    <p>판매 페이지가 사라졌거나(판매 종료), 한국으로 배송되지 않거나, 알리익스프레스 제휴 대상에서 빠진 상품은 <strong>확인일과 함께 페이지 상단에 안내</strong>합니다. 이때 구매 버튼 대신 같은 카테고리의 다른 제품을 보여주고, 목록·추천 상품에서도 제외합니다. 판매 여부가 확인되지 않은 상품을 계속 "구매 가능"처럼 보여주지 않습니다.</p>
    <p>판매 불가로 확인된 제품 페이지는 방문자용 안내만 남기고 검색 색인(<code>meta robots noindex, follow</code>)과 사이트맵에서 제외합니다. 같은 기준으로 상세 설명이 충분하지 않은 자동 생성 제품 페이지도 색인에서 빼고, 상세 보강을 마친 제품만 색인합니다.</p>
  </section>

  <section class="doc-card">
    <h2 class="doc-h2">3. 제품 소개 기준과 편집 독립성</h2>
    <ul>
      <li><strong>선정 기준</strong>: 판매량·평균 평점·가격대·계절 수요(세일 일정, 시즌 용품), 관련 가이드와의 연관성을 함께 봅니다.</li>
      <li><strong>제휴 마케팅 고지</strong>: 이 사이트는 알리익스프레스 및 테무(Temu) 어필리에이트 활동으로 일정액의 수수료를 제공받을 수 있습니다. 제품 페이지 상단에는 <code>광고 · 이 페이지의 링크로 구매하면 직구가이드가 수수료를 받습니다</code>라고 표시하고, 하단에도 제휴 고지 문구를 둡니다.</li>
      <li><strong>수수료는 순위·가격에 영향을 주지 않습니다</strong>: 어떤 제품이 상단에 오는지, 어떤 가격을 표기하는지는 위 선정·확인 기준에 따릅니다. 제휴 수수료가 없는 제품도 같은 기준으로 소개하고, 제휴가 끊긴 제품은 사실대로 안내합니다.</li>
      <li><strong>광고와 콘텐츠의 구분</strong>: 사이트에는 Google AdSense 광고가 게재될 수 있습니다. 광고 영역은 콘텐츠·추천 제품과 분리해 표시하며, 광고주나 협찬사가 제품 순위·가격 표기·리뷰 내용에 개입하지 않습니다.</li>
      <li><strong>협찬·제공을 받는 경우</strong>: 협찬이나 제품 제공을 받아 소개할 때는 글에 그 사실을 먼저 밝힙니다. 표시 없이 추천인 척하지 않습니다.</li>
    </ul>
  </section>

  <section class="doc-card">
    <h2 class="doc-h2">4. 정정 요청과 문의 방법</h2>
    <p>내용이 실제와 다르거나 바뀐 것을 발견하셨다면 <a href="../qna/">문의·Q&amp;A 페이지</a>의 <strong>구글 폼</strong>으로 알려 주세요. 문의 유형에서 <code>기타 의견</code>을 고르고 아래 내용을 함께 적어 주시면 확인이 빠릅니다.</p>
    <ul>
      <li>문제가 있는 페이지 주소(<code>/p/번호/</code> 또는 가이드 링크) 또는 제품 번호</li>
      <li>무엇이 다른지(가격·옵션·배송·품절·인증 표기 등)</li>
      <li>확인하신 날짜와 화면(가능하면 캡처)</li>
    </ul>
    <p>접수된 내용은 확인 후 해당 페이지의 가격 확인일·안내문·표기를 고치고, 필요한 경우 이 페이지의 업데이트 이력에 남깁니다. 개인정보를 어떻게 다루는지는 <a href="../privacy/">개인정보 처리방침</a>에서 확인할 수 있습니다. 사이트는 회원가입 없이 이용하며, 문의 폼에 입력한 정보는 답변과 공개 Q&amp;A 정리 목적으로만 사용합니다.</p>
  </section>

  <section class="doc-card">
    <h2 class="doc-h2">5. 운영 정보와 업데이트 이력</h2>
    <table class="doc-table">
      <tbody>
        <tr><th>사이트 이름</th><td>직구가이드 (<code>jikguguide.com</code>)</td></tr>
        <tr><th>운영 형태</th><td>개인 운영 · 회원가입 없음</td></tr>
        <tr><th>운영 시작</th><td>2026년 12월 (사이트 공개 2026-12-16, 가격 실측 기록 시작 2026-12-18)</td></tr>
        <tr><th>제품 카탈로그</th><td>{COUNT}개 · {CAT_N}개 카테고리 ({esc(TODAY)} 기준)</td></tr>
        <tr><th>가이드·비교표·매거진</th><td>가이드 {GUIDE_N}편 · 비교표 {CURATIONS_N}편 · 매거진 {MAGAZINE_N}편 ({esc(TODAY)} 기준)</td></tr>
        <tr><th>실측 가격 기록</th><td>{esc(HIST_FIRST)} ~ {esc(HIST_LAST)} · {COUNT}개 제품 · {HIST_TOTAL}회 기록</td></tr>
      </tbody>
    </table>
    <h3 class="doc-h3">업데이트 이력</h3>
    <table class="doc-table">
      <thead><tr><th>날짜</th><th>내용</th></tr></thead>
      <tbody>
        <tr><td>2026-12-16</td><td>직구가이드 사이트 공개</td></tr>
        <tr><td>2026-12-18</td><td>가격 실측 기록(가격 확인일·가격 변동 이력) 시작</td></tr>
        <tr><td>2026-12-29</td><td>실측 가격 단계(관측 최저·저렴한 단계·보통·높은 단계) 표기 도입</td></tr>
        <tr><td>2026-12-30</td><td>사이트 소개·운영 원칙 페이지(이 페이지) 공개 · 판매 불가·상세 미보강 제품 페이지 검색 색인 제외(noindex, follow)</td></tr>
      </tbody>
    </table>
    <p>이 페이지의 내용이 바뀌면 위 이력에 날짜와 바뀐 내용을 남깁니다. 수치는 {esc(TODAY)} 기준입니다.</p>
  </section>

  <section class="doc-card">
    <h2 class="doc-h2">자주 묻는 질문</h2>
    <dl class="about-faq">
      {faq_html}
    </dl>
  </section>
"""

    ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "AboutPage",
                    "@id": f"{CANONICAL}#webpage",
                    "url": CANONICAL,
                    "name": OG_TITLE,
                    "description": DESC,
                    "inLanguage": "ko-KR",
                    "dateModified": TODAY,
                    "isPartOf": {"@id": f"{SITE}/#website"},
                    "about": {"@id": f"{SITE}/#organization"},
                    "publisher": {"@id": f"{SITE}/#organization"},
                },
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "직구가이드", "item": f"{SITE}/"},
                        {"@type": "ListItem", "position": 2, "name": "직구가이드 소개", "item": CANONICAL},
                    ],
                },
                {
                    "@type": "FAQPage",
                    "@id": f"{CANONICAL}#faq",
                    "mainEntity": [
                        {
                            "@type": "Question",
                            "name": q,
                            "acceptedAnswer": {"@type": "Answer", "text": a},
                        }
                        for q, a in FAQ
                    ],
                },
            ],
        },
        ensure_ascii=False,
    )

    logo_alt = alt_text.logo_alt("사이트 소개·운영 원칙")
    page = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(TITLE)}</title>
<meta name="description" content="{esc(DESC)}">
<meta name="theme-color" content="#E52528">
<meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<script>document.documentElement.classList.add('js');</script>
<link rel="canonical" href="{CANONICAL}">
<link rel="alternate" type="application/rss+xml" title="직구가이드 RSS" href="{SITE}/rss.xml">
<meta property="og:type" content="website">
<meta property="og:url" content="{CANONICAL}">
<meta property="og:title" content="{esc(OG_TITLE)}">
<meta property="og:description" content="{esc(DESC)}">
<meta property="og:image" content="{SITE}/assets/og-home.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(OG_ALT)}">
<meta property="og:site_name" content="직구가이드">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(OG_TITLE)}">
<meta name="twitter:description" content="{esc(DESC)}">
<meta name="twitter:image" content="{SITE}/assets/og-home.jpg">
<meta name="twitter:image:alt" content="{esc(OG_ALT)}">
<link rel="shortcut icon" href="/favicon.ico">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="stylesheet" href="../styles.css">
<meta name="google-adsense-account" content="{ADSENSE_ACCOUNT}">
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA_ID}');
</script>
<script type="application/ld+json">{ld}</script>
<style>{PAGE_CSS}</style>
</head>
<body>
<header class="seo-nav">
  <a class="seo-brand" href="../"><img src="../assets/logo.png" alt="{esc(logo_alt)}">직구가이드</a>
  <a class="seo-back" href="../">홈으로 →</a>
</header>
<main class="doc-wrap">{body}
  <footer class="seo-foot" style="margin-top:26px;padding-top:18px;border-top:1px solid #e5e7eb;font-size:12px;color:#6b7280;line-height:1.6;">
    <a href="../">직구가이드 홈</a> · <a href="../privacy/">개인정보 처리방침</a> · <a href="../qna/">문의 · Q&amp;A</a> · <a href="../guide/">직구 초보 가이드</a> · <a href="../calculator/">관부가세 계산기</a> · <a href="../about/">소개·검증 기준</a>
    <p style="margin-top:8px;">※ {esc(AFFILIATE_DISCLOSURE)}</p>
  </footer>
</main>
<script src="../share.js" defer></script>
</body>
</html>
"""
    out = ROOT / "about" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return out


def main() -> None:
    out = build()
    print(
        f"Generated {out.relative_to(ROOT)} ({out.stat().st_size:,} bytes) · "
        f"products {COUNT} · history {HIST_TOTAL}pts/{HIST_MULTI}multi · detail filled {FILLED_N} · guide {GUIDE_N}"
    )


if __name__ == "__main__":
    sys.exit(main())

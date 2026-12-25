#!/usr/bin/env python3
"""알리 신상·테크 트렌드 매거진: /magazine/ 허브 + 트렌드 리포트 3편."""
from __future__ import annotations

import json
from datetime import datetime

from common import (BY_N, CODES, SITE, article_jsonld, collection_jsonld, crumb, esc, faq_block, foot,
                    head, nav, pick_grid, price_line, table, write)
import alt_text
from brands import link_cell, price_cell

ARTICLES = [
    {
        "slug": "mini-pc-n100-n150-ryzen",
        "tag": "칩 비교",
        "title": "인텔 N100 vs N150 vs 라이젠 미니PC — 무엇이 다르고 무엇을 사야 하나",
        "desc": "N95·N100·N150은 같은 실리콘의 다른 이름입니다. 펜티엄 7505와 라이젠 H 계열까지, 미니PC 칩 7종을 코어·GPU·전력·용도로 비교했습니다.",
        "meta": "칩 7종 비교 · 약 11분 · 2026.12.17",
    },
    {
        "slug": "december-aliexpress-sale-strategy",
        "tag": "세일 전략",
        "title": "12월 알리 세일 — 메리 윈터·브랜드 데이·페이데이에서 손해 안 보는 법",
        "desc": "12.15~18 메리 윈터, 12.20~23 브랜드 데이, 12.24~28 알급날·페이데이. 쿠폰을 겹쳐 쓰는 순서와 합산과세·배송 마감 역산까지 정리했습니다.",
        "meta": "세일 3구간 · 약 9분 · 2026.12.17",
    },
    {
        "slug": "gan-charger-pd31-guide",
        "tag": "충전 규격",
        "title": "GaN 충전기와 PD 3.1 — 100W·140W·240W를 실패 없이 고르는 법",
        "desc": "PD 3.0과 PD 3.1 EPR의 차이, 5A e-marker 케이블, 멀티포트 출력 분배, GaN 2·3세대. 충전기 스펙 표기를 읽는 방법을 정리했습니다.",
        "meta": "충전 규격 해설 · 약 10분 · 2026.12.17",
    },
]


def render_hub() -> None:
    up = "../"
    base = f"{SITE}/magazine/"
    cards = []
    for ai, a in enumerate(ARTICLES):
        cards.append(f"""      <a class="hub-card reveal" style="--d:{ai * 45}ms" href="{up}magazine/{a['slug']}/">
        <span class="hub-tag">{esc(a['tag'])}</span>
        <h3>{esc(a['title'])}</h3>
        <p>{esc(a['desc'])}</p>
        <span class="hub-meta">{esc(a['meta'])}</span>
      </a>""")
    faqs = [
        ("매거진 글은 어떤 기준으로 쓰나요?",
         "알리익스프레스에서 실제로 판매되는 제품의 공개 사양과 제조사 표기를 기준으로 쓰고, 직구가이드에 등록된 제품과 연결합니다. 가격은 참고가이며, 스펙은 옵션·생산 로트에 따라 달라질 수 있어 표마다 기준을 적어 두었습니다."),
        ("제품 리뷰인가요, 광고인가요?",
         "제품을 직접 구매해 측정한 리뷰가 아니라, 공개 사양과 통관·사용 조건을 정리한 가이드입니다. 링크를 통해 구매하면 일정액의 수수료를 받을 수 있지만, 순위와 판단은 제품 데이터와 스펙을 기준으로 작성했습니다."),
        ("칩·규격 정보는 언제 기준인가요?",
         "2026년 12월 기준입니다. 인텔·AMD의 칩 라인업과 USB-IF 규격은 계속 바뀌므로, 구매 직전에 제품 상세의 사양 표기를 한 번 더 확인하세요."),
    ]
    body = f"""{head(
        title="테크 매거진 — 미니PC 칩·알리 세일·충전 규격 | 직구가이드",
        desc="직구 소비자 관점에서 다시 쓴 테크 트렌드 3편. N100·N150·라이젠 미니PC 칩 비교, 12월 알리 세일 전략, GaN·PD 3.1 충전 규격 해설.",
        canonical=base,
        up=up,
        og_type="website",
        keywords="미니PC 칩 비교, N100 N150 차이, 알리 12월 세일, PD 3.1, GaN 충전기",
        extra_jsonld=collection_jsonld(
            page_url=base,
            name="테크 매거진",
            desc="미니PC 칩·알리 세일·충전 규격을 다룬 트렌드 리포트 3편.",
            parts=[(a["title"], f"/magazine/{a['slug']}/") for a in ARTICLES],
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("매거진", "")],
        ),
    )}{nav(up, "magazine", alt_text.hub_topic("magazine"))}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("매거진", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>TECH MAGAZINE · 2026.12</span>
    <h1 class="doc-title">알리 신상·테크 트렌드 매거진</h1>
    <p class="doc-lead">스펙 표는 읽기 어렵고, 리뷰는 광고가 많습니다. 이 매거진은 <b>직구로 사는 사람이 실제로 판단해야 하는 지점</b>만 골라 다시 씁니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>세 편 모두 <b>제품을 고르는 순간에 쓰는 글</b>입니다. 칩 이름이 헷갈릴 때, 세일이 시작됐는데 뭘 사야 할지 모를 때, 충전기 표기가 이해되지 않을 때 바로 꺼내 보세요.</p>
      <div class="hub-grid hub-grid--3">
{chr(10).join(cards)}
      </div>
    </div>
    <div class="cta-row">
      <a class="cta cta-red" href="{up}magazine/mini-pc-n100-n150-ryzen/">미니PC 칩 비교부터</a>
      <a class="cta cta-line" href="{up}curations/">예산·용도별 비교표</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("magazine/index.html", body)


# ---------------------------------------------------------------- 1. 칩 비교
def render_chips() -> None:
    up = "../../"
    url = f"{SITE}/magazine/mini-pc-n100-n150-ryzen/"

    chips = [
        ["<b>Intel N95</b>", "4 / 4", "3.4GHz", "UHD 16EU", "15W", "DDR4·DDR5", "O", "사무·영상"],
        ["<b>Intel N100</b>", "4 / 4", "3.4GHz", "UHD 24EU", "6W", "DDR4·DDR5", "O", "사무·NAS"],
        ["<b>Intel N150</b>", "4 / 4", "3.6GHz", "UHD 24EU", "6W", "DDR4·DDR5", "O", "N100 리프레시"],
        ["<b>Pentium Gold 7505</b>", "2 / 4", "3.5GHz", "UHD 48EU", "15W", "DDR4·LPDDR4", "X", "다중 화면"],
        ["<b>Ryzen 5 PRO 6650H</b>", "6 / 12", "4.5GHz", "Radeon 660M", "35~40W", "DDR5·LPDDR5", "O", "가벼운 게임"],
        ["<b>Ryzen 5 7640HS</b>", "6 / 12", "5.0GHz", "Radeon 760M", "35W", "DDR5 2슬롯", "O", "게임·편집"],
        ["<b>Ryzen 7 H255</b>", "8 / 16", "5GHz대", "Radeon 780M", "45W", "DDR5 2슬롯", "O", "게임·작업"],
    ]
    guide = [
        ["유튜브·넷플릭스, 문서, 웹 서핑", "<b>N150 / N100</b>", "AV1 디코드로 4K 영상이 부드럽고 전력이 낮음"],
        ["사무 + 모니터 2대", "<b>N150 / 펜티엄 7505</b>", "내장 그래픽 EU 수가 많아 다중 화면이 안정적"],
        ["NAS·서버·24시간 상시", "<b>N100</b>", "6W TDP, 발열·소음이 가장 낮음"],
        ["가벼운 게임(롤·인디)", "<b>Ryzen 5 7640HS / H255</b>", "RDNA3 내장 그래픽, 1080p 중옵"],
        ["영상 편집 입문·사진 보정", "<b>Ryzen 7 H255</b>", "8코어 16스레드, 램 32GB까지"],
        ["책상 위 조용한 보조 PC", "<b>N150</b>", "성능 모드 15W 이하, 팬 소음 낮음"],
    ]

    faqs = [
        ("N100과 N150은 뭐가 다른가요?",
         "같은 Alder Lake-N 계열의 리프레시입니다. 코어·스레드(4/4)와 캐시는 같고, 최대 클럭이 3.4GHz에서 3.6GHz로, 내장 그래픽 클럭이 750MHz에서 1.0GHz로 올라갔습니다. 체감 차이는 크지 않고, 같은 가격이면 N150을 고르면 됩니다."),
        ("미니PC로 게임이 되나요?",
         "N100·N150의 내장 그래픽으로는 롤·인디 게임 정도가 한계입니다. 라이젠 760M·780M 계열은 1080p 중간 옵션에서 AAA 게임도 시도할 수 있지만, 발열과 팬 소음이 커집니다. 게임이 주목적이면 외장 GPU(OCuLink)나 콘솔을 권합니다."),
        ("N100으로 유튜브 4K가 끊기나요?",
         "N100·N150은 AV1 하드웨어 디코드를 지원해 유튜브 4K 재생은 무리 없습니다. 다만 램이 8GB이고 브라우저 탭을 많이 띄우면 끊길 수 있어, 16GB 구성이 안전합니다. 펜티엄 7505는 AV1 디코드가 없어 4K AV1 영상에서 CPU 사용률이 올라갑니다."),
        ("라이젠 미니PC는 발열이 심한가요?",
         "H 계열은 35~45W급이라 N100(6W)과 비교할 수 없이 발열이 큽니다. 제조사 성능 모드(저소음 28W·균형 35W·성능 40W)에 따라 소음이 달라지므로, 책상 위에 둘 거라면 저소음 모드 후기를 확인하세요."),
        ("램 8GB로 충분한가요?",
         "웹·문서만 쓰면 8GB도 가능하지만, 윈도우 11에 브라우저 탭 10개 이상이면 16GB를 권합니다. 미니PC는 램이 온보드인 모델이 많아 나중에 못 늘리므로, '슬롯이 있는지'를 구매 전에 확인하는 것이 가장 중요합니다."),
    ]

    body = f"""{head(
        title="인텔 N100 vs N150 vs 라이젠 미니PC 칩 비교 — 코어·GPU·전력·용도 | 직구가이드",
        desc="N95·N100·N150·펜티엄 7505·라이젠 6650H·7640HS·H255까지 미니PC 칩 7종을 코어, GPU, TDP, 메모리, AV1 지원으로 비교하고 용도별 선택 기준을 정리했습니다.",
        canonical=url,
        up=up,
        keywords="N100 N150 차이, 미니PC 칩 비교, 라이젠 미니PC, 인텔 N150 성능, 미니PC 추천",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="인텔 N100 vs N150 vs 라이젠 미니PC — 칩 비교와 선택 가이드",
            desc="미니PC 칩 7종의 코어·GPU·전력·AV1 지원 비교와 용도별 선택 기준.",
            section="매거진",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("매거진", "/magazine/"), ("미니PC 칩 비교", "")],
        ),
    )}{nav(up, "magazine", "N100 vs N150 vs 라이젠 미니PC 칩 비교")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("매거진", up + "magazine/"), ("미니PC 칩 비교", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>CHIPSET · 2026.12.17</span>
    <h1 class="doc-title">N100 vs N150 vs 라이젠 — 미니PC 칩 비교</h1>
    <p class="doc-lead">미니PC 광고는 <b>"N100"과 "N150"을 같은 급처럼</b> 씁니다. 실제로는 같은 실리콘의 다른 이름이고, 진짜 차이는 <b>코어 수와 전력</b>에서 납니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>2026년 알리 미니PC 시장은 세 갈래입니다. <b>① 인텔 N 계열</b>(N95·N100·N150) <b>② 펜티엄·셀러론 리프레시</b>(7505 등) <b>③ 라이젠 H 계열</b>(6650H·7640HS·H255). 가격은 10만원대부터 60만원대까지 벌어지지만, 표에 적힌 숫자만 보면 차이가 잘 드러나지 않습니다.</p>
      <p>이 글은 <b>칩 사양 → 실제 제품 → 용도</b> 순서로 정리했습니다. 칩 이름만 보고 고르면 "N100인데 왜 느리지" 같은 일이 생기므로, 코어·GPU·램 구성까지 같이 봐야 합니다.</p>

      <h2>칩 7종 한눈 비교</h2>
      {table(["칩", "코어/스레드", "최대 클럭", "내장 GPU", "TDP", "메모리", "AV1", "판단"], chips)}
      <p class="table-note">클럭·TDP 는 인텔·AMD 공개 사양과 제조사 표기 기준입니다. 완제품 미니PC는 제조사 성능 모드(저소음 8W·균형 10W·성능 15W 등)에 따라 실제 전력·소음이 달라집니다. AV1 디코드는 4K 유튜브·넷플릭스 재생의 하드웨어 가속 여부입니다.</p>

      <h2>1. N100과 N150 — 이름만 다르고 실리콘은 같습니다</h2>
      <p>N150은 N100의 리프레시입니다. 코어 4개·스레드 4개, 6MB 캐시는 그대로이고 <b>최대 클럭이 3.4GHz → 3.6GHz</b>, <b>내장 그래픽이 750MHz → 1.0GHz</b>로 올라갔습니다. 벤치마크 차이는 한 자릿수 퍼센트입니다.</p>
      <ul>
        <li>둘 다 <b>6W TDP</b>라 팬이 작고 조용합니다. 24시간 켜두는 용도(NAS·서버·키오스크)에 맞습니다.</li>
        <li>메모리는 <b>1채널</b>입니다. 8GB 한 장이면 대역폭이 부족해 여러 작업에서 답답해질 수 있어, 가능하면 16GB 구성을 고릅니다.</li>
        <li><b>AV1 하드웨어 디코드</b>를 지원해 유튜브 4K 재생이 부드럽습니다. 이게 N계열의 가장 큰 실용 장점입니다.</li>
      </ul>
      <p>N95는 같은 계열이지만 <b>TDP가 15W</b>이고 GPU 실행 유닛이 16EU로 적습니다. 발열이 조금 더 나고, 성능 모드에서 소음이 커질 수 있습니다. 가격 차이가 크지 않다면 N150 쪽이 낫습니다.</p>
      <div class="callout">
        <b>같은 N150인데 가격이 다른 이유</b> — 램(8GB/16GB)과 SSD(256GB/512GB), 램이 온보드인지 SO-DIMM인지, 와이파이 세대(5 vs 6), M.2 슬롯 수가 다릅니다. 칩이 같아도 <b>본체 가격의 절반은 램·SSD</b>입니다.
      </div>

      <h2>2. 펜티엄 골드 7505 — 코어는 적고 화면은 강합니다</h2>
      <p>7505는 2코어 4스레드라 코어 수만 보면 N150보다 불리합니다. 그런데 내장 그래픽이 <b>48EU</b>로 많아 다중 모니터 출력과 사무 화면 처리가 안정적입니다. 대신 <b>AV1 디코드가 없어</b> 유튜브 4K AV1 영상에서는 CPU가 일을 합니다.</p>
      <p>"사무·인강·모니터 2대"가 목적이면 여전히 합리적인 선택이고, "4K 영상 감상"이 중심이면 N150이 낫습니다.</p>

      <h2>3. 라이젠 H 계열 — 코어 수가 두 배, 전력도 두 배</h2>
      <p>6650H(6C/12T) · 7640HS(6C/12T) · H255(8C/16T)는 N계열과 급이 다릅니다. <b>RDNA2/3 내장 그래픽</b>이라 1080p 게임이 가능하고, 코어가 많아 편집·멀티태스킹에서 체감 차이가 큽니다.</p>
      <ul>
        <li><b>전력</b> — 35~45W급이라 N150(6W)의 6~7배. 어댑터가 19V로 크고, 성능 모드에서 팬 소리가 납니다.</li>
        <li><b>메모리</b> — 대부분 <b>DDR5 SO-DIMM 2슬롯</b>이라 32GB·64GB로 늘릴 수 있습니다. 단, 6650H를 쓴 일부 모델은 LPDDR5 온보드라 교체가 안 됩니다.</li>
        <li><b>확장</b> — USB4(40Gbps)와 OCuLink를 갖춘 모델은 외장 GPU까지 연결할 수 있습니다.</li>
      </ul>

      <h2>용도별 선택 가이드</h2>
      {table(["이런 용도라면", "추천 칩", "근거"], guide)}

      <h2>이 글에서 연결한 실제 제품</h2>
      <p>아래 제품은 모두 직구가이드에 등록된 모델이며, 칩과 램 구성이 표와 연결됩니다. 이름을 누르면 상세 스펙과 현재 판매가 확인 링크로 이동합니다.</p>
      {table(["제품", "칩·메모리", "참고가"], [
        [link_cell(46, up) + '<span class="sub">DDR4 SO-DIMM · M.2 2슬롯</span>', "N95 · 8/16GB", price_cell(46)],
        [link_cell(47, up) + '<span class="sub">LPDDR4 온보드 16GB</span>', "펜티엄 골드 7505 · 16GB", price_cell(47)],
        [link_cell(48, up) + '<span class="sub">LPDDR5 온보드 · USB4/OCuLink</span>', "Ryzen 5 PRO 6650H · 16GB", price_cell(48)],
        [link_cell(49, up) + '<span class="sub">Radeon 780M</span>', "Ryzen 7 H255", price_cell(49)],
        [link_cell(50, up) + '<span class="sub">LPDDR5 온보드 · Wi-Fi 6</span>', "Ryzen 7 H255 · 16GB", price_cell(50)],
      ], num_cols=(2,))}
      {pick_grid([46, 48, 49, 50], up)}
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}curations/budget-mini-pc/">10만~20만원대 미니PC 비교표</a>
      <a class="cta cta-line" href="{up}guide/mini-pc-tech-checklist/">미니PC 직구 체크리스트</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("magazine/mini-pc-n100-n150-ryzen/index.html", body)


# ---------------------------------------------------------------- 2. 12월 세일
def render_sale() -> None:
    up = "../../"
    url = f"{SITE}/magazine/december-aliexpress-sale-strategy/"

    schedule = [
        ["<b>메리 윈터</b>", "12.15 ~ 12.18", "종료", "연말 최대 할인율 구간. 쿠폰 소진이 빠름"],
        ["<b>브랜드 데이</b>", "12.20 ~ 12.23", "종료", "브랜드별 특가. 미니PC·태블릿 옵션가 변동 큼"],
        ["<b>알급날·페이데이</b>", "12.24 ~ 12.28", "진행 중", "월말 정산 성격. 재고 처분·추가 쿠폰"],
    ]
    today = datetime.now().strftime("%Y-%m-%d")
    active_codes = [c for c in CODES if not c.get("until") or c["until"] >= today]
    code_rows = []
    for c in active_codes:
        until = c.get("until", "")
        code_rows.append([
            f'<code>{esc(c["code"])}</code>',
            esc(c.get("label", c.get("benefit", ""))),
            esc(until or "기간 미표기"),
            f'<button type="button" class="copy-inline" data-copy="{esc(c["code"])}" '
            f'onclick="navigator.clipboard&amp;&amp;navigator.clipboard.writeText(this.dataset.copy);this.textContent=\'복사됨\';'
            f'if(typeof gtag===\'function\')gtag(\'event\',\'copy_coupon\',{{coupon_code:this.dataset.copy}});">복사</button>',
        ])
    what_to_buy = [
        ["미니PC·태블릿", "O", "세일 때 옵션가(램·SSD) 할인이 붙는 경우가 많음. 단, 옵션별 가격을 직접 비교"],
        ["충전기·케이블·허브", "O", "재고 처분이 많아 평소보다 낮은 가격이 나옴. 정품 스토어 확인"],
        ["캠핑·차량 장비", "O", "연말 시즌 재고 처분. 배터리 제품은 용량(Wh) 확인"],
        ["대형 가전·설치 필요 제품", "X", "배송 지연·A/S 문제가 세일 기간에 커짐"],
        ["선물용(크리스마스 전 도착)", "△", "12.18 이후 주문은 도착이 1월이 될 수 있음"],
    ]
    steps = [
        ("① 장바구니에 미리 담아 가격을 기억합니다", "세일 전 가격을 캡처해 두면 '정가 부풀리기'를 판별할 수 있습니다. 세일 시작 후 30~50% 할인처럼 보이는 가격이 실제로는 평소 가격인 경우가 흔합니다."),
        ("② 쿠폰은 '셀러 → 플랫폼 코드 → 카드' 순서로 겹칩니다", "상품 페이지의 셀러 쿠폰을 먼저 받고, 결제 화면에서 플랫폼 할인코드를 입력한 뒤, 카드사 할인이 있으면 마지막에 적용됩니다. 순서가 바뀌면 코드가 적용되지 않을 수 있습니다."),
        ("③ $150 합산과세를 피합니다", "같은 날 같은 셀러에서 여러 건을 사면 한 건으로 합산될 수 있습니다. 미니PC처럼 $150을 넘는 물품은 부가세 10%가 붙으므로, 총액을 미리 계산해 예산을 잡습니다."),
        ("④ 배송 마감일을 역산합니다", "중국 발송은 보통 7~14일, 세일 기간에는 2주 이상 걸립니다. 크리스마스 전에 받아야 한다면 12.18 이전 주문이 마지막선입니다."),
        ("⑤ 반품 조건을 확인합니다", "세일 기간에는 무료반품 배지가 빠지는 상품이 있습니다. 받은 날 개봉 영상을 찍고, 문제가 있으면 15일 안에 반품·환불을 신청하세요."),
    ]

    faqs = [
        ("할인코드는 중복 적용되나요?",
         "플랫폼 할인코드는 보통 1건에 1개만 적용됩니다. 셀러 쿠폰·플랫폼 코드·카드 할인은 서로 다른 층이라 겹칠 수 있지만, 같은 종류의 코드 2개는 겹치지 않습니다. 결제 화면에서 최종 금액이 줄어드는지 확인하고, 안 되면 코드를 하나씩 바꿔 봅니다."),
        ("세일 때 산 게 더 비싼 것 같습니다.",
         "세일 전 가격을 기록해 두지 않으면 판단이 어렵습니다. 상품 페이지의 가격 이력(쿠폰 적용 전 금액)과 다른 셀러의 가격을 함께 보고, '정가 대비 할인율'이 아니라 '내가 낼 최종 금액'으로 비교하세요. 옵션(램·SSD·케이블)이 다르면 가격 비교가 무의미합니다."),
        ("주문을 취소하고 다시 사도 되나요?",
         "배송 전이면 취소가 가능하지만, 세일 기간에는 판매자가 출고를 서두르는 경우가 있어 취소가 거절될 수 있습니다. 취소 후 재주문은 쿠폰이 이미 소진됐을 수 있으니, 결제 전에 옵션·금액을 확인하는 편이 안전합니다."),
        ("관부가세는 세일가 기준인가요, 정가 기준인가요?",
         "실제 결제한 물품가격(할인 적용 후 금액)을 기준으로 신고됩니다. 다만 배송비가 포함되거나, 같은 날 여러 건이 합산되면 총액이 올라갑니다. 결제 전 관부가세 계산기로 예상 세액을 확인하세요."),
    ]

    body = f"""{head(
        title="12월 알리익스프레스 세일 전략 — 메리 윈터·브랜드 데이·페이데이 | 직구가이드",
        desc="12.15~18 메리 윈터, 12.20~23 브랜드 데이, 12.24~28 알급날·페이데이. 할인코드를 겹쳐 쓰는 순서, 합산과세 피하는 법, 배송 마감 역산까지 직구 소비자 관점으로 정리했습니다.",
        canonical=url,
        up=up,
        keywords="알리 12월 세일, 메리윈터, 알리 브랜드데이, 알리 페이데이, 알리 할인코드, 직구 세일 전략",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="12월 알리 세일 — 메리 윈터·브랜드 데이·페이데이에서 손해 안 보는 법",
            desc="12월 알리 세일 3구간과 쿠폰·합산과세·배송 마감 전략.",
            section="매거진",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("매거진", "/magazine/"), ("12월 알리 세일 전략", "")],
        ),
    )}{nav(up, "magazine", "12월 알리 세일 손해 안 보는 법")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("매거진", up + "magazine/"), ("12월 알리 세일 전략", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>SALE · 2026.12.17</span>
    <h1 class="doc-title">12월 알리 세일에서 손해 안 보는 법</h1>
    <p class="doc-lead">12월 알리는 <b>세 번의 세일</b>로 나뉩니다. 쿠폰이 가장 많이 풀리는 구간은 첫 세일이고, <b>가격이 가장 애매한 구간도 첫 세일</b>입니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>연말 알리 세일은 이름만 다르고 구조는 비슷합니다. <b>플랫폼 쿠폰 + 셀러 쿠폰 + 카드 할인</b>을 겹쳐 쓰는 방식이고, 세일마다 쿠폰 총량과 적용 조건이 다릅니다. 문제는 <b>"최대 60% 할인"</b> 같은 표기가 정가를 부풀린 경우가 많다는 점입니다.</p>

      <h2>12월 세일 3구간</h2>
      {table(["세일", "기간", "상태", "성격"], schedule)}

      <h2>지금 쓸 수 있는 할인코드</h2>
      <p class="table-cap">2026-12-25 확인 기준입니다. 코드는 수량이 정해져 있어 조기 소진될 수 있습니다.</p>
      <div class="table-wrap code-table">
        <table class="doc-table">
          <thead><tr><th>코드</th><th>조건</th><th>유효기간</th><th></th></tr></thead>
          <tbody id="code-rows">
{chr(10).join("        <tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in code_rows) if code_rows else '        <tr><td colspan="4">지금 쓸 수 있는 코드가 없습니다. 새 코드는 유튜브와 홈에서 가장 먼저 공개됩니다.</td></tr>'}
          </tbody>
        </table>
      </div>
      <p class="table-note">만료·미확인 코드는 걸지 않습니다. 최신 코드는 <a href="{up}#coupon-title">홈의 할인코드 영역</a>과 <a href="https://www.youtube.com/@%EC%A7%81%EA%B5%AC%EA%B0%80%EC%9D%B4%EB%93%9C?sub_confirmation=1" target="_blank" rel="noopener">유튜브 @직구가이드</a>에서 먼저 공개됩니다.</p>

      <h2>손해 안 보는 5단계</h2>
      <ol>
{chr(10).join(f"        <li><b>{esc(t[2:])}</b> — {esc(d)}</li>" for t, d in steps)}
      </ol>

      <h2>세일 때 사면 좋은 것 / 피할 것</h2>
      {table(["품목", "세일 유리", "이유"], what_to_buy)}

      <h2>정가 부풀리기 판별법</h2>
      <ul>
        <li><b>가격 이력</b>을 봅니다. 상품 페이지의 '정가'가 세일마다 바뀌면 신뢰하지 마세요.</li>
        <li>같은 제품을 파는 <b>다른 셀러 3곳</b>의 가격을 비교합니다. 공식 스토어 가격이 기준선입니다.</li>
        <li>할인율이 아니라 <b>최종 결제 금액</b>으로 비교합니다. 쿠폰 적용 후 금액이 기준입니다.</li>
        <li>옵션을 엽니다. 같은 상품명에 저장공간·구성이 다르면 가격 비교가 무의미합니다.</li>
      </ul>

      <h2>세일 기간에 특히 볼 만한 제품</h2>
      {pick_grid([46, 48, 224, 221, 94, 132], up, {46: "10만원대 미니PC — 옵션가 비교", 224: "100W 충전기 — 플러그 옵션 확인"})}
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}guide/coupon-refund-tips/">쿠폰 중복·환불 가이드</a>
      <a class="cta cta-line" href="{up}calculator/">관부가세 계산기</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
<script>
/* codes.json 이 바뀌면 이 페이지만 다시 만들지 않아도 표가 갱신되도록 */
(function () {{
  var rows = document.getElementById('code-rows');
  if (!rows || !window.fetch) return;
  fetch('../../data/codes.json', {{ cache: 'no-store' }})
    .then(function (r) {{ return r.json(); }})
    .then(function (d) {{
      var today = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
      var codes = (d.codes || []).filter(function (c) {{ return !c.until || c.until >= today; }});
      if (!codes.length) {{
        rows.innerHTML = '<tr><td colspan="4">지금 쓸 수 있는 코드가 없습니다. 새 코드는 유튜브와 홈에서 가장 먼저 공개됩니다.</td></tr>';
        return;
      }}
      rows.innerHTML = codes.map(function (c) {{
        var code = String(c.code).replace(/[<>&\"]/g, '');
        var label = String(c.label || c.benefit || '').replace(/[<>]/g, '');
        var until = String(c.until || '기간 미표기').replace(/[<>]/g, '');
        return '<tr><td><code>' + code + '</code></td><td>' + label + '</td><td>' + until +
          '</td><td><button type="button" class="copy-inline" data-copy="' + code +
          '" onclick="navigator.clipboard&amp;&amp;navigator.clipboard.writeText(this.dataset.copy);this.textContent=&#39;복사됨&#39;;if(typeof gtag===&#39;function&#39;)gtag(&#39;event&#39;,&#39;copy_coupon&#39;,{{coupon_code:this.dataset.copy}});">복사</button></td></tr>';
      }}).join('');
    }})
    .catch(function () {{}});
}})();
</script>
</body>
</html>
"""
    write("magazine/december-aliexpress-sale-strategy/index.html", body)


# ---------------------------------------------------------------- 3. GaN·PD 3.1
def render_gan() -> None:
    up = "../../"
    url = f"{SITE}/magazine/gan-charger-pd31-guide/"

    spec = [
        ["<b>USB PD 3.0</b>", "최대 100W (20V × 5A)", "노트북·폰·태블릿 대부분", "3A(60W)/5A(100W) 케이블 구분"],
        ["<b>USB PD 3.1 (EPR)</b>", "최대 240W (48V × 5A)", "고성능 노트북·미니PC·독", "EPR 케이블(50V 5A) 필요"],
        ["<b>PPS</b>", "3.3~21V 가변", "삼성 고속충전", "PPS 표기 없는 충전기는 25W 제한"],
        ["<b>Qi2</b>", "무선 15W", "아이폰·갤럭시 Qi2 기기", "자석 정렬 여부 확인"],
        ["<b>Qi2.2</b>", "무선 25W", "Qi2.2 지원 최신 기기", "기기 지원 없으면 15W로 동작"],
    ]
    products = [
        [link_cell(146, up) + '<span class="sub">140W 디지털 디스플레이</span>', price_cell(146), "PD 3.1급 140W", "노트북 1대 + 폰, 출력 표시 확인"],
        [link_cell(221, up) + '<span class="sub">100W 6포트</span>', price_cell(221), "100W 멀티포트", "데스크에서 기기 여러 대"],
        [link_cell(224, up) + '<span class="sub">100W 충전기(상위 구성)</span>', price_cell(224), "100W", "케이블·포트 옵션 확인"],
        [link_cell(66, up) + '<span class="sub">100W 충전기(기본 구성)</span>', price_cell(66), "100W", "단독 사용 시 100W"],
        [link_cell(182, up) + '<span class="sub">하기비스 380W 충전 스테이션</span>', price_cell(182), "380W 데스크형", "여러 기기 상시 충전"],
        [link_cell(109, up) + '<span class="sub">550W 멀티 충전 스테이션</span>', price_cell(109), "550W", "데스크 전원 통합"],
        [link_cell(21, up) + '<span class="sub">72W 듀얼 케이블</span>', price_cell(21), "72W", "릴 케이블 내장, 여행용"],
        [link_cell(179, up) + '<span class="sub">240W 수납형 케이블</span>', price_cell(179), "PD 3.1 케이블", "140W·240W 충전에 필요한 케이블"],
        [link_cell(213, up) + '<span class="sub">Qi2.2 25W 무선</span>', price_cell(213), "무선 25W", "Qi2.2 지원 기기에서만 25W"],
    ]
    split = [
        ["1포트만 사용", "140W", "노트북 단독 충전"],
        ["2포트 동시", "100W + 30W", "노트북 + 폰"],
        ["3포트 동시", "65W + 45W + 30W", "노트북 + 태블릿 + 폰"],
    ]

    faqs = [
        ("100W 충전기로 140W 노트북을 충전할 수 있나요?",
         "충전은 되지만 100W로 제한됩니다. 노트북이 140W를 요구하면 충전 속도가 느려지고, 게임·편집 중에는 배터리가 서서히 줄 수 있습니다. 노트북 어댑터에 적힌 출력(65W/100W/140W)을 먼저 확인하세요."),
        ("PD 3.1 케이블은 어떻게 구분하나요?",
         "케이블에 <b>240W(50V 5A)</b> 또는 EPR 표기가 있어야 합니다. 100W 케이블(20V 5A)로는 28V 이상 전압이 나가지 않아 140W·240W 충전이 되지 않습니다. 충전기·케이블·기기 세 가지가 모두 EPR을 지원해야 합니다."),
        ("GaN 충전기는 발열이 적나요?",
         "같은 출력의 실리콘 충전기보다 작고 효율이 높아 발열이 적은 편입니다. 다만 100W 이상을 작은 본체에 넣으면 표면 온도는 올라갑니다. 손으로 만져 뜨거울 정도(50도 이상)면 출력이 자동으로 줄어드는 제품이 많으니, 통풍되는 곳에 두세요."),
        ("멀티포트 충전기는 왜 출력이 나뉘나요?",
         "총 출력이 정해져 있어 여러 기기가 동시에 요청하면 포트별로 나눠 줍니다. 140W 제품이면 1포트 140W, 2포트 100W+30W처럼 배분됩니다. 노트북을 항상 최대 속도로 충전해야 한다면 노트북 전용 포트가 따로 있는 제품이 낫습니다."),
        ("무선 충전 25W는 어떤 기기에서 되나요?",
         "Qi2.2 규격을 지원하는 기기에서만 25W가 나옵니다. 아이폰은 Qi2(15W) 세대가 대부분이고, 25W는 최신 Qi2.2 지원 기기부터입니다. 기기 지원 전력을 확인하지 않고 25W 충전기를 사면 15W로 동작합니다."),
    ]

    body = f"""{head(
        title="GaN 충전기·PD 3.1 완전 정리 — 100W·140W·240W 실패 없이 고르는 법 | 직구가이드",
        desc="USB PD 3.0과 PD 3.1 EPR의 차이, 5A e-marker 케이블, 멀티포트 출력 분배, GaN 2·3세대. 알리 충전기 스펙 표기를 읽고 실패 없이 고르는 방법을 정리했습니다.",
        canonical=url,
        up=up,
        keywords="PD 3.1, GaN 충전기, 100W 충전기 추천, 140W 충전기, 240W 케이블, e-marker",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="GaN 충전기와 PD 3.1 — 100W·140W·240W를 실패 없이 고르는 법",
            desc="PD 3.0/3.1 EPR, 케이블, 멀티포트 분배, GaN 세대별 차이 해설.",
            section="매거진",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("매거진", "/magazine/"), ("GaN·PD 3.1 가이드", "")],
        ),
    )}{nav(up, "magazine", "GaN 충전기와 PD 3.1 가이드")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("매거진", up + "magazine/"), ("GaN·PD 3.1 가이드", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>CHARGING · 2026.12.17</span>
    <h1 class="doc-title">GaN 충전기와 PD 3.1 — 실패 없이 고르는 법</h1>
    <p class="doc-lead">충전기 스펙에서 중요한 건 <b>W 숫자 하나</b>가 아닙니다. <b>전압·전류·케이블·포트 분배</b> 네 가지가 맞아야 표기만큼 나옵니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>알리 충전기 목록에는 <b>"100W", "PD 3.1", "GaN", "초고속"</b>이 함께 붙습니다. 그런데 100W라고 적힌 충전기로 100W가 나오지 않는 경우가 흔합니다. 이유는 대부분 <b>케이블</b>이거나 <b>포트 분배</b>입니다.</p>
      <p>이 글은 규격 → 케이블 → 제품 순서로, 충전기가 표기대로 동작하는 조건을 정리합니다.</p>

      <h2>규격 한눈에</h2>
      {table(["규격", "최대 출력", "쓰는 곳", "확인할 것"], spec)}

      <h2>1. PD 3.0과 PD 3.1은 '전압'이 다릅니다</h2>
      <p>PD 3.0은 최대 <b>20V × 5A = 100W</b>입니다. PD 3.1은 여기에 <b>EPR(Extended Power Range)</b>이 붙어 28V·36V·48V까지 올라가고, 최대 <b>240W</b>가 됩니다. 140W 충전기는 28V를 쓰는 PD 3.1 제품입니다.</p>
      <ul>
        <li>노트북이 65W·100W급이면 PD 3.0 충전기로 충분합니다.</li>
        <li>140W 이상 노트북(고성능 크리에이터·게이밍)은 <b>충전기·케이블·기기</b>가 모두 EPR을 지원해야 합니다.</li>
        <li>미니PC·독처럼 19V·20V 고정 입력을 쓰는 기기는 PD 전압 협상이 안 되는 경우가 있어, 전용 어댑터가 안전합니다.</li>
      </ul>

      <h2>2. 케이블이 절반입니다 — 3A vs 5A</h2>
      <div class="table-wrap">
        <table class="doc-table">
          <thead><tr><th>케이블</th><th>최대</th><th>표기</th><th>결과</th></tr></thead>
          <tbody>
            <tr><td>3A 케이블</td><td>60W (20V × 3A)</td><td>대부분 기본 동봉</td><td>100W 충전기에 꽂으면 60W</td></tr>
            <tr><td>5A e-marker</td><td>100W (20V × 5A)</td><td><b>5A / 100W</b></td><td>100W 충전 가능</td></tr>
            <tr><td>EPR 케이블</td><td>240W (48V × 5A)</td><td><b>50V 5A / 240W</b></td><td>140W·240W 충전 가능</td></tr>
          </tbody>
        </table>
      </div>
      <p>충전기 본체가 100W여도 기본 케이블이 3A면 60W로 제한됩니다. 알리 제품은 <b>케이블 포함 여부와 허용 전류</b>가 옵션으로 갈리므로, 본체 가격만 비교하면 안 됩니다.</p>

      <h2>3. 멀티포트는 '합산 출력'입니다</h2>
      <p>140W 3포트 충전기의 출력 분배는 대개 이런 식입니다(제품마다 다름).</p>
      {table(["사용 포트", "분배 예시", "이런 상황"], split)}
      <p>노트북을 100W로 충전하면서 폰도 충전하려면 합산 <b>130W 이상</b>이 필요합니다. 100W 6포트 제품은 포트가 많아도 총량이 100W라, 노트북이 65W로 떨어질 수 있습니다.</p>

      <h2>4. GaN은 '작고 덜 뜨거운' 기술입니다</h2>
      <p>GaN(질화갈륨)은 실리콘 대신 쓰는 반도체 소재로, 같은 출력을 <b>더 작은 본체</b>로 만들 수 있고 스위칭 손실이 적어 발열이 덜합니다. 2세대·3세대 표기는 주로 <b>같은 크기에서 출력을 더 올린</b> 개선입니다.</p>
      <ul>
        <li>작은 본체에 100W 이상을 넣으면 표면 온도는 올라갑니다. 손으로 만져 뜨거우면 출력이 자동으로 줄어드는 제품이 많습니다.</li>
        <li>침대·소파 위처럼 통풍이 안 되는 곳에 두면 열이 쌓입니다. 책상 위 세워 두는 형태가 안전합니다.</li>
        <li>해외 플러그(EU/US/UK) 옵션을 확인하세요. 한국은 EU(C/F) 타입이 바로 맞습니다.</li>
      </ul>

      <h2>충전기 고르는 순서</h2>
      <ol>
        <li><b>기기의 최대 입력</b>을 확인합니다(노트북 어댑터에 적힌 W).</li>
        <li>그 출력을 <b>한 포트에서</b> 낼 수 있는 충전기를 고릅니다.</li>
        <li><b>케이블 허용 전류</b>를 맞춥니다(60W/100W/240W).</li>
        <li>동시 충전 기기 수를 세어 <b>합산 출력</b>을 확인합니다.</li>
        <li>플러그 규격과 <b>KC 인증·과충전 보호</b> 표기를 확인합니다.</li>
      </ol>

      <h2>이 글에서 연결한 충전 제품</h2>
      {table(["제품", "참고가", "출력 등급", "이런 분께"], products, num_cols=(1,))}
      {pick_grid([146, 221, 179, 213, 182, 21], up, {146: "140W · PD 3.1급", 179: "240W 케이블 — EPR 필수"})}
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}c/power/">충전·전원 전체 보기</a>
      <a class="cta cta-line" href="{up}curations/desk-setup-gadgets/">데스크셋업 충전 구성</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("magazine/gan-charger-pd31-guide/index.html", body)


def build() -> list[str]:
    render_hub()
    render_chips()
    render_sale()
    render_gan()
    return ["magazine/"] + [f"magazine/{a['slug']}/" for a in ARTICLES]


if __name__ == "__main__":
    print("\n".join(build()))

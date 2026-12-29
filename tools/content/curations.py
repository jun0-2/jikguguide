#!/usr/bin/env python3
"""예산·용도별 TOP 비교표: /curations/ 허브 + 비교 글 11편."""
from __future__ import annotations

from common import (BY_N, SITE, article_jsonld, collection_jsonld, crumb, esc, faq_block, foot, head,
                    nav, pick_grid, price_line, table, write)
import alt_text
from brands import link_cell, price_cell


def model_cell(n: int, up: str, spec: str) -> str:
    p = BY_N[n]
    return f'<a href="{up}p/{n}/"><b>{esc(p["name"])}</b></a><span class="sub">{spec}</span>'


# ---------------------------------------------------------------- 허브
HUBS = [
    {
        "slug": "aliexpress-vs-temu-price",
        "tag": "알리 vs 테무",
        "title": "알리 vs 테무 가격·혜택 비교 총정리",
        "desc": "실측 60종 가격 비교와 테무 추천 코드 acd847434(30% 할인·150,000원 쿠폰 묶음), 무료배송 13,000원·반품 90일·가격 조정 30일, 알리 스토어 쿠폰·초이스 데이를 나란히 정리했습니다.",
        "meta": "실측 60종 비교 · 약 9분",
    },
    {
        "slug": "gan-charger-65w-100w",
        "tag": "충전기",
        "title": "65W·100W GaN 충전기 비교 추천",
        "desc": "폰·태블릿이면 65W, 노트북이면 100W. 플러그(KR/EU/US)·KC 표기·베이스어스 공식 스토어 쿠폰 유무까지 구분해 14종을 실측가로 비교했습니다.",
        "meta": "충전기 14종 비교 · 약 9분",
    },
    {
        "slug": "tesla-model-y-accessories",
        "tag": "테슬라",
        "title": "테슬라 모델 Y 추천 용품 총정리",
        "desc": "모델 Y 주니퍼(2025+)·기존형(2020~2024)·YL 세대별 호환이 확인된 12종만 골라 매트·선쉐이드·수납·거치대의 실측가와 옵션 주의를 정리했습니다.",
        "meta": "모델 Y 용품 12종 · 약 8분",
    },
    {
        "slug": "budget-mini-pc",
        "tag": "미니PC",
        "title": "10만~20만원대 가성비 미니PC 비교표",
        "desc": "GMKtec G3S와 BNCF BPad X1을 포함해 10만~20만원대 미니PC와 45만~70만원대 3종을 스펙·가격으로 비교했습니다. 무엇을 할 때 어느 모델이 맞는지 용도별로 정리.",
        "meta": "미니PC·태블릿 6종 비교 · 약 9분",
    },
    {
        "slug": "desk-setup-gadgets",
        "tag": "데스크셋업",
        "title": "직장인 데스크셋업·충전 가젯 필수템 비교",
        "desc": "허브·충전기·모니터·입력기기·스피커까지, 책상에서 실제로 쓰는 순서로 골랐습니다. 8만원 입문 세팅부터 60만원 상급 세팅까지 3단계로 비교.",
        "meta": "데스크 장비 15종 비교 · 약 10분",
    },
    {
        "slug": "camping-car-essentials",
        "tag": "차박·캠핑",
        "title": "차박·캠핑·자동차 가성비 필수템 비교",
        "desc": "전원·조명·공기·수납·차량 장비를 시나리오별로 묶었습니다. 차박 1박 최소 구성부터 캠핑 2박, 차량 상비 세트까지 실제 제품으로 비교.",
        "meta": "캠핑·차량 장비 18종 비교 · 약 9분",
    },
    {
        "slug": "under-200k-mini-pc",
        "tag": "미니PC",
        "title": "20만원대 이하 가성비 미니PC 비교 TOP 5",
        "desc": "실측가 순으로 고른 미니PC 5종. 20만원대 이하 3종(MLLSE M2·GMKtec G3S·GenMachine 라이젠)과 예산을 30만원대로 넓힌 2종을 N95·N150·라이젠 스펙과 실측가로 비교.",
        "meta": "미니PC 5종 비교 · 약 9분",
    },
    {
        "slug": "gan-100w-chargers",
        "tag": "충전기",
        "title": "100W 이상 GaN 고속충전기·충전 스테이션 비교 TOP 5",
        "desc": "100W 이상 GaN 멀티포트 충전기 5종을 포트 구성·PD 3.1·한국형 플러그·실측가로 비교했습니다. 100W·140W·380W·550W 급을 어디에 쓸지 정리.",
        "meta": "충전기 5종 비교 · 약 9분",
    },
    {
        "slug": "retro-handheld-compare",
        "tag": "레트로 게임기",
        "title": "레트로 휴대용 게임기 비교 — 레트로이드 포켓 6 · 앤버닉 · 아야네오",
        "desc": "직구가이드에 등록된 휴대용 게임기 4종(레트로이드 포켓 6, 앤버닉 RG DS Plus, 앤버닉 RG SP, 아야네오 포켓 어드밴스)을 화면 크기·성격·실측가·알리 평점으로 비교했습니다.",
        "meta": "휴대용 게임기 4종 비교 · 약 8분",
    },
    {
        "slug": "minipc-cpu-compare",
        "tag": "미니PC",
        "title": "미니PC CPU별 비교 — 인텔 N95·N150·펜티엄 vs 라이젠·i9",
        "desc": "등록된 미니PC 11종을 CPU 계열(인텔 N95·N150·펜티엄 7505, 라이젠 7430U·6600H·H255, i9-10980HK, i3-4030U)별로 묶어 실측가·메모리·용도로 비교했습니다.",
        "meta": "미니PC 11종 비교 · 약 10분",
    },
    {
        "slug": "danawa-hot-picks",
        "tag": "인기 소액템",
        "title": "국내 인기 직구 소액템 16종 — AI 안경·스마트 선글라스 포함",
        "desc": "2026-12-28 국내 직구 인기 트렌드에서 고른 알리 소액템 16종. AI 안경·스마트 선글라스 3종, 클립 오픈이어 이어폰, 라발리어 마이크, ARGB 케이스 팬, 스마트링까지 실측가·평점·주의사항으로 정리.",
        "meta": "인기 직구 소액템 16종 · 약 9분",
    },
]


def render_hub() -> None:
    up = "../"
    base = f"{SITE}/curations/"
    cards = []
    for hi, h in enumerate(HUBS):
        cards.append(f"""      <a class="hub-card reveal" style="--d:{hi * 45}ms" href="{up}curations/{h['slug']}/">
        <span class="hub-tag">{esc(h['tag'])}</span>
        <h3>{esc(h['title'])}</h3>
        <p>{esc(h['desc'])}</p>
        <span class="hub-meta">{esc(h['meta'])}</span>
      </a>""")
    faqs = [
        ("비교표의 가격은 실제 결제 금액인가요?",
         "아니요. 직구가이드 제품 데이터에 기록된 참고가이고, 알리익스프레스의 옵션·세일·환율에 따라 달라집니다. 특히 미니PC·태블릿은 메모리·저장공간 옵션에 따라 가격 차가 크므로, 결제 화면에서 옵션을 연 뒤 금액을 확인하세요."),
        ("표에 없는 제품은 왜 없나요?",
         f"직구가이드에 실제로 등록된 제품 중에서 용도가 겹치지 않는 것만 골랐습니다. 등록되지 않은 모델은 스펙을 확인할 수 없어 표에 넣지 않았습니다. 전체 {len(BY_N)}개는 홈에서 카테고리·검색으로 찾을 수 있습니다."),
        ("예산이 정해져 있으면 어떤 순서로 골라야 하나요?",
         "① 용도(무엇을 할지)를 먼저 정하고 ② 그 용도에 필요한 최소 사양을 정한 뒤 ③ 예산 안에서 사양을 만족하는 모델을 고릅니다. 가격이 낮은 제품부터 보면 램·저장공간이 부족해 다시 사는 일이 생깁니다."),
    ]
    body = f"""{head(
        title="예산·용도별 TOP 비교표 — 미니PC·충전기·테슬라·알리vs테무·레트로 게임기 | 직구가이드",
        desc="알리익스프레스에서 실제로 사는 제품을 예산과 용도로 묶어 비교했습니다. 10만~20만원대 미니PC, 직장인 데스크셋업, 차박·캠핑 필수템, 20만원대 이하 미니PC, 100W 이상·65W/100W GaN 충전기, 레트로 휴대용 게임기, 미니PC CPU별 비교, 국내 인기 직구 소액템 16종, 테슬라 모델 Y 용품, 알리 vs 테무 가격 비교까지 11편.",
        canonical=base,
        up=up,
        og_type="website",
        keywords="미니PC 비교, 가성비 미니PC 추천, 데스크셋업 가젯, 차박 필수템, 캠핑 장비 비교, 레트로 게임기 비교, 미니PC CPU 비교, 테슬라 모델 Y 용품, 65W 100W 충전기, 알리 vs 테무",
        extra_jsonld=collection_jsonld(
            page_url=base,
            name="예산·용도별 TOP 비교표",
            desc="미니PC·데스크셋업·차박 장비에 더해 가성비 미니PC TOP 5, 100W 이상·65W/100W GaN 충전기, 레트로 휴대용 게임기 비교, 미니PC CPU별 비교, 국내 인기 소액템 16종, 테슬라 모델 Y 용품, 알리 vs 테무 가격 비교까지 총 11편.",
            parts=[(h["title"], f"/curations/{h['slug']}/") for h in HUBS],
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "")],
        ),
    )}{nav(up, "curations", alt_text.hub_topic("curations"))}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("비교표", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>BUYING GUIDE · 2026.12</span>
    <h1 class="doc-title">예산·용도별 TOP 비교표</h1>
    <p class="doc-lead">"이 예산이면 뭐가 좋은가"에 답하는 <b>11편의 비교표</b>입니다. 스펙표만 늘어놓지 않고, <b>무엇에 쓰면 되고 무엇에는 부족한지</b>를 함께 적었습니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>비교표는 <b>직구가이드에 등록된 실제 제품</b>만 씁니다. 등록되지 않은 모델은 가격·스펙을 확인할 수 없어 넣지 않았습니다. 일곱 편 모두 표 아래에 <b>구매 전 확인 항목</b>과 <b>자주 하는 실패</b>를 함께 정리했으니, 표만 보고 끝내지 마세요.</p>
      <div class="hub-grid hub-grid--3">
{chr(10).join(cards)}
      </div>

      <h2>비교표를 읽는 방법</h2>
      <ul>
        <li><b>참고가</b>는 원화 환산 참고값입니다. 미니PC·태블릿은 <b>램·저장공간 옵션</b>에 따라, 충전·캠핑 장비는 <b>구성품(케이블·파우치)</b>에 따라 실제 결제가가 달라집니다.</li>
        <li><b>관세</b>는 품목으로 정해집니다. 컴퓨터·태블릿은 0%, 생활가전·충전기·조명은 8%인 경우가 많고, $150을 넘으면 부가세 10%가 붙습니다.</li>
        <li>표의 제품명을 누르면 상세 페이지로, 상세 페이지에서 다시 알리 판매 페이지로 이동합니다.</li>
      </ul>
    </div>
    <div class="cta-row">
      <a class="cta cta-red" href="{up}curations/budget-mini-pc/">미니PC 비교표부터</a>
      <a class="cta cta-line" href="{up}calculator/">관부가세 계산기</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("curations/index.html", body)


# ---------------------------------------------------------------- 1. 미니PC
def render_mini_pc() -> None:
    up = "../../"
    url = f"{SITE}/curations/budget-mini-pc/"

    rows_budget = [
        ["1", model_cell(46, up, "N95 · DDR4 8/16GB · 256GB"), "4코어 4스레드 / 16EU", "256GB (M.2 2슬롯)", "HDMI 2.0 ×2 (4K60)", price_cell(46), "웹서핑·문서·영상 감상, 모니터 2대"],
        ["2", model_cell(45, up, "안드로이드 태블릿 · 10만원대"), "안드로이드 태블릿", "옵션에 따름", "USB-C, 무선", price_cell(45), "영상·독서용 보조 화면(PC 아님)"],
    ]
    rows_upper = [
        ["1", model_cell(47, up, "Pentium Gold 7505 · 16GB LPDDR4"), "2코어 4스레드 / 48EU", "256GB~1TB (M.2 2슬롯)", "HDMI 2.0 ×2 · WiFi 6", price_cell(47), "문서·인강·사무용, 램 고정"],
        ["2", model_cell(49, up, "Ryzen 7 H255 · Radeon 780M"), "8코어 16스레드 / 780M", "512GB~", "USB4 계열 · 2.5G LAN", price_cell(49), "게임·편집 겸용, 발열 소음 확인"],
        ["3", model_cell(50, up, "Ryzen 7 H255 · LPDDR5 16GB"), "8코어 16스레드 / 780M", "512GB", "Wi-Fi 6 · BT 5.2", price_cell(50), "LPDDR5 16GB 고정, 게임·작업"],
    ]
    tablet_rows = [
        [model_cell(45, up, "안드로이드 · 10만원대"), "화면·배터리 일체", "영상·독서·키즈용", price_cell(45)],
        [model_cell(44, up, "스냅드래곤 8 Elite Gen 5 · 8.8인치 165Hz"), "게이밍 태블릿", "게임·필기, PC 대체 아님", price_cell(44)],
        [model_cell(41, up, "13인치 3.5K 144Hz · ZUI"), "대화면 태블릿", "영상·필기(구글 미탑재)", price_cell(41)],
    ]

    faqs = [
        ("10만원대 미니PC로 유튜브 4K가 되나요?",
         "N95·N100·N150 계열은 AV1 하드웨어 디코드를 지원하므로 유튜브 4K 재생은 무리 없이 됩니다. 다만 4K 편집이나 여러 탭을 띄운 브라우저 작업은 램 8GB에서 버거울 수 있어, 16GB 구성이나 램 교체가 가능한 모델이 안전합니다."),
        ("미니PC에 윈도우가 포함되어 있나요?",
         "GMKtec 계열은 Windows 11 Pro 포함 구성이 일반적이고, 상품 상세에 표기됩니다. 포함되지 않은 구성은 윈도우 라이선스를 따로 사야 하므로, 옵션명에 'Win11 Pro' 또는 'No OS'가 있는지 확인하세요. 같은 모델이라도 옵션에 따라 다릅니다."),
        ("램을 나중에 늘릴 수 있나요?",
         "모델마다 다릅니다. G3S는 SO-DIMM 슬롯 1개로 교체가 가능하고, G3 Ultra·M10은 램이 온보드(납땜)라 늘릴 수 없습니다. 미니PC를 오래 쓸 계획이면 구매 전에 '온보드인지, 슬롯인지'를 확인하는 것이 가장 중요합니다."),
        ("미니PC 직구에 관세가 붙나요?",
         "컴퓨터는 정보기술협정(ITA) 대상으로 관세 0%입니다. 물품가격이 $150을 넘으면 부가세 10%가 붙습니다. 40만원대 이상 모델은 모두 $150을 넘기 때문에 부가세를 포함해 예산을 잡아야 합니다."),
        ("발열과 소음은 어느 정도인가요?",
         "N95·N100급은 팬이 작아 조용한 편이고, 라이젠 H 계열은 성능 모드에서 팬 소리가 커집니다. 후기에서 '성능 모드 소음'을 확인하고, 책상 위에 둘 거라면 저소음 모드가 있는 모델이 낫습니다."),
    ]

    body = f"""{head(
        title="10만~20만원대 가성비 미니PC 비교표 — GMKtec G3S vs BNCF BPad X1 | 직구가이드",
        desc="10만~20만원대 미니PC(GMKtec G3S, BNCF BPad X1)과 45만~70만원대 3종을 칩·메모리·저장·연결·가격으로 비교했습니다. 용도별 선택 기준과 직구 체크포인트 포함.",
        canonical=url,
        up=up,
        keywords="가성비 미니PC, 10만원대 미니PC, GMKtec G3S, GMKtec G3 Ultra, 미니PC 비교표, 미니PC 추천",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="10만~20만원대 가성비 미니PC 비교표",
            desc="10만~20만원대 미니PC 2종과 45만~70만원대 3종의 스펙·가격 비교.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("10만~20만원대 미니PC", "")],
        ),
    )}{nav(up, "curations", "10만~20만원대 가성비 미니PC 비교표")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("비교표", up + "curations/"), ("10만~20만원대 미니PC", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>MINI PC · 2026.12.17</span>
    <h1 class="doc-title">10만~20만원대 가성비 미니PC 비교표</h1>
    <p class="doc-lead">미니PC는 <b>칩보다 램이 먼저</b> 발목을 잡습니다. 같은 가격대에서 <b>램 16GB·온보드 여부·M.2 슬롯 수</b>를 기준으로 6종을 비교했습니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>10만~20만원대 미니PC는 용도가 분명합니다. <b>웹·문서·영상 감상</b>은 N95·N100·N150급으로 충분하고, <b>게임·편집</b>은 라이젠 H 계열이 필요합니다. 이 글은 예산 구간을 둘로 나눠, 각 구간에서 실제로 등록된 모델을 비교합니다.</p>

      <h2>10만~20만원대 — 2종 비교</h2>
      {table(["순위", "제품 · 칩", "CPU · GPU", "저장", "연결", "참고가", "이런 용도"], rows_budget, num_cols=(5,))}
      <p class="table-note">스펙은 제조사 공개 사양 기준이며 옵션(램·SSD)에 따라 달라집니다. 참고가는 직구가이드 제품 데이터 기준입니다.</p>

      <h3>1위 GMKtec G3S — '일단 되는' 가성비</h3>
      <p>N95(4코어 4스레드, 최대 3.4GHz)에 DDR4 SO-DIMM 슬롯 1개, M.2 슬롯 2개, HDMI 2.0 2개(4K60)를 갖춘 <b>교과서적인 사무용 미니PC</b>입니다. 램을 직접 교체할 수 있어 8GB 구성으로 사서 16GB로 올리는 방법이 실용적입니다. 와이파이는 5세대(802.11ac)라 6GHz 환경에서는 아쉽고, 유선 기가비트 랜이 하나 있습니다.</p>
      <p><b>이런 분께</b> — 거실 TV에 물려 유튜브·넷플릭스, 서재에서 문서·인강. <b>이런 분께는 아쉽습니다</b> — 4K 편집, 여러 탭 + 스프레드시트 동시 작업.</p>

      <h3>가격이 오른 모델 — GMKtec M10</h3>
      <p><b>#048 GMKtec M10</b>(라이젠 5 6600H·LPDDR5 24GB)은 2026-12-18 확인 기준 <b>67만원대</b>로, 이 글의 10만~20만원대 구간에서 빠졌습니다. 등록 당시 제품명은 M8이었지만 링크가 가리키는 상품이 M10으로 바뀌어 있어 표에서 제외했습니다. 같은 라인을 보신다면 45만~70만원대 표의 <b>#047 GMKtec G3 Ultra</b>(16GB·512GB, 45만원대)를 먼저 보세요.</p>
      <p><b>주의</b> — GMKtec M 계열은 옵션(SSD 포함 여부·플러그)에 따라 결제가가 크게 달라지니, 결제 화면에서 저장공간과 최종 금액을 반드시 확인하세요.</p>

      <h3>2위 BNCF BPad X1 8.68인치 태블릿 — PC가 아닙니다</h3>
      <p>10만원대 초반으로 가장 싸지만 <b>안드로이드 태블릿</b>입니다(8.68인치 90Hz FHD·4G LTE·5,000mAh). 윈도우가 필요한 작업(엑셀 매크로, 프린터 드라이버, 은행 프로그램)은 안 되고, 영상·독서·키즈용 보조 화면으로 봐야 합니다. '미니PC'로 검색했다가 태블릿을 받는 실수가 여기서 나옵니다.</p>

      <h2>45만~70만원대 — 예산이 조금 더 있다면</h2>
      {table(["순위", "제품 · 칩", "CPU · GPU", "저장", "연결", "참고가", "이런 용도"], rows_upper, num_cols=(5,))}
      <p>이 구간부터는 <b>코어 수</b>가 달라집니다. G3 Ultra는 펜티엄 골드 7505(2코어 4스레드)지만 내장 그래픽 48EU로 사무·영상 출력이 안정적이고, K12·FIREBAT F1은 라이젠 H 계열로 게임·편집까지 커버합니다. 단 F1은 <b>LPDDR5 16GB가 온보드</b>라 램을 따로 늘리기는 어렵습니다.</p>
      <div class="callout">
        <b>이 구간의 함정</b> — '라이젠 7'이라고만 적힌 목록은 세대에 따라 성능 차가 큽니다. H255·7640HS·6650H처럼 <b>모델 번호까지</b> 확인하고, 램이 온보드인지 SO-DIMM인지도 함께 보세요.
      </div>

      <h2>미니PC 대신 태블릿이 나은 경우</h2>
      {table(["제품", "형태", "이런 분께", "참고가"], tablet_rows, num_cols=(3,))}
      <p>침대·소파에서 쓰거나 펜으로 필기할 거라면 태블릿이 낫습니다. 대신 윈도우 프로그램은 못 쓰고, 문서 작업은 화면·키보드 제약이 있습니다.</p>

      <h2>구매 전 확인 5가지</h2>
      <ol>
        <li><b>램이 온보드인지</b> — 온보드면 업그레이드 불가. 16GB로 충분한 용도를 정하세요.</li>
        <li><b>윈도우 포함 여부</b> — 'Win11 Pro' 표기 확인. 미포함이면 라이선스 비용이 추가됩니다.</li>
        <li><b>어댑터 입력 전압</b> — 대부분 100-240V 프리볼트지만, 110V 전용이면 변압기가 필요합니다. 플러그는 중국형이라 돼지코를 준비하세요.</li>
        <li><b>무선 인증(전파인증)</b> — 와이파이·블루투스가 있으면 자가사용 1대 기준으로 통관되는 경우가 많습니다. 2대 이상은 판매용으로 볼 수 있습니다.</li>
        <li><b>관부가세</b> — 컴퓨터는 관세 0%, 부가세 10%. $150 초과분부터 계산해 총액을 봅니다.</li>
      </ol>

      <h2>이 글에서 비교한 제품</h2>
      {pick_grid([46, 45, 47, 49, 50], up, {46: "N95 · 램 교체 가능 · 가성비", 47: "16GB·512GB · Choice 특가"})}
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}c/mini-pc/">미니PC·태블릿 전체 보기</a>
      <a class="cta cta-line" href="{up}magazine/mini-pc-n100-n150-ryzen/">N100 vs N150 vs 라이젠 칩 비교</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("curations/budget-mini-pc/index.html", body)


# ---------------------------------------------------------------- 2. 데스크셋업
def render_desk() -> None:
    up = "../../"
    url = f"{SITE}/curations/desk-setup-gadgets/"

    tiers = [
        ["입문", "8만원 이하", "허브 1개 + 노트북 스탠드 + 멀티탭", "노트북 화면 하나로 일하고, 충전기·케이블만 정리", "105 · 110 · 208"],
        ["표준", "20만~30만원", "허브 + 100W 충전기 + 무선 충전 + 보조모니터", "모니터 2대, 노트북은 덮고 데스크처럼", "189 · 221 · 69 · 12"],
        ["상급", "50만원 이상", "도킹 + OLED 모니터 + 기계식 키보드 + 스피커", "영상·개발 등 화면과 입력이 중요한 작업", "121 · 111 · 87 · 61"],
    ]
    rows = [
        ["허브", link_cell(105, up) + '<span class="sub">USB-C 데이터 허브</span>', price_cell(105), "노트북 포트 확장. 영상 출력은 없음"],
        ["허브(영상)", link_cell(189, up) + '<span class="sub">디스플레이 USB-C 허브</span>', price_cell(189), "HDMI로 모니터까지 — 데스크셋업 핵심"],
        ["충전기", link_cell(221, up) + '<span class="sub">100W 6포트</span>', price_cell(221), "노트북+폰+워치를 한 번에. 5A 케이블 필요"],
        ["보조 충전", link_cell(66, up) + '<span class="sub">100W 단일 포트</span>', price_cell(66), "출장·회의실용. 작고 가벼움"],
        ["무선", link_cell(69, up) + '<span class="sub">무선 충전 스탠드</span>', price_cell(69), "거치+충전. 케이스 두께 확인"],
        ["모니터", link_cell(12, up) + '<span class="sub">11.3인치 바형</span>', price_cell(12), "메신저·타임라인용 세로 보조 화면"],
        ["모니터(고급)", link_cell(111, up) + '<span class="sub">13.3인치 OLED</span>', price_cell(111), "색 작업·영상 감상. 휴대 가능"],
        ["입력", link_cell(87, up) + '<span class="sub">AULA F108 PRO</span>', price_cell(87), "풀배열 기계식. 소음은 축으로 결정"],
        ["마우스", link_cell(214, up) + '<span class="sub">로지텍 MX Master 4</span>', price_cell(214), "멀티 기기 전환·가로 스크롤"],
        ["오디오", link_cell(61, up) + '<span class="sub">에디파이어 MR4 MK2</span>', price_cell(61), "모니터 옆 북셀프 스피커"],
        ["전원", link_cell(208, up) + '<span class="sub">오리코 데스크 멀티탭</span>', price_cell(208), "책상 위 콘센트 확보. 플러그 규격 확인"],
        ["모니터 암", link_cell(19, up) + '<span class="sub">노트북 거치 도킹</span>', price_cell(19), "노트북을 세워 두는 수직 거치+독"],
    ]

    faqs = [
        ("허브 하나로 모니터·충전·SSD를 다 연결할 수 있나요?",
         "허브가 ① HDMI 영상 출력 ② PD 패스스루 ③ USB-A 데이터를 모두 지원하면 가능합니다. 다만 노트북 USB-C가 DP Alt Mode를 지원해야 영상이 나가고, PD 패스스루가 100W여도 허브 자체가 쓰는 전력만큼 줄어듭니다. 노트북 충전이 느리면 충전기를 허브가 아닌 노트북에 직접 꽂으세요."),
        ("100W 충전기 하나로 노트북과 폰을 동시에 충전할 수 있나요?",
         "됩니다. 다만 포트를 동시에 쓰면 출력이 나뉘므로, 100W 노트북 + 25W 폰이면 합산 125W가 필요해 100W 제품에서는 노트북이 65~70W로 떨어질 수 있습니다. 노트북을 항상 풀속도로 충전해야 한다면 140W급 멀티포트가 안전합니다."),
        ("보조모니터는 어떤 걸 골라야 하나요?",
         "노트북 옆에 세로로 두고 메신저·코드·타임라인을 볼 용도면 11~13인치 바형이 실용적입니다. 색 작업이라면 OLED·IPS 패널과 색재현율 표기를 봐야 하고, 연결은 USB-C DP Alt 또는 HDMI 중 노트북이 지원하는 쪽으로 고릅니다."),
        ("무선 충전 스탠드는 발열이 심한가요?",
         "15W 이상 고속 무선 충전은 발열이 생기고, 열이 오르면 충전 속도가 자동으로 줄어듭니다. 스탠드형은 충전 패드와 폰 사이에 공간이 있어 발열이 덜하고, 케이스가 두꺼우면 자석 정렬이 어긋나 속도가 더 떨어집니다."),
    ]

    body = f"""{head(
        title="직장인 데스크셋업·충전 가젯 비교 — 허브·충전기·모니터 12종 | 직구가이드",
        desc="책상에서 실제로 쓰는 순서로 고른 데스크셋업 장비 12종. 허브·100W 충전기·보조모니터·키보드·스피커를 8만원 입문부터 60만원 상급까지 3단계로 비교했습니다.",
        canonical=url,
        up=up,
        keywords="데스크셋업, 직장인 데스크테리어, USB-C 허브 추천, 100W 충전기, 보조모니터, 알리 가젯",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="직장인 데스크셋업·충전 가젯 필수템 비교",
            desc="허브·충전기·모니터·입력기기 12종을 3단계 세팅으로 비교.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("데스크셋업·충전 가젯", "")],
        ),
    )}{nav(up, "curations", "직장인 데스크셋업·충전 가젯 비교")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("비교표", up + "curations/"), ("데스크셋업·충전 가젯", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>DESK SETUP · 2026.12.17</span>
    <h1 class="doc-title">직장인 데스크셋업·충전 가젯 비교</h1>
    <p class="doc-lead">데스크셋업은 <b>비싼 장비</b>보다 <b>선 정리와 충전</b>에서 만족도가 갈립니다. 예산 3단계로 나눠, 실제로 등록된 제품만 골라 배치했습니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>책상 위 장비는 크게 네 덩어리입니다 — <b>① 포트 확장(허브·독) ② 전원(충전기·멀티탭) ③ 화면(모니터·암) ④ 입력·소리(키보드·마우스·스피커)</b>. 순서를 지켜야 합니다. 허브를 먼저 정하지 않으면 모니터·SSD·충전기가 서로 맞지 않아 케이블만 늘어납니다.</p>

      <h2>예산별 3단계 세팅</h2>
      {table(["단계", "예산", "구성", "이런 분께", "제품 번호"], tiers)}

      <h2>장비별 비교표 — 무엇을 먼저 사야 하나</h2>
      {table(["역할", "제품", "참고가", "고를 때 기준"], rows, num_cols=(2,))}

      <h3>1순위 — 허브(영상 출력 여부가 갈림길)</h3>
      <p>데스크셋업에서 가장 먼저 사는 것이 허브입니다. <b>USB-C 허브(105)</b>는 데이터·충전 위주이고, <b>디스플레이 USB-C 허브(189)</b>는 HDMI 출력이 있어 모니터를 허브에 물릴 수 있습니다. 노트북을 덮고 쓰려면 반드시 후자 쪽입니다. 노트북 USB-C가 DP Alt Mode를 지원하는지 먼저 확인하세요.</p>

      <h3>2순위 — 충전기(100W vs 140W)</h3>
      <p><b>100W 6포트(221)</b>는 노트북·폰·워치·이어폰을 한 번에 물리는 데스크용입니다. 포트를 동시에 쓰면 출력이 나뉘므로, 100W 노트북을 풀속도로 충전해야 한다면 <b>140W급</b>이 낫습니다. 100W 충전에는 <b>5A e-marker 케이블</b>이 필요하다는 점도 기억하세요.</p>

      <h3>3순위 — 화면</h3>
      <p>보조 화면은 용도로 갈립니다. <b>11.3인치 바형(12)</b>은 세로로 세워 메신저·타임라인을 두는 용도, <b>13.3인치 OLED(111)</b>는 색 작업·영상 감상용입니다. 노트북을 세워 두는 <b>수직 거치 도킹(19)</b>을 쓰면 책상 깊이를 많이 아낄 수 있습니다.</p>

      <h3>4순위 — 입력·소리</h3>
      <p>키보드는 <b>축</b>이 소음을 결정합니다. 사무실이라면 리니어(적축) 계열이 무난하고, 풀배열이 필요 없으면 87키·75% 배열로 책상 폭을 줄일 수 있습니다. 스피커는 모니터 옆 공간에 맞춰 <b>MR4 MK2(61)</b> 같은 북셀프형이 무난하고, 책상이 좁으면 <b>M60(59)</b>이 낫습니다.</p>

      <h2>자주 하는 실패 3가지</h2>
      <div class="verdict">
        <div class="verdict-item"><b>① 영상 안 되는 허브</b> — 'USB-C 허브'만 보고 사면 HDMI가 없는 모델이 옵니다. 제품명·상세에 <b>HDMI/디스플레이</b>가 있는지 확인하세요.</div>
        <div class="verdict-item"><b>② 60W 케이블</b> — 100W 충전기에 3A 케이블을 쓰면 60W로 제한됩니다. 케이블에 <b>5A/100W</b> 표기가 있는지 봅니다.</div>
        <div class="verdict-item"><b>③ 플러그 규격</b> — 멀티탭·충전기의 플러그가 EU/US/UK 중 무엇인지 옵션에서 고르지 않으면 돼지코를 따로 사야 합니다.</div>
      </div>

      <h2>이 글에서 비교한 제품</h2>
      {pick_grid([189, 221, 12, 87, 61, 208, 105, 111, 214], up, {189: "모니터까지 물리는 허브 — 1순위", 221: "100W 6포트 데스크 충전기"})}
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}c/tech/">테크·가젯 전체 보기</a>
      <a class="cta cta-line" href="{up}c/power/">충전·전원 전체 보기</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("curations/desk-setup-gadgets/index.html", body)


# ---------------------------------------------------------------- 3. 차박·캠핑
def render_camping() -> None:
    up = "../../"
    url = f"{SITE}/curations/camping-car-essentials/"

    scenarios = [
        ["차박 1박", "전원 + 조명 + 침구", "보조배터리·랜턴·가열 담요", "5만~10만원", "015 · 132 · 202"],
        ["캠핑 2박", "전원 + 조명 + 에어·청소 + 수납", "대용량 배터리·랜턴 2개·에어펌프·압축 백팩", "15만~25만원", "094 · 242 · 259 · 073"],
        ["차량 상비", "점프스타터 + 공기압 + 충전", "시거잭 충전기·에어 컴프레서·비상 라디오", "10만~15만원", "205 · 230 · 235"],
    ]
    rows_power = [
        [link_cell(94, up) + '<span class="sub">60000mAh 보조배터리</span>', price_cell(94), "폰·랜턴·소형 가전 여러 번", "기내 반입 불가(약 222Wh) · 차량 이동 전용"],
        [link_cell(15, up) + '<span class="sub">자가 발전 보조배터리</span>', price_cell(15), "태양광·수동 발전 겸용", "발전량은 비상용 수준. 상시 충전원 아님"],
        [link_cell(235, up) + '<span class="sub">수동 발전식 비상 라디오</span>', price_cell(235), "재난·정전 대비", "라디오·조명·비상 충전 3역할"],
        [link_cell(230, up) + '<span class="sub">투키 100W 차량 충전기</span>', price_cell(230), "이동 중 노트북·폰 충전", "시거잭 정격·퓨즈 확인"],
    ]
    rows_light = [
        [link_cell(132, up) + '<span class="sub">대용량 LED 캠핑 랜턴</span>', price_cell(132), "텐트 메인 조명", "밝기·배터리 표기, 삼각대 걸이 확인"],
        [link_cell(242, up) + '<span class="sub">RGB 충전식 캠핑 조명</span>', price_cell(242), "분위기·보조 조명", "RGB는 밝기보다 무드용"],
        [link_cell(70, up) + '<span class="sub">태양광 충전식 랜턴</span>', price_cell(70), "비상·최소 구성", "태양광 충전은 느림 — USB 충전 병행"],
        [link_cell(259, up) + '<span class="sub">FLEXTAIL 초소형 에어펌프</span>', price_cell(259), "매트·튜브 공기 주입", "타이어용 아님 · 노즐 호환 확인"],
        [link_cell(22, up) + '<span class="sub">WUBEN G5 손전등</span>', price_cell(22), "손전등·작업등", "자석·클립으로 고정"],
    ]
    rows_gear = [
        [link_cell(202, up) + '<span class="sub">네이처하이크 전기 가열 담요</span>', price_cell(202), "침구 보온", "보조배터리 용량·전원 규격 확인"],
        [link_cell(73, up) + '<span class="sub">진공 압축 백팩</span>', price_cell(73), "부피 압축 수납", "지퍼·밸브 내구성 후기 확인"],
        [link_cell(115, up) + '<span class="sub">88L 접이식 휠 가방</span>', price_cell(115), "짐 많은 차박", "바퀴·프레임 강도"],
        [link_cell(26, up) + '<span class="sub">네이처하이크 폴대</span>', price_cell(26), "트레킹·타프 지지", "락킹 방식(외락/내락) 확인"],
        [link_cell(142, up) + '<span class="sub">네이처하이크 BBQ 스토브</span>', price_cell(142), "조리", "연료·사용 장소 규정 확인"],
    ]
    rows_car = [
        [link_cell(205, up) + '<span class="sub">점프스타터 에어 컴프레서</span>', price_cell(205), "방전 시동 + 공기압", "피크 전류·배터리 용량 표기"],
        [link_cell(158, up) + '<span class="sub">올인원 점프 스타터</span>', price_cell(158), "시동 보조", "차량 배기량·전압(12V) 확인"],
        [link_cell(82, up) + '<span class="sub">70mai A810 Lite 블랙박스</span>', price_cell(82), "주행 기록", "상시전원 키트 별도 · 설치 난이도"],
        [link_cell(229, up) + '<span class="sub">디지털 룸미러 블랙박스</span>', price_cell(229), "후방 시야 확보", "거울형 장착 규격·배선"],
        [link_cell(72, up) + '<span class="sub">브러시리스 고압 세차건</span>', price_cell(72), "세차·간단 세척", "물 공급원 필요 · 배터리 지속시간"],
        [link_cell(230, up) + '<span class="sub">투키 100W 충전기</span>', price_cell(230), "차량 충전", "시거잭 정격 확인"],
    ]

    faqs = [
        ("차박 1박에 보조배터리는 얼마나 필요하나요?",
         "폰 2대 + 랜턴 + 소형 선풍기 정도면 20,000mAh급으로 충분하고, 전기 담요·노트북까지 쓰면 60,000mAh급이 필요합니다. 다만 60,000mAh(약 222Wh)는 기내 반입 기준(100Wh 초과)을 넘어 비행기에는 들고 탈 수 없으니, 차량 이동 전용으로 보세요."),
        ("미니 에어펌프로 타이어에 바람을 넣을 수 있나요?",
         "캠핑용 초소형 에어펌프는 매트·튜브용이라 타이어 공기압(약 30~35psi)까지 올리는 데 시간이 오래 걸리고 과열될 수 있습니다. 타이어용은 점프스타터에 붙은 에어 컴프레서나 전용 컴프레서를 쓰세요."),
        ("점프스타터는 어떤 기준으로 고르나요?",
         "차량 전압(12V)과 배터리 용량, 피크 전류(A)를 봅니다. 2000cc 이하 승용차는 대부분 1000A급으로 충분하고, 배기량이 크거나 디젤이면 여유를 둡니다. 여름철 고온 보관은 배터리를 상하게 하므로 글러브박스보다 트렁크 서늘한 곳에 두세요."),
        ("캠핑 조명은 몇 개가 적당한가요?",
         "텐트 안 메인 조명 1개 + 테이블·분위기용 1개, 최소 2개를 권합니다. 메인은 밝기(루멘)와 배터리 지속시간 표기가 있는 제품, 보조는 충전식 소형이 실용적입니다. 태양광 충전 랜턴은 충전 속도가 느려 비상용으로만 보세요."),
    ]

    body = f"""{head(
        title="차박·캠핑·자동차 가성비 필수템 비교 — 전원·조명·차량 장비 18종 | 직구가이드",
        desc="차박 1박, 캠핑 2박, 차량 상비 세 시나리오로 나눈 캠핑·차량 필수템 18종 비교. 전원·조명·에어펌프·점프스타터를 가격과 용도로 비교했습니다.",
        canonical=url,
        up=up,
        keywords="차박 필수템, 캠핑 장비 추천, 캠핑 랜턴, 점프스타터, 에어펌프, 알리 캠핑",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="차박·캠핑·자동차 가성비 필수템 비교",
            desc="차박·캠핑·차량 상비 시나리오별 장비 18종 비교.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("차박·캠핑 필수템", "")],
        ),
    )}{nav(up, "curations", "차박·캠핑·자동차 가성비 필수템 비교")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("비교표", up + "curations/"), ("차박·캠핑 필수템", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>CAMPING &amp; CAR · 2026.12.17</span>
    <h1 class="doc-title">차박·캠핑·자동차 가성비 필수템 비교</h1>
    <p class="doc-lead">캠핑 장비는 <b>한 번에 다 사면 안 쓰는 것</b>이 생깁니다. 시나리오 3개로 나눠 <b>먼저 사야 하는 것</b>부터 정리했습니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>차박·캠핑 장비는 무게와 부피가 곧 만족도입니다. 알리에서 사면 가격은 낮지만 <b>배터리 용량·전원 규격·호환</b>을 놓치면 현장에서 못 쓰는 일이 생깁니다. 아래 표는 시나리오별 최소 구성과, 각 품목에서 확인해야 할 숫자입니다.</p>

      <h2>시나리오별 최소 구성</h2>
      {table(["시나리오", "필수 카테고리", "구성 예", "예산", "제품 번호"], scenarios)}

      <h2>전원 — 가장 먼저 정할 것</h2>
      {table(["제품", "참고가", "역할", "고를 때 기준"], rows_power, num_cols=(1,))}
      <div class="callout">
        <b>용량 계산 공식</b> — 보조배터리 표기 <code>mAh × 3.7V ÷ 1000 = Wh</code>. 60,000mAh ≈ 222Wh입니다. 국내선 기내 반입은 100Wh 이하(1인 5개), 100~160Wh는 항공사 승인 2개, 160Wh 초과는 반입 금지라, 대용량 배터리는 <b>차량 이동 전용</b>으로 쓰세요.
      </div>

      <h2>조명·손전등</h2>
      {table(["제품", "참고가", "역할", "고를 때 기준"], rows_light, num_cols=(1,))}

      <h2>수납·침구·조리</h2>
      {table(["제품", "참고가", "역할", "고를 때 기준"], rows_gear, num_cols=(1,))}

      <h2>차량 상비 장비</h2>
      {table(["제품", "참고가", "역할", "고를 때 기준"], rows_car, num_cols=(1,))}

      <h2>현장에서 실패하는 3가지</h2>
      <div class="verdict">
        <div class="verdict-item"><b>① 노즐이 안 맞는 에어펌프</b> — 매트·튜브·타이어는 노즐 규격이 다릅니다. 제품 구성에 노즐이 몇 종인지 확인하세요.</div>
        <div class="verdict-item"><b>② 배터리 용량 착각</b> — mAh만 보고 Wh를 계산하지 않으면 기내 반입·사용 시간에서 어긋납니다.</div>
        <div class="verdict-item"><b>③ 전원 규격</b> — 전기 담요·쿠커류는 12V/220V/5V가 섞여 있습니다. 차량 시거잭(12V)인지 보조배터리 USB(5V)인지 확인하세요.</div>
      </div>

      <h2>이 글에서 비교한 제품</h2>
      {pick_grid([94, 132, 259, 205, 202, 15, 242, 230, 73], up, {94: "60,000mAh — 차량 전용", 205: "시동+공기압 2역할"})}
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}c/outdoor/">아웃도어·캠핑 전체 보기</a>
      <a class="cta cta-line" href="{up}c/car/">자동차·드라이브 전체 보기</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("curations/camping-car-essentials/index.html", body)


# ---------------------------------------------------------------- 4. 20만원대 이하 미니PC TOP 5
def render_under_200k() -> None:
    up = "../../"
    url = f"{SITE}/curations/under-200k-mini-pc/"

    rows = [
        ["1", model_cell(262, up, "i3 4030U · 8GB/128GB"), "i3 4030U (2코어 4스레드)", "128GB SSD", "WiFi 5 · USB 3.0", price_cell(262), "4.6 · 2,000+", "문서·웹서핑·1080p 영상 서브 PC"],
        ["2", model_cell(46, up, "N95 · DDR4 · 128/256GB"), "N95 (4코어 4스레드)", "128·256GB (M.2 2슬롯)", "HDMI 2.0×2(4K60) · WiFi 5 · Win11 Pro", price_cell(46), "4.9 · 5,000+", "거실 TV·문서·인강, 램 교체 가능"],
        ["3", model_cell(265, up, "Ryzen 5300U~5600H · DIY"), "5300U·5475U·5600H·5625U 선택", "옵션(베어본 가능)", "DDR4 3200 · WiFi 6 · HDMI", price_cell(265), "4.8 · 477", "작업·가벼운 게임, 램·SSD 옵션 확인"],
        ["4", model_cell(268, up, "i9-10980HK / i3-6100U · 16~32GB"), "i9-10980HK 또는 i3-6100U", "512GB~2TB SSD", "WiFi 6 · BT 5.2 · Win11", price_cell(268), "4.7 · 484", "성능 위주, 30만원대"],
        ["5", model_cell(267, up, "i9-10980HK / N150 · 16~32GB"), "i9-10980HK 또는 N150", "1·2TB SSD 옵션", "WiFi 6 · BT 5.2 · Win11", price_cell(267), "4.7 · 377", "N150 저전력 또는 i9 고성능 선택"],
    ]

    faqs = [
        ("20만원대 이하 미니PC만 보고 있는데 30만원대가 왜 들어 있나요?",
         "직구가이드에 등록된 미니PC 가운데 실측가 30만원 미만 모델은 MLLSE M2(#262), GMKtec G3S(#046), GenMachine 라이젠(#265) 3종뿐입니다. TOP 5를 채우기 위해 예산을 30만원대까지 넓힌 #268·#267을 4·5위로 함께 실었고, 표에는 실측가를 그대로 적었습니다. 20만원대 이하만 원하면 1~3위를 보면 됩니다."),
        ("10만원대 MLLSE M2로 유튜브 4K를 볼 수 있나요?",
         "i3 4030U는 오래된 4세대 프로세서라 요즘 4K 스트리밍에 쓰이는 AV1 하드웨어 디코드가 없습니다. 1080p 영상·문서·웹서핑·간단한 태블릿 대용 서브 PC로는 충분하지만, 4K 시청이나 편집용으로는 부족합니다. 4K 영상이 주 용도라면 N95·N150 계열(GMKtec G3S·i9/N150)을 보세요."),
        ("이 제품들 윈도우가 포함되어 있나요?",
         "옵션에 따라 다릅니다. GMKtec G3S는 Windows 11 Pro 포함 구성이 있고, i9 10980HK·i9/N150 모델도 Windows 11 옵션을 안내합니다. GenMachine은 DIY 미니PC라 램·SSD·OS 포함 여부를 옵션에서 골라야 합니다. 결제 화면의 옵션명에서 'Win11' 또는 'No OS'를 확인하세요."),
        ("램을 나중에 늘릴 수 있나요?",
         "GMKtec G3S는 DDR4 SO-DIMM 슬롯 방식이라 램 교체·증설이 가능하고 M.2 슬롯이 2개입니다. GenMachine도 DDR4 구성이라 옵션에 따라 램·SSD를 직접 다는 DIY 모델이 있습니다. 반면 온보드(LPDDR)로 붙은 모델은 증설이 어려우니 상품 페이지에서 'SO-DIMM' 또는 'onboard' 표기를 확인하세요."),
        ("미니PC 직구에 관세가 붙나요?",
         "컴퓨터는 정보기술협정(ITA) 대상으로 관세 0%입니다. 물품가격이 미화 150달러를 넘으면 부가세 10%가 붙습니다. 20만원대 초반 모델은 150달러 안팎이라 환율에 따라 면세·과세가 갈리니 결제 전에 관부가세 계산기로 확인하세요."),
    ]

    body = f"""{head(
        title="20만원대 이하 가성비 미니PC 비교 TOP 5 — N95·N150·라이젠 스펙·실측가 | 직구가이드",
        desc="실측가 순으로 고른 미니PC 5종. MLLSE M2, GMKtec G3S, GenMachine 라이젠, i9 10980HK, i9/N150을 스펙·실측가·평점·이런 용도로 비교했습니다. 20만원대 이하 3종과 30만원대 2종을 나눠 정리.",
        canonical=url,
        up=up,
        keywords="가성비 미니PC, 20만원대 미니PC, 10만원대 미니PC, GMKtec G3S, MLLSE M2, GenMachine 미니PC, N150 미니PC, 미니PC 비교표",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="20만원대 이하 가성비 미니PC 비교 TOP 5",
            desc="실측가 순으로 고른 미니PC 5종의 스펙·실측가·평점 비교.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("20만원대 이하 가성비 미니PC", "")],
        ),
    )}{nav(up, "curations", "20만원대 이하 가성비 미니PC 비교 TOP 5")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("비교표", up + "curations/"), ("20만원대 이하 가성비 미니PC", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>MINI PC TOP 5 · 2026.12.19</span>
    <h1 class="doc-title">20만원대 이하 가성비 미니PC 비교 TOP 5</h1>
    <p class="doc-lead">실측가가 낮은 순서로 <b>등록된 미니PC 5종</b>을 모았습니다. 20만원대 이하로 등록된 3종과, 예산을 30만원대까지 넓힌 2종을 구분해 <b>스펙·실측가·평점</b>을 나란히 비교했습니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>직구가이드 '미니PC·태블릿' 카테고리는 31종이고, 이름에 '미니PC'가 들어가는 12종 가운데 <b>실측가가 낮은 5종</b>을 골랐습니다. 표의 <b>실측가</b>는 가격 확인일 2026-12-19 기준으로 알리 판매 페이지에서 확인한 원화 금액이고, <b>평점·판매</b>는 알리 집계값입니다.</p>
      <div class="callout">
        <b>먼저 알려 둘 것</b> — 실측가 <b>30만원 미만</b>으로 등록된 미니PC는 <b>#262·#046·#265 3종</b>뿐입니다. 'TOP 5'를 채우기 위해 예산을 30만원대까지 넓힌 #268·#267을 4·5위로 함께 실었습니다. 20만원대 이하만 원하면 1~3위를 보세요. 등록 제품 중 <b>N100</b> 칩 모델은 없어 N95·N150·라이젠·i3 조합을 비교했습니다.
      </div>

      <h2>실측가 순 미니PC 5종 비교</h2>
      {table(["순위", "제품 · 칩", "CPU", "저장", "연결", "실측가", "평점 · 판매", "이런 용도"], rows, num_cols=(5,))}
      <p class="table-note">스펙은 상품 페이지·제조사 공개 사양 기준이며 옵션(램·SSD)에 따라 달라집니다. 실측가는 2026-12-19 확인 기준 참고가입니다. 가격은 옵션·세일·환율에 따라 달라지니 결제 화면에서 확인하세요.</p>

      <h2>1위 MLLSE M2 — 10만원대, 서브 PC용</h2>
      <p><b>#262 MLLSE M2</b>는 인텔 i3 4030U에 8GB 램·128GB SSD를 담은 10만원대 미니PC입니다(실측가 {price_line(BY_N[262])}). 문서·웹서핑·1080p 영상 감상처럼 가벼운 용도에는 충분하지만, 오래된 4세대 프로세서라 <b>4K AV1 하드웨어 디코드가 없고</b> 무거운 작업에는 부족합니다. 알리 평점 4.6으로 1점 후기에 부팅 불가·초기 불량 지적이 있어, 받자마자 개봉 영상과 부팅·포트 테스트를 하는 것이 특히 중요합니다.</p>

      <h2>2위 GMKtec G3S — 20만원대의 기준</h2>
      <p><b>#046 GMKtec G3S</b>는 N95·DDR4 8GB·128/256GB 구성에 HDMI 2.0 2개(4K60)와 Windows 11 Pro를 포함하는 모델입니다(실측가 {price_line(BY_N[46])}). <b>DDR4 SO-DIMM 슬롯</b> 방식이라 램을 교체·증설할 수 있고 M.2 슬롯도 2개입니다. 평점 4.9·리뷰 491개·판매 5,000+로 이 표에서 후기가 가장 많습니다. EU 플러그 구성이니 돼지코를 준비하세요.</p>

      <h2>3위 GenMachine 라이젠 — 20만원대 라이젠 입문</h2>
      <p><b>#265 GenMachine 라이젠 미니PC</b>는 라이젠 5300U부터 5600H까지 골라 담을 수 있고 DDR4·WiFi 6·HDMI를 갖춘 DIY 미니PC입니다(실측가 {price_line(BY_N[265])}, 평점 4.8). <b>주의</b> — 이 가격은 램·SSD가 없는 베어본 등 낮은 옵션 기준으로 표시될 수 있습니다. 결제 화면에서 <b>램·SSD 포함 구성</b>의 최종 금액을 확인하세요.</p>

      <h2>4~5위 i9 10980HK · i9/N150 — 30만원대</h2>
      <p>예산을 30만원대까지 넓히면 <b>성능이나 저전력 선택지</b>가 생깁니다. <b>#268 i9 10980HK 게이밍 미니PC</b>(실측가 {price_line(BY_N[268])}, 평점 4.7·484)는 i9-10980HK 또는 i3-6100U에 16·32GB 램, 512GB~2TB SSD를 조합합니다. <b>#267 i9/N150 미니PC 16GB</b>(실측가 {price_line(BY_N[267])}, 평점 4.7·377)는 i9-10980HK와 N150 중 골라 담고 16·32GB 램, 1·2TB SSD까지 붙일 수 있습니다. 두 제품 모두 <b>옵션에 따라 가격 차가 크므로</b> 표의 실측가가 어느 옵션 기준인지 결제 화면에서 확인하세요.</p>

      <h2>구매 전 확인 5가지</h2>
      <ol>
        <li><b>램이 온보드인지, 슬롯인지</b> — 온보드면 업그레이드 불가. G3S·GenMachine은 DDR4 SO-DIMM 계열입니다.</li>
        <li><b>윈도우 포함 여부</b> — 옵션명의 Win11 Pro / No OS 표기 확인. 미포함이면 라이선스 비용이 추가됩니다.</li>
        <li><b>플러그·어댑터</b> — 100-240V 프리볼트인지, EU·중국 플러그면 돼지코를 준비하세요. 110V 전용이면 변압기가 필요합니다.</li>
        <li><b>전파인증 자가사용 기준</b> — 와이파이·블루투스 기기는 모델별 1대 면제 등 기준을 확인하세요.</li>
        <li><b>관부가세</b> — 컴퓨터는 관세 0%, $150을 넘으면 부가세 10%. 결제 전에 계산기로 확인하세요.</li>
      </ol>

      <h2>이 글에서 비교한 제품</h2>
      {pick_grid([46, 262, 265, 268, 267], up, {46: "N95 · 램 교체 가능 · 20만원대", 262: "10만원대 서브 PC"})}
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}c/mini-pc/">미니PC·태블릿 전체 보기</a>
      <a class="cta cta-line" href="{up}guide/mini-pc-windows-check/">미니PC 수령 후 체크 5가지</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("curations/under-200k-mini-pc/index.html", body)


# ---------------------------------------------------------------- 5. 100W 이상 GaN 충전기 TOP 5
def render_gan_chargers() -> None:
    up = "../../"
    url = f"{SITE}/curations/gan-100w-chargers/"

    rows = [
        ["1", model_cell(221, up, "UGREEN · 100W 6포트"), "100W / 65W 옵션 · 6in1 데스크톱", "6포트", "EU·US·UK 등 옵션(한국형 KR은 재고 확인)", price_cell(221), "4.9 · 3,000+", "데스크에서 노트북+폰 여러 대"],
        ["2", model_cell(66, up, "Baseus · 100W 미니 GaN"), "100W (단독 사용 시)", "휴대용 미니", "EU 화이트 1m 케이블 기본 구성 · 돼지코 필요", price_cell(66), "4.9 · 3,000+", "가방에 넣는 노트북용 충전기"],
        ["3", model_cell(146, up, "140W 디지털 디스플레이 · 6in1"), "140W · PD 3.1급", "멀티포트 · 출력 표시", "EU 플러그 옵션", price_cell(146), "4.8 · 168", "노트북 1대+폰, 출력 확인"],
        ["4", model_cell(109, up, "550W 멀티 충전 스테이션 · 7in1"), "550W 표기 · 100W 수납형 USB-C 케이블 내장", "멀티포트(케이블 내장)", "기본 US · Korean Plug 옵션 있음", price_cell(109), "4.8 · 5,000+", "데스크 전원 통합"],
        ["5", model_cell(182, up, "하기비스 380W 충전 스테이션"), "380W · PD 3.1 · 140W 듀얼", "8포트", "EU·CN·US 플러그 선택", price_cell(182), "4.9 · 250", "여러 기기 상시 충전"],
    ]

    faqs = [
        ("100W 충전기면 100W 노트북을 항상 100W로 충전할 수 있나요?",
         "아닙니다. 여러 포트를 동시에 쓰면 출력이 나뉩니다. 100W 노트북 + 25W 폰이면 합산 125W가 필요해 100W 제품에서는 노트북이 65~70W로 떨어질 수 있습니다. 노트북을 항상 풀속도로 충전해야 하면 140W 이상 멀티포트를 고르세요."),
        ("140W·240W 충전에는 케이블도 따로 있나요?",
         "네. USB-C 케이블은 허용 전류가 3A면 60W, 5A면 100W까지입니다. 140W·240W를 쓰려면 5A 이상·E-Marker가 들어간 케이블이 필요합니다. 100W 충전기에는 5A·100W 표시가 있는 케이블을 쓰세요."),
        ("한국형 플러그(KR) 옵션은 어떻게 고르나요?",
         "결제 화면의 플러그 옵션에서 KR(한국형)을 고르거나, 없으면 EU·US·CN 플러그에 돼지코를 준비합니다. 한국형 옵션은 일부 제품이 품절되거나 국가별로만 제공될 수 있으니 결제 직전에 재고를 확인하세요."),
        ("100W 이상 GaN 멀티탭이 있나요?",
         "직구가이드에 등록된 제품 중 AC 콘센트가 있는 GaN 멀티탭은 LDNIO 45W GaN 큐브 멀티탭(#017)이 유일하고, 100W 이상은 USB-C 충전기·충전 스테이션으로 비교했습니다. 콘센트와 고속충전을 함께 쓸 때는 AC 멀티탭에 100W 충전기를 꽂아 쓰는 조합을 권합니다."),
        ("요금제에 맞는 제품을 한 줄로 고르면요?",
         "노트북 1대+폰이면 100W 멀티포트(#221 유그린 100W 6포트), 이동이 많으면 미니 (#066 베이스어스 100W), 140W 노트북이면 #146 140W, 데스크 상시 통합이면 #109 550W 또는 #182 380W를 보세요."),
    ]

    body = f"""{head(
        title="100W 이상 GaN 고속충전기 비교 TOP 5 — 포트·PD 3.1·한국형 플러그 | 직구가이드",
        desc="100W 이상 GaN 고속충전기 5종을 포트 구성·PD 3.1·한국형 플러그·실측가·평점으로 비교했습니다. 유그린 100W 6포트, 베이스어스 100W, 140W 디스플레이 충전기, 550W·380W 충전 스테이션.",
        canonical=url,
        up=up,
        keywords="100W 충전기, GaN 충전기, 140W 충전기, PD 3.1 충전기, 멀티포트 충전기, 유그린 100W, 베이스어스 100W, 충전 스테이션",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="100W 이상 GaN 고속충전기·충전 스테이션 비교 TOP 5",
            desc="100W 이상 GaN 충전기 5종의 포트 구성·PD 3.1·한국형 플러그·실측가 비교.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("100W 이상 GaN 충전기", "")],
        ),
    )}{nav(up, "curations", "100W 이상 GaN 고속충전기·충전 스테이션 비교 TOP 5")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("비교표", up + "curations/"), ("100W 이상 GaN 충전기", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>GaN CHARGER TOP 5 · 2026.12.19</span>
    <h1 class="doc-title">100W 이상 GaN 고속충전기·충전 스테이션 비교 TOP 5</h1>
    <p class="doc-lead">노트북을 충전해야 하면 <b>100W 이상</b>이 기준선입니다. 실측가가 낮은 순서로 <b>GaN 멀티포트 충전기 5종</b>을 골라 <b>포트 구성·PD 3.1·한국형 플러그·실측가</b>를 비교했습니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>표의 <b>실측가</b>는 가격 확인일 2026-12-19 기준으로 알리 판매 페이지에서 확인한 원화 금액이고, <b>평점·판매</b>는 알리 집계값입니다. 같은 제품도 <b>플러그·출력(W) 옵션</b>에 따라 가격이 달라지므로 결제 화면에서 최종 금액을 확인하세요.</p>
      <div class="callout">
        <b>멀티탭은 따로 보세요</b> — AC 콘센트가 달린 GaN 멀티탭은 등록 제품 중 <b>LDNIO 45W GaN 큐브 멀티탭(#017 · 21,990원)</b>이 유일하고 45W입니다. 100W 이상은 USB-C 충전기·충전 스테이션 5종으로 비교했고, 콘센트가 필요하면 AC 멀티탭에 100W 충전기를 꽂는 조합이 확실합니다.
      </div>

      <h2>실측가 순 GaN 충전기 5종 비교</h2>
      {table(["순위", "제품 · 브랜드", "출력 · 규격", "포트", "플러그", "실측가", "평점 · 판매", "이런 분께"], rows, num_cols=(5,))}
      <p class="table-note">포트 수·출력·플러그는 상품 페이지 표기와 2026-12-18~19 확인값 기준입니다. 멀티포트는 동시 사용 시 포트별 출력이 나뉩니다.</p>

      <h2>1위 유그린 100W 6포트 — 데스크의 기본값</h2>
      <p><b>#221 유그린 100W 6포트 충전기</b>는 실측가 {price_line(BY_N[221])}, 평점 4.9에 리뷰 402개·판매 3,000+입니다. 6포트 데스크톱형으로 노트북·폰·태블릿을 한 곳에서 충전합니다. <b>주의</b> — 실측가 34,047원은 기본 선택된 <b>65W(US) 옵션</b> 기준으로 확인돼, 100W 옵션과 플러그에 따라 금액이 달라집니다. 한국형(KR) 플러그는 재고에 따라 품절될 수 있으니 결제 화면에서 확인하고, 다른 플러그라면 돼지코를 준비하세요.</p>

      <h2>2위 베이스어스 100W — 가방에 넣는 미니</h2>
      <p><b>#066 베이스어스 100W 충전기</b>는 실측가 {price_line(BY_N[66])}, 평점 4.9·판매 3,000+인 미니형 GaN 충전기입니다. 기본 구성이 EU 화이트 플러그·1m 케이블이라 돼지코가 필요합니다. 단독으로 쓰면 100W를 내지만, 다른 기기와 같이 쓰면 출력이 나뉩니다.</p>

      <h2>3위 140W 디지털 디스플레이 — PD 3.1급</h2>
      <p><b>#146 140W 디지털 디스플레이 충전기</b>는 실측가 {price_line(BY_N[146])}, 평점 4.8인 6in1 멀티포트 충전기입니다. 화면에 출력이 표시되고 140W PD 3.1급을 지원합니다. 140W 충전에는 <b>5A·E-Marker 케이블</b>이 필요하니, 케이블 허용 전류를 먼저 확인하세요.</p>

      <h2>4위 550W 멀티 충전 스테이션 — 데스크 전원 통합</h2>
      <p><b>#109 550W 멀티 충전 스테이션</b>은 실측가 {price_line(BY_N[109])}, 평점 4.8·리뷰 935개·판매 5,000+입니다. 100W 수납형 USB-C 케이블을 내장한 7in1 스테이션으로, 데스크 위 기기 여러 대를 한 번에 물리는 용도입니다. <b>Korean Plug 옵션</b>이 있어 결제 화면에서 선택할 수 있습니다(기본 US).</p>

      <h2>5위 하기비스 380W 충전 스테이션 — PD 3.1 듀얼 140W</h2>
      <p><b>#182 하기비스 380W 충전 스테이션</b>은 실측가 {price_line(BY_N[182])}, 평점 4.9·판매 250으로 총출력 380W, PD 3.1 규격에 8포트·140W 듀얼 출력을 표기합니다. 여러 노트북을 상시 충전할 때 보세요. EU·CN·US 플러그를 선택할 수 있습니다.</p>

      <h2>더 큰 출력·더 많은 포트 — 함께 보면 좋은 제품</h2>
      <p>표 밖에서도 출력과 가격에 따라 선택지가 있습니다. <b>#251 1200W 12포트 충전 스테이션</b>(실측가 {price_line(BY_N[251])}, 평점 4.6·1,000+)은 PD 3.1·140W·100W PPS를 표기하지만 평점이 상대적으로 낮고 배송비가 별도입니다. <b>#64 어썸테크 멀티포트 충전기</b>({price_line(BY_N[64])}, 평점 5.0)는 260W·릴 케이블 4개 내장, <b>#224 베이스어스 100W 충전기</b>({price_line(BY_N[224])}, 평점 4.9·5,000+)는 6만원대 상위 구성, <b>#69 GaN 6in1 105W 무선 충전 스탠드</b>({price_line(BY_N[69])}, 평점 4.9)는 105W GaN에 15W 무선 충전을 더한 스탠드형입니다.</p>
      {pick_grid([221, 66, 146, 109, 182], up, {221: "100W 6포트 · 데스크 기본", 182: "380W · PD 3.1"})}

      <h2>구매 전 확인 6가지</h2>
      <ol>
        <li><b>합산 출력</b> — 표의 W는 보통 최대 출력입니다. 기기를 여러 대 꽂으면 포트별 출력이 나뉩니다.</li>
        <li><b>PD 3.1과 케이블</b> — 140W·240W는 5A·E-Marker 케이블이 필요하고, 3A 케이블은 60W로 제한됩니다.</li>
        <li><b>한국형 플러그(KR)</b> — 결제 화면에서 KR 옵션을 고르거나 돼지코를 준비합니다. 접지형은 3핀 모양을 확인하세요.</li>
        <li><b>입력 전압</b> — 100-240V 프리볼트인지 확인합니다. 110V 전용이면 변압기가 필요합니다.</li>
        <li><b>KC 인증·과충전 보호 표기</b> — 직구 제품에는 KC 마크가 없는 경우가 많으니 보호 회로 표기를 확인하세요.</li>
        <li><b>관부가세</b> — 충전기·전원 기기는 관세 8%, $150을 넘으면 부가세 10%. 계산기로 확인하세요.</li>
      </ol>
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}c/power/">충전·전원 전체 보기</a>
      <a class="cta cta-line" href="{up}magazine/gan-charger-pd31-guide/">GaN·PD 3.1 고르는 법</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("curations/gan-100w-chargers/index.html", body)



def rate_cell(n: int) -> str:
    """알리 실측 평점·판매량 표기 — products.json 값만 쓴다."""
    p = BY_N[n]
    bits = []
    if p.get("rating"):
        bits.append(f"★{float(p['rating']):.1f}")
    if p.get("orders"):
        bits.append(f"{esc(p['orders'])} 판매")
    return " · ".join(bits) if bits else "—"


# ---------------------------------------------------------------- 6. 레트로 휴대용 게임기 비교
def render_retro_handheld() -> None:
    up = "../../"
    url = f"{SITE}/curations/retro-handheld-compare/"

    rows = [
        ["1", model_cell(89, up, "레트로이드 · 안드로이드"), "5.5인치 AMOLED · 1920×1080 · 120Hz", "고성능 안드로이드 · 대화면 AMOLED", price_cell(89), rate_cell(89), "에뮬레이터·안드로이드 게임까지 폭넓게"],
        ["2", model_cell(136, up, "앤버닉 · 듀얼 스크린"), "4.3인치 IPS ×2 · 1024×768", "폴더형 · 터치·스타일러스 · 리눅스", price_cell(136), rate_cell(136), "닌텐도 DS 계열·터치 게임"],
        ["3", model_cell(124, up, "앤버닉 · 폴더형"), "3.4인치 IPS · 720×480", "클램셸(폴더형) · 스틱 없는 버튼형", price_cell(124), rate_cell(124), "GBA·레트로 입문, 가방 속 휴대"],
        ["4", model_cell(103, up, "아야네오(KONKR) · GBA 스타일"), "3.5인치 LCD · 960×640 (3:2)", "GBA 스타일 바디 · 안드로이드", price_cell(103), rate_cell(103), "GBA 감성 + 가벼운 안드로이드 게임"],
    ]

    faqs = [
        ("레트로이드 포켓 6은 어떤 게임까지 되나요?",
         "레트로이드 포켓 6은 제조사 공개 사양 기준 스냅드래곤 8 Gen 2와 5.5인치 120Hz AMOLED를 쓴 안드로이드 게임기입니다. 레트로 에뮬레이터와 안드로이드 게임을 폭넓게 다루지만, 에뮬레이터별 호환성과 실제 프레임은 게임마다 다르므로 구매 전 후기·영상에서 구동 확인을 하세요."),
        ("앤버닉 RG SP와 RG DS Plus는 무엇이 다른가요?",
         "둘 다 앤버닉의 폴더형 게임기이지만 화면 구성이 다릅니다. RG SP는 3.4인치 IPS 단일 화면(720×480)에 스틱 없는 GBA 스타일이고, RG DS Plus는 4.3인치 IPS 듀얼 스크린(1024×768 ×2)에 아래 화면 터치·스타일러스 입력을 지원합니다. 닌텐도 DS처럼 두 화면을 쓰는 게임이 목적이면 RG DS Plus, 가볍게 들고 다니며 한 화면으로 즐기려면 RG SP가 맞습니다."),
        ("아야네오 포켓 어드밴스는 어떤 기기인가요?",
         "아야네오의 보급 라인(KONKR) 포켓 어드밴스로, 제조사 공개 사양 기준 3.5인치 3:2 LCD(960×640)에 GBA 스타일 바디를 쓴 안드로이드 게임기입니다. GBA 해상도(240×160)를 4배 정수배로 키워 보여 주도록 설계돼 GBA 게임이 또렷합니다. 다만 직구가이드 알리 판매처의 판매량·리뷰가 아직 적어(구매자 집계 확인 필요) 초기 불량 후기를 꼭 확인하세요."),
        ("휴대용 게임기 직구에 세금이 붙나요?",
         "와이파이·블루투스가 있는 휴대용 게임기는 전파법상 적합성평가(KC 인증) 대상이지만, 개인이 사용할 목적으로 반입하는 기자재는 모델별 1대까지 면제되고 반입일부터 1년 안에 되팔면 안 됩니다. 자가사용 전자기기는 목록통관 배제 품목이라 미국발이어도 면세 기준이 $150이고, 넘으면 IT 기기 관세 0%에 부가세 10%가 붙습니다. 결제 전에 관부가세 계산기로 예상 세액을 확인하세요."),
        ("미유(Miyoo) 같은 다른 레트로 게임기는 없나요?",
         "직구가이드에 등록된 휴대용 게임기는 위 4종(레트로이드 포켓 6, 앤버닉 RG DS Plus, 앤버닉 RG SP, 아야네오 포켓 어드밴스)뿐입니다. 등록되지 않은 모델은 가격·사양을 확인할 수 없어 표에 넣지 않았습니다. 새 모델이 등록되면 이 표에 함께 추가됩니다."),
    ]

    body = f"""{head(
        title="레트로 휴대용 게임기 비교 — 레트로이드 포켓 6 · 앤버닉 · 아야네오 | 직구가이드",
        desc="직구가이드에 등록된 휴대용 게임기 4종을 화면 크기·성격·실측가·알리 평점으로 비교했습니다. 레트로이드 포켓 6(5.5인치 AMOLED), 앤버닉 RG DS Plus(4.3인치 듀얼 스크린), 앤버닉 RG SP(3.4인치 폴더형), 아야네오 포켓 어드밴스(3.5인치 GBA 스타일).",
        canonical=url,
        up=up,
        keywords="레트로 게임기 추천, 레트로이드 포켓 6, 앤버닉 RG SP, 앤버닉 RG DS Plus, 아야네오 포켓 어드밴스, 휴대용 게임기 비교, 직구 게임기",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="레트로 휴대용 게임기 비교 — 레트로이드 포켓 6 vs 앤버닉 vs 아야네오",
            desc="등록된 휴대용 게임기 4종의 화면 크기·성격·실측가 비교.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("레트로 휴대용 게임기 비교", "")],
        ),
    )}{nav(up, "curations", "레트로 휴대용 게임기 비교")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("비교표", up + "curations/"), ("레트로 휴대용 게임기 비교", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>RETRO HANDHELD · 2026.12.22</span>
    <h1 class="doc-title">레트로 휴대용 게임기 비교</h1>
    <p class="doc-lead">레트로 게임기는 <b>화면 크기와 생김새</b>가 용도를 가릅니다. 직구가이드에 등록된 <b>휴대용 게임기 4종</b>을 화면·성격·실측가·알리 평점으로 나란히 비교했습니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>표의 <b>실측가·평점·판매</b>는 알리익스프레스 판매 페이지에서 확인한 값이고, <b>화면 사양</b>은 각 제조사(레트로이드·앤버닉·아야네오) 공개 사양을 2026-12-22에 확인한 값입니다. 알리 판매 페이지의 옵션·리비전에 따라 달라질 수 있으니 결제 화면에서 한 번 더 확인하세요.</p>

      <h2>휴대용 게임기 4종 한눈 비교</h2>
      {table(["순위", "제품 · 브랜드", "화면", "성격 · 조작부", "실측가", "평점 · 판매", "이런 분께"], rows, num_cols=(4,))}
      <p class="table-note">화면 사양은 제조사 공개 사양 기준(2026-12-22 확인), 실측가는 알리 판매 페이지 확인 기준입니다. 판매·평점은 알리 집계값입니다.</p>

      <div class="callout">
        <b>미리 알려 드릴 것</b> — 직구가이드에 등록된 휴대용 게임기는 이 <b>4종뿐</b>입니다. 미유(Miyoo) 등 다른 모델은 가격·사양을 확인할 수 없어 표에 넣지 않았습니다.
      </div>

      <h2>1위 레트로이드 포켓 6 — 5.5인치 AMOLED 대화면</h2>
      <p><b>#089 레트로이드 포켓 6 게임기</b>는 레트로이드의 안드로이드 휴대용 게임기입니다(실측가 {price_line(BY_N[89])}, {rate_cell(89)}). 제조사 공개 사양 기준 <b>5.5인치 AMOLED 1920×1080 · 120Hz</b> 화면에 스냅드래곤 8 Gen 2를 씁니다. 네 종류 중 <b>화면이 가장 크고 선명</b>하며, 에뮬레이터뿐 아니라 안드로이드 게임·앱도 그대로 돌립니다. 대신 가격이 네 종류 중 가장 높고, 고성능 칩 특성상 발열·배터리 지속시간 후기를 확인하는 것이 좋습니다.</p>
      <p><b>이런 분께</b> — 한 대로 여러 기종의 에뮬레이터와 안드로이드 게임까지 즐기고 싶은 분. <b>이런 분께는 아쉽습니다</b> — 가볍게 들고 다니는 입문용만 필요하거나, 10만원 안팎 예산으로 시작하려는 분.</p>

      <h2>2위 앤버닉 RG DS Plus — 4.3인치 듀얼 스크린</h2>
      <p><b>#136 앤버닉 RG DS Plus 게임기</b>는 <b>4.3인치 IPS 화면 두 개(1024×768)</b>를 접이식 본체에 담은 리눅스 게임기입니다(실측가 {price_line(BY_N[136])}, {rate_cell(136)}). 아래 화면은 터치·스타일러스 입력을 지원해 닌텐도 DS처럼 두 화면을 함께 쓰는 게임에 맞습니다. 화면 한 장은 위아래로 나뉘어 쓰는 구조라, 세로 화면이 큰 최신 게임보다 <b>DS 계열·터치 게임</b>에 강합니다.</p>
      <p><b>이런 분께</b> — 닌텐도 DS 추억을 그대로 되살리고 싶은 분, 스타일러스 터치 게임을 좋아하는 분. <b>이런 분께는 아쉽습니다</b> — 고사양 에뮬(PS2·스위치 등)이나 큰 단일 화면을 원하는 분.</p>

      <h2>3위 앤버닉 RG SP — 3.4인치 폴더형 가성비</h2>
      <p><b>#124 앤버닉 RG SP 게임기</b>는 3.4인치 IPS(720×480) 화면에 GBA 스타일 폴더형(클램셸) 본체를 쓴 입문기입니다(실측가 {price_line(BY_N[124])}, {rate_cell(124)}). 접으면 작아져 가방에 넣기 좋고, 아날로그 스틱 없이 십자키·버튼으로 조작하는 원형 레트로 컨트롤러를 그대로 살렸습니다. GBA(240×160)를 3배 정수배(720×480)로 또렷하게 보여 줍니다.</p>
      <p><b>이런 분께</b> — GBA·레트로 게임을 가볍게 즐기려는 입문자, 10만원 안팎 예산. <b>이런 분께는 아쉽습니다</b> — 아날로그 스틱·3D 게임(PS1·N64 등)이 중심이거나 큰 화면을 원하는 분.</p>

      <h2>4위 아야네오 포켓 어드밴스 — 3.5인치 GBA 스타일</h2>
      <p><b>#103 아야네오 포켓 어드밴스 게임기</b>는 아야네오의 보급 라인(KONKR)이 만든 GBA 스타일 안드로이드 게임기입니다(실측가 {price_line(BY_N[103])}, {rate_cell(103)}). 제조사 공개 사양 기준 <b>3.5인치 3:2 LCD(960×640)</b>로 GBA 해상도를 4배 정수배로 키워 보여 주고, 안드로이드 기반이라 에뮬레이터 외 안드로이드 앱도 쓸 수 있습니다. 다만 알리 판매처의 <b>구매자 후기가 아직 적으니</b>(판매 6건·리뷰 1건) 초기 불량 여부를 꼭 확인하고 사세요.</p>
      <p><b>이런 분께</b> — GBA 감성의 작은 본체에 안드로이드 편의성까지 원하는 분. <b>이런 분께는 아쉽습니다</b> — 후기가 검증된 제품만 사고 싶은 분, 큰 화면을 원하는 분.</p>

      <h2>구매 전 확인 5가지</h2>
      <ol>
        <li><b>화면 크기와 비율</b> — GBA(3:2) 게임을 정수배로 또렷하게 보려면 720×480(RG SP)이나 960×640(포켓 어드밴스)이 유리합니다. 큰 화면·고해상도가 목적이면 포켓 6의 5.5인치 AMOLED를 보세요.</li>
        <li><b>무슨 게임을 할지 먼저 정합니다</b> — DS 계열은 듀얼 스크린(RG DS Plus), GBA·레트로는 폴더형 소형(RG SP·포켓 어드밴스), 안드로이드 게임까지는 포켓 6이 맞습니다.</li>
        <li><b>전파인증(KC) 1인 1대 면제와 1년 재판매 금지</b> — 와이파이·블루투스 게임기는 모델별 1대까지 면제되고, 반입일부터 1년 안에 되팔면 안 됩니다.</li>
        <li><b>관부가세</b> — 자가사용 전자기기는 목록통관 배제 품목이라 미국발이어도 면세 기준이 $150입니다. 넘으면 IT 기기 관세 0%·부가세 10%가 붙으니 <a href="{up}calculator/">관부가세 계산기</a>로 확인하세요.</li>
        <li><b>초기 불량·A/S</b> — 국내 A/S는 사실상 어렵습니다. 받자마자 개봉 영상과 화면·버튼·충전 테스트를 하고, 문제가 있으면 15일 안에 반품·환불을 신청하세요.</li>
      </ol>

      <h2>이 글에서 비교한 제품</h2>
      {pick_grid([89, 136, 124, 103], up, {89: "5.5인치 AMOLED · 4종 중 최고 사양", 136: "4.3인치 듀얼 스크린 · DS 감성"})}
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}c/mini-pc/">미니PC·태블릿 전체 보기</a>
      <a class="cta cta-line" href="{up}magazine/mini-pc-n100-n150-ryzen/">N100 vs N150 vs 라이젠 칩 비교</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("curations/retro-handheld-compare/index.html", body)


# ---------------------------------------------------------------- 7. 미니PC CPU별 비교
def render_minipc_cpu() -> None:
    up = "../../"
    url = f"{SITE}/curations/minipc-cpu-compare/"

    chips = [
        ["<b>인텔 N95</b>", "4 / 4", "UHD 16EU · 15W · AV1 디코드", model_cell(46, up, "GMKtec G3S"), "사무·유튜브 4K·거실 TV"],
        ["<b>인텔 N150</b>", "4 / 4", "UHD 24EU · 6W · N100 리프레시", model_cell(267, up, "i9/N150 미니PC · N150 옵션"), "저전력 사무·상시 부팅"],
        ["<b>인텔 N100</b>", "4 / 4", "UHD 24EU · 6W", "등록 제품 없음", "사무·NAS (참고)"],
        ["<b>펜티엄 골드 7505</b>", "2 / 4", "UHD 48EU · 15W · AV1 미지원", model_cell(47, up, "GMKtec G3 Ultra"), "다중 모니터 사무·인강"],
        ["<b>라이젠 5 7430U</b>", "6 / 12", "Zen 3 · Radeon Vega 7 · 15W", model_cell(263, up, "FIREBAT R3"), "사무·가벼운 게임"],
        ["<b>라이젠 5 6600H</b>", "6 / 12", "Zen 3+ · Radeon 660M · 45W", model_cell(48, up, "GMKtec M10") + " / " + model_cell(266, up, "CHUWI UBox"), "멀티태스킹·가벼운 게임"],
        ["<b>라이젠 7 H255</b>", "8 / 16", "Zen 4 · Radeon 780M · 45W", model_cell(50, up, "FIREBAT F1") + " / " + model_cell(49, up, "GMKtec K12"), "게임·편집"],
        ["<b>라이젠 5 5600H 외</b>", "옵션별 상이", "GenMachine: 5300U·5475U·5600H·5625U 선택", model_cell(265, up, "GenMachine 라이젠"), "DIY 베어본"],
        ["<b>인텔 i9-10980HK</b>", "8 / 16", "10세대 · 45W · UHD", model_cell(268, up, "i9 10980HK 게이밍 미니PC") + " / " + model_cell(267, up, "i9/N150 옵션"), "고성능 구세대 코어"],
        ["<b>인텔 i3-4030U</b>", "2 / 4", "구세대 저전력 · 15W", model_cell(262, up, "MLLSE M2"), "최저가 서브 PC"],
    ]

    rows = [
        [model_cell(46, up, "N95 · DDR4 8/16GB · 128/256GB"), "인텔 N95", "DDR4 SO-DIMM · M.2 2슬롯", price_cell(46), rate_cell(46), "사무·영상 감상, 램 교체 가능"],
        [model_cell(267, up, "i9-10980HK 또는 N150 · 16/32GB"), "i9-10980HK / N150", "16·32GB · 1·2TB SSD 옵션", price_cell(267), rate_cell(267), "저전력 N150 또는 고성능 i9 선택"],
        [model_cell(47, up, "펜티엄 7505 · LPDDR4 16GB 온보드 · 512GB"), "펜티엄 골드 7505", "LPDDR4 16GB 온보드(증설 불가)", price_cell(47), rate_cell(47), "다중 모니터 사무·인강"],
        [model_cell(262, up, "i3-4030U · 8GB · 128GB SSD · Win10"), "인텔 i3-4030U", "8GB · 128GB SSD · WiFi 5", price_cell(262), rate_cell(262), "10만원대 서브 PC(4K AV1 미지원)"],
        [model_cell(265, up, "5300U~5600H 선택 · DDR4 · WiFi 6"), "라이젠 5300U~5600H", "옵션(기본 베어본, NO RAM NO ROM)", price_cell(265), rate_cell(265), "DIY 조립·예산 맞춤"],
        [model_cell(263, up, "7430U · 16GB · 512GB · WiFi 6"), "라이젠 5 7430U", "16GB · 512GB SSD", price_cell(263), rate_cell(263), "사무·가벼운 게임 완본체"],
        [model_cell(266, up, "6600H · 16GB · 512GB"), "라이젠 5 6600H", "16GB · 512GB SSD", price_cell(266), rate_cell(266), "4K 디코딩·멀티태스킹"],
        [model_cell(48, up, "6600H · LPDDR5 24GB · SSD 없는 베어본 기본"), "라이젠 5 6600H", "LPDDR5 24GB · SSD 옵션", price_cell(48), rate_cell(48), "메모리 24GB, SSD 옵션 확인"],
        [model_cell(50, up, "H255 · LPDDR5 16GB · 512GB SSD"), "라이젠 7 H255", "LPDDR5 16GB 온보드 · 512GB", price_cell(50), rate_cell(50), "게임·작업 완본체"],
        [model_cell(49, up, "H255 · 베어본(NO RAM/SSD/OS)"), "라이젠 7 H255", "베어본(램·SSD·OS 옵션)", price_cell(49), rate_cell(49), "게임·편집, 부품 별도 구매"],
        [model_cell(268, up, "i9-10980HK · 16/32GB · 512GB~2TB"), "인텔 i9-10980HK", "16·32GB · 512GB~2TB SSD", price_cell(268), rate_cell(268), "윈도우11 게이밍·고성능"],
    ]

    faqs = [
        ("N95·N100·N150은 무슨 차이인가요?",
         "셋 다 인텔 Alder Lake-N 계열의 저전력(6~15W) 쿼드코어입니다. N95는 4코어 4스레드·UHD 16EU·15W, N100은 UHD 24EU·6W, N150은 N100의 리프레시로 최대 클럭이 3.4GHz에서 3.6GHz로 올라갔습니다. 셋 다 AV1 하드웨어 디코드를 지원해 유튜브 4K 재생이 되고, 사무·영상 감상용으로 충분합니다. 직구가이드에 등록된 미니PC 중 N95는 #046 GMKtec G3S, N150은 #267 i9/N150 미니PC의 N150 옵션이고, N100 모델은 등록돼 있지 않습니다."),
        ("라이젠 미니PC는 어떤 걸 사야 하나요?",
         "사무·가벼운 게임 완본체는 라이젠 5 7430U(6코어 12스레드·15W)의 #263 FIREBAT R3(16GB·512GB)가 가성비가 좋습니다. 게임·편집까지 폭을 넓히려면 라이젠 7 H255(8코어 16스레드·Radeon 780M·45W)의 #050 FIREBAT F1(16GB·512GB 완본체)이나 #049 GMKtec K12(베어본)를 보세요. #048 GMKtec M10은 라이젠 5 6600H·LPDDR5 24GB지만 기본 선택이 SSD 없는 베어본이라 저장장치를 따로 골라야 합니다."),
        ("GMKtec G3 Ultra(#047)와 G3S(#046)는 무엇이 다른가요?",
         "G3S(#046)는 인텔 N95·DDR4 8/16GB·128/256GB 모델로 램을 직접 교체할 수 있고 실측가 24만원대(★4.9·5,000+ 판매)입니다. G3 Ultra(#047)는 펜티엄 골드 7505·LPDDR4 16GB 온보드·512GB로 코어는 2개 4스레드지만 내장 그래픽이 48EU라 다중 모니터 사무용에 맞고, 실측가 45만원대(★4.3·103 판매)입니다. AV1 하드웨어 디코드가 없어 4K 유튜브가 중심이면 N95·N150 계열이 낫습니다."),
        ("미니PC를 살 때 가장 먼저 확인할 것은 무엇인가요?",
         "① 램이 온보드(납땜)인지 SO-DIMM 슬롯인지 ② 램·SSD·윈도우가 포함된 완본체인지 베어본인지 ③ 어댑터 입력 전압(100-240V)과 플러그 규격 ④ 전파인증 1대 면제(반입일부터 1년 재판매 금지) ⑤ $150 초과 시 부가세 10%입니다. 특히 베어본(예: #049 K12, #048 M10 기본 옵션, #265 GenMachine 기본 옵션)은 램·SSD를 따로 사야 해서 표시가와 실제 결제가가 달라집니다."),
        ("미니PC 직구에 관세가 붙나요?",
         "컴퓨터(미니PC)는 정보기술협정(ITA) 대상으로 관세 0%입니다. 다만 물품가격이 $150을 넘으면 부가세 10%가 붙습니다. 자가사용 전자기기는 목록통관 배제 품목이라 미국발이어도 면세 기준이 $150이므로, 20만원대 후반 관리부터는 부가세를 포함해 예산을 잡아야 합니다. 결제 전에 관부가세 계산기로 확인하세요."),
    ]

    body = f"""{head(
        title="미니PC CPU별 비교 — 인텔 N95·N150·펜티엄 vs 라이젠·i9 | 직구가이드",
        desc="직구가이드에 등록된 미니PC 11종을 CPU 계열별로 비교했습니다. N95·N150·펜티엄 7505, 라이젠 7430U·6600H·H255, i9-10980HK, i3-4030U의 코어·용도·실측가·구매 체크포인트를 정리.",
        canonical=url,
        up=up,
        keywords="미니PC CPU 비교, N95 N150 차이, 펜티엄 7505 미니PC, 라이젠 미니PC, 7430U 6600H H255, i9-10980HK 미니PC, GMKtec G3S, FIREBAT F1, 미니PC 추천",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="미니PC CPU별 비교 — 인텔 N95·N150·펜티엄 vs 라이젠·i9",
            desc="등록된 미니PC 11종을 CPU 계열·실측가·용도로 비교.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("미니PC CPU별 비교", "")],
        ),
    )}{nav(up, "curations", "미니PC CPU별 비교")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("비교표", up + "curations/"), ("미니PC CPU별 비교", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>MINI PC BY CPU · 2026.12.22</span>
    <h1 class="doc-title">미니PC CPU별 비교</h1>
    <p class="doc-lead">미니PC는 <b>칩 계열</b>이 용도와 전력·발열을 가릅니다. 직구가이드에 등록된 미니PC <b>11종</b>을 CPU 계열로 묶어 코어 수·실측가·메모리·용도로 비교했습니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>표의 <b>실측가</b>는 각 제품 가격 확인일(2026-12-20~22)에 알리 판매 페이지에서 확인한 원화 금액이고, <b>평점·판매</b>는 알리 집계값입니다. 코어·스레드·TDP는 인텔·AMD 공개 사양을 기준으로 했습니다. 완제품 미니PC는 제조사 성능 모드에 따라 실제 전력·소음이 달라지고, 베어본은 옵션에 따라 결제가가 크게 변합니다.</p>

      <h2>CPU 계열 한눈 비교</h2>
      {table(["CPU 계열", "코어 / 스레드", "공개 사양 포인트", "등록 제품", "이런 용도"], chips)}
      <p class="table-note">코어·스레드·TDP·내장 그래픽은 인텔·AMD 공개 사양 기준입니다. 등록 제품이 없는 CPU는 참고용으로만 적었습니다.</p>

      <h2>등록된 미니PC 11종 — CPU·메모리·실측가</h2>
      {table(["제품 · 구성", "CPU", "메모리 · 저장", "실측가", "평점 · 판매", "이런 용도"], rows, num_cols=(3,))}
      <p class="table-note">구성은 알리 판매 페이지 옵션·제품 데이터 기준이며, 옵션(램·SSD)에 따라 가격이 달라집니다. 실측가는 제품별 가격 확인일 기준 참고가입니다.</p>

      <div class="callout">
        <b>먼저 알려 드릴 것</b> — <b>N100</b> 칩을 쓴 모델은 직구가이드에 등록돼 있지 않습니다. 저전력 인텔은 <b>#046 GMKtec G3S(N95)</b>와 <b>#267 i9/N150 미니PC 16GB(N150 옵션)</b>가 해당합니다.
      </div>

      <h2>1. 인텔 N95·N150 — 사무·영상 감상의 기본값</h2>
      <p>N95(#046 GMKtec G3S)는 4코어 4스레드·DDR4 SO-DIMM·M.2 슬롯 2개·HDMI 2.0 2개(4K60) 구성으로, 웹서핑·문서·유튜브 4K 감상에 충분합니다(실측가 {price_line(BY_N[46])}, {rate_cell(46)}). 램을 직접 교체할 수 있어 8GB 구성으로 사서 16GB로 올리는 방법이 실용적입니다. N150은 같은 계열 리프레시로, <b>#267 i9/N150 미니PC 16GB</b>에서 N150 옵션을 고르면 16·32GB 램과 1·2TB SSD를 붙일 수 있습니다(표시가 {price_line(BY_N[267])}은 옵션에 따라 달라집니다).</p>

      <h2>2. 펜티엄 골드 7505 — 코어는 적고 화면은 강함</h2>
      <p><b>#047 GMKtec G3 Ultra 미니PC</b>(실측가 {price_line(BY_N[47])}, {rate_cell(47)})는 2코어 4스레드·LPDDR4 16GB 온보드·512GB 구성입니다. 코어 수는 N95보다 적지만 내장 그래픽이 48EU라 다중 모니터 사무·인강에 안정적입니다. 단 <b>AV1 하드웨어 디코드가 없어</b> 4K 유튜브 AV1 영상이 중심이면 N95·N150 계열이 낫고, LPDDR4가 온보드(납땜)라 램 증설이 안 됩니다.</p>

      <h2>3. AMD 라이젠 5 7430U — 완본체 가성비</h2>
      <p><b>#263 FIREBAT R3 미니PC</b>(실측가 {price_line(BY_N[263])}, {rate_cell(263)})는 라이젠 5 7430U(6코어 12스레드·Zen 3·Radeon Vega 7·15W)에 16GB 램·512GB SSD·WiFi 6를 갖춘 완본체입니다. 램·SSD를 따로 사지 않아도 바로 쓸 수 있어 사무·웹서핑·가벼운 게임을 시작하는 분께 무난합니다.</p>

      <h2>4. 라이젠 5 6600H — 24GB 메모리와 16GB 완본체</h2>
      <p>6600H(6코어 12스레드·Zen 3+·Radeon 660M·45W)는 <b>#048 GMKtec M10</b>과 <b>#266 CHUWI UBox</b>가 씁니다. M10은 LPDDR5 24GB를 얹었지만 <b>기본 옵션이 SSD 없는 베어본</b>이고 실측가 {price_line(BY_N[48])}({rate_cell(48)}), UBox는 16GB·512GB 완본체로 실측가 {price_line(BY_N[266])}({rate_cell(266)})입니다. 램 용량이 중요하면 M10, 바로 쓸 완본체가 편하면 UBox를 보세요.</p>

      <h2>5. 라이젠 7 H255 — 게임·편집</h2>
      <p>H255(8코어 16스레드·Zen 4·Radeon 780M·45W)는 이 표에서 가장 강한 내장 그래픽입니다. <b>#050 FIREBAT F1</b>은 LPDDR5 16GB·512GB SSD 완본체로 실측가 {price_line(BY_N[50])}({rate_cell(50)})이고, <b>#049 GMKtec K12</b>는 실측가 {price_line(BY_N[49])}({rate_cell(49)})로 <b>베어본(NO RAM/SSD/OS)</b>입니다. 완본체로 바로 쓰려면 F1, 램·SSD를 직접 고르려면 K12가 맞습니다. H 계열은 발열이 커서 성능 모드 팬 소음 후기를 확인하세요.</p>

      <h2>6. 인텔 i9-10980HK · i3-4030U — 고성능 구세대와 최저가</h2>
      <p><b>#268 i9 10980HK 게이밍 미니PC</b>(실측가 {price_line(BY_N[268])}, {rate_cell(268)})와 <b>#267 i9/N150 미니PC 16GB</b>는 i9-10980HK(8코어 16스레드·45W) 옵션을 고를 수 있습니다. 최신 라이젠 H255보다 코어가 많지만 구세대(10세대) 칩이라 발열·전력은 큽니다. <b>#262 MLLSE M2</b>(실측가 {price_line(BY_N[262])}, {rate_cell(262)})는 i3-4030U·8GB·128GB SSD의 10만원대 서브 PC로, 4K AV1 하드웨어 디코드가 없고 1점 후기에 초기 불량·부팅 불가 지적이 있어 받자마자 부팅·포트 테스트를 해야 합니다.</p>

      <h2>7. GenMachine 라이젠 — DIY 베어본</h2>
      <p><b>#265 GenMachine 라이젠 미니PC</b>(표시가 {price_line(BY_N[265])}, {rate_cell(265)})는 라이젠 5300U·5475U·5600H·5625U 중 골라 담고 DDR4·WiFi 6·HDMI를 갖춘 DIY 미니PC입니다. 표시가는 <b>램·SSD 없는 베어본(5600H) 기준</b>일 수 있으니, 결제 화면에서 램·SSD 포함 구성의 최종 금액을 확인하세요. 팬 소음 지적 후기가 있는 대신 램·SSD를 직접 장착한 후기가 많습니다.</p>

      <h2>구매 전 체크포인트 5가지</h2>
      <ol>
        <li><b>램이 온보드인지 SO-DIMM인지</b> — G3S·GenMachine은 DDR4 SO-DIMM 계열이지만, G3 Ultra·M10·FIREBAT F1 등은 LPDDR 온보드라 증설이 안 됩니다.</li>
        <li><b>완본체인지 베어본인지</b> — #049 K12, #048 M10 기본 옵션, #265 GenMachine 기본 옵션은 램·SSD가 빠진 베어본입니다. SSD·램·OS를 따로 사면 표시가보다 총액이 올라갑니다.</li>
        <li><b>윈도우 포함 여부</b> — 옵션명의 Win11 Pro / No OS 표기를 확인하세요. 미포함이면 라이선스 비용이 추가됩니다.</li>
        <li><b>플러그·전압·전파인증</b> — 100-240V 프리볼트인지, EU·중국 플러그면 돼지코가 필요합니다. 와이파이·블루투스 기기는 모델별 1대까지 KC 면제이고 반입일부터 1년 안에 되팔면 안 됩니다.</li>
        <li><b>관부가세</b> — 컴퓨터는 관세 0%, $150을 넘으면 부가세 10%. <a href="{up}calculator/">관부가세 계산기</a>로 결제 전에 확인하세요.</li>
      </ol>

      <h2>이 글에서 비교한 제품</h2>
      {pick_grid([46, 263, 50, 47, 267, 262], up, {46: "N95 · 24만원대 · 램 교체 가능", 50: "H255 완본체 · 65만원대", 263: "7430U 완본체 · 52만원대"})}
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}c/mini-pc/">미니PC·태블릿 전체 보기</a>
      <a class="cta cta-line" href="{up}magazine/mini-pc-n100-n150-ryzen/">N100 vs N150 vs 라이젠 칩 비교</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("curations/minipc-cpu-compare/index.html", body)


# ---------------------------------------------------------------- 8. 국내 인기 직구 소액템 16종
def render_danawa_hot_picks() -> None:
    up = "../../"
    url = f"{SITE}/curations/danawa-hot-picks/"

    rows = [
        ["AI 안경", model_cell(403, up, "오디오형 · 카메라 없음"), "통화·음악·AI 번역을 소리로만", price_cell(403), rate_cell(403), "1만 원 이하 입문"],
        ["AI 안경", model_cell(404, up, "GUHUAVMI M08T · 800만 화소"), "160개+ 언어 표기(규격란 17개)·ChatGPT 4.0", price_cell(404), rate_cell(404), "5만 원대 카메라형"],
        ["AI 안경", model_cell(405, up, "GUHUAVMI M02S · 4K 표기"), "규격란 1080p 30fps·언어 18개·IP65", price_cell(405), rate_cell(405), "6만 원대 카메라형"],
        ["오디오", model_cell(406, up, "오픈이어 클립형 · 50,000+ 판매"), "귀를 막지 않는 클립형 · 4,040원", price_cell(406), rate_cell(406), "운동·출퇴근"],
        ["오디오", model_cell(407, up, "Type-C 수신기 · 1to1/1to2"), "플러그 앤 플레이 · 무지향성", price_cell(407), rate_cell(407), "스마트폰·태블릿 영상"],
        ["오디오", model_cell(416, up, "Type-C · 0.78mm 2PIN"), "OFC 실버 도금 · NO MIC/WITH MIC", price_cell(416), rate_cell(416), "KZ 이어폰 케이블 업그레이드"],
        ["오디오", model_cell(418, up, "Type-C/3.5mm · 마이크 내장"), "인라인 컨트롤 · 유선", price_cell(418), rate_cell(418), "3.5mm 없는 폰"],
        ["청소", model_cell(408, up, "브러시·펜팁·스펀지 3종"), "재고 4개 · White/Black", price_cell(408), rate_cell(408), "이어폰·케이스 먼지"],
        ["청소", model_cell(409, up, "금속 펜팁 + 소프트 브러시"), "재고 93 · White/Black", price_cell(409), rate_cell(409), "노즐·충전 케이스"],
        ["청소", model_cell(415, up, "스프레이+극세사 천 일체형"), "3색 · 2,400원", price_cell(415), rate_cell(415), "폰·태블릿 화면"],
        ["PC", model_cell(417, up, "실리콘 16개 · 8색"), "USB·HDMI·Type-C 포트용", price_cell(417), rate_cell(417), "먼지·액체 차단"],
        ["PC", model_cell(411, up, "12cm · ARGB 4핀 PWM"), "600~1500RPM · 45.2CFM · 옵션 12종", price_cell(411), rate_cell(411), "케이스 팬"],
        ["PC", model_cell(412, up, "USB 3.0 · 외장 안테나 2개"), "802.11ax · 1800Mbps 표기", price_cell(412), rate_cell(412), "데스크톱 무선 랜"],
        ["생활", model_cell(413, up, "USB 충전 · 220V용"), "재고 6개 · 옵션 2종", price_cell(413), rate_cell(413), "1만 원 이하 면도기"],
        ["웨어러블", model_cell(414, up, "충전 케이스 · 5ATM"), "심박·혈중산소·피부 온도 · 7~13호", price_cell(414), rate_cell(414), "링형 건강 측정"],
        ["생활", model_cell(410, up, "실리콘 · 색상 3종 · 이어팁 4종"), "소음 감소 수면용", price_cell(410), rate_cell(410), "수면·공부·여행"],
    ]

    faqs = [
        ("다나와와 제휴된 순위인가요?",
         "아닙니다. 2026-12-28 국내 가격비교 서비스의 해외직구 인기 목록에서 눈에 띈 상품을 참고해 유사·중복 상품을 정리하고, 알리익스프레스 판매 페이지에서 실측한 16종입니다. 다나와와의 제휴·후원 관계는 없으며, 가격·재고·옵션은 알리익스프레스 결제 화면 기준으로 확인해 주세요."),
        ("AI 안경 3종은 무엇이 다른가요?",
         "#403은 카메라 없이 통화·녹음·AI 번역을 소리로 듣는 오디오형(8,030원), #404 GUHUAVMI M08T는 800만 화소 카메라형(53,300원), #405 GUHUAVMI M02S는 카메라형(63,800원)입니다. 4K 표기와 실제 1080p 30fps 차이, Wi-Fi가 파일 전송용이라는 점 등은 AI 안경 비교 가이드(/guide/ai-smart-glasses/)에 정리했습니다."),
        ("소액템을 하나만 주문하면 배송비가 붙나요?",
         "이번 16종 중 대부분은 단품 가격이 ₩10,000 미만이라 '₩10,000 이상 주문 시 무료배송' 기준에 미달합니다. 단독 주문 시 배송비가 붙을 수 있으므로 여러 개를 한 주문에 묶거나, 배송비가 포함된 옵션·판매처를 결제 화면에서 확인하세요."),
        ("리뷰·판매량이 '유사상품 집계'라는 건 무슨 뜻인가요?",
         "알리익스프레스가 여러 판매자의 유사한 상품 리뷰와 판매량을 합쳐 보여주는 스페셜 페이지입니다. 이 큐레이션에서는 판매자 기준 리뷰·판매량도 함께 확인해 카드의 주의 배지와 제품 페이지에 적어 두었습니다."),
        ("KC 인증은 확인됐나요?",
         "이번 16종은 판매 페이지(규격란)에 KC 인증번호 표기가 확인되지 않았습니다. 전자기기는 모델별 1대까지 전파인증이 면제되고 반입일부터 1년 안에 되팔면 안 되는 규칙이 있으니, 구매 전 판매자에게 인증번호를 확인하는 것이 안전합니다. 자세한 내용은 전자기기 직구 가이드(/guide/electronics-import/)를 보세요."),
    ]

    body = f"""{head(
        title="국내 인기 직구 소액템 16종 — AI 안경·스마트 선글라스·클립 이어폰 큐레이션 | 직구가이드",
        desc="2026-12-28 국내 직구 인기 트렌드에서 고른 알리 소액템 16종. AI 안경·스마트 선글라스 3종, 클립형 오픈이어 이어폰, 무선 라발리어 마이크, ARGB 케이스 팬, WiFi 6 어댑터, R09 스마트링까지 실측가·평점·구매 전 주의사항으로 정리했습니다.",
        canonical=url,
        up=up,
        keywords="직구 소액템, 알리 인기상품, AI 안경, 스마트 선글라스, AI 번역 안경, 클립형 오픈이어 이어폰, 무선 라발리어 마이크, ARGB 케이스 팬, R09 스마트링, VGR V-353",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="국내 인기 직구 소액템 16종 — AI 안경·스마트 선글라스 포함",
            desc="2026-12-28 국내 직구 인기 트렌드에서 고른 알리 소액템 16종 — 실측가·평점·주의사항 정리.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("인기 직구 소액템 16종", "")],
        ),
    )}{nav(up, "curations", "국내 인기 직구 소액템 16종 — AI 안경·스마트 선글라스 포함")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("비교표", up + "curations/"), ("인기 직구 소액템 16종", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>HOT PICKS · 2026.12.28</span>
    <h1 class="doc-title">국내 인기 직구 소액템 16종</h1>
    <p class="doc-lead">2026년 12월 28일 국내 <b>해외직구 인기 목록</b>에서 눈에 띈 알리 소액템을 골라, 유사·중복을 정리한 <b>16종</b>입니다. <b>AI 안경·스마트 선글라스 3종</b>을 맨 앞에 두고, 클립 이어폰·라발리어 마이크·청소 소품·PC 주변기기까지 <b>실측가와 평점</b>으로 정리했습니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>이 페이지는 국내 가격비교 서비스의 <b>해외직구 인기 목록(2026-12-28 확인)</b>을 참고한 독립 큐레이션입니다. 다나와와 제휴·후원 관계는 없고, 같은 상품이 여러 판매처에 올라온 경우 <b>평점·판매량이 검증된 대표 상품</b>만 남겼습니다. 표의 <b>실측가</b>는 2026-12-28 알리익스프레스 판매 페이지에서 직접 확인한 원화 금액이고, <b>평점·판매</b>는 알리 집계값입니다.</p>
      <div class="callout">
        <b>AI 안경부터 보세요</b> — 이번 목록에서 가장 눈에 띄는 카테고리는 <b>AI 안경·스마트 선글라스 3종</b>(#403~#405)입니다. 오디오형·카메라형 차이, 4K 표기와 실제 화소, Wi-Fi·언어 표기의 함정은 <a href="{up}guide/ai-smart-glasses/">AI 안경·스마트 선글라스 비교 가이드</a>에 따로 정리했습니다.
      </div>

      <h2>16종 한눈 비교</h2>
      {table(["구분", "제품", "특징", "실측가", "평점 · 판매", "이런 분께"], rows, num_cols=(3,))}
      <p class="table-note">2026-12-28 실측 기준. 리뷰·판매량에 '유사상품 집계'가 포함된 제품은 카드의 주의 배지와 제품 페이지에 함께 표시했습니다.</p>

      <h2>1. AI 안경·스마트 선글라스 3종 — 오디오형과 카메라형 구분</h2>
      <p><b>#403 AI 번역 스마트 선글라스(8,030원)</b>는 카메라 없이 안경 다리 스피커로 통화·음악·AI 번역을 듣는 <b>오디오형</b>입니다. 평점 4.9(리뷰 4,794·10,000+ 판매, 유사상품 집계)이지만 규격란 언어 표기는 '영어'뿐이라 번역 언어는 판매자·앱 기준으로 확인해야 합니다.</p>
      <p><b>#404 GUHUAVMI M08T(53,300원)</b>는 800만 화소 카메라·1080P 영상·ChatGPT 4.0을 내세운 <b>카메라형</b>이고, <b>#405 GUHUAVMI M02S(63,800원)</b>는 5,000+ 판매·평점 4.9로 이번 3종 중 판매량이 가장 많습니다. 두 카메라형 모두 <b>제목의 '4K·160개 이상 언어' 표기와 규격란(1080P 30fps·17~18개 언어)</b>이 다르며, <b>Wi-Fi는 안경에서 폰으로 파일을 옮기는 용도</b>입니다. 자세한 비교표와 실사용 함정은 <a href="{up}guide/ai-smart-glasses/">AI 안경 비교 가이드</a>에서 확인하세요.</p>

      <h2>2. 오디오·마이크·케이블 — 1,700~6,900원대 4종</h2>
      <p>귀를 막지 않는 <b>#406 클립형 오픈이어 이어폰(4,040원)</b>은 50,000+ 판매·평점 4.6의 대량 판매 제품입니다. <b>#407 무선 라발리어 마이크(6,220원)</b>는 Type-C 수신기를 꽂는 1to1·1to2 옵션, <b>#416 KZ OFC 실버 도금 케이블(6,970원)</b>은 0.78mm 2PIN·Type-C 케이블, <b>#418 XK C타입 유선 이어폰(2,260원)</b>은 마이크 내장 유선 이어폰입니다.</p>

      <h2>3. 청소·관리 소액템 — 1,700~2,400원대 3종 + 방진 마개</h2>
      <p><b>#408 이어폰 3-in-1 청소 키트(1,819원)</b>와 <b>#409 이어버드 청소 펜(1,734원)</b>은 이어폰 노즐·충전 케이스용이고, <b>#415 2-in-1 스크린 클리너 스프레이(2,400원)</b>는 스프레이와 극세사 천이 뚜껑 안에 들어 있습니다. <b>#417 노트북 포트 방진 마개 16개(2,120원)</b>는 USB·HDMI·Type-C 포트에 끼워 먼지와 액체를 막습니다.</p>

      <h2>4. PC·주변기기·생활 — 팬·WiFi 6·면도기·스마트링·귀마개</h2>
      <p><b>#411 UPSIREN UF-1 PRISM 4 PRO(4,740원)</b>는 12cm ARGB 4핀 PWM 케이스 팬(600~1500RPM·45.2CFM)이고, <b>#412 WiFi 6 USB 3.0 어댑터(12,000원)</b>는 외장 안테나 2개가 달린 802.11ax 무선 어댑터입니다. <b>#413 VGR V-353(8,200원)</b>은 USB 충전식 면도기·트리머, <b>#414 R09 스마트 링(26,600원)</b>은 충전 케이스가 포함된 5ATM 방수 링, <b>#410 에사저 수면용 실리콘 귀마개(7,600원)</b>는 색상 3종의 실리콘 귀마개입니다.</p>

      <h2>구매 전 꼭 확인할 것</h2>
      <ul>
        <li><b>₩10,000 이상 무료배송</b> — 16종 중 13종이 단품 ₩10,000 미만입니다. 단독 주문 시 배송비가 붙을 수 있으니 묶음 주문을 권합니다.</li>
        <li><b>리뷰·판매량 유사상품 집계</b> — 알리 '스페셜 페이지'는 여러 판매자의 유사 상품 리뷰·판매량을 합쳐 표시합니다. 표시 값과 판매자 기준 값을 카드 배지에서 구분해 적었습니다.</li>
        <li><b>KC 인증정보</b> — 이번 16종은 판매 페이지에 KC 인증번호 표기가 확인되지 않았습니다. 전자기기는 <a href="{up}guide/electronics-import/">전파인증 1대 면제·1년 재판매 금지</a> 규칙을 확인하세요.</li>
        <li><b>소액 재고</b> — #408(4개)·#413(6개)·#407(16개)은 재고가 적은 편입니다. 결제 전 재고를 확인하세요.</li>
        <li><b>관부가세</b> — 16종 모두 합계가 $150을 넘지 않지만, 여러 개를 묶으면 넘을 수 있습니다. <a href="{up}calculator/">관부가세 계산기</a>로 확인하세요.</li>
      </ul>

      <h2>이 큐레이션에서 고른 제품 16종</h2>
      {pick_grid(list(range(403, 419)), up, {403: "오디오형 · 8,030원", 404: "카메라형 M08T · 53,300원", 405: "카메라형 M02S · 63,800원", 406: "클립 오픈이어 · 4,040원", 407: "Type-C 라발리어 · 6,220원", 411: "12cm ARGB 팬 · 4,740원", 414: "스마트 링 · 26,600원", 413: "VGR 면도기 · 8,200원", 412: "WiFi 6 어댑터 · 12,000원", 410: "수면 귀마개 · 7,600원"})}
    </div>

    <div class="cta-row">
      <a class="cta cta-red" href="{up}guide/ai-smart-glasses/">AI 안경·스마트 선글라스 비교 가이드</a>
      <a class="cta cta-line" href="{up}curations/">전체 비교표 보기</a>
    </div>
  </article>

{faq_block(faqs)}
{foot(up)}
</main>
</body>
</html>
"""
    write("curations/danawa-hot-picks/index.html", body)


def build() -> list[str]:
    render_hub()
    render_mini_pc()
    render_desk()
    render_camping()
    render_under_200k()
    render_gan_chargers()
    render_retro_handheld()
    render_minipc_cpu()
    render_danawa_hot_picks()
    return ["curations/"] + [f"curations/{h['slug']}/" for h in HUBS]



if __name__ == "__main__":
    print("\n".join(build()))

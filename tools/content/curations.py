#!/usr/bin/env python3
"""예산·용도별 TOP 비교표: /curations/ 허브 + 비교 글 3편."""
from __future__ import annotations

from common import (BY_N, SITE, article_jsonld, collection_jsonld, crumb, esc, faq_block, foot, head,
                    nav, pick_grid, price_line, table, write)
from brands import link_cell, price_cell


def model_cell(n: int, up: str, spec: str) -> str:
    p = BY_N[n]
    return f'<a href="{up}p/{n}/"><b>{esc(p["name"])}</b></a><span class="sub">{spec}</span>'


# ---------------------------------------------------------------- 허브
HUBS = [
    {
        "slug": "budget-mini-pc",
        "tag": "미니PC",
        "title": "10만~20만원대 가성비 미니PC 비교표",
        "desc": "GMKtec G3S·M8, 올도큐브 iPlay 80을 포함해 10만~20만원대 미니PC 3종과 20만~40만원대 3종을 스펙·가격으로 비교했습니다. 무엇을 할 때 어느 모델이 맞는지 용도별로 정리.",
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
         "직구가이드에 실제로 등록된 제품 중에서 용도가 겹치지 않는 것만 골랐습니다. 등록되지 않은 모델은 스펙을 확인할 수 없어 표에 넣지 않았습니다. 전체 {len(PRODUCTS)}개는 홈에서 카테고리·검색으로 찾을 수 있습니다."),
        ("예산이 정해져 있으면 어떤 순서로 골라야 하나요?",
         "① 용도(무엇을 할지)를 먼저 정하고 ② 그 용도에 필요한 최소 사양을 정한 뒤 ③ 예산 안에서 사양을 만족하는 모델을 고릅니다. 가격이 낮은 제품부터 보면 램·저장공간이 부족해 다시 사는 일이 생깁니다."),
    ]
    body = f"""{head(
        title="예산·용도별 TOP 비교표 — 미니PC·데스크셋업·차박 장비 | 직구가이드",
        desc="알리익스프레스에서 실제로 사는 제품을 예산과 용도로 묶어 비교했습니다. 10만~20만원대 미니PC, 직장인 데스크셋업, 차박·캠핑 필수템 3편.",
        canonical=base,
        up=up,
        og_type="website",
        keywords="미니PC 비교, 가성비 미니PC 추천, 데스크셋업 가젯, 차박 필수템, 캠핑 장비 비교",
        extra_jsonld=collection_jsonld(
            page_url=base,
            name="예산·용도별 TOP 비교표",
            desc="미니PC·데스크셋업·차박 장비를 예산과 용도로 비교한 3편.",
            parts=[(h["title"], f"/curations/{h['slug']}/") for h in HUBS],
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "")],
        ),
    )}{nav(up, "curations")}
<main class="wrap doc-wrap doc-wrap--wide" id="top">
{crumb([("홈", up), ("비교표", "")])}
  <div class="doc-head reveal">
    <span class="doc-eyebrow"><i></i>BUYING GUIDE · 2026.12</span>
    <h1 class="doc-title">예산·용도별 TOP 비교표</h1>
    <p class="doc-lead">"이 예산이면 뭐가 좋은가"에 답하는 <b>3편의 비교표</b>입니다. 스펙표만 늘어놓지 않고, <b>무엇에 쓰면 되고 무엇에는 부족한지</b>를 함께 적었습니다.</p>
  </div>

  <article class="article reveal">
    <div class="article-body" id="body">
      <p>비교표는 <b>직구가이드에 등록된 실제 제품</b>만 씁니다. 등록되지 않은 모델은 가격·스펙을 확인할 수 없어 넣지 않았습니다. 세 편 모두 표 아래에 <b>구매 전 확인 항목</b>과 <b>자주 하는 실패</b>를 함께 정리했으니, 표만 보고 끝내지 마세요.</p>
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
        ["2", model_cell(48, up, "Ryzen 5 PRO 6650H · 16GB LPDDR5"), "6코어 12스레드 / Radeon 660M", "512GB~1TB", "USB4 · OCuLink · 2.5G LAN ×2", price_cell(48), "가벼운 편집·게임, 외장 GPU 확장"],
        ["3", model_cell(45, up, "안드로이드 태블릿 · 10만원대 초반"), "안드로이드 태블릿", "옵션에 따름", "USB-C, 무선", price_cell(45), "영상·독서용 보조 화면(PC 아님)"],
    ]
    rows_upper = [
        ["1", model_cell(47, up, "Pentium Gold 7505 · 16GB LPDDR4"), "2코어 4스레드 / 48EU", "256GB~1TB (M.2 2슬롯)", "HDMI 2.0 ×2 · WiFi 6", price_cell(47), "문서·인강·사무용, 램 고정"],
        ["2", model_cell(49, up, "Ryzen 7 H255 · Radeon 780M"), "8코어 16스레드 / 780M", "512GB~", "USB4 계열 · 2.5G LAN", price_cell(49), "게임·편집 겸용, 발열 소음 확인"],
        ["3", model_cell(50, up, "Ryzen 5 7640HS · Radeon 760M"), "6코어 12스레드 / 760M", "512GB (M.2 2슬롯)", "USB4 · HDMI 2.1 · 2.5G LAN", price_cell(50), "램 2슬롯 업그레이드, 게임·작업"],
    ]
    tablet_rows = [
        [model_cell(45, up, "안드로이드 · 10만원대 초반"), "화면·배터리 일체", "영상·독서·키즈용", price_cell(45)],
        [model_cell(44, up, "스냅드래곤 8 Elite Gen 5 · 8.8인치 165Hz"), "게이밍 태블릿", "게임·필기, PC 대체 아님", price_cell(44)],
        [model_cell(41, up, "13인치 3.5K 144Hz · ZUI"), "대화면 태블릿", "영상·필기(구글 미탑재)", price_cell(41)],
    ]

    faqs = [
        ("10만원대 미니PC로 유튜브 4K가 되나요?",
         "N95·N100·N150 계열은 AV1 하드웨어 디코드를 지원하므로 유튜브 4K 재생은 무리 없이 됩니다. 다만 4K 편집이나 여러 탭을 띄운 브라우저 작업은 램 8GB에서 버거울 수 있어, 16GB 구성이나 램 교체가 가능한 모델이 안전합니다."),
        ("미니PC에 윈도우가 포함되어 있나요?",
         "GMKtec 계열은 Windows 11 Pro 포함 구성이 일반적이고, 상품 상세에 표기됩니다. 포함되지 않은 구성은 윈도우 라이선스를 따로 사야 하므로, 옵션명에 'Win11 Pro' 또는 'No OS'가 있는지 확인하세요. 같은 모델이라도 옵션에 따라 다릅니다."),
        ("램을 나중에 늘릴 수 있나요?",
         "모델마다 다릅니다. G3S는 SO-DIMM 슬롯 1개로 교체가 가능하고, M8·G3 Ultra는 램이 온보드(납땜)라 늘릴 수 없습니다. 미니PC를 오래 쓸 계획이면 구매 전에 '온보드인지, 슬롯인지'를 확인하는 것이 가장 중요합니다."),
        ("미니PC 직구에 관세가 붙나요?",
         "컴퓨터는 정보기술협정(ITA) 대상으로 관세 0%입니다. 물품가격이 $150을 넘으면 부가세 10%가 붙습니다. 20만원대 후반 모델은 대부분 $150을 넘기 때문에 부가세를 포함해 예산을 잡아야 합니다."),
        ("발열과 소음은 어느 정도인가요?",
         "N95·N100급은 팬이 작아 조용한 편이고, 라이젠 H 계열은 성능 모드에서 팬 소리가 커집니다. 후기에서 '성능 모드 소음'을 확인하고, 책상 위에 둘 거라면 저소음 모드가 있는 모델이 낫습니다."),
    ]

    body = f"""{head(
        title="10만~20만원대 가성비 미니PC 비교표 — GMKtec G3S·M8 vs 올도큐브 | 직구가이드",
        desc="10만~20만원대 미니PC 3종(GMKtec G3S·M8, 올도큐브 iPlay 80)과 20만~40만원대 3종을 칩·메모리·저장·연결·가격으로 비교했습니다. 용도별 선택 기준과 직구 체크포인트 포함.",
        canonical=url,
        up=up,
        keywords="가성비 미니PC, 10만원대 미니PC, GMKtec G3S, GMKtec M8, 미니PC 비교표, 미니PC 추천",
        extra_jsonld=article_jsonld(
            page_url=url,
            headline="10만~20만원대 가성비 미니PC 비교표",
            desc="10만~20만원대 미니PC 3종과 20만~40만원대 3종의 스펙·가격 비교.",
            section="비교표",
            faqs=faqs,
            breadcrumbs=[("직구가이드", "/"), ("비교표", "/curations/"), ("10만~20만원대 미니PC", "")],
        ),
    )}{nav(up, "curations")}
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

      <h2>10만~20만원대 — 3종 비교</h2>
      {table(["순위", "제품 · 칩", "CPU · GPU", "저장", "연결", "참고가", "이런 용도"], rows_budget, num_cols=(5,))}
      <p class="table-note">스펙은 제조사 공개 사양 기준이며 옵션(램·SSD)에 따라 달라집니다. 참고가는 직구가이드 제품 데이터 기준입니다.</p>

      <h3>1위 GMKtec G3S — '일단 되는' 가성비</h3>
      <p>N95(4코어 4스레드, 최대 3.4GHz)에 DDR4 SO-DIMM 슬롯 1개, M.2 슬롯 2개, HDMI 2.0 2개(4K60)를 갖춘 <b>교과서적인 사무용 미니PC</b>입니다. 램을 직접 교체할 수 있어 8GB 구성으로 사서 16GB로 올리는 방법이 실용적입니다. 와이파이는 5세대(802.11ac)라 6GHz 환경에서는 아쉽고, 유선 기가비트 랜이 하나 있습니다.</p>
      <p><b>이런 분께</b> — 거실 TV에 물려 유튜브·넷플릭스, 서재에서 문서·인강. <b>이런 분께는 아쉽습니다</b> — 4K 편집, 여러 탭 + 스프레드시트 동시 작업.</p>

      <h3>2위 GMKtec M8 — 이 가격대의 이례적인 구성</h3>
      <p>라이젠 5 PRO 6650H(6코어 12스레드, 최대 4.5GHz)에 라데온 660M, <b>16GB LPDDR5-6400 온보드</b>, USB4(40Gbps)와 OCuLink, 2.5G 랜 2개를 담았습니다. 이 구성이 20만원 안쪽으로 올라오는 건 흔치 않은 일이라, 등록 당시 가장 먼저 확인한 모델입니다. 단, <b>램이 온보드</b>라 16GB로 평생 써야 하고, 512GB/1TB 옵션에 따라 가격 차가 큽니다.</p>
      <p><b>이런 분께</b> — 사무 + 가벼운 게임(리그 오브 레전드·인디), 나중에 외장 GPU(OCuLink)까지 생각하는 분. <b>주의</b> — 옵션가 변동이 큰 모델이라 결제 화면에서 저장공간과 최종 금액을 반드시 확인하세요.</p>

      <h3>3위 올도큐브 iPlay 80 미니 프로 — PC가 아닙니다</h3>
      <p>10만원대 초반으로 가장 싸지만 <b>안드로이드 태블릿</b>입니다. 윈도우가 필요한 작업(엑셀 매크로, 프린터 드라이버, 은행 프로그램)은 안 되고, 영상·독서·키즈용 보조 화면으로 봐야 합니다. '미니PC'로 검색했다가 태블릿을 받는 실수가 여기서 나옵니다.</p>

      <h2>20만~40만원대 — 예산이 조금 더 있다면</h2>
      {table(["순위", "제품 · 칩", "CPU · GPU", "저장", "연결", "참고가", "이런 용도"], rows_upper, num_cols=(5,))}
      <p>이 구간부터는 <b>코어 수</b>가 달라집니다. G3 Ultra는 펜티엄 골드 7505(2코어 4스레드)지만 내장 그래픽 48EU로 사무·영상 출력이 안정적이고, K12·FIREBAT F1은 라이젠 H 계열로 게임·편집까지 커버합니다. F1은 <b>DDR5 SO-DIMM 2슬롯</b>이라 램을 32GB 이상으로 늘릴 수 있는 몇 안 되는 모델입니다.</p>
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
      {pick_grid([46, 48, 45, 47, 49, 50], up, {46: "N95 · 램 교체 가능 · 가성비", 48: "라이젠 5 PRO · 램 온보드 16GB"})}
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
    )}{nav(up, "curations")}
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
    )}{nav(up, "curations")}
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


def build() -> list[str]:
    render_hub()
    render_mini_pc()
    render_desk()
    render_camping()
    return ["curations/"] + [f"curations/{h['slug']}/" for h in HUBS]


if __name__ == "__main__":
    print("\n".join(build()))

#!/usr/bin/env python3
"""알리익스프레스 세일 일정 캘린더 파일 생성기 → data/ali_sales.ics

    python3 tools/build_sales_ics.py

- **확인된 일정**(공식 행사 페이지에서 확인한 날짜)과 **통상 일정([예상])**을 제목 앞에 구분해 넣는다.
- 확인된 일정은 확인일을 DESCRIPTION 에 적는다. [예상] 일정은 매년 비슷한 시기에 열려 온
  통상 일정이라 해마다 날짜가 달라질 수 있다는 점을 적는다.
- 날짜는 종일 일정(Asia/Seoul 기준 날짜)으로, DTEND 는 마지막 날 다음 날(배타적)이다.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "ali_sales.ics"

# (start YYYY-MM-DD, end YYYY-MM-DD(포함), 요약, 설명, confirmed)
CONFIRMED = [
    (
        "2026-12-24", "2026-12-28",
        "알리 12월 월말결산 · 알급날(페이데이) — 진행 중 [확인]",
        "알리익스프레스 해외직구 Korea 공식 행사 페이지(12월 월말결산)가 2026-12-24 0시에 열려 12.24~28 진행 중입니다(확인일 2026-12-25). "
        "알리 공식 프로모션 캘린더의 페이데이 표기는 12.25~28. 이번 행사는 입력형 할인코드 대신 행사 페이지·앱 쿠폰과 "
        "결제혜택(공식 배너: 토스페이 Brand+ 특정 상품 한정 6만원 이상 4,500원·16만원 이상 13,000원, 12.15~31 23:59 선착순)이 안내되고 있습니다. "
        "자세한 조건은 https://jikguguide.com/salecalendar/ 에서 확인하세요.",
    ),
]

# 통상 일정([예상]) — 2027년
TYPICAL = []


def add_typical(y: int, m: int, d1: int, d2: int, name: str, period: str) -> None:
    TYPICAL.append((
        f"{y}-{m:02d}-{d1:02d}", f"{y}-{m:02d}-{d2:02d}",
        f"[예상] {name}",
        f"{period}에 열려 온 통상 일정입니다(2027년 기준 예상). 해마다 날짜가 달라질 수 있고 공식 발표는 아직 없습니다. "
        "정확한 일정은 알리익스프레스 공지와 https://jikguguide.com/salecalendar/ 에서 확인하세요.",
    ))


# 매월 초이스 데이 (1~7일) — 1월은 새해 세일과 함께 통칭
for m in range(1, 13):
    if m == 1:
        add_typical(2027, 1, 1, 7, "1월 새해 · 초이스 데이", "매년 1월 1~7일")
    else:
        add_typical(2027, m, 1, 7, f"{m}월 초이스 데이", "매월 1~7일")

add_typical(2027, 3, 15, 20, "애니버서리 세일", "3월 중순")
add_typical(2027, 6, 15, 20, "썸머 세일", "6월 중순")
add_typical(2027, 8, 15, 25, "백투스쿨 세일", "8월 중순~말")
add_typical(2027, 11, 11, 11, "광군제 (11.11)", "11월 11일 전후")

# 블랙프라이데이: 11월 넷째 주 금요일
_nov1 = date(2027, 11, 1)
_first_fri = _nov1.toordinal() + ((4 - _nov1.weekday()) % 7)
_bf = date.fromordinal(_first_fri + 21)
add_typical(2027, 11, _bf.day, _bf.day, "블랙프라이데이", "11월 넷째 주 금요일 전후")

add_typical(2027, 12, 15, 18, "메리 윈터", "12월 중순")
add_typical(2027, 12, 20, 23, "브랜드 데이", "12월 20~23일")
add_typical(2027, 12, 25, 28, "페이데이", "12월 25~28일")


def fold(line: str, limit: int = 73) -> str:
    """iCalendar 75 octet 줄 제한 (UTF-8) — 계속 줄은 공백으로 시작."""
    out = []
    cur = ""
    cur_len = 0
    for ch in line:
        b = len(ch.encode("utf-8"))
        if cur_len + b > limit:
            out.append(cur)
            cur = " " + ch
            cur_len = 1 + b
        else:
            cur += ch
            cur_len += b
    out.append(cur)
    return "\r\n".join(out)


def esc(text: str) -> str:
    return (text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n"))


def main() -> None:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//jikguguide.com//AliExpress Sale Calendar KR//KO",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:직구가이드 알리익스프레스 세일 일정",
        "X-WR-CALDESC:알리익스프레스 연간 세일 일정 — [확인]은 공식 페이지에서 확인한 날짜, [예상]은 통상 일정(변동 가능)",
        "X-WR-TIMEZONE:Asia/Seoul",
        "REFRESH-INTERVAL;VALUE=DURATION:P1D",
        "X-PUBLISHED-TTL:P1D",
    ]
    stamp = "20261225T000000Z"
    for i, (d1, d2, summary, desc) in enumerate(CONFIRMED):
        start = date.fromisoformat(d1)
        end = date.fromisoformat(d2)
        lines += [
            "BEGIN:VEVENT",
            f"UID:ali-sale-confirmed-{i}-{start.strftime('%Y%m%d')}@jikguguide.com",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{date.fromordinal(end.toordinal() + 1).strftime('%Y%m%d')}",
            fold(f"SUMMARY:{esc(summary)}"),
            fold(f"DESCRIPTION:{esc(desc)}"),
            "URL:https://jikguguide.com/salecalendar/",
            "TRANSP:TRANSPARENT",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "DESCRIPTION:알리 세일 시작",
            "TRIGGER:-PT9H",
            "END:VALARM",
            "END:VEVENT",
        ]
    for i, (d1, d2, summary, desc) in enumerate(TYPICAL):
        start = date.fromisoformat(d1)
        end = date.fromisoformat(d2)
        lines += [
            "BEGIN:VEVENT",
            f"UID:ali-sale-typical-{i}-{start.strftime('%Y%m%d')}@jikguguide.com",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{date.fromordinal(end.toordinal() + 1).strftime('%Y%m%d')}",
            fold(f"SUMMARY:{esc(summary)}"),
            fold(f"DESCRIPTION:{esc(desc)}"),
            "URL:https://jikguguide.com/salecalendar/",
            "TRANSP:TRANSPARENT",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    OUT.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    print(f"ali_sales.ics: 확인 {len(CONFIRMED)}건 · 예상 {len(TYPICAL)}건 → {OUT.relative_to(ROOT.parent)}")


if __name__ == "__main__":
    main()

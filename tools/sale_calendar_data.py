#!/usr/bin/env python3
"""세일 달력 단일 데이터 소스 — /salecalendar/ 페이지와 jikguguide-sales.ics 가 함께 읽는다.

    from sale_calendar_data import events, PAGE_URL, ICS_URL, WEB_SUBSCRIBE_URL, GOOGLE_ADD_URL

- 확정(confirmed): 알리익스프레스 공식 행사 페이지·결제혜택 배너에서 직접 확인한 날짜.
- 예상(expected): 전년·정기 패턴으로 계산한 통상 일정. 공식 발표 전이며 해마다 날짜가 달라질 수 있다.
- 없는 세일 날짜나 확인되지 않은 할인율은 적지 않는다.
  새 확정 일정은 CONFIRMED 에, 예상 일정 규칙은 expected_events() 에 추가한다.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote

KST = timezone(timedelta(hours=9))
SITE = "https://jikguguide.com"
PAGE_URL = f"{SITE}/salecalendar/"
ICS_FILENAME = "jikguguide-sales.ics"
ICS_URL = f"{PAGE_URL}{ICS_FILENAME}"
WEB_SUBSCRIBE_URL = f"webcal://jikguguide.com/salecalendar/{ICS_FILENAME}"
GOOGLE_ADD_URL = "https://calendar.google.com/calendar/render?cid=" + quote(WEB_SUBSCRIBE_URL, safe="")
ICS_CALNAME = "직구가이드 해외직구 세일 달력"
ICS_CALDESC = (
    "알리익스프레스 해외직구 세일 일정 — [확정]은 공식 발표 확인, [예상]은 전년 패턴 추정. "
    "자세한 일정은 https://jikguguide.com/salecalendar/ 에서 확인하세요."
)

KIND_LABEL = {"confirmed": "확정", "expected": "예상"}

# 공식 확인 완료 일정 — 알리 공식 행사 페이지·결제혜택 배너에서 직접 확인한 날짜만 넣는다.
CONFIRMED: list[dict] = [
    {
        "id": "newyear-2027",
        "name": "2027 새해 세일 (초이스 데이)",
        "tag": "2027 새해 세일",
        "start": "2027-01-01",
        "end": "2027-01-07",
        "period": "2027.01.01~07",
        "basis": "알리 코리아 홈 배너 '세일 시작: 1월 1일 00:00' + 공식 할인코드 5종 (2026-12-30) · 1/1 세일 진행 중·'세일 종료: 1월 7일 23:59' 공식 표기 확인",
        "detail": "복슬복슬 새해특가 · 공식 코드 KRNY40(₩500,000↑ ₩53,000)·KRNY23(₩300,000↑ ₩31,000)·KRNY16(₩200,000↑ ₩21,000)·KRNY09(₩100,000↑ ₩11,500)·KRNY04(₩50,000↑ ₩6,000) · 네이버페이 결제 할인 10만원↑ 7,000원 즉시(1/1 00:00~1/7 23:59, 선착순) · 1/7 23:59 종료(알리 코리아 홈 표기)",
        "summary": "2027 새해 세일 (1.1~7)",
    },
    {
        "id": "tosspay-2026",
        "name": "토스페이 Brand+ 결제 할인",
        "tag": "토스페이",
        "start": "2026-12-15",
        "end": "2026-12-31",
        "period": "2026.12.15~31 23:59",
        "basis": "알리 공식 행사 페이지 결제혜택 배너 확인 (2026-12-25)",
        "detail": "Brand+ 특정 상품 한정 · 6만원 이상 4,500원 · 16만원 이상 13,000원 즉시 할인 · 선착순 한정수량",
        "summary": "토스페이 Brand+ 결제 할인 (12.15~31)",
    },
    {
        "id": "brand-day-2026",
        "name": "브랜드 데이",
        "tag": "브랜드 데이",
        "start": "2026-12-20",
        "end": "2026-12-23",
        "period": "2026.12.20~23",
        "basis": "알리 공식 행사 페이지 확인 (2026-12-23)",
        "detail": "공식 확인 일정 · 종료",
        "summary": "브랜드 데이 (12.20~23)",
    },
    {
        "id": "payday-2026",
        "name": "알급날·페이데이",
        "tag": "알급날·페이데이",
        "start": "2026-12-24",
        "end": "2026-12-28",
        "period": "2026.12.24~28",
        "basis": "알리 공식 행사 페이지 확인 (2026-12-25)",
        "detail": "12월 월말결산 공식 행사 · 입력형 할인코드 대신 행사 페이지·앱 쿠폰과 결제 혜택",
        "summary": "알급날·페이데이 — 12월 월말결산",
    },
]


def _period(s: date, e: date) -> str:
    """표시용 기간 — 2027.01.01~07 / 2027.03.15~20 / 2027.11.11."""
    if s == e:
        return f"{s.year}.{s.month:02d}.{s.day:02d}"
    if s.month == e.month and s.year == e.year:
        return f"{s.year}.{s.month:02d}.{s.day:02d}~{e.day:02d}"
    return f"{s.year}.{s.month:02d}.{s.day:02d}~{e.year}.{e.month:02d}.{e.day:02d}"


def _short(s: date, e: date) -> str:
    """제목용 짧은 기간 — 1.1~7 / 11.11."""
    if s == e:
        return f"{s.month}.{s.day}"
    if s.month == e.month:
        return f"{s.month}.{s.day}~{e.day}"
    return f"{s.month}.{s.day}~{e.month}.{e.day}"


def expected_events() -> list[dict]:
    """전년·정기 패턴으로 계산한 예상 일정(공식 발표 전). 날짜를 지어내지 않고 기존 패턴만 옮긴다."""
    out: list[dict] = []

    def add(eid: str, name: str, tag: str, y: int, m: int, d1: int, d2: int, basis: str,
            summary: str | None = None) -> None:
        s, e = date(y, m, d1), date(y, m, d2)
        out.append({
            "id": eid,
            "name": name,
            "tag": tag,
            "kind": "expected",
            "start": s.isoformat(),
            "end": e.isoformat(),
            "period": _period(s, e),
            "basis": basis,
            "detail": "전년·정기 패턴 기반 예상 일정 · 공식 발표 전",
            "summary": summary or f"{name} ({_short(s, e)})",
        })

    # 매월 초이스 데이 (1~7일) — 2026년 12월(이미 지난 달)과 2027년 1~12월
    add("choice-2026-12", "초이스 데이", "초이스 데이", 2026, 12, 1, 7, "매월 1~7일 정기 패턴 추정")
    for m in range(1, 13):
        if m == 1:
            continue  # 2027-01은 CONFIRMED(newyear-2027)로 이동 (2026-12-30 공식 확인)
        else:
            add(f"choice-2027-{m:02d}", "초이스 데이", "초이스 데이", 2027, m, 1, 7,
                "매월 1~7일 정기 패턴 추정", f"{m}월 초이스 데이")

    add("anniversary-2027", "애니버서리 세일", "애니버서리", 2027, 3, 15, 20,
        "전년 3월 중순 일정 기준 예상", "애니버서리 세일 (3월)")
    add("summer-2027", "썸머 세일", "썸머", 2027, 6, 15, 20,
        "전년 6월 중순 일정 기준 예상", "썸머 세일 (6월)")
    add("back-to-school-2027", "백투스쿨 세일", "백투스쿨", 2027, 8, 15, 25,
        "전년 8월 중순~말 일정 기준 예상", "백투스쿨 세일 (8월)")
    add("double11-2027", "광군제 (11.11)", "광군제", 2027, 11, 11, 11,
        "매년 11.11 고정 패턴 추정", "광군제 (11.11)")

    # 블랙프라이데이: 11월 넷째 주 금요일 (2026-11-27 · 2027-11-26)
    for y in (2026, 2027):
        nov1 = date(y, 11, 1)
        first_fri = nov1.toordinal() + ((4 - nov1.weekday()) % 7)
        bf = date.fromordinal(first_fri + 21)
        add(f"black-friday-{y}", "블랙프라이데이", "블랙프라이데이", y, 11, bf.day, bf.day,
            "11월 넷째 주 금요일 고정 패턴 추정", f"블랙프라이데이 ({y}.{bf.month:02d}.{bf.day:02d})")

    add("merry-winter-2026", "메리 윈터", "메리 윈터", 2026, 12, 15, 18,
        "전년 12월 중순 일정 기준 예상")
    add("merry-winter-2027", "메리 윈터", "메리 윈터", 2027, 12, 15, 18,
        "전년 12월 중순 일정 기준 예상")
    add("brand-day-2027", "브랜드 데이", "브랜드 데이", 2027, 12, 20, 23,
        "전년 12월 20~23일 일정 기준 예상")
    add("payday-2027", "페이데이", "페이데이", 2027, 12, 25, 28,
        "전년 12월 25~28일 일정 기준 예상")
    return out


def events() -> list[dict]:
    """확정 + 예상 전체를 시작일 순으로 돌려준다(같은 날은 확정 먼저)."""
    confirmed = [dict(e, kind="confirmed") for e in CONFIRMED]
    rows = confirmed + expected_events()
    order = {e["id"]: i for i, e in enumerate(rows)}
    rows.sort(key=lambda e: (e["start"], 0 if e["kind"] == "confirmed" else 1, order[e["id"]]))
    return rows


def active_events(today: date, rows: list[dict] | None = None) -> list[dict]:
    rows = rows if rows is not None else events()
    t = today.isoformat()
    act = [e for e in rows if e["start"] <= t <= e["end"]]
    act.sort(key=lambda e: (e["end"], 0 if e["kind"] == "confirmed" else 1))
    return act


def upcoming_events(today: date, rows: list[dict] | None = None) -> list[dict]:
    rows = rows if rows is not None else events()
    t = today.isoformat()
    return [e for e in rows if e["start"] > t]


def soon_events(today: date, rows: list[dict] | None = None, days: int = 30) -> list[dict]:
    """오늘 이후 days일 안에 시작하는 일정."""
    rows = rows if rows is not None else events()
    t = today.isoformat()
    limit = date.fromordinal(today.toordinal() + days).isoformat()
    return [e for e in rows if t < e["start"] <= limit]


def closing_events(today: date, rows: list[dict] | None = None) -> list[dict]:
    """오늘부터 이번 주 일요일(월요일 시작 주)까지 마감하는 일정."""
    rows = rows if rows is not None else events()
    t = today.isoformat()
    week_end = date.fromordinal(today.toordinal() + (6 - today.weekday())).isoformat()
    out = [e for e in rows if t <= e["end"] <= week_end]
    out.sort(key=lambda e: (e["end"], 0 if e["kind"] == "confirmed" else 1))
    return out

#!/usr/bin/env python3
"""세일 달력 iCalendar(.ics) 생성기 — 구독용 정적 파일

    python3 tools/build_sales_ics.py

출력 (같은 내용을 두 경로에 쓴다 — 빌드 스크립트가 함께 호출)
- site/salecalendar/jikguguide-sales.ics  : /salecalendar/ 캘린더 구독 주소 (정본)
- site/data/ali_sales.ics                  : 홈(index.html)의 예전 다운로드 링크 호환용

규격
- RFC 5545 · UTF-8 · CRLF 줄바꿈 · 75옥텟 이하 줄 접기(folding)
- 종일 일정(VALUE=DATE), DTEND 는 마지막 날 다음 날(배타적)
- 확정/예상 구분: SUMMARY·DESCRIPTION 앞 [확정] / [예상]
- 데이터는 tools/sale_calendar_data.py 한 곳에서만 읽는다(페이지와 동일한 단일 소스).
- URL·DESCRIPTION 에 https://jikguguide.com/salecalendar/ 만 넣는다(외부 제휴 단축 링크 없음).
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import sale_calendar_data as sd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "salecalendar" / sd.ICS_FILENAME
LEGACY_OUT = ROOT / "data" / "ali_sales.ics"
KST = timezone(timedelta(hours=9))


def _now_kst() -> datetime:
    return datetime.now(KST)


def fold(line: str, limit: int = 73) -> str:
    """iCalendar 75옥텟 줄 제한(UTF-8) — 계속 줄은 공백 하나로 시작한다."""
    out: list[str] = []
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
    return (
        str(text)
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\n")
        .replace("\n", "\\n")
    )


def _description(e: dict) -> str:
    kind = e["kind"]
    lines = []
    if kind == "confirmed":
        lines.append(f"알리익스프레스 공식 확인 일정입니다. 근거: {e['basis']}.")
    else:
        lines.append(
            "전년·정기 패턴으로 계산한 예상 일정입니다(공식 발표 전). 해마다 날짜가 달라질 수 있습니다. "
            f"근거: {e['basis']}."
        )
    if e.get("detail"):
        lines.append(e["detail"])
    lines.append(f"자세한 일정과 최근 변경: {sd.PAGE_URL}")
    return "\n".join(lines)


def _summary(e: dict) -> str:
    return f"[{sd.KIND_LABEL.get(e['kind'], e['kind'])}] {e.get('summary') or e['name']}"


def build(today: date | None = None, now_utc: datetime | None = None) -> tuple[str, list[dict]]:
    today = today or _now_kst().date()
    now_utc = now_utc or datetime.now(timezone.utc)
    stamp = now_utc.strftime("%Y%m%dT%H%M%SZ")
    rows = [e for e in sd.events() if e["end"] >= today.isoformat()]
    rows.sort(key=lambda e: (e["start"], 0 if e["kind"] == "confirmed" else 1, e["id"]))

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Jikguguide//Sale Calendar//KO",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        fold(f"X-WR-CALNAME:{esc(sd.ICS_CALNAME)}"),
        fold(f"X-WR-CALDESC:{esc(sd.ICS_CALDESC)}"),
        "X-WR-TIMEZONE:Asia/Seoul",
        "REFRESH-INTERVAL;VALUE=DURATION:P1D",
        "X-PUBLISHED-TTL:P1D",
        "BEGIN:VTIMEZONE",
        "TZID:Asia/Seoul",
        "BEGIN:STANDARD",
        "DTSTART:19700101T000000",
        "TZOFFSETFROM:+0900",
        "TZOFFSETTO:+0900",
        "TZNAME:KST",
        "END:STANDARD",
        "END:VTIMEZONE",
    ]
    for e in rows:
        s = date.fromisoformat(e["start"])
        en = date.fromisoformat(e["end"])
        end_exclusive = date.fromordinal(en.toordinal() + 1)
        lines += [
            "BEGIN:VEVENT",
            f"UID:salecalendar-{e['id']}@jikguguide.com",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{s.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{end_exclusive.strftime('%Y%m%d')}",
            fold(f"SUMMARY:{esc(_summary(e))}"),
            fold(f"DESCRIPTION:{esc(_description(e))}"),
            f"URL:{sd.PAGE_URL}",
            f"CATEGORIES:{'알리익스프레스,해외직구,' + sd.KIND_LABEL.get(e['kind'], e['kind'])}",
            "TRANSP:TRANSPARENT",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    text = "\r\n".join(lines) + "\r\n"
    return text, rows


def main(today: date | None = None) -> int:
    text, rows = build(today)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(text.encode("utf-8"))
    LEGACY_OUT.parent.mkdir(parents=True, exist_ok=True)
    LEGACY_OUT.write_bytes(text.encode("utf-8"))
    conf = sum(1 for e in rows if e["kind"] == "confirmed")
    exp = len(rows) - conf
    print(f"{sd.ICS_FILENAME}: 확정 {conf}건 · 예상 {exp}건 → {OUT.relative_to(ROOT.parent)} (+ data/ali_sales.ics)")
    return len(rows)


if __name__ == "__main__":
    main()

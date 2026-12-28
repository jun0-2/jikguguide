#!/usr/bin/env python3
"""세일 달력 .ics 문법 검증 — salecalendar/jikguguide-sales.ics (RFC 5545)

    python3 tools/validate_sales_ics.py

검사 항목
1. UTF-8 · CRLF 줄바꿈(단독 LF 없음) · 물리 줄이 75옥텟 이하(줄 접기)
2. BEGIN:VCALENDAR / END:VCALENDAR, VERSION:2.0, PRODID:-//Jikguguide//Sale Calendar//KO
3. X-WR-CALNAME:직구가이드 해외직구 세일 달력 · X-WR-TIMEZONE:Asia/Seoul · VTIMEZONE Asia/Seoul
4. VEVENT 마다 UID · DTSTAMP · DTSTART;VALUE=DATE · DTEND;VALUE=DATE · SUMMARY · DESCRIPTION
   - UID 중복 없음, DTSTART/DTEND 날짜 유효, DTEND > DTSTART, DTSTAMP 는 UTC(Y..Z)
   - SUMMARY 앞 [확정] 또는 [예상]
   - URL · DESCRIPTION 에 https://jikguguide.com/salecalendar/ 포함
5. 외부 제휴 단축 링크(temu.to · temu.com) 없음
종료 코드: 0 = 통과, 1 = 실패
"""
from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICS = ROOT / "salecalendar" / "jikguguide-sales.ics"
LEGACY = ROOT / "data" / "ali_sales.ics"
PAGE_URL = "https://jikguguide.com/salecalendar/"
EXPECTED_CALNAME = "직구가이드 해외직구 세일 달력"
EXPECTED_PRODID = "-//Jikguguide//Sale Calendar//KO"


def unfold(text: str) -> list[str]:
    """RFC 5545 줄 접기 해제 — CRLF + 공백/탭으로 이어진 줄을 합친다."""
    raw = text.split("\r\n")
    out: list[str] = []
    for line in raw:
        if line[:1] in (" ", "\t") and out:
            out[-1] += line[1:]
        else:
            out.append(line)
    return out


def parse_events(lines: list[str]) -> tuple[list[dict], list[str]]:
    events: list[dict] = []
    cur: dict | None = None
    errors: list[str] = []
    for line in lines:
        if line == "BEGIN:VEVENT":
            cur = {}
            continue
        if line == "END:VEVENT":
            if cur is not None:
                events.append(cur)
            cur = None
            continue
        if cur is None or ":" not in line:
            continue
        key, val = line.split(":", 1)
        cur[key] = val
    return events, errors


def main() -> int:
    errors: list[str] = []
    if not ICS.exists():
        print(f"FAIL: {ICS} 파일이 없습니다")
        return 1
    data = ICS.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as e:
        print(f"FAIL: UTF-8 디코딩 실패 — {e}")
        return 1

    # 1) CRLF 줄바꿈 — 단독 LF 없음, 파일 끝 CRLF
    if not text.endswith("\r\n"):
        errors.append("파일이 CRLF 로 끝나지 않습니다")
    stripped = text.replace("\r\n", "")
    if "\n" in stripped or "\r" in stripped:
        errors.append("CRLF 가 아닌 줄바꿈(단독 LF/CR)이 있습니다")
    if "\ufeff" in text:
        errors.append("BOM 이 있습니다")

    # 2) 물리 줄 75옥텟 이하
    phys = text.split("\r\n")
    for i, line in enumerate(phys, 1):
        if len(line.encode("utf-8")) > 75:
            errors.append(f"줄 {i} 이 75옥텟 초과({len(line.encode('utf-8'))}): {line[:30]}…")

    lines = unfold(text)
    while lines and lines[-1] == "":
        lines.pop()
    props: dict[str, str] = {}
    for line in lines:
        if ":" in line and not line.startswith(" ") and not line.startswith("\t"):
            k, v = line.split(":", 1)
            props.setdefault(k, v)

    if lines[0] != "BEGIN:VCALENDAR" or lines[-1] != "END:VCALENDAR":
        errors.append("BEGIN:VCALENDAR / END:VCALENDAR 로 감싸져 있지 않습니다")
    if props.get("VERSION") != "2.0":
        errors.append(f"VERSION 이 2.0 이 아닙니다: {props.get('VERSION')!r}")
    if props.get("PRODID") != EXPECTED_PRODID:
        errors.append(f"PRODID 불일치: {props.get('PRODID')!r}")
    if props.get("X-WR-CALNAME") != EXPECTED_CALNAME:
        errors.append(f"X-WR-CALNAME 불일치: {props.get('X-WR-CALNAME')!r}")
    if props.get("X-WR-TIMEZONE") != "Asia/Seoul":
        errors.append(f"X-WR-TIMEZONE 불일치: {props.get('X-WR-TIMEZONE')!r}")
    if "BEGIN:VTIMEZONE" not in lines or "TZID:Asia/Seoul" not in lines:
        errors.append("VTIMEZONE Asia/Seoul 블록이 없습니다")

    # 3) 외부 제휴 단축 링크 금지
    low = text.lower()
    for bad in ("temu.to", "temu.com"):
        if bad in low:
            errors.append(f"외부 링크 {bad} 가 들어 있습니다")

    # 4) VEVENT 필수 필드
    events, _ = parse_events(lines)
    if not events:
        errors.append("VEVENT 가 하나도 없습니다")
    uids: set[str] = set()
    n_conf = n_exp = 0
    for idx, ev in enumerate(events, 1):
        uid = ev.get("UID", "")
        label = uid or f"이벤트 #{idx}"
        if not uid:
            errors.append(f"{label}: UID 없음")
        elif uid in uids:
            errors.append(f"{label}: UID 중복")
        uids.add(uid)

        stamp = ev.get("DTSTAMP", "")
        if not re.fullmatch(r"\d{8}T\d{6}Z", stamp):
            errors.append(f"{label}: DTSTAMP 형식 오류 {stamp!r}")
        else:
            try:
                datetime.strptime(stamp, "%Y%m%dT%H%M%SZ")
            except ValueError:
                errors.append(f"{label}: DTSTAMP 날짜 오류 {stamp!r}")

        ds = ev.get("DTSTART;VALUE=DATE", "")
        de = ev.get("DTEND;VALUE=DATE", "")
        if not re.fullmatch(r"\d{8}", ds):
            errors.append(f"{label}: DTSTART;VALUE=DATE 없음/오류 {ds!r}")
        if not re.fullmatch(r"\d{8}", de):
            errors.append(f"{label}: DTEND;VALUE=DATE 없음/오류 {de!r}")
        if re.fullmatch(r"\d{8}", ds) and re.fullmatch(r"\d{8}", de):
            try:
                d1 = datetime.strptime(ds, "%Y%m%d")
                d2 = datetime.strptime(de, "%Y%m%d")
                if d2 <= d1:
                    errors.append(f"{label}: DTEND({de}) 가 DTSTART({ds}) 보다 뒤가 아닙니다")
            except ValueError as e:
                errors.append(f"{label}: 날짜 오류 {e}")

        summary = ev.get("SUMMARY", "")
        if not summary:
            errors.append(f"{label}: SUMMARY 없음")
        elif summary.startswith("[확정]"):
            n_conf += 1
        elif summary.startswith("[예상]"):
            n_exp += 1
        else:
            errors.append(f"{label}: SUMMARY 가 [확정]/[예상] 으로 시작하지 않습니다 — {summary!r}")

        desc = ev.get("DESCRIPTION", "")
        if not desc:
            errors.append(f"{label}: DESCRIPTION 없음")
        elif PAGE_URL not in desc:
            errors.append(f"{label}: DESCRIPTION 에 {PAGE_URL} 없음")
        url = ev.get("URL", "")
        if url != PAGE_URL:
            errors.append(f"{label}: URL 이 {PAGE_URL} 가 아닙니다 — {url!r}")

    # 레거시 사본(홈 링크 호환)도 같은 내용인지
    if LEGACY.exists() and LEGACY.read_bytes() != data:
        errors.append("data/ali_sales.ics 가 최신 .ics 와 다릅니다(빌드 다시 실행 필요)")

    if errors:
        print(f"FAIL — {ICS.relative_to(ROOT)} 검증 오류 {len(errors)}건")
        for e in errors[:40]:
            print("  -", e)
        return 1
    print(
        f"OK — {ICS.relative_to(ROOT)}: VEVENT {len(events)}건(확정 {n_conf} · 예상 {n_exp}), "
        f"CRLF·줄 접기·필수 필드·URL·외부 링크 없음 모두 통과 ({len(data):,} bytes)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

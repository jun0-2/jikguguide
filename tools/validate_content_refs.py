#!/usr/bin/env python3
"""상품 참조 전수 검사 — #번호 · /p/{n}/ 링크가 products.json 과 일치하는지 확인한다.

    python3 tools/validate_content_refs.py          # 경고까지 출력
    python3 tools/validate_content_refs.py --strict # 경고도 실패로 처리

검사 대상
- data/qna.json 의 Q&A 본문·링크
- 생성된 HTML(p/, c/ 제외한 본문 페이지)의 '#045 제품명' 표기와 /p/{n}/ 링크
- '#047 … 약 18만원대' 처럼 번호 뒤에 붙은 가격대 표기

종료 코드: 0 = 통과, 1 = 존재하지 않는 번호/링크 또는 --strict 에서 경고 존재
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from site_data import BY_N, PRODUCTS, QNA_ITEMS

ROOT = Path(__file__).resolve().parent.parent
LINK_RE = re.compile(r"/p/(\d+)/")
HASH_RE = re.compile(r"(?<![&\w;])#(\d{2,3})(?!\d)")
PRICE_RE = re.compile(r"약\s*(\d{1,3})\s*만\s*원대")
TAG_RE = re.compile(r"<[^>]+>")
BLOCK_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.S | re.I)
SKIP = {"p", "c", "tools"}


def price_bucket(krw: int | None) -> int | None:
    if not krw:
        return None
    return krw // 10000


def check_text(text: str, where: str, errors: list[str], warnings: list[str]) -> None:
    for m in LINK_RE.finditer(text):
        n = int(m.group(1))
        if n not in BY_N:
            errors.append(f"{where}: 존재하지 않는 제품 링크 /p/{n}/")
    for m in HASH_RE.finditer(text):
        num = m.group(1)
        n = int(num)
        if n not in BY_N:
            errors.append(f"{where}: 존재하지 않는 제품 번호 #{num}")
            continue
        prod = BY_N[n]
        tail = text[m.end(): m.end() + 40]
        # 번호 뒤에 이름이 바로 붙어 있으면 이름 첫 토큰과 비교
        name_tok = re.match(r"\s*([A-Za-z가-힣][^\s,()·<>]{1,20})", tail)
        if name_tok:
            tok = name_tok.group(1)
            full = f"{prod['name']} {prod.get('nameEn', '')}".lower()
            if not full.replace(" ", "").startswith(tok.lower().replace(" ", "")[:4]) and tok.lower() not in full:
                warnings.append(f"{where}: #{num} 뒤 이름 '{tok}' ≠ 실제 제품명 '{prod['name']}'")
        # 가격대 표기 검사
        pm = PRICE_RE.search(tail)
        if pm:
            claimed = int(pm.group(1))
            actual = price_bucket(prod.get("krw"))
            if actual is not None and claimed != actual:
                warnings.append(
                    f"{where}: #{num} 가격대 '약 {claimed}만원대' ≠ 실제 약 {actual}만원대({prod['krw']:,}원)"
                )


def main() -> int:
    strict = "--strict" in sys.argv
    errors: list[str] = []
    warnings: list[str] = []

    for qi in QNA_ITEMS:
        where = f"qna.json:{qi.get('id')}"
        blob = f"{qi.get('question', '')} {qi.get('answer', '')}"
        check_text(blob, where, errors, warnings)
        for lk in qi.get("links", []):
            href = str(lk.get("href", ""))
            m = re.match(r"^/p/(\d+)/$", href)
            if not m:
                continue
            n = int(m.group(1))
            if n not in BY_N:
                errors.append(f"{where}: 링크 {href} 대상 제품 없음")
                continue
            prod = BY_N[n]
            label = str(lk.get("label", ""))
            lm = HASH_RE.match(label)
            if lm and int(lm.group(1)) != n:
                errors.append(f"{where}: 링크 이름표 '{label}' 의 번호가 href {href} 와 다름")
            elif label:
                name_part = HASH_RE.sub("", label).strip()
                if name_part and name_part not in prod["name"] and prod["name"] not in name_part:
                    warnings.append(f"{where}: 링크 이름표 '{label}' ≠ 실제 제품명 '{prod['name']}'")

    for f in ROOT.rglob("*.html"):
        rel = f.relative_to(ROOT)
        if rel.parts[0] in SKIP or len(rel.parts) == 1:
            continue
        text = BLOCK_RE.sub(" ", f.read_text(encoding="utf-8"))
        text = TAG_RE.sub(" ", text)
        check_text(text, str(rel), errors, warnings)

    print(f"검사: Q&A {len(QNA_ITEMS)}건, 제품 {len(PRODUCTS)}개, HTML 문서")
    for w in warnings:
        print("  경고:", w)
    for e in errors:
        print("  오류:", e)
    if errors or (strict and warnings):
        print(f"FAIL — 오류 {len(errors)}건, 경고 {len(warnings)}건")
        return 1
    print(f"OK — 오류 0건, 경고 {len(warnings)}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())

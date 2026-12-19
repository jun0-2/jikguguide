#!/usr/bin/env python3
"""전 사이트 <img> alt 태그 전수 감사.

    python3 tools/audit_alt_tags.py [--json tmp/alt_audit_report.json]

검사 항목
- alt 속성이 아예 없는 <img> (missing alt) → 0 이어야 한다.
- alt="" 인 <img> 가 진짜 장식용(aria-hidden="true")인지 → 비장식 empty alt → 0 이어야 한다.
- 고도화된 alt(네이버 연관검색어 결합) 적용 건수와 유형별 샘플.
- 카테고리 키워드가 data/naver_keywords.json 의 네이버 조사 키워드에 있는지 확인.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"tools", ".git", "__pycache__", "node_modules"}
SKIP_FILES = {"naver6a5a37259f0a71cdc85879b508aacb86.html", "7c9e2a4b1d8f3056a2c4e6b8d0f1a3c5.txt"}
IMG_RE = re.compile(r"<img\b[^>]*>", re.S)
ATTR_RE = re.compile(r'\b([\w:-]+)\s*=\s*"([^"]*)"')
ALT_RE = re.compile(r'\balt\s*=\s*("([^"]*)"|\'([^\']*)\')', re.S)


def page_kind(rel: Path) -> str:
    parts = rel.parts
    if not parts:
        return "other"
    if len(parts) == 1:
        return "home"
    head = parts[0]
    if head == "p":
        return "product"
    if head == "c":
        return "category"
    if head in ("brands", "curations", "magazine", "guide", "calculator", "tracking", "sizechart",
                "qna", "privacy"):
        return head
    return "other"


def classify(alt: str, src: str, kind: str) -> str:
    if alt == "":
        return "decorative-empty"
    if alt.startswith("직구가이드 로고 — "):
        return "logo-upgraded"
    if alt.endswith("실측 이미지") and "알리익스프레스 직구" in alt:
        return "product-main-upgraded"
    if alt.endswith(" · 알리 직구 추천)"):
        return "product-card-upgraded"
    if alt.endswith(" · 알리 추천)"):
        return "brand-card-upgraded"
    return "other:" + alt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    ap.add_argument("--samples", type=int, default=3)
    args = ap.parse_args()

    data = json.loads((ROOT / "data" / "naver_keywords.json").read_text(encoding="utf-8"))
    known_keywords = set()
    for c in data.get("categories", {}).values():
        known_keywords.add(c.get("keyword", ""))
        known_keywords.update(c.get("keywords", []))
    for b in data.get("brands", {}).values():
        known_keywords.add(b.get("keyword", ""))
        known_keywords.update(b.get("keywords", []))
    for s in data.get("subtypes", []):
        known_keywords.add(s.get("keyword", ""))

    files = []
    for f in sorted(ROOT.rglob("*.html")):
        rel = f.relative_to(ROOT)
        if f.name in SKIP_FILES or any(p in SKIP_DIRS for p in rel.parts[:-1]):
            continue
        files.append(f)

    total = 0
    missing: list[tuple[str, str]] = []
    empty_decorative: list[tuple[str, str]] = []
    empty_non_decorative: list[tuple[str, str]] = []
    kinds: collections.Counter = collections.Counter()
    kinds_by_page: collections.Counter = collections.Counter()
    samples: dict[str, list[tuple[str, str]]] = collections.defaultdict(list)
    unknown_kw: collections.Counter = collections.Counter()
    alt_dupes: collections.Counter = collections.Counter()

    for f in files:
        rel = str(f.relative_to(ROOT))
        kind = page_kind(f.relative_to(ROOT))
        text = f.read_text(encoding="utf-8")
        for tag in IMG_RE.findall(text):
            total += 1
            attrs = dict(ATTR_RE.findall(tag))
            src = attrs.get("src", "")
            m = ALT_RE.search(tag)
            if not m:
                missing.append((rel, tag[:160]))
                continue
            alt = m.group(2) if m.group(2) is not None else m.group(3)
            alt_dupes[alt] += 1
            if alt.strip() == "":
                if attrs.get("aria-hidden") == "true":
                    empty_decorative.append((rel, tag[:160]))
                    kinds["decorative-empty"] += 1
                else:
                    empty_non_decorative.append((rel, tag[:160]))
                continue
            cat = classify(alt, src, kind)
            if cat.startswith("other:"):
                unknown_kw[alt] += 1
            kinds[cat] += 1
            kinds_by_page[(kind, cat)] += 1
            if len(samples[cat]) < args.samples and (rel, alt) not in samples[cat]:
                samples[cat].append((rel, alt))

    print("=" * 60)
    print(f"파일 {len(files)}개 · <img> 총 {total}개")
    print(f"missing alt : {len(missing)}")
    print(f"empty alt (장식용 aria-hidden=true) : {len(empty_decorative)}")
    print(f"empty alt (비장식 — 0이어야 함) : {len(empty_non_decorative)}")
    print("-" * 60)
    print("유형별 건수")
    for k, v in kinds.most_common():
        print(f"  {k:26s} {v}")
    print("-" * 60)
    print("유형별 샘플")
    for k, items in samples.items():
        for rel, alt in items:
            print(f"  [{k}] {rel} :: {alt}")
    if unknown_kw:
        print("-" * 60)
        print("고도화 패턴 외 alt:", len(unknown_kw), "종")
        for a, c in unknown_kw.most_common(10):
            print(f"  {c}x {a}")
    # 네이버 조사 키워드와 매칭 확인 (alt 에서 괄호/패턴 안 키워드 추출)
    matched = 0
    checked = 0
    for alt in alt_dupes:
        m = re.match(r"^.+ \((.+?) · 알리 직구 추천\)$", alt) or re.match(r"^.+ - 알리익스프레스 직구 (.+) 실측 이미지$", alt)
        if not m:
            continue
        checked += 1
        kw = m.group(1)
        if kw in known_keywords:
            matched += 1
        else:
            unknown_kw[kw] += 1
    print("-" * 60)
    print(f"네이버 조사 키워드 매칭: {matched}/{checked}")
    if missing or empty_non_decorative:
        print("FAIL")
    else:
        print("PASS — missing alt 0, 비장식 empty alt 0")
    report = {
        "files": len(files), "images": total, "missingAlt": len(missing),
        "emptyAltDecorative": len(empty_decorative), "emptyAltNonDecorative": len(empty_non_decorative),
        "byKind": dict(kinds), "samples": {k: v for k, v in samples.items()},
        "keywordsMatched": matched, "keywordsChecked": checked,
    }
    if args.json:
        out = Path(args.json)
        if not out.is_absolute():
            out = ROOT.parent / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print("report:", out)
    return 0 if not missing and not empty_non_decorative else 1


if __name__ == "__main__":
    sys.exit(main())

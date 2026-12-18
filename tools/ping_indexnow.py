#!/usr/bin/env python3
"""IndexNow 전송 — sitemap_state.json 의 diff 로 '바뀐 URL' 만 검색엔진에 알린다.

    python3 tools/ping_indexnow.py            # 실제 전송
    python3 tools/ping_indexnow.py --dry-run  # 전송 없이 대상만 확인

준비물
- data/site_meta.json 의 indexNow.key  → 사이트 루트의 {key}.txt 파일 내용과 같아야 한다.
  (build_pages.py 가 해당 파일을 자동 생성한다)
- 사이트가 실제로 배포되어 {keyLocation} 이 200 으로 열려야 한다.

동작
1. data/sitemap_state.json 에서 URL 별 콘텐츠 해시를 읽는다.
2. data/indexnow_state.json 의 notified 해시와 다른 URL 만 모은다.
3. https://api.indexnow.org/indexnow 에 {host, key, keyLocation, urlList} POST (최대 10,000개/회).
4. 200/202 응답을 받은 URL 만 notified 로 기록한다.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from site_data import META, SITE

ROOT = Path(__file__).resolve().parent.parent
SITEMAP_STATE = ROOT / "data" / "sitemap_state.json"
INDEXNOW_STATE = ROOT / "data" / "indexnow_state.json"
BATCH = 1000


def _load(path: Path, default: dict) -> dict:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def changed_urls() -> list[str]:
    sitemap = _load(SITEMAP_STATE, {"urls": {}})
    notified = _load(INDEXNOW_STATE, {"notified": {}}).get("notified", {})
    out = []
    for url, info in (sitemap.get("urls") or {}).items():
        if notified.get(url) != info.get("hash"):
            out.append(url)
    return sorted(out)


def post(urls: list[str], dry_run: bool = False) -> tuple[int, str]:
    cfg = META.get("indexNow") or {}
    key = cfg.get("key")
    key_location = cfg.get("keyLocation")
    host = cfg.get("host") or SITE.replace("https://", "").rstrip("/")
    endpoint = cfg.get("endpoint", "https://api.indexnow.org/indexnow")
    if not key or not key_location:
        return 0, "data/site_meta.json 에 indexNow.key/keyLocation 이 없습니다"
    if dry_run:
        return 0, "dry-run"
    body = json.dumps({"host": host, "key": key, "keyLocation": key_location, "urlList": urls}).encode("utf-8")
    req = urllib.request.Request(
        endpoint, data=body, headers={"Content-Type": "application/json; charset=utf-8"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.status, res.read().decode("utf-8", "replace")[:200]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]
    except Exception as e:  # 네트워크 오류
        return 0, str(e)


def main() -> int:
    dry = "--dry-run" in sys.argv
    urls = changed_urls()
    print(f"IndexNow 대상: {len(urls)}개 URL" + (" (dry-run)" if dry else ""))
    for u in urls[:10]:
        print("  ", u)
    if len(urls) > 10:
        print(f"   … 외 {len(urls) - 10}개")
    if not urls:
        print("바뀐 URL 이 없어 전송하지 않습니다.")
        return 0

    sitemap = _load(SITEMAP_STATE, {"urls": {}})
    sent: list[str] = []
    for i in range(0, len(urls), BATCH):
        batch = urls[i: i + BATCH]
        code, msg = post(batch, dry)
        print(f"  POST {len(batch)}개 → HTTP {code} {msg}")
        if dry:
            return 0
        if code in (200, 202):
            sent.extend(batch)
        else:
            print("  전송 실패 — indexnow_state.json 은 성공한 URL 만 기록합니다.")

    if sent:
        state = _load(INDEXNOW_STATE, {"notified": {}})
        notified = state.get("notified", {})
        for u in sent:
            notified[u] = (sitemap.get("urls", {}).get(u) or {}).get("hash", "")
        INDEXNOW_STATE.write_text(
            json.dumps(
                {
                    "note": "IndexNow 로 전송에 성공한 URL 의 콘텐츠 해시. build_sitemap.py 의 해시와 다르면 다시 보낸다.",
                    "notified": dict(sorted(notified.items())),
                },
                ensure_ascii=False,
                indent=1,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"성공 {len(sent)}개 → data/indexnow_state.json 기록")
    return 0


if __name__ == "__main__":
    sys.exit(main())

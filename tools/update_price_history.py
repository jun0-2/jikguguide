#!/usr/bin/env python3
"""실측 가격 히스토리 누적기 — site/data/price_history.json

알리익스프레스 판매 페이지에서 **실제로 확인한**(실측) 날짜별 가격만 누적한다.
가짜·추정 가격 포인트는 절대 만들지 않는다.

    # 매일 루틴: 오늘 실측 원본(tmp/ali_batch_YYYYMMDD_raw.json)을 반영
    python3 tools/update_price_history.py --date 2026-12-25 --raw ../tmp/ali_batch_1225_raw.json

    # 실측 원본이 없을 때: products.json 에서 오늘 확인일(priceCheckedAt)이 적힌 제품을 반영
    python3 tools/update_price_history.py --date 2026-12-25 --from-products

    # 초기 구축(과거 실측 원본 일괄 반영): {date: {pid: {"krw": n, "item": "..."}}}
    python3 tools/update_price_history.py --obs-json ../tmp/price_history_obs_1224.json

저장 구조
    {
      "updated": "YYYY-MM-DD",
      "note": "...",
      "history": { "001": [ {"date": "2026-12-18", "krw": 111200}, ... ], ... }
    }

규칙
- 같은 날짜에 여러 번 들어오면 마지막 값으로 덮어쓴다(하루 1포인트).
- 제품의 현재 `itemId` 와 다른 상품에서 나온 기록(교체 전 상품)은 남기지 않는다.
- krw 는 1원 이상의 정수만 받는다.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # site/
WORKSPACE = ROOT.parent
PRODUCTS_PATH = ROOT / "data" / "products.json"
HISTORY_PATH = ROOT / "data" / "price_history.json"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def load_products() -> dict[str, dict]:
    data = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))
    return {str(p["id"]): p for p in data.get("products", [])}


def load_history() -> dict:
    if HISTORY_PATH.exists():
        return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    return {
        "updated": "",
        "note": "알리익스프레스 상품 페이지에서 직접 확인한 실측 판매가만 날짜별로 누적합니다. 옵션·세일·환율에 따라 결제 금액은 달라질 수 있습니다.",
        "history": {},
    }


def _krw(value) -> int | None:
    try:
        n = int(round(float(value)))
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def merge_entry(history: dict, pid: str, date: str, krw: int, item: str = "") -> None:
    """history[pid] 에 (date, krw) 포인트를 넣는다. item 이 현재 itemId 와 다르면 버린다."""
    if not DATE_RE.match(date):
        raise SystemExit(f"날짜 형식이 잘못되었습니다: {date}")
    pid = str(pid).zfill(3)
    points = [p for p in history["history"].get(pid, []) if p.get("date") != date]
    point = {"date": date, "krw": int(krw)}
    if item:
        point["item"] = str(item)
    points.append(point)
    points.sort(key=lambda p: p["date"])
    history["history"][pid] = points


def prune_other_items(history: dict, products: dict[str, dict]) -> int:
    """현재 itemId 와 다른 상품에서 기록된 포인트를 제거한다(교체 전 상품의 가격 이력 방지)."""
    removed = 0
    for pid, points in list(history["history"].items()):
        cur = products.get(pid)
        cur_item = str((cur or {}).get("itemId") or "")
        keep = [p for p in points if not p.get("item") or not cur_item or str(p["item"]) == cur_item]
        removed += len(points) - len(keep)
        if keep:
            history["history"][pid] = keep
        else:
            history["history"].pop(pid, None)
    return removed


def add_raw(history: dict, raw_path: Path, date: str, products: dict[str, dict]) -> int:
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    added = 0
    for key, rec in raw.items():
        if not isinstance(rec, dict):
            continue
        if rec.get("un") or rec.get("inel"):
            continue
        krw = _krw(rec.get("krw"))
        if not krw:
            continue
        pid = str(key).zfill(3)
        if pid not in products:
            continue
        item = str(rec.get("item") or products[pid].get("itemId") or "")
        merge_entry(history, pid, date, krw, item)
        added += 1
    return added


def add_from_products(history: dict, date: str, products: dict[str, dict]) -> int:
    """products.json 기준 보충 — 그 날짜에 이미 실측 원본에서 들어온 포인트가 있으면 덮어쓰지 않는다."""
    added = 0
    for pid, p in products.items():
        if str(p.get("priceCheckedAt") or "") != date:
            continue
        if any(pt.get("date") == date for pt in history["history"].get(pid, [])):
            continue
        krw = _krw(p.get("krw"))
        if not krw:
            continue
        merge_entry(history, pid, date, krw, str(p.get("itemId") or ""))
        added += 1
    return added


def add_obs_json(history: dict, path: Path) -> int:
    obs = json.loads(path.read_text(encoding="utf-8"))
    added = 0
    for date, items in obs.items():
        if not DATE_RE.match(str(date)):
            continue
        for key, rec in items.items():
            if not isinstance(rec, dict):
                continue
            krw = _krw(rec.get("krw"))
            if not krw:
                continue
            merge_entry(history, str(key).zfill(3), date, krw, str(rec.get("item") or ""))
            added += 1
    return added


def finalize(history: dict, products: dict[str, dict]) -> dict:
    removed = prune_other_items(history, products)
    # 사이트에 현재 존재하는 제품만 남긴다
    history["history"] = {k: v for k, v in history["history"].items() if k in products and v}
    dates = [p["date"] for pts in history["history"].values() for p in pts]
    history["updated"] = max(dates) if dates else ""
    HISTORY_PATH.write_text(json.dumps(history, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    multi = sum(1 for pts in history["history"].values() if len(pts) >= 2)
    single = sum(1 for pts in history["history"].values() if len(pts) == 1)
    print(f"price_history: 제품 {len(history['history'])}개 · 포인트 {len(dates)}개 "
          f"(2개 이상 {multi} · 1개 {single}) · 교체 전 상품 포인트 제거 {removed} · updated {history['updated']}")
    return history


def main() -> int:
    ap = argparse.ArgumentParser(description="실측 가격 히스토리 누적기")
    ap.add_argument("--date", default="", help="관측 날짜 YYYY-MM-DD (--raw·--from-products 와 함께)")
    ap.add_argument("--raw", default="", help="실측 원본 JSON (tmp/ali_batch_YYYYMMDD_raw.json)")
    ap.add_argument("--from-products", action="store_true",
                    help="products.json 에서 priceCheckedAt 이 --date 인 제품을 반영")
    ap.add_argument("--obs-json", default="", help="{date: {pid: {krw,item}}} 일괄 반영(초기 구축용)")
    args = ap.parse_args()

    products = load_products()
    history = load_history()
    added = 0

    if args.obs_json:
        p = Path(args.obs_json)
        if not p.is_absolute():
            p = (WORKSPACE / p) if (WORKSPACE / p).exists() else p
        added += add_obs_json(history, p)

    if args.raw or args.from_products:
        if not DATE_RE.match(args.date):
            raise SystemExit("--raw / --from-products 를 쓰려면 --date YYYY-MM-DD 가 필요합니다.")
    if args.raw:
        p = Path(args.raw)
        if not p.is_absolute():
            p = (WORKSPACE / p) if (WORKSPACE / p).exists() else (ROOT / p)
        added += add_raw(history, p, args.date, products)
    if args.from_products:
        added += add_from_products(history, args.date, products)

    if not (args.obs_json or args.raw or args.from_products):
        ap.print_help()
        return 1

    finalize(history, products)
    print(f"반영한 실측 포인트: {added}개")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

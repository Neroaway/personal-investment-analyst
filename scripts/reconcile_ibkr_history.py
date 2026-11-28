#!/usr/bin/env python3
"""Merge IBKR history batches, detect coverage gaps, deduplicate, and calculate cost.

Run with ``--help`` for usage. Input: ``trade_batches`` (each with
coverage_start, coverage_end, trades) plus every top-level field accepted by
calculate_adjusted_cost.py except history_coverage_start/end.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Iterable

# Make the sibling module importable even under `python -I` or when imported
# from another working directory (Claude, Antigravity and Codex all differ here).
sys.path.insert(0, str(Path(__file__).resolve().parent))

from calculate_adjusted_cost import calculate_adjusted_cost, normalize_side, parse_date  # noqa: E402


def _trade_key(trade: dict[str, Any]) -> tuple[Any, ...]:
    execution_id = trade.get("execution_id") or trade.get("trade_id")
    if execution_id:
        return ("id", str(execution_id))
    try:
        side = normalize_side(trade.get("side"))
    except ValueError:
        side = str(trade.get("side", "")).upper()
    try:
        trade_date = parse_date(trade.get("date"), "trade.date").isoformat()
    except ValueError:
        trade_date = str(trade.get("date"))
    return (
        "composite",
        trade_date,
        str(trade.get("symbol", "")).upper(),
        side,
        str(trade.get("quantity")),
        str(trade.get("price")),
        str(trade.get("commission", 0)),
        str(trade.get("currency", "")).upper(),
    )


def reconcile_history(bundle: dict[str, Any]) -> dict[str, Any]:
    batches = bundle.get("trade_batches") or []
    if not isinstance(batches, list) or not batches:
        raise ValueError("trade_batches 必须是非空数组")

    intervals: list[tuple[date, date]] = []
    merged: list[dict[str, Any]] = []
    seen_ids: set[tuple[Any, ...]] = set()
    # Composite keys cannot tell two genuine identical fills apart, so the merged
    # count for each composite key is the maximum count seen in any single batch.
    composite_kept: Counter[tuple[Any, ...]] = Counter()
    duplicates_removed = 0
    used_composite_key = False
    out_of_window: list[str] = []

    for batch_index, batch in enumerate(batches):
        start = parse_date(batch.get("coverage_start"), "trade_batch.coverage_start")
        end = parse_date(batch.get("coverage_end"), "trade_batch.coverage_end")
        if end < start:
            raise ValueError("trade_batch.coverage_end 早于 coverage_start")
        intervals.append((start, end))
        batch_composite: Counter[tuple[Any, ...]] = Counter()
        for trade in batch.get("trades") or []:
            trade_date = parse_date(trade.get("date"), "trade.date")
            if not start <= trade_date <= end:
                out_of_window.append(f"batch {batch_index}: {trade_date.isoformat()}")
            key = _trade_key(trade)
            if key[0] == "id":
                if key in seen_ids:
                    duplicates_removed += 1
                    continue
                seen_ids.add(key)
                merged.append(trade)
                continue
            used_composite_key = True
            batch_composite[key] += 1
            if batch_composite[key] > composite_kept[key]:
                composite_kept[key] += 1
                merged.append(trade)
            else:
                duplicates_removed += 1

    intervals.sort()
    collapsed: list[list[date]] = []
    for start, end in intervals:
        if not collapsed or start > collapsed[-1][1] + timedelta(days=1):
            collapsed.append([start, end])
        else:
            collapsed[-1][1] = max(collapsed[-1][1], end)

    gaps: list[dict[str, str]] = []
    for left, right in zip(collapsed, collapsed[1:]):
        gaps.append(
            {
                "start": (left[1] + timedelta(days=1)).isoformat(),
                "end": (right[0] - timedelta(days=1)).isoformat(),
            }
        )

    payload = {key: value for key, value in bundle.items() if key != "trade_batches"}
    payload["trades"] = sorted(merged, key=lambda item: parse_date(item.get("date"), "trade.date"))
    payload["history_coverage_start"] = collapsed[0][0].isoformat()
    payload["history_coverage_end"] = collapsed[-1][1].isoformat()
    # A gap the caller already knows about must never be cleared by the merge.
    payload["history_has_gaps"] = bool(gaps) or bool(bundle.get("history_has_gaps", False))
    calculation = calculate_adjusted_cost(payload)

    reconciliation = {
        "batch_count": len(batches),
        "input_trade_count": sum(len(batch.get("trades") or []) for batch in batches),
        "merged_trade_count": len(merged),
        "duplicates_removed": duplicates_removed,
        "deduplication_used_composite_key": used_composite_key,
        "coverage_intervals": [
            {"start": start.isoformat(), "end": end.isoformat()} for start, end in collapsed
        ],
        "coverage_gaps": gaps,
        "trades_outside_batch_window": out_of_window,
    }
    if used_composite_key:
        calculation["warnings"].append("部分交易无 execution_id，跨批次去重使用组合键（按单批次最大出现次数保留）")
    if out_of_window:
        calculation["warnings"].append("部分交易日期不在其所属批次的覆盖区间内，请核对批次 coverage_start/end")
    return {"reconciliation": reconciliation, "calculation": calculation}


def _load(path: str) -> dict[str, Any]:
    if path == "-":
        return json.load(sys.stdin)
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="合并并对账分段获取的 IBKR 历史，然后计算生命周期成本")
    parser.add_argument("input", help="批次 JSON 文件；使用 - 从 stdin 读取")
    parser.add_argument("--pretty", action="store_true", help="格式化 JSON 输出")
    args = parser.parse_args(argv)
    try:
        result = reconcile_history(_load(args.input))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

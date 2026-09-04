#!/usr/bin/env python3
"""Merge IBKR history batches, detect coverage gaps, deduplicate, and calculate cost."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

from calculate_adjusted_cost import calculate_adjusted_cost


def _date(value: Any, field: str) -> date:
    if not value:
        raise ValueError(f"缺少日期：{field}")
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()
    except ValueError as exc:
        raise ValueError(f"{field} 必须是 ISO 日期") from exc


def _trade_key(trade: dict[str, Any]) -> tuple[Any, ...]:
    execution_id = trade.get("execution_id") or trade.get("trade_id")
    if execution_id:
        return ("id", str(execution_id))
    return (
        "composite",
        trade.get("date"),
        str(trade.get("symbol", "")).upper(),
        str(trade.get("side", "")).upper(),
        str(trade.get("quantity")),
        str(trade.get("price")),
        str(trade.get("commission", 0)),
        str(trade.get("currency", "")),
    )


def reconcile_history(bundle: dict[str, Any]) -> dict[str, Any]:
    batches = bundle.get("trade_batches") or []
    if not isinstance(batches, list) or not batches:
        raise ValueError("trade_batches 必须是非空数组")

    intervals: list[tuple[date, date]] = []
    merged: list[dict[str, Any]] = []
    seen_from_batch: dict[tuple[Any, ...], int] = {}
    duplicates_removed = 0
    used_composite_key = False

    for batch_index, batch in enumerate(batches):
        start = _date(batch.get("coverage_start"), "trade_batch.coverage_start")
        end = _date(batch.get("coverage_end"), "trade_batch.coverage_end")
        if end < start:
            raise ValueError("trade_batch.coverage_end 早于 coverage_start")
        intervals.append((start, end))
        for trade in batch.get("trades") or []:
            key = _trade_key(trade)
            used_composite_key = used_composite_key or key[0] == "composite"
            previous_batch = seen_from_batch.get(key)
            if previous_batch is not None and previous_batch != batch_index:
                duplicates_removed += 1
                continue
            seen_from_batch[key] = batch_index
            merged.append(trade)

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
    payload["trades"] = sorted(merged, key=lambda item: str(item.get("date", "")))
    payload["history_coverage_start"] = collapsed[0][0].isoformat()
    payload["history_coverage_end"] = collapsed[-1][1].isoformat()
    payload["history_has_gaps"] = bool(gaps)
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
    }
    if used_composite_key:
        calculation["warnings"].append("部分交易无 execution_id，跨批次去重使用组合键")
    return {"reconciliation": reconciliation, "calculation": calculation}


def _load(path: str) -> dict[str, Any]:
    if path == "-":
        return json.load(sys.stdin)
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="合并并对账分段获取的 IBKR 历史")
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

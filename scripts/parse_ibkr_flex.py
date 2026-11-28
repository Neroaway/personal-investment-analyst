#!/usr/bin/env python3
"""Convert IBKR Flex Query XML exports into a reconcile_ibkr_history.py bundle.

IBKR limits one Flex Query run to 365 days, so pass every yearly export since
account opening; each FlexStatement becomes one trade batch whose coverage is
the statement's fromDate..toDate.

The parser never asserts completeness: the *_complete_since_inception flags
are always written as false. Set them to true only after verifying coverage,
dividends and corporate actions as described in
references/ibkr-data-completeness.md.

Recommended Flex Query sections: Account Information, Trades (Execution level),
Open Positions, Cash Transactions, Corporate Actions, Transfers.

Run with ``--help`` for usage. Standard library only; no network access.
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))

from calculate_adjusted_cost import parse_date  # noqa: E402

try:  # defusedxml protects against entity-expansion attacks when available.
    from defusedxml import ElementTree as ET  # type: ignore
except ImportError:  # pragma: no cover - depends on environment
    import xml.etree.ElementTree as ET  # noqa: N817


DIVIDEND_TYPES = {"DIVIDENDS", "PAYMENT IN LIEU OF DIVIDENDS", "WITHHOLDING TAX"}
SKIPPED_TRADE_LEVELS = {"CLOSED_LOT", "SYMBOL_SUMMARY", "ASSET_SUMMARY", "WASH_SALE", "SUMMARY"}


def _iso(value: Any, field: str) -> str | None:
    if value in (None, ""):
        return None
    return parse_date(value, field).isoformat()


def _abs_text(value: Any) -> str:
    text = str(value or "0").replace(",", "").strip() or "0"
    return text[1:] if text.startswith("-") else text


def _matches(element: Any, symbol: str | None) -> bool:
    return not symbol or str(element.get("symbol", "")).upper() == symbol


def _trade_rows(statement: Any) -> list[Any]:
    rows = list(statement.iter("Trade"))
    has_execution_rows = any(row.get("levelOfDetail", "").upper() == "EXECUTION" for row in rows)
    selected = []
    for row in rows:
        level = row.get("levelOfDetail", "").upper()
        if level in SKIPPED_TRADE_LEVELS:
            continue
        if has_execution_rows and level not in ("", "EXECUTION"):
            continue  # ORDER rows aggregate the EXECUTION rows already kept
        selected.append(row)
    return selected


def parse_flex_files(paths: Iterable[str], symbol: str | None = None, account: str | None = None) -> dict[str, Any]:
    symbol = symbol.upper() if symbol else None
    warnings: list[str] = []
    statements: list[Any] = []
    for path in paths:
        root = ET.parse(path).getroot()
        found = list(root.iter("FlexStatement"))
        if not found:
            raise ValueError(f"{path} 中没有 FlexStatement；请确认导出的是 Flex Query XML")
        statements.extend(found)

    accounts = {statement.get("accountId") for statement in statements if statement.get("accountId")}
    if account:
        statements = [s for s in statements if s.get("accountId") == account]
        if not statements:
            raise ValueError(f"文件中没有账户 {account} 的 FlexStatement")
    elif len(accounts) > 1:
        raise ValueError(f"文件包含多个账户 {sorted(accounts)}；请用 --account 指定一个")

    inception: str | None = None
    base_currency: str | None = None
    batches: list[dict[str, Any]] = []
    dividends: list[dict[str, Any]] = []
    actions: list[dict[str, Any]] = []
    transfers: list[dict[str, Any]] = []
    cancellations: list[dict[str, Any]] = []
    latest_end: str | None = None
    latest_statement: Any = None

    for statement in statements:
        info = statement.find("AccountInformation")
        if info is not None:
            opened = _iso(info.get("dateOpened"), "AccountInformation.dateOpened")
            if opened and inception and opened != inception:
                warnings.append(f"不同报表中的 dateOpened 不一致：{inception} vs {opened}")
            inception = inception or opened
            base_currency = base_currency or info.get("currency")

        start = _iso(statement.get("fromDate"), "FlexStatement.fromDate")
        end = _iso(statement.get("toDate"), "FlexStatement.toDate")
        if not start or not end:
            raise ValueError("FlexStatement 缺少 fromDate/toDate，无法确定覆盖区间")
        if latest_end is None or end > latest_end:
            latest_end, latest_statement = end, statement

        trades: list[dict[str, Any]] = []
        for row in _trade_rows(statement):
            if not _matches(row, symbol):
                continue
            side_text = row.get("buySell", "").upper()
            record = {
                "date": _iso(row.get("tradeDate") or row.get("dateTime"), "Trade.tradeDate"),
                "symbol": row.get("symbol"),
                "side": side_text.split(" ")[0],
                "quantity": _abs_text(row.get("quantity")),
                "price": _abs_text(row.get("tradePrice")),
                "gross_amount": _abs_text(row.get("proceeds")),
                "commission": _abs_text(row.get("ibCommission")),
                "commission_currency": row.get("ibCommissionCurrency") or row.get("currency"),
                "fees": _abs_text(row.get("taxes")),
                "currency": row.get("currency"),
                "fx_rate_to_base": row.get("fxRateToBase"),
                "multiplier": row.get("multiplier") or "1",
                "execution_id": row.get("ibExecID") or row.get("tradeID") or row.get("transactionID"),
                "asset_category": row.get("assetCategory"),
            }
            if "(CA.)" in side_text or row.get("transactionType", "").upper().endswith("CANCEL"):
                cancellations.append(record)
                continue
            trades.append(record)
        batches.append({"coverage_start": start, "coverage_end": end, "trades": trades})

        for row in statement.iter("CashTransaction"):
            kind = row.get("type", "").upper()
            if kind not in DIVIDEND_TYPES or not row.get("symbol") or not _matches(row, symbol):
                continue
            if row.get("levelOfDetail", "").upper() == "SUMMARY":
                continue
            dividends.append(
                {
                    "date": _iso(row.get("dateTime") or row.get("settleDate") or row.get("reportDate"), "CashTransaction.dateTime"),
                    "symbol": row.get("symbol"),
                    "type": row.get("type"),
                    "net_amount": row.get("amount"),
                    "currency": row.get("currency"),
                    "fx_rate_to_base": row.get("fxRateToBase"),
                    "transaction_id": row.get("transactionID"),
                }
            )

        for row in statement.iter("CorporateAction"):
            if not _matches(row, symbol):
                continue
            actions.append(
                {
                    "date": _iso(row.get("reportDate") or row.get("dateTime"), "CorporateAction.dateTime"),
                    "symbol": row.get("symbol"),
                    "type": row.get("type"),
                    "description": row.get("actionDescription") or row.get("description"),
                    "share_adjustment": row.get("quantity") or "0",
                    "currency": row.get("currency"),
                    "fx_rate_to_base": row.get("fxRateToBase"),
                    "needs_review": True,
                }
            )

        for row in statement.iter("Transfer"):
            if not _matches(row, symbol):
                continue
            transfers.append(
                {
                    "date": _iso(row.get("date") or row.get("dateTime"), "Transfer.date"),
                    "symbol": row.get("symbol"),
                    "direction": row.get("direction"),
                    "quantity": row.get("quantity"),
                    "description": row.get("description"),
                }
            )

    # Deduplicate cash transactions that appear in overlapping statements.
    unique_dividends: dict[Any, dict[str, Any]] = {}
    for item in dividends:
        key = item["transaction_id"] or (item["date"], item["symbol"], item["type"], item["net_amount"])
        unique_dividends[key] = item

    current_position: dict[str, Any] | None = None
    if symbol and latest_statement is not None:
        section = latest_statement.find("OpenPositions")
        if section is None:
            warnings.append("最新报表未包含 Open Positions，需从 IBKR 持仓接口补充 current_position")
        else:
            rows = [r for r in section.iter("OpenPosition") if _matches(r, symbol)]
            summary_rows = [r for r in rows if r.get("levelOfDetail", "").upper() != "LOT"]
            quantity = sum((Decimal(str(r.get("position") or 0)) for r in summary_rows), Decimal("0"))
            current_position = {"quantity": str(quantity), "as_of": latest_end, "source": "Flex OpenPositions"}

    if not inception:
        warnings.append("报表中没有 AccountInformation.dateOpened；须从账户资料确认开户日，不得用首笔交易代替")
    if actions:
        warnings.append("存在公司行动：share_adjustment 直接取自 Flex quantity，拆股请改为 ratio 并逐条复核")
    if transfers:
        warnings.append("存在转仓记录：转入持仓缺少原始成本时，结果只能为 Level C")
    if cancellations:
        warnings.append(f"发现 {len(cancellations)} 条取消/更正交易，已排除在 trades 外，需人工核对原始成交是否也应剔除")

    bundle: dict[str, Any] = {
        "source": "ibkr_flex_query_xml",
        "symbol": symbol,
        "account_inception_date": inception,
        "as_of_date": latest_end,
        "base_currency": base_currency or "USD",
        "trade_batches": sorted(batches, key=lambda b: b["coverage_start"]),
        "dividends": sorted(unique_dividends.values(), key=lambda d: d["date"] or ""),
        "corporate_actions": actions,
        "transfers": transfers,
        "cancelled_or_corrected_trades": cancellations,
        "trades_complete_since_inception": False,
        "dividends_complete_since_inception": False,
        "corporate_actions_complete_since_inception": False,
        "parser_warnings": warnings,
    }
    if current_position is not None:
        bundle["current_position"] = current_position
    return bundle


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把 IBKR Flex Query XML 转成 reconcile_ibkr_history.py 的输入 JSON")
    parser.add_argument("inputs", nargs="+", help="一个或多个 Flex Query XML 文件（每份最长 365 天）")
    parser.add_argument("--symbol", help="只保留该证券（建议总是指定）")
    parser.add_argument("--account", help="文件包含多个账户时指定 accountId")
    parser.add_argument("--output", help="输出 JSON 路径；省略则打印到 stdout")
    args = parser.parse_args(argv)
    try:
        bundle = parse_flex_files(args.inputs, symbol=args.symbol, account=args.account)
    except (ValueError, OSError, ET.ParseError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    rendered = json.dumps(bundle, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

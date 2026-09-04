#!/usr/bin/env python3
"""Calculate IBKR lifetime adjusted cost from normalized JSON input.

The script performs no network access. It deliberately requires explicit coverage
and completeness assertions before labeling a result Level A or B.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Iterable


ZERO = Decimal("0")
MONEY_QUANT = Decimal("0.000001")


def _decimal(value: Any, field: str, default: Decimal | None = None) -> Decimal:
    if value is None and default is not None:
        return default
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{field} 必须是数值，收到 {value!r}") from exc


def _date(value: Any, field: str) -> date:
    if not value:
        raise ValueError(f"缺少必填日期字段：{field}")
    text = str(value).strip()
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        try:
            return date.fromisoformat(text[:10])
        except ValueError as exc:
            raise ValueError(f"{field} 必须是 ISO 日期，收到 {value!r}") from exc


def _optional_date(value: Any, field: str) -> date | None:
    return None if value in (None, "") else _date(value, field)


def _symbol_matches(record: dict[str, Any], symbol: str | None) -> bool:
    return not symbol or str(record.get("symbol", "")).upper() == symbol.upper()


def _fx(record: dict[str, Any], base_currency: str, warnings: list[str]) -> Decimal:
    currency = str(record.get("currency") or base_currency).upper()
    if currency == base_currency:
        return _decimal(record.get("fx_rate_to_base", 1), "fx_rate_to_base")
    if record.get("fx_rate_to_base") is None:
        raise ValueError(
            f"{currency} 记录缺少 fx_rate_to_base；不得用当前汇率替代历史逐笔汇率"
        )
    rate = _decimal(record["fx_rate_to_base"], "fx_rate_to_base")
    warnings.append(f"已按逐笔 fx_rate_to_base 将 {currency} 折算为 {base_currency}")
    return rate


def _gross_amount(record: dict[str, Any], quantity: Decimal, price: Decimal) -> Decimal:
    if record.get("gross_amount") is not None:
        return abs(_decimal(record["gross_amount"], "gross_amount"))
    if record.get("cash_flow") is not None:
        return abs(_decimal(record["cash_flow"], "cash_flow"))
    return abs(quantity * price)


def _position_quantity(position: Any) -> Decimal:
    if isinstance(position, dict):
        value = position.get("quantity", position.get("current_shares"))
    else:
        value = position
    if value is None:
        raise ValueError("current_position 必须提供 quantity/current_shares")
    return _decimal(value, "current_position.quantity")


def _json_number(value: Decimal | None) -> float | None:
    if value is None:
        return None
    return float(value.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP))


def _sorted_events(
    trades: list[dict[str, Any]], actions: list[dict[str, Any]]
) -> list[tuple[date, int, dict[str, Any]]]:
    events: list[tuple[date, int, dict[str, Any]]] = []
    for trade in trades:
        events.append((_date(trade.get("date"), "trade.date"), 0, trade))
    for action in actions:
        events.append((_date(action.get("date"), "corporate_action.date"), 1, action))
    return sorted(events, key=lambda item: (item[0], item[1]))


def calculate_adjusted_cost(payload: dict[str, Any]) -> dict[str, Any]:
    warnings: list[str] = []
    inception = _date(payload.get("account_inception_date"), "account_inception_date")
    as_of = _optional_date(payload.get("as_of_date"), "as_of_date") or date.today()
    coverage_start = _optional_date(payload.get("history_coverage_start"), "history_coverage_start")
    coverage_end = _optional_date(payload.get("history_coverage_end"), "history_coverage_end")
    symbol = str(payload.get("symbol") or "").upper() or None
    base_currency = str(payload.get("base_currency") or "USD").upper()
    tolerance = abs(_decimal(payload.get("share_tolerance", "0.000001"), "share_tolerance"))

    all_trades = payload.get("trades") or []
    all_dividends = payload.get("dividends") or []
    all_actions = payload.get("corporate_actions") or []
    if not isinstance(all_trades, list) or not isinstance(all_dividends, list) or not isinstance(all_actions, list):
        raise ValueError("trades、dividends、corporate_actions 必须是数组")

    trades = [item for item in all_trades if _symbol_matches(item, symbol)]
    dividends = [item for item in all_dividends if _symbol_matches(item, symbol)]
    actions = [item for item in all_actions if _symbol_matches(item, symbol)]

    total_buy_quantity = ZERO
    total_sell_quantity = ZERO
    buy_cash_outflow = ZERO
    sell_cash_inflow = ZERO
    buy_commission = ZERO
    sell_commission = ZERO

    dated_trades: list[tuple[date, dict[str, Any]]] = []
    for trade in trades:
        trade_date = _date(trade.get("date"), "trade.date")
        dated_trades.append((trade_date, trade))
        side = str(trade.get("side") or "").strip().upper()
        if side in {"BOT", "B"}:
            side = "BUY"
        elif side in {"SLD", "S"}:
            side = "SELL"
        if side not in {"BUY", "SELL"}:
            raise ValueError(f"不支持的 side：{trade.get('side')!r}")
        quantity = abs(_decimal(trade.get("quantity"), "trade.quantity"))
        price = abs(_decimal(trade.get("price", 0), "trade.price"))
        fx = _fx(trade, base_currency, warnings)
        gross = _gross_amount(trade, quantity, price) * fx
        commission = abs(_decimal(trade.get("commission", 0), "trade.commission")) * fx
        if side == "BUY":
            total_buy_quantity += quantity
            buy_cash_outflow += gross
            buy_commission += commission
        else:
            total_sell_quantity += quantity
            sell_cash_inflow += gross
            sell_commission += commission

    net_dividends = ZERO
    for dividend in dividends:
        fx = _fx(dividend, base_currency, warnings)
        raw = dividend.get("net_amount", dividend.get("cash_flow", dividend.get("amount")))
        if raw is None:
            raise ValueError("dividend 必须提供 net_amount、cash_flow 或 amount")
        net_dividends += _decimal(raw, "dividend.net_amount") * fx

    reconstructed_shares = ZERO
    for _, event_type, record in _sorted_events(trades, actions):
        if event_type == 0:
            side = str(record.get("side") or "").strip().upper()
            quantity = abs(_decimal(record.get("quantity"), "trade.quantity"))
            reconstructed_shares += quantity if side in {"BUY", "BOT", "B"} else -quantity
        elif record.get("ratio") is not None:
            reconstructed_shares *= _decimal(record["ratio"], "corporate_action.ratio")
        else:
            adjustment = record.get("share_adjustment", record.get("quantity"))
            if adjustment is None:
                raise ValueError("corporate_action 必须提供 ratio 或 share_adjustment")
            reconstructed_shares += _decimal(adjustment, "corporate_action.share_adjustment")

    current_shares = _position_quantity(payload.get("current_position"))
    share_difference = reconstructed_shares - current_shares
    shares_reconciled = abs(share_difference) <= tolerance
    total_commission = buy_commission + sell_commission

    coverage_ok = bool(
        coverage_start
        and coverage_end
        and coverage_start <= inception
        and coverage_end >= as_of
        and not payload.get("history_has_gaps", False)
    )
    trades_complete = bool(payload.get("trades_complete_since_inception", False)) and coverage_ok
    dividends_complete = bool(payload.get("dividends_complete_since_inception", False))
    actions_complete = bool(payload.get("corporate_actions_complete_since_inception", False))

    if not coverage_ok:
        warnings.append("历史覆盖未被证明从开户日连续延伸至 as-of 日期")
    if not shares_reconciled:
        warnings.append("历史交易重建股数与 IBKR 当前持仓不一致")

    if trades_complete and shares_reconciled and dividends_complete and actions_complete:
        level = "A"
        result_label = "完整开户以来经济成本"
    elif trades_complete and shares_reconciled:
        level = "B"
        result_label = "开户以来完整交易成本（分红或公司行动完整性有限）"
    else:
        level = "C"
        result_label = "基于当前可获得历史的估算值"

    profit_nic = buy_cash_outflow + total_commission - sell_cash_inflow
    remaining_nic = profit_nic - net_dividends
    denominator = buy_cash_outflow + total_commission
    recovery_ratio = None if denominator == ZERO else (sell_cash_inflow + net_dividends) / denominator
    lifetime_average_buy_price = (
        None
        if total_buy_quantity == ZERO
        else (buy_cash_outflow + buy_commission) / total_buy_quantity
    )

    if abs(current_shares) <= tolerance:
        profit_adjusted_cost = None
        dividend_adjusted_cost = None
        partial_dividend_estimate = None
        lifetime_net_cash_result = -remaining_nic
        warnings.append("当前已经清仓，因此不存在当前每股摊薄成本")
    else:
        profit_adjusted_cost = profit_nic / current_shares
        raw_dividend_cost = remaining_nic / current_shares
        dividend_adjusted_cost = raw_dividend_cost if dividends_complete else None
        partial_dividend_estimate = raw_dividend_cost if not dividends_complete and dividends else None
        lifetime_net_cash_result = None
        if not dividends_complete:
            warnings.append("分红现金流未完整覆盖；Dividend Adjusted Cost 不作为完整结果")

    trade_dates = sorted(item[0] for item in dated_trades)
    corporate_action_adjustment = reconstructed_shares - total_buy_quantity + total_sell_quantity

    return {
        "symbol": symbol,
        "base_currency": base_currency,
        "as_of_date": as_of.isoformat(),
        "account_inception_date": inception.isoformat(),
        "first_trade_date": trade_dates[0].isoformat() if trade_dates else None,
        "last_trade_date": trade_dates[-1].isoformat() if trade_dates else None,
        "history_coverage_start": coverage_start.isoformat() if coverage_start else None,
        "history_coverage_end": coverage_end.isoformat() if coverage_end else None,
        "data_completeness_level": level,
        "result_label": result_label,
        "total_buy_quantity": _json_number(total_buy_quantity),
        "total_sell_quantity": _json_number(total_sell_quantity),
        "buy_cash_outflow": _json_number(buy_cash_outflow),
        "sell_cash_inflow": _json_number(sell_cash_inflow),
        "total_buy_commission": _json_number(buy_commission),
        "total_sell_commission": _json_number(sell_commission),
        "total_commission": _json_number(total_commission),
        "net_dividends": _json_number(net_dividends),
        "current_shares": _json_number(current_shares),
        "reconstructed_shares": _json_number(reconstructed_shares),
        "corporate_actions_adjustment": _json_number(corporate_action_adjustment),
        "share_reconciliation_difference": _json_number(share_difference),
        "shares_reconciled": shares_reconciled,
        "lifetime_average_buy_price": _json_number(lifetime_average_buy_price),
        "profit_adjusted_cost": _json_number(profit_adjusted_cost),
        "profit_adjusted_cost_complete": level in {"A", "B"},
        "dividend_adjusted_cost": _json_number(dividend_adjusted_cost),
        "dividend_adjusted_cost_complete": level == "A",
        "partial_dividend_adjusted_cost_estimate": _json_number(partial_dividend_estimate),
        "remaining_net_invested_capital": _json_number(remaining_nic),
        "capital_recovery_ratio": _json_number(recovery_ratio),
        "lifetime_net_cash_result": _json_number(lifetime_net_cash_result),
        "warnings": list(dict.fromkeys(warnings)),
    }


def _load(path: str) -> dict[str, Any]:
    if path == "-":
        return json.load(sys.stdin)
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="计算 IBKR 开户以来个股/ETF 经济成本")
    parser.add_argument("input", help="输入 JSON 文件；使用 - 从 stdin 读取")
    parser.add_argument("--pretty", action="store_true", help="格式化 JSON 输出")
    args = parser.parse_args(argv)
    try:
        result = calculate_adjusted_cost(_load(args.input))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

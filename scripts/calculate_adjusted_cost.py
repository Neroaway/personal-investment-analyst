#!/usr/bin/env python3
"""Calculate IBKR lifetime adjusted cost from normalized JSON input.

The script performs no network access and uses only the Python standard
library. It deliberately requires explicit coverage and completeness
assertions before labeling a result Level A or B.

Run with ``--help`` for usage. Input contract: see
references/ibkr-data-completeness.md, section 6.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Iterable


ZERO = Decimal("0")
MONEY_QUANT = Decimal("0.000001")
# gross_amount 与 quantity × price 的相对差异超过该比例时提示可能已含佣金
GROSS_MISMATCH_RATIO = Decimal("0.005")
_COMPACT_DATE = re.compile(r"^(\d{4})(\d{2})(\d{2})$")


def _decimal(value: Any, field: str, default: Decimal | None = None) -> Decimal:
    if value is None and default is not None:
        return default
    try:
        return Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{field} 必须是数值，收到 {value!r}") from exc


def parse_date(value: Any, field: str) -> date:
    """Parse ISO and common IBKR date spellings into a date.

    Accepts ``2024-03-18``, ``2024-03-18T09:30:00Z``, ``20240318``,
    ``20240318;093000`` (Flex Query), and ``2024-03-18, 09:30:00``
    (Activity Statement CSV).
    """
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if value in (None, ""):
        raise ValueError(f"缺少必填日期字段：{field}")
    text = str(value).strip()
    head = re.split(r"[;,\sT]", text, maxsplit=1)[0]
    compact = _COMPACT_DATE.match(head)
    try:
        if compact:
            return date(int(compact.group(1)), int(compact.group(2)), int(compact.group(3)))
        return date.fromisoformat(head[:10])
    except ValueError as exc:
        raise ValueError(f"{field} 必须是 ISO 或 IBKR 日期格式，收到 {value!r}") from exc


def _optional_date(value: Any, field: str) -> date | None:
    return None if value in (None, "") else parse_date(value, field)


def normalize_side(value: Any) -> str:
    side = str(value or "").strip().upper()
    if side in {"BUY", "BOT", "B"}:
        return "BUY"
    if side in {"SELL", "SLD", "S"}:
        return "SELL"
    raise ValueError(f"不支持的 side：{value!r}")


def _symbol_matches(record: dict[str, Any], symbol: str | None) -> bool:
    return not symbol or str(record.get("symbol", "")).upper() == symbol.upper()


def _fx(record: dict[str, Any], base_currency: str, warnings: list[str]) -> Decimal:
    currency = str(record.get("currency") or base_currency).upper()
    if currency == base_currency:
        return _decimal(record.get("fx_rate_to_base", 1), "fx_rate_to_base")
    if record.get("fx_rate_to_base") in (None, ""):
        raise ValueError(
            f"{currency} 记录缺少 fx_rate_to_base；不得用当前汇率替代历史逐笔汇率"
        )
    rate = _decimal(record["fx_rate_to_base"], "fx_rate_to_base")
    warnings.append(f"已按逐笔 fx_rate_to_base 将 {currency} 折算为 {base_currency}")
    return rate


def _commission_fx(
    trade: dict[str, Any], trade_fx: Decimal, base_currency: str
) -> Decimal:
    trade_currency = str(trade.get("currency") or base_currency).upper()
    commission_currency = str(trade.get("commission_currency") or trade_currency).upper()
    if trade.get("commission_fx_rate_to_base") not in (None, ""):
        return _decimal(trade["commission_fx_rate_to_base"], "commission_fx_rate_to_base")
    if commission_currency == trade_currency:
        return trade_fx
    if commission_currency == base_currency:
        return Decimal("1")
    raise ValueError(
        f"佣金币种 {commission_currency} 与交易币种 {trade_currency} 和基准币种均不同，"
        "需提供 commission_fx_rate_to_base"
    )


def _gross_amount(
    trade: dict[str, Any], quantity: Decimal, price: Decimal, warnings: list[str]
) -> Decimal:
    multiplier = abs(_decimal(trade.get("multiplier", 1), "trade.multiplier"))
    computed = abs(quantity * price * multiplier)
    raw = trade.get("gross_amount")
    if raw is None:
        raw = trade.get("cash_flow")
    if raw is None:
        return computed
    gross = abs(_decimal(raw, "trade.gross_amount"))
    if computed > ZERO and abs(gross - computed) > max(Decimal("0.01"), computed * GROSS_MISMATCH_RATIO):
        warnings.append(
            f"{trade.get('date')} {trade.get('symbol', '')} 的 gross_amount 与 quantity×price 差异超过 0.5%；"
            "请确认 gross_amount 未包含佣金（如 IBKR netCash），否则佣金会被重复计算"
        )
    return gross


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


def _dividend_net(dividend: dict[str, Any], warnings: list[str]) -> Decimal:
    if dividend.get("net_amount") is not None:
        return _decimal(dividend["net_amount"], "dividend.net_amount")
    raw = dividend.get("cash_flow", dividend.get("amount"))
    if raw is None:
        raise ValueError("dividend 必须提供 net_amount，或 amount/cash_flow（可配合 withholding_tax）")
    amount = _decimal(raw, "dividend.amount")
    if dividend.get("withholding_tax") is not None:
        return amount - abs(_decimal(dividend["withholding_tax"], "dividend.withholding_tax"))
    if dividend.get("is_net") is not True:
        warnings.append(
            "部分分红记录只有 amount，未提供 net_amount/withholding_tax/is_net；"
            "无法确认为税后实际到账，Dividend Adjusted Cost 可能偏低"
        )
    return amount


def calculate_adjusted_cost(payload: dict[str, Any]) -> dict[str, Any]:
    warnings: list[str] = []
    inception = parse_date(payload.get("account_inception_date"), "account_inception_date")
    as_of = _optional_date(payload.get("as_of_date"), "as_of_date")
    if as_of is None:
        as_of = date.today()
        warnings.append("未提供 as_of_date，已使用脚本运行当日")
    coverage_start = _optional_date(payload.get("history_coverage_start"), "history_coverage_start")
    coverage_end = _optional_date(payload.get("history_coverage_end"), "history_coverage_end")
    symbol = str(payload.get("symbol") or "").upper() or None
    base_currency = str(payload.get("base_currency") or "USD").upper()
    tolerance = abs(_decimal(payload.get("share_tolerance", "0.000001"), "share_tolerance"))
    allow_short = payload.get("allow_short_positions") is True

    all_trades = payload.get("trades") or []
    all_dividends = payload.get("dividends") or []
    all_actions = payload.get("corporate_actions") or []
    if not isinstance(all_trades, list) or not isinstance(all_dividends, list) or not isinstance(all_actions, list):
        raise ValueError("trades、dividends、corporate_actions 必须是数组")
    if not symbol:
        symbols = {str(item.get("symbol", "")).upper() for item in all_trades if item.get("symbol")}
        if len(symbols) > 1:
            raise ValueError(f"未指定 symbol，但交易中包含多个证券：{sorted(symbols)}")

    trades = [item for item in all_trades if _symbol_matches(item, symbol)]
    dividends = [item for item in all_dividends if _symbol_matches(item, symbol)]
    actions = [item for item in all_actions if _symbol_matches(item, symbol)]

    total_buy_quantity = ZERO
    total_sell_quantity = ZERO
    buy_cash_outflow = ZERO
    sell_cash_inflow = ZERO
    buy_commission = ZERO
    sell_commission = ZERO
    buy_other_fees = ZERO
    sell_other_fees = ZERO

    # (date, event_type, input_order, signed_share_delta | record)
    events: list[tuple[date, int, int, Any]] = []
    trade_dates: list[date] = []
    for index, trade in enumerate(trades):
        trade_date = parse_date(trade.get("date"), "trade.date")
        trade_dates.append(trade_date)
        side = normalize_side(trade.get("side"))
        quantity = abs(_decimal(trade.get("quantity"), "trade.quantity"))
        price = abs(_decimal(trade.get("price", 0), "trade.price"))
        fx = _fx(trade, base_currency, warnings)
        gross = _gross_amount(trade, quantity, price, warnings) * fx
        commission = abs(_decimal(trade.get("commission", 0), "trade.commission")) * _commission_fx(
            trade, fx, base_currency
        )
        other_fees = abs(_decimal(trade.get("fees", 0), "trade.fees")) * fx
        if side == "BUY":
            total_buy_quantity += quantity
            buy_cash_outflow += gross
            buy_commission += commission
            buy_other_fees += other_fees
            events.append((trade_date, 0, index, ("BUY", quantity)))
        else:
            total_sell_quantity += quantity
            sell_cash_inflow += gross
            sell_commission += commission
            sell_other_fees += other_fees
            events.append((trade_date, 0, index, ("SELL", quantity)))

    corporate_action_cash = ZERO
    for index, action in enumerate(actions):
        action_date = parse_date(action.get("date"), "corporate_action.date")
        events.append((action_date, 1, index, action))
        if action.get("cash_amount") is not None:
            corporate_action_cash += _decimal(action["cash_amount"], "corporate_action.cash_amount") * _fx(
                action, base_currency, warnings
            )

    net_dividends = ZERO
    for dividend in dividends:
        net_dividends += _dividend_net(dividend, warnings) * _fx(dividend, base_currency, warnings)

    # Rebuild shares chronologically. Split ratios also rescale cumulative buy/sell
    # quantities so that the lifetime average buy price is comparable with today's price.
    reconstructed_shares = ZERO
    split_adjusted_buy_quantity = ZERO
    negative_dates: list[str] = []
    events.sort(key=lambda item: (item[0], item[1], item[2]))
    for position, (event_date, event_type, _, record) in enumerate(events):
        if event_type == 0:
            side, quantity = record
            if side == "BUY":
                reconstructed_shares += quantity
                split_adjusted_buy_quantity += quantity
            else:
                reconstructed_shares -= quantity
        elif record.get("ratio") is not None:
            ratio = _decimal(record["ratio"], "corporate_action.ratio")
            if ratio <= ZERO:
                raise ValueError("corporate_action.ratio 必须为正数（如 4:1 拆股填 4，1:10 合股填 0.1）")
            reconstructed_shares *= ratio
            split_adjusted_buy_quantity *= ratio
        else:
            adjustment = record.get("share_adjustment", record.get("quantity"))
            if adjustment is None:
                if record.get("cash_amount") is None:
                    raise ValueError("corporate_action 必须提供 ratio、share_adjustment 或 cash_amount")
                continue
            reconstructed_shares += _decimal(adjustment, "corporate_action.share_adjustment")
        is_last_of_day = position == len(events) - 1 or events[position + 1][0] != event_date
        if is_last_of_day and reconstructed_shares < -tolerance:
            negative_dates.append(event_date.isoformat())

    current_shares = _position_quantity(payload.get("current_position"))
    share_difference = reconstructed_shares - current_shares
    shares_reconciled = abs(share_difference) <= tolerance
    total_commission = buy_commission + sell_commission
    total_other_fees = buy_other_fees + sell_other_fees
    total_trading_fees = total_commission + total_other_fees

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
    structural_problem = False

    if trade_dates and min(trade_dates) < inception:
        warnings.append("存在早于开户日的交易：开户日可能有误，或混入了其他账户数据")
        structural_problem = True
    if not coverage_ok:
        warnings.append("历史覆盖未被证明从开户日连续延伸至 as-of 日期")
    if not shares_reconciled:
        warnings.append("历史交易重建股数与 IBKR 当前持仓不一致")
    if negative_dates and not allow_short:
        warnings.append(
            "按日期重建的持仓在 " + ", ".join(negative_dates[:5])
            + " 出现负数：通常意味着缺失早期买入、转入持仓或公司行动"
        )
        structural_problem = True
    if current_shares < ZERO and not allow_short:
        warnings.append("当前持仓为负数（空头）；本脚本的摊薄成本口径只适用于多头")
        structural_problem = True

    if structural_problem:
        level = "C"
    elif trades_complete and shares_reconciled and dividends_complete and actions_complete:
        level = "A"
    elif trades_complete and shares_reconciled:
        level = "B"
    else:
        level = "C"
    result_label = {
        "A": "完整开户以来经济成本",
        "B": "开户以来完整交易成本（分红或公司行动完整性有限）",
        "C": "基于当前可获得历史的估算值",
    }[level]

    profit_nic = buy_cash_outflow + total_trading_fees - sell_cash_inflow - corporate_action_cash
    remaining_nic = profit_nic - net_dividends
    denominator = buy_cash_outflow + total_trading_fees
    recovery_ratio = (
        None
        if denominator == ZERO
        else (sell_cash_inflow + corporate_action_cash + net_dividends) / denominator
    )
    lifetime_average_buy_price = (
        None
        if split_adjusted_buy_quantity == ZERO
        else (buy_cash_outflow + buy_commission + buy_other_fees) / split_adjusted_buy_quantity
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
        dividend_adjusted_cost = raw_dividend_cost if level == "A" else None
        partial_dividend_estimate = raw_dividend_cost if level != "A" and dividends else None
        lifetime_net_cash_result = None
        if not dividends_complete:
            warnings.append("分红现金流未完整覆盖；Dividend Adjusted Cost 不作为完整结果")

    sorted_dates = sorted(trade_dates)
    corporate_action_adjustment = reconstructed_shares - total_buy_quantity + total_sell_quantity

    return {
        "symbol": symbol,
        "base_currency": base_currency,
        "as_of_date": as_of.isoformat(),
        "account_inception_date": inception.isoformat(),
        "first_trade_date": sorted_dates[0].isoformat() if sorted_dates else None,
        "last_trade_date": sorted_dates[-1].isoformat() if sorted_dates else None,
        "history_coverage_start": coverage_start.isoformat() if coverage_start else None,
        "history_coverage_end": coverage_end.isoformat() if coverage_end else None,
        "data_completeness_level": level,
        "result_label": result_label,
        "total_buy_quantity": _json_number(total_buy_quantity),
        "split_adjusted_total_buy_quantity": _json_number(split_adjusted_buy_quantity),
        "total_sell_quantity": _json_number(total_sell_quantity),
        "buy_cash_outflow": _json_number(buy_cash_outflow),
        "sell_cash_inflow": _json_number(sell_cash_inflow),
        "corporate_action_cash_inflow": _json_number(corporate_action_cash),
        "total_buy_commission": _json_number(buy_commission),
        "total_sell_commission": _json_number(sell_commission),
        "total_commission": _json_number(total_commission),
        "total_other_fees": _json_number(total_other_fees),
        "total_trading_fees": _json_number(total_trading_fees),
        "net_dividends": _json_number(net_dividends),
        "current_shares": _json_number(current_shares),
        "reconstructed_shares": _json_number(reconstructed_shares),
        "corporate_actions_adjustment": _json_number(corporate_action_adjustment),
        "share_reconciliation_difference": _json_number(share_difference),
        "shares_reconciled": shares_reconciled,
        "negative_running_position_dates": negative_dates,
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
    parser = argparse.ArgumentParser(description="计算 IBKR 开户以来个股/ETF 经济成本（仅标准库，无网络访问）")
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

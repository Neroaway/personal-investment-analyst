#!/usr/bin/env python3
"""Validate the non-formula contract of a three-statement DCF model.

The input is a JSON audit payload assembled from the finished workbook.  This
validator does not replace spreadsheet formula/error scans; it enforces the
valuation-date, accounting-definition, WACC, terminal-value, and disclosure
gates that can otherwise pass an internally balanced model.

Run with ``--help`` for usage. Exit code: 0 = PASS / PASS WITH WARNINGS,
1 = FAIL, 2 = unreadable payload.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any


PRICE_TYPES = {"Close", "Last", "Delayed"}
CASH_DIVIDEND_SOURCE_TYPES = {
    "cash_flow_statement",
    "cash_disbursement",
    "verified_cash_flow",
}
REQUIRED_FEATURES = {
    "formula_linked_three_statement",
    "bear_base_bull",
    "wacc_terminal_growth_sensitivity",
    "ufcf",
    "mid_year_convention",
    "gordon_growth_terminal_value",
    "exit_multiple_cross_check",
}


def _number(payload: dict[str, Any], field: str, errors: list[str], default: float | None = None) -> float | None:
    value = payload.get(field, default)
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        errors.append(f"{field} must be numeric")
        return None


def _parse_date(value: Any, field: str, errors: list[str]) -> date | None:
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        errors.append(f"{field} must be an ISO date (YYYY-MM-DD)")
        return None


def validate_dcf_contract(payload: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    valuation_date = _parse_date(payload.get("valuation_date"), "valuation_date", errors)
    fiscal_year_end = _parse_date(payload.get("fiscal_year_end"), "fiscal_year_end", errors)
    latest_bs_date = _parse_date(
        payload.get("latest_reported_balance_sheet_date"),
        "latest_reported_balance_sheet_date",
        errors,
    )
    analysis_run_date = _parse_date(
        payload.get("analysis_run_date"), "analysis_run_date", errors
    )
    latest_filing_date = _parse_date(
        payload.get("latest_filing_date"), "latest_filing_date", errors
    )
    latest_period_end = _parse_date(
        payload.get("latest_reported_period_end"),
        "latest_reported_period_end",
        errors,
    )

    if analysis_run_date and latest_filing_date and latest_filing_date > analysis_run_date:
        errors.append("latest filing date cannot be after analysis run date")
    if latest_filing_date and latest_period_end and latest_period_end > latest_filing_date:
        errors.append("latest reported period end cannot be after filing date")
    if latest_bs_date and latest_period_end and latest_bs_date != latest_period_end:
        errors.append("latest balance sheet date must match the verified latest reported period end")
    if payload.get("latest_filing_verified_online") is not True:
        errors.append("latest filing must be verified at run time against an authoritative online source")
    if not payload.get("latest_filing_source_url"):
        errors.append("latest filing source URL is required")
    if not payload.get("financial_data_retrieved_at"):
        errors.append("financial data retrieval timestamp is required")
    if payload.get("newer_filing_available") is True:
        errors.append("a newer available filing must be incorporated before valuation delivery")

    if valuation_date and latest_bs_date and latest_bs_date > valuation_date:
        errors.append("latest reported balance sheet date cannot be after valuation date")
    if valuation_date and latest_filing_date and latest_filing_date > valuation_date:
        errors.append(
            "latest filing date is after valuation date (look-ahead); for a historical "
            "valuation use only filings public on or before the valuation date"
        )
    if valuation_date and analysis_run_date and valuation_date > analysis_run_date:
        errors.append("valuation date cannot be after the analysis run date")

    is_interim = bool(
        valuation_date
        and fiscal_year_end
        and valuation_date != fiscal_year_end
    )
    if is_interim:
        for field in (
            "reported_to_valuation_bridge",
            "post_valuation_stub",
            "stub_only_in_dcf",
            "date_based_discounting",
            "periods_non_overlapping",
        ):
            if payload.get(field) is not True:
                errors.append(f"interim valuation requires {field}=true")

    history_years = int(_number(payload, "history_fiscal_years", errors, 0) or 0)
    history_quarters = int(_number(payload, "history_quarters", errors, 0) or 0)
    if history_years < 5 or history_quarters < 8:
        if payload.get("historical_data_limit_disclosed") is True:
            warnings.append(
                f"historical coverage is limited to {history_years} fiscal years "
                f"and {history_quarters} quarters"
            )
        else:
            errors.append("historical coverage requires 5 fiscal years and 8 quarters")

    if payload.get("accounting_framework_consistent") is not True:
        errors.append("historical accounting framework is inconsistent or unreconciled")
    if payload.get("parent_net_income_used_for_eps") is not True:
        errors.append("diluted EPS must use parent net income")
    if payload.get("nci_reconciled") is not True:
        errors.append("consolidated net income, NCI, and parent net income must reconcile")

    eps_difference = abs(_number(payload, "eps_reconciliation_difference", errors, 0.0) or 0.0)
    eps_tolerance = abs(_number(payload, "eps_reconciliation_tolerance", errors, 0.01) or 0.0)
    if eps_difference > eps_tolerance:
        errors.append("reported diluted EPS does not reconcile within tolerance")

    dividend_source = payload.get("dividends_paid_source_type")
    if dividend_source == "unavailable_disclosed":
        warnings.append("cash dividends paid are unavailable and explicitly disclosed")
    elif dividend_source not in CASH_DIVIDEND_SOURCE_TYPES:
        errors.append("Dividends Paid must use verified cash-payment data, not declared/appropriated dividends")

    if payload.get("nwc_mapping_consistent") is not True:
        errors.append("operating NWC mapping must match balance sheet, cash flow, and DCF")
    if payload.get("full_year_and_stub_double_counted") is True:
        errors.append("full-year forecast and post-valuation stub are double counted")
    if payload.get("cash_roll_forward_tied") is not True:
        errors.append("cash roll-forward does not tie to the balance sheet")
    if payload.get("hidden_plug") is True:
        errors.append("cash, equity, or other hidden plug is not permitted")

    if payload.get("cash_reasonableness_warning") is True:
        if payload.get("cash_reasonableness_explained") is True:
            warnings.append("forecast cash accumulation requires highlighted explanation")
        else:
            errors.append("abnormal forecast cash accumulation is not explained")

    try:
        calculated_wacc = float(payload["calculated_wacc"])
        selected_wacc = float(payload["selected_wacc"])
        overlay = float(payload.get("risk_overlay", 0.0) or 0.0)
        wacc_tolerance = abs(float(payload.get("wacc_tolerance", 0.0001) or 0.0001))
        if abs(selected_wacc - (calculated_wacc + overlay)) > wacc_tolerance:
            errors.append("Selected WACC must equal Calculated WACC plus the stated overlay")
        if abs(overlay) > wacc_tolerance and payload.get("risk_overlay_documented") is not True:
            errors.append("non-zero WACC overlay requires source, rationale, date, and scenario")
        terminal_growth = float(payload["terminal_growth"])
        if terminal_growth >= selected_wacc:
            errors.append("terminal growth must be strictly below Selected WACC")
    except (KeyError, TypeError, ValueError):
        errors.append("calculated_wacc, selected_wacc and terminal_growth must be numeric")

    try:
        tv_to_ev = float(payload["terminal_value_to_ev"])
        if tv_to_ev >= 0.85:
            warnings.append("HIGH DEPENDENCE: terminal value is at least 85% of enterprise value")
        elif tv_to_ev >= 0.75:
            warnings.append("WATCH: terminal value is at least 75% of enterprise value")
    except (KeyError, TypeError, ValueError):
        errors.append("terminal_value_to_ev must be numeric")

    if payload.get("terminal_economics_consistent") is not True:
        errors.append("terminal growth, margins, ROIC, and reinvestment rate are not reconciled")

    price_snapshot = payload.get("price_snapshot") or {}
    missing_snapshot = [
        field
        for field in ("date", "time", "timezone", "source", "type")
        if not price_snapshot.get(field)
    ]
    if missing_snapshot:
        errors.append("price snapshot missing: " + ", ".join(missing_snapshot))
    elif price_snapshot.get("type") not in PRICE_TYPES:
        errors.append("price snapshot type must be Close, Last, or Delayed")
    else:
        _parse_date(price_snapshot.get("date"), "price_snapshot.date", errors)

    current_price = payload.get("current_price")
    base_fair_value = payload.get("base_fair_value")
    valuation_label = str(payload.get("discount_premium_label", ""))
    try:
        price = float(current_price)
        fair_value = float(base_fair_value)
        if fair_value <= 0:
            errors.append("base_fair_value must be positive to compute Discount/(Premium)")
        if price > fair_value and "Margin of Safety" in valuation_label:
            errors.append("a premium to base fair value cannot be labeled Margin of Safety")
        if price < fair_value and "Premium" in valuation_label:
            errors.append("a discount to base fair value cannot be labeled Premium")
    except (TypeError, ValueError):
        errors.append("current_price and base_fair_value must be numeric")

    features = payload.get("features") or {}
    for feature in sorted(REQUIRED_FEATURES):
        if features.get(feature) is not True:
            errors.append(f"required DCF feature missing: {feature}")
    # ADR/ADS conversion is only checked for depositary-receipt listings; ordinary
    # listings (e.g. AAPL, 2330.TW) must not fail for lacking an ADR ratio.
    is_adr = features.get("is_adr")
    if is_adr is None:
        is_adr = features.get("adr_ratio") is not None
    if is_adr:
        try:
            if float(features.get("adr_ratio")) <= 0:
                errors.append("ADR/ADS ratio must be positive")
        except (TypeError, ValueError):
            errors.append("ADR/ADS listing requires a numeric adr_ratio")
        if features.get("adr_conversion_checked") is False:
            errors.append("ADR/ADS share and FX conversion check failed")

    status = "FAIL" if errors else ("PASS WITH WARNINGS" if warnings else "PASS")
    return {"status": status, "errors": errors, "warnings": warnings}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON audit payload")
    parser.add_argument("--output", type=Path, help="optional JSON result path")
    args = parser.parse_args()

    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "FAIL", "errors": [f"cannot read payload: {exc}"], "warnings": []}))
        return 2
    result = validate_dcf_contract(payload)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 1 if result["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())

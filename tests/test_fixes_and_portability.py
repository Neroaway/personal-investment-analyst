"""Regression tests for cost-basis edge cases, Flex parsing and cross-platform use.

All accounts, trades and amounts below are fictional.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from calculate_adjusted_cost import calculate_adjusted_cost, parse_date  # noqa: E402
from parse_ibkr_flex import parse_flex_files  # noqa: E402
from reconcile_ibkr_history import reconcile_history  # noqa: E402


def payload(**overrides):
    base = {
        "symbol": "XYZ",
        "base_currency": "USD",
        "account_inception_date": "2022-01-03",
        "as_of_date": "2026-09-02",
        "history_coverage_start": "2022-01-03",
        "history_coverage_end": "2026-09-02",
        "trades_complete_since_inception": True,
        "dividends_complete_since_inception": True,
        "corporate_actions_complete_since_inception": True,
        "dividends": [],
        "corporate_actions": [],
    }
    base.update(overrides)
    return base


class CostEdgeCaseTests(unittest.TestCase):
    def test_ibkr_date_formats_are_accepted(self):
        for text in ("20240318", "20240318;093000", "2024-03-18, 09:30:00", "2024-03-18T09:30:00Z"):
            self.assertEqual(parse_date(text, "d").isoformat(), "2024-03-18")

    def test_split_adjusts_lifetime_average_buy_price(self):
        result = calculate_adjusted_cost(
            payload(
                trades=[{"date": "2023-01-10", "symbol": "XYZ", "side": "BUY", "quantity": 10, "price": 400, "commission": 0}],
                corporate_actions=[{"date": "2024-06-10", "symbol": "XYZ", "ratio": 4}],
                current_position={"quantity": 40},
            )
        )
        self.assertEqual(result["data_completeness_level"], "A")
        self.assertAlmostEqual(result["lifetime_average_buy_price"], 100.0)
        self.assertAlmostEqual(result["profit_adjusted_cost"], 100.0)

    def test_negative_running_position_forces_level_c(self):
        # Sell before any recorded buy, then a buy restores the count: the final
        # shares reconcile, but the history is clearly missing early buys.
        result = calculate_adjusted_cost(
            payload(
                trades=[
                    {"date": "2023-01-10", "symbol": "XYZ", "side": "SELL", "quantity": 5, "price": 100},
                    {"date": "2023-02-10", "symbol": "XYZ", "side": "BUY", "quantity": 15, "price": 100},
                ],
                current_position={"quantity": 10},
            )
        )
        self.assertTrue(result["shares_reconciled"])
        self.assertEqual(result["data_completeness_level"], "C")
        self.assertEqual(result["negative_running_position_dates"], ["2023-01-10"])

    def test_same_day_sell_then_buy_is_not_flagged(self):
        result = calculate_adjusted_cost(
            payload(
                trades=[
                    {"date": "2023-01-10", "symbol": "XYZ", "side": "SELL", "quantity": 5, "price": 100},
                    {"date": "2023-01-10", "symbol": "XYZ", "side": "BUY", "quantity": 5, "price": 100},
                ],
                current_position={"quantity": 0},
            )
        )
        self.assertEqual(result["negative_running_position_dates"], [])

    def test_gross_including_commission_is_warned(self):
        result = calculate_adjusted_cost(
            payload(
                trades=[{"date": "2023-01-10", "symbol": "XYZ", "side": "BUY", "quantity": 10, "price": 100, "gross_amount": 1010, "commission": 10}],
                current_position={"quantity": 10},
            )
        )
        self.assertTrue(any("重复计算" in w for w in result["warnings"]))

    def test_other_fees_and_commission_currency(self):
        result = calculate_adjusted_cost(
            payload(
                trades=[
                    {
                        "date": "2023-01-10", "symbol": "XYZ", "side": "BUY", "quantity": 100, "price": 50,
                        "currency": "HKD", "fx_rate_to_base": 0.128, "commission": 2, "commission_currency": "USD",
                        "fees": 10,
                    }
                ],
                current_position={"quantity": 100},
            )
        )
        # 5000 HKD * 0.128 = 640; commission 2 USD; fees 10 HKD * 0.128 = 1.28
        self.assertAlmostEqual(result["buy_cash_outflow"], 640.0)
        self.assertAlmostEqual(result["total_commission"], 2.0)
        self.assertAlmostEqual(result["total_trading_fees"], 3.28)
        self.assertAlmostEqual(result["profit_adjusted_cost"], 6.4328)

    def test_withholding_tax_is_deducted_from_gross_dividend(self):
        result = calculate_adjusted_cost(
            payload(
                trades=[{"date": "2023-01-10", "symbol": "XYZ", "side": "BUY", "quantity": 10, "price": 100}],
                dividends=[{"date": "2024-01-10", "symbol": "XYZ", "amount": 20, "withholding_tax": 6}],
                current_position={"quantity": 10},
            )
        )
        self.assertAlmostEqual(result["net_dividends"], 14.0)
        self.assertAlmostEqual(result["dividend_adjusted_cost"], 98.6)

    def test_trade_before_inception_forces_level_c(self):
        result = calculate_adjusted_cost(
            payload(
                trades=[{"date": "2021-06-01", "symbol": "XYZ", "side": "BUY", "quantity": 10, "price": 100}],
                current_position={"quantity": 10},
            )
        )
        self.assertEqual(result["data_completeness_level"], "C")


class ReconcileTests(unittest.TestCase):
    def test_same_execution_id_within_one_batch_is_removed(self):
        trade = {"execution_id": "x1", "date": "2023-01-10", "symbol": "XYZ", "side": "BUY", "quantity": 10, "price": 100}
        bundle = payload(current_position={"quantity": 10})
        bundle.update({"trade_batches": [{"coverage_start": "2022-01-03", "coverage_end": "2026-09-02", "trades": [trade, dict(trade)]}]})
        result = reconcile_history(bundle)
        self.assertEqual(result["reconciliation"]["duplicates_removed"], 1)
        self.assertTrue(result["calculation"]["shares_reconciled"])

    def test_identical_fills_without_ids_survive_overlap(self):
        fill = {"date": "2024-01-10", "symbol": "XYZ", "side": "BUY", "quantity": 5, "price": 100}
        bundle = payload(current_position={"quantity": 15})
        bundle.update(
            {
                "trade_batches": [
                    {"coverage_start": "2022-01-03", "coverage_end": "2024-01-10", "trades": [dict(fill), dict(fill)]},
                    {"coverage_start": "2024-01-10", "coverage_end": "2026-09-02", "trades": [dict(fill), dict(fill), dict(fill)]},
                ]
            }
        )
        result = reconcile_history(bundle)
        self.assertEqual(result["calculation"]["reconstructed_shares"], 15.0)
        self.assertEqual(result["reconciliation"]["duplicates_removed"], 2)

    def test_caller_reported_gap_is_not_cleared(self):
        bundle = payload(current_position={"quantity": 10}, history_has_gaps=True)
        bundle.update(
            {
                "trade_batches": [
                    {
                        "coverage_start": "2022-01-03",
                        "coverage_end": "2026-09-02",
                        "trades": [{"execution_id": "x", "date": "2023-01-10", "symbol": "XYZ", "side": "BUY", "quantity": 10, "price": 100}],
                    }
                ]
            }
        )
        self.assertEqual(reconcile_history(bundle)["calculation"]["data_completeness_level"], "C")


FLEX_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<FlexQueryResponse queryName="lifetime" type="AF">
  <FlexStatements count="1">
    <FlexStatement accountId="U0000000" fromDate="{start}" toDate="{end}">
      <AccountInformation accountId="U0000000" currency="USD" dateOpened="20220103"/>
      <Trades>{trades}</Trades>
      {positions}
      <CashTransactions>{cash}</CashTransactions>
    </FlexStatement>
  </FlexStatements>
</FlexQueryResponse>
"""


class FlexParserTests(unittest.TestCase):
    def _write(self, folder, name, **parts):
        path = Path(folder) / name
        path.write_text(FLEX_TEMPLATE.format(**parts), encoding="utf-8")
        return str(path)

    def test_flex_files_convert_to_a_reconcilable_bundle(self):
        with tempfile.TemporaryDirectory() as folder:
            first = self._write(
                folder,
                "y1.xml",
                start="20220103",
                end="20230102",
                trades=(
                    '<Trade symbol="XYZ" buySell="BUY" quantity="10" tradePrice="100" proceeds="-1000" '
                    'ibCommission="-1" ibCommissionCurrency="USD" currency="USD" fxRateToBase="1" '
                    'tradeDate="20220510" ibExecID="e1" levelOfDetail="EXECUTION"/>'
                    '<Trade symbol="XYZ" buySell="BUY" quantity="10" tradePrice="100" proceeds="-1000" '
                    'ibCommission="-1" currency="USD" tradeDate="20220510" levelOfDetail="ORDER"/>'
                    '<Trade symbol="XYZ" buySell="SELL" quantity="-4" tradePrice="0" proceeds="0" '
                    'currency="USD" tradeDate="20220510" levelOfDetail="CLOSED_LOT"/>'
                ),
                positions="",
                cash="",
            )
            second = self._write(
                folder,
                "y2.xml",
                start="20230103",
                end="20240102",
                trades=(
                    '<Trade symbol="XYZ" buySell="SELL" quantity="-4" tradePrice="150" proceeds="600" '
                    'ibCommission="-1" ibCommissionCurrency="USD" currency="USD" fxRateToBase="1" '
                    'tradeDate="20230601" ibExecID="e2" levelOfDetail="EXECUTION"/>'
                ),
                positions='<OpenPositions><OpenPosition symbol="XYZ" position="6" levelOfDetail="SUMMARY"/></OpenPositions>',
                cash=(
                    '<CashTransaction type="Dividends" symbol="XYZ" amount="12" currency="USD" fxRateToBase="1" '
                    'dateTime="20230915;202000" transactionID="c1"/>'
                    '<CashTransaction type="Withholding Tax" symbol="XYZ" amount="-3.6" currency="USD" fxRateToBase="1" '
                    'dateTime="20230915;202000" transactionID="c2"/>'
                    '<CashTransaction type="Broker Interest Received" amount="5" currency="USD" dateTime="20230930"/>'
                ),
            )
            bundle = parse_flex_files([second, first], symbol="XYZ")

        self.assertEqual(bundle["account_inception_date"], "2022-01-03")
        self.assertEqual(len(bundle["trade_batches"]), 2)
        self.assertEqual(len(bundle["trade_batches"][0]["trades"]), 1)  # ORDER and CLOSED_LOT dropped
        self.assertFalse(bundle["trades_complete_since_inception"])
        self.assertEqual(bundle["current_position"]["quantity"], "6")

        result = reconcile_history(bundle)
        calc = result["calculation"]
        self.assertTrue(calc["shares_reconciled"])
        self.assertAlmostEqual(calc["net_dividends"], 8.4)
        self.assertEqual(calc["data_completeness_level"], "C")  # nothing asserted yet

        bundle.update(
            {
                "trades_complete_since_inception": True,
                "dividends_complete_since_inception": True,
                "corporate_actions_complete_since_inception": True,
            }
        )
        calc = reconcile_history(bundle)["calculation"]
        self.assertEqual(calc["data_completeness_level"], "A")
        # (1000 + 2 - 600) / 6
        self.assertAlmostEqual(calc["profit_adjusted_cost"], 67.0)


class PortabilityTests(unittest.TestCase):
    def test_scripts_run_isolated_from_any_working_directory(self):
        bundle = payload(current_position={"quantity": 10})
        bundle["trade_batches"] = [
            {
                "coverage_start": "2022-01-03",
                "coverage_end": "2026-09-02",
                "trades": [{"execution_id": "x", "date": "2023-01-10", "symbol": "XYZ", "side": "BUY", "quantity": 10, "price": 100}],
            }
        ]
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "bundle.json"
            source.write_text(json.dumps(bundle), encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, "-I", str(SCRIPTS / "reconcile_ibkr_history.py"), str(source)],
                cwd=folder,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertTrue(json.loads(completed.stdout)["calculation"]["shares_reconciled"])

    def test_every_script_supports_help(self):
        for script in sorted(SCRIPTS.glob("*.py")):
            completed = subprocess.run(
                [sys.executable, "-I", str(script), "--help"], capture_output=True, text=True, check=False
            )
            self.assertEqual(completed.returncode, 0, f"{script.name}: {completed.stderr}")

    def test_frontmatter_is_portable_across_claude_and_antigravity(self):
        text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        self.assertIsNotNone(match)
        fields = dict(
            line.split(":", 1) for line in match.group(1).splitlines() if re.match(r"^[a-z_-]+:", line)
        )
        self.assertEqual(set(fields), {"name", "description"})
        name = fields["name"].strip()
        self.assertEqual(name, "personal-investment-analyst")
        self.assertRegex(name, r"^[a-z0-9-]{1,64}$")
        description = fields["description"].strip()
        self.assertLessEqual(len(description), 1024)
        self.assertNotRegex(description, r"[<>]")
        self.assertIn("DCF", description)
        self.assertIn("IBKR", description)

    def test_skill_body_has_no_platform_specific_invocation_syntax(self):
        text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("$personal-investment-analyst", text)
        self.assertNotIn("~/.codex", text)


if __name__ == "__main__":
    unittest.main()

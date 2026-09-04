from __future__ import annotations

import sys
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from calculate_adjusted_cost import calculate_adjusted_cost  # noqa: E402
from reconcile_ibkr_history import reconcile_history  # noqa: E402


def base_payload(symbol="TSM"):
    return {
        "symbol": symbol,
        "base_currency": "USD",
        "account_inception_date": "2024-03-18",
        "as_of_date": "2026-09-02",
        "history_coverage_start": "2024-03-18",
        "history_coverage_end": "2026-09-02",
        "trades_complete_since_inception": True,
        "dividends_complete_since_inception": True,
        "corporate_actions_complete_since_inception": True,
        "dividends": [],
        "corporate_actions": [],
    }


class SkillRoutingContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        cls.valuation = (SKILL_ROOT / "references" / "valuation-framework.md").read_text(
            encoding="utf-8"
        )
        cls.dcf = (SKILL_ROOT / "references" / "dcf-framework.md").read_text(encoding="utf-8")

    def test_01_aapl_reasonable_valuation_routes_to_valuation_not_ibkr(self):
        self.assertIn("估值模式", self.skill)
        self.assertIn("不读取个人账户", self.skill)
        self.assertIn("Comps", self.valuation)
        self.assertIn("合理价值", self.valuation)

    def test_02_tsm_dcf_contract_has_required_components(self):
        for item in ("UFCF", "WACC", "Gordon Growth Model", "DCF Bridge", "5×5"):
            self.assertIn(item, self.dcf)

    def test_03_combined_tsm_routes_to_valuation_and_ibkr_lifetime(self):
        self.assertIn("综合模式", self.skill)
        self.assertIn("分别完成公司估值与 IBKR 生命周期分析", self.skill)
        self.assertIn("即使中间一次或多次完全清仓，也不得重置历史", self.skill)


class LifetimeCostTests(unittest.TestCase):
    def test_04_tsm_profit_adjusted_cost_uses_lifetime_history(self):
        payload = base_payload()
        payload.update(
            {
                "trades": [
                    {"date": "2024-06-01", "symbol": "TSM", "side": "BUY", "quantity": 100, "price": 300, "commission": 50, "currency": "USD"},
                    {"date": "2025-06-01", "symbol": "TSM", "side": "SELL", "quantity": 60, "price": 300, "commission": 50, "currency": "USD"},
                ],
                "current_position": {"quantity": 40},
            }
        )
        result = calculate_adjusted_cost(payload)
        self.assertEqual(result["data_completeness_level"], "A")
        self.assertAlmostEqual(result["profit_adjusted_cost"], 302.5)

    def test_05_soxx_uses_same_lifetime_cost_but_etf_contract_avoids_company_dcf(self):
        payload = base_payload("SOXX")
        payload.update(
            {
                "trades": [
                    {"date": "2024-04-01", "symbol": "SOXX", "side": "BUY", "quantity": 10, "price": 200, "commission": 2},
                    {"date": "2025-04-01", "symbol": "SOXX", "side": "SELL", "quantity": 4, "price": 250, "commission": 2},
                ],
                "current_position": {"quantity": 6},
            }
        )
        result = calculate_adjusted_cost(payload)
        self.assertAlmostEqual(result["profit_adjusted_cost"], 167.333333, places=5)
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("ETF 不做传统公司 DCF", skill)

    def test_06_full_exit_and_rebuy_does_not_reset_history(self):
        payload = base_payload()
        payload.update(
            {
                "trades": [
                    {"date": "2024-04-01", "symbol": "TSM", "side": "BUY", "quantity": 10, "price": 100, "commission": 0},
                    {"date": "2025-04-01", "symbol": "TSM", "side": "SELL", "quantity": 10, "price": 150, "commission": 0},
                    {"date": "2026-04-01", "symbol": "TSM", "side": "BUY", "quantity": 10, "price": 120, "commission": 0},
                ],
                "current_position": {"quantity": 10},
            }
        )
        result = calculate_adjusted_cost(payload)
        self.assertAlmostEqual(result["profit_adjusted_cost"], 70.0)
        self.assertEqual(result["first_trade_date"], "2024-04-01")

    def test_07_reconcile_batches_deduplicates_and_matches_position(self):
        bundle = base_payload()
        bundle.pop("history_coverage_start")
        bundle.pop("history_coverage_end")
        bundle.update(
            {
                "current_position": {"quantity": 6},
                "trade_batches": [
                    {
                        "coverage_start": "2024-03-18",
                        "coverage_end": "2025-06-30",
                        "trades": [
                            {"execution_id": "a", "date": "2024-05-01", "symbol": "TSM", "side": "BUY", "quantity": 10, "price": 100, "commission": 1}
                        ],
                    },
                    {
                        "coverage_start": "2025-06-01",
                        "coverage_end": "2026-09-02",
                        "trades": [
                            {"execution_id": "a", "date": "2024-05-01", "symbol": "TSM", "side": "BUY", "quantity": 10, "price": 100, "commission": 1},
                            {"execution_id": "b", "date": "2026-01-01", "symbol": "TSM", "side": "SELL", "quantity": 4, "price": 150, "commission": 1},
                        ],
                    },
                ],
            }
        )
        result = reconcile_history(bundle)
        self.assertEqual(result["reconciliation"]["duplicates_removed"], 1)
        self.assertTrue(result["calculation"]["shares_reconciled"])
        self.assertEqual(result["calculation"]["reconstructed_shares"], 6.0)

    def test_08_incomplete_dividends_downgrades_to_level_b(self):
        payload = base_payload()
        payload.update(
            {
                "dividends_complete_since_inception": False,
                "trades": [
                    {"date": "2024-04-01", "symbol": "TSM", "side": "BUY", "quantity": 10, "price": 100, "commission": 1}
                ],
                "dividends": [{"date": "2026-01-01", "symbol": "TSM", "net_amount": 10}],
                "current_position": {"quantity": 10},
            }
        )
        result = calculate_adjusted_cost(payload)
        self.assertEqual(result["data_completeness_level"], "B")
        self.assertIsNone(result["dividend_adjusted_cost"])
        self.assertAlmostEqual(result["partial_dividend_adjusted_cost_estimate"], 99.1)

    def test_09_zero_position_has_no_division_and_reports_net_cash_result(self):
        payload = base_payload()
        payload.update(
            {
                "trades": [
                    {"date": "2024-04-01", "symbol": "TSM", "side": "BUY", "quantity": 10, "price": 100, "commission": 1},
                    {"date": "2025-04-01", "symbol": "TSM", "side": "SELL", "quantity": 10, "price": 120, "commission": 1},
                ],
                "current_position": {"quantity": 0},
            }
        )
        result = calculate_adjusted_cost(payload)
        self.assertIsNone(result["profit_adjusted_cost"])
        self.assertIsNone(result["dividend_adjusted_cost"])
        self.assertAlmostEqual(result["lifetime_net_cash_result"], 198.0)

    def test_10_share_mismatch_forces_level_c(self):
        payload = base_payload()
        payload.update(
            {
                "trades": [
                    {"date": "2024-04-01", "symbol": "TSM", "side": "BUY", "quantity": 10, "price": 100, "commission": 1}
                ],
                "current_position": {"quantity": 12},
            }
        )
        result = calculate_adjusted_cost(payload)
        self.assertEqual(result["data_completeness_level"], "C")
        self.assertFalse(result["profit_adjusted_cost_complete"])
        self.assertAlmostEqual(result["share_reconciliation_difference"], -2.0)


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from validate_dcf_model_contract import validate_dcf_contract  # noqa: E402


def valid_tsm_payload():
    return {
        "analysis_run_date": "2026-09-04",
        "valuation_date": "2026-09-02",
        "fiscal_year_end": "2026-12-31",
        "latest_filing_date": "2026-07-16",
        "latest_reported_period_end": "2026-06-30",
        "latest_reported_balance_sheet_date": "2026-06-30",
        "latest_filing_verified_online": True,
        "latest_filing_source_url": "https://investor.tsmc.com/english/quarterly-results/2026/q2",
        "financial_data_retrieved_at": "2026-09-04T09:30:00+08:00",
        "newer_filing_available": False,
        "reported_to_valuation_bridge": True,
        "post_valuation_stub": True,
        "stub_only_in_dcf": True,
        "date_based_discounting": True,
        "periods_non_overlapping": True,
        "history_fiscal_years": 5,
        "history_quarters": 8,
        "historical_data_limit_disclosed": False,
        "accounting_framework_consistent": True,
        "parent_net_income_used_for_eps": True,
        "nci_reconciled": True,
        "eps_reconciliation_difference": 0.0,
        "eps_reconciliation_tolerance": 0.01,
        "dividends_paid_source_type": "cash_flow_statement",
        "nwc_mapping_consistent": True,
        "full_year_and_stub_double_counted": False,
        "cash_roll_forward_tied": True,
        "hidden_plug": False,
        "cash_reasonableness_warning": False,
        "cash_reasonableness_explained": False,
        "calculated_wacc": 0.109,
        "selected_wacc": 0.109,
        "risk_overlay": 0.0,
        "risk_overlay_documented": False,
        "terminal_growth": 0.03,
        "terminal_value_to_ev": 0.74,
        "terminal_economics_consistent": True,
        "price_snapshot": {
            "date": "2026-09-02",
            "time": "10:15:30",
            "timezone": "America/New_York",
            "source": "IBKR",
            "type": "Last",
        },
        "current_price": 412.03,
        "base_fair_value": 253.87,
        "discount_premium_label": "Premium to Base Fair Value",
        "features": {
            "formula_linked_three_statement": True,
            "bear_base_bull": True,
            "wacc_terminal_growth_sensitivity": True,
            "ufcf": True,
            "mid_year_convention": True,
            "gordon_growth_terminal_value": True,
            "exit_multiple_cross_check": True,
            "is_adr": True,
            "adr_ratio": 5,
        },
    }


class DcfModelContractTests(unittest.TestCase):
    def test_01_tsm_interim_stub_contract_passes(self):
        result = validate_dcf_contract(valid_tsm_payload())
        self.assertEqual(result["status"], "PASS")

    def test_02_interim_valuation_rejects_full_year_dcf(self):
        payload = valid_tsm_payload()
        payload["stub_only_in_dcf"] = False
        payload["full_year_and_stub_double_counted"] = True
        result = validate_dcf_contract(payload)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("double counted" in item for item in result["errors"]))

    def test_03_history_requires_five_years_and_eight_quarters(self):
        payload = valid_tsm_payload()
        payload["history_fiscal_years"] = 3
        payload["history_quarters"] = 4
        result = validate_dcf_contract(payload)
        self.assertEqual(result["status"], "FAIL")
        payload["historical_data_limit_disclosed"] = True
        self.assertEqual(validate_dcf_contract(payload)["status"], "PASS WITH WARNINGS")

    def test_04_mixed_accounting_framework_or_wrong_eps_numerator_fails(self):
        payload = valid_tsm_payload()
        payload["accounting_framework_consistent"] = False
        payload["parent_net_income_used_for_eps"] = False
        payload["nci_reconciled"] = False
        payload["eps_reconciliation_difference"] = 0.25
        result = validate_dcf_contract(payload)
        self.assertEqual(result["status"], "FAIL")
        self.assertGreaterEqual(len(result["errors"]), 4)

    def test_05_declared_dividend_is_not_dividends_paid(self):
        payload = valid_tsm_payload()
        payload["dividends_paid_source_type"] = "declared_or_appropriated"
        result = validate_dcf_contract(payload)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("Dividends Paid" in item for item in result["errors"]))

    def test_06_nwc_mapping_must_match_all_three_uses(self):
        payload = valid_tsm_payload()
        payload["nwc_mapping_consistent"] = False
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")

    def test_07_cash_warning_cannot_be_hidden_by_balancing_checks(self):
        payload = valid_tsm_payload()
        payload["cash_reasonableness_warning"] = True
        payload["cash_reasonableness_explained"] = True
        self.assertEqual(validate_dcf_contract(payload)["status"], "PASS WITH WARNINGS")
        payload["cash_reasonableness_explained"] = False
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")

    def test_08_unexplained_wacc_difference_fails(self):
        payload = valid_tsm_payload()
        payload["selected_wacc"] = 0.114
        payload["risk_overlay"] = 0.005
        payload["risk_overlay_documented"] = False
        result = validate_dcf_contract(payload)
        self.assertEqual(result["status"], "FAIL")
        payload["risk_overlay_documented"] = True
        self.assertEqual(validate_dcf_contract(payload)["status"], "PASS")

    def test_09_terminal_value_warning_thresholds(self):
        watch = valid_tsm_payload()
        watch["terminal_value_to_ev"] = 0.75
        result = validate_dcf_contract(watch)
        self.assertEqual(result["status"], "PASS WITH WARNINGS")
        self.assertTrue(any("WATCH" in item for item in result["warnings"]))

        high = copy.deepcopy(watch)
        high["terminal_value_to_ev"] = 0.85
        result = validate_dcf_contract(high)
        self.assertTrue(any("HIGH DEPENDENCE" in item for item in result["warnings"]))

    def test_10_premium_cannot_be_labeled_margin_of_safety(self):
        payload = valid_tsm_payload()
        payload["discount_premium_label"] = "Margin of Safety"
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")

    def test_11_price_snapshot_requires_time_timezone_source_and_type(self):
        payload = valid_tsm_payload()
        payload["price_snapshot"].pop("timezone")
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")

    def test_12_non_adr_company_does_not_need_adr_ratio(self):
        payload = valid_tsm_payload()
        payload["features"].pop("is_adr")
        payload["features"].pop("adr_ratio")
        self.assertEqual(validate_dcf_contract(payload)["status"], "PASS")

        payload["features"]["is_adr"] = True
        result = validate_dcf_contract(payload)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("adr_ratio" in item for item in result["errors"]))

    def test_13_latest_filing_must_be_verified_and_incorporated(self):
        payload = valid_tsm_payload()
        payload["latest_filing_verified_online"] = False
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")

        payload = valid_tsm_payload()
        payload["newer_filing_available"] = True
        result = validate_dcf_contract(payload)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("newer available filing" in item for item in result["errors"]))

    def test_14_latest_period_must_drive_balance_sheet(self):
        payload = valid_tsm_payload()
        payload["latest_reported_balance_sheet_date"] = "2026-03-31"
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")


    def test_15_terminal_growth_must_be_below_wacc(self):
        payload = valid_tsm_payload()
        payload["terminal_growth"] = 0.109
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")
        payload.pop("terminal_growth")
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")

    def test_16_historical_valuation_rejects_look_ahead_filing(self):
        payload = valid_tsm_payload()
        payload["valuation_date"] = "2026-07-01"
        result = validate_dcf_contract(payload)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("look-ahead" in item for item in result["errors"]))

    def test_17_discount_cannot_be_labeled_premium(self):
        payload = valid_tsm_payload()
        payload["current_price"] = 200.0
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")
        payload["discount_premium_label"] = "Margin of Safety"
        self.assertEqual(validate_dcf_contract(payload)["status"], "PASS")

    def test_18_exit_multiple_cross_check_is_required(self):
        payload = valid_tsm_payload()
        payload["features"]["exit_multiple_cross_check"] = False
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")

    def test_19_non_numeric_inputs_fail_instead_of_crashing(self):
        payload = valid_tsm_payload()
        payload["eps_reconciliation_difference"] = "n/a"
        self.assertEqual(validate_dcf_contract(payload)["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()

"""Dollar plans not sold by card are paid by a Payoneer request or wire transfer (no database)."""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import Mock

from frappe_stub import _Dict, platform_modules

PKG = Path(__file__).resolve().parents[1] / "reckon_saas_platform"


class PayoneerTests(unittest.TestCase):
    def test_dollar_plans_with_cards_off_and_ai_plans_always(self):
        with platform_modules("paddle", "saas", "invoices", "payoneer") as (frappe, (paddle, _saas, invoices, payoneer)):
            frappe.db.get_single_value = Mock(return_value=None)
            cases = ((False, "USD", "accounts", True), (True, "USD", "accounts", False), (True, "USD", "sales_agent", True),
                     (False, "BDT", "sales_agent", False), (True, "BDT", "accounts", False), (False, None, "accounts", False))
            for on, currency, module, expected in cases:
                paddle.is_enabled = Mock(return_value=on)
                plan = {"currency": currency, "saas_module": module}
                self.assertEqual(payoneer.pays_plan(plan), expected)
                self.assertEqual({"Payoneer", "Wire Transfer"} <= set(payoneer.plan_providers(plan)), expected)
                self.assertEqual("bKash" in payoneer.plan_providers(plan), not expected)
                self.assertEqual(payoneer.plan_instructions(plan), payoneer.PLAN_TEXT if expected else invoices.DEFAULT_INSTRUCTIONS)

    def test_an_invoice_is_judged_by_its_plan(self):
        with platform_modules("payoneer") as (frappe, (payoneer,)):
            frappe.db.get_value = Mock(return_value=_Dict(saas_module="reckonerp", covered_modules="hrms\nsales_agent"))
            self.assertEqual(payoneer.for_record({"plan": "P", "currency": "USD"})["covered_modules"], "hrms\nsales_agent")
            self.assertEqual(payoneer.for_record({"currency": "USD", "module": "crm"})["saas_module"], "crm")

    def signup(self, currency, on=False):
        with platform_modules("marketing", "paddle", "vat", "coupons", "plan_billing", "invoices", "payoneer", "saas") as (frappe, mods):
            _m, paddle, _v, _c, billing, _i, _p, saas = mods
            frappe.db.get_single_value = Mock(return_value=None)
            frappe.db.get_value = Mock(side_effect=lambda *a, **k: _Dict(plan="P", billing_cycle="Monthly") if k.get("as_dict") else None)
            billing.plan_variant = Mock(return_value=_Dict(name="P", plan_name="P", price=10, currency=currency, billing_cycle="Monthly"))
            paddle.is_enabled = Mock(return_value=on)
            paddle.checkout_extras = Mock(return_value=[])
            return saas.signup_payment_info("REG-1")

    def test_signup_asks_where_to_send_the_request(self):
        info = self.signup("USD")
        self.assertEqual((info["payoneer"], info["providers"], info["manual"], info["card"]), (True, ["Payoneer", "Wire Transfer"], True, None))
        taka = self.signup("BDT")
        self.assertFalse(taka["payoneer"])
        self.assertIn("bKash", taka["providers"])

    def test_the_signup_needs_a_real_email_for_payoneer(self):
        with platform_modules("saas") as (frappe, (saas,)):
            frappe.db.get_value = Mock(return_value="Awaiting Payment")
            saas.mark_registration_paid = Mock()
            for bad in ("TRX123", "a@b", "a b@c.com", "<a@b.com>"):
                with self.assertRaisesRegex(Exception, "email address"):
                    saas.submit_registration_payment("REG-1", "Payoneer", bad)
            self.assertFalse(saas.mark_registration_paid.called)
            saas.submit_registration_payment("REG-1", "Payoneer", "buyer@example.com")
            saas.mark_registration_paid.assert_called_once_with("REG-1", "Payoneer", "buyer@example.com")
            with self.assertRaisesRegex(Exception, "email address"):
                saas.submit_registration_payment("REG-1", "Wire Transfer", "TRX123")

    def test_the_pages_use_it(self):
        signup = (PKG / "www" / "reckonerp_signup.html").read_text(encoding="utf-8")
        page = (PKG / "www" / "reckonerp_subscription.html").read_text(encoding="utf-8")
        self.assertIn("if (info.payoneer)", signup)
        self.assertIn("sub.pay_providers or payment_providers", page)
        self.assertLess(page.index("{% if transfer_names %}"), page.index('{% elif pay_show == "usd" %}'))
        with platform_modules("signup_i18n") as (_f, (i18n,)):
            tables = [v for v in vars(i18n).values() if isinstance(v, dict) and "en" in v and "bn" in v]
            for key in ("pay_payoneer", "pay_payoneer_text", "pay_payoneer_email", "pay_payoneer_submit", "pay_payoneer_way"):
                self.assertTrue(any(key in t["en"] and key in t["bn"] and t["en"][key] != t["bn"][key] for t in tables), key)


if __name__ == "__main__":
    unittest.main()

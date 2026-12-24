"""While cards are off, dollar plans are paid by a Payoneer request (no database)."""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import Mock

from frappe_stub import _Dict, platform_modules

PKG = Path(__file__).resolve().parents[1] / "reckon_saas_platform"


class PayoneerTests(unittest.TestCase):
    def test_only_dollar_plans_with_cards_off(self):
        with platform_modules("paddle", "saas", "invoices", "payoneer") as (frappe, (paddle, _saas, invoices, payoneer)):
            frappe.db.get_single_value = Mock(return_value=None)
            for on, currency, expected in ((False, "USD", True), (True, "USD", False), (False, "BDT", False), (True, "BDT", False), (False, None, False)):
                paddle.is_enabled = Mock(return_value=on)
                self.assertEqual(payoneer.pays_plan(currency), expected)
                self.assertEqual("Payoneer" in payoneer.plan_providers(currency), expected)
                self.assertEqual("bKash" in payoneer.plan_providers(currency), not expected)
                self.assertEqual(payoneer.plan_instructions(currency), payoneer.PLAN_TEXT if expected else invoices.DEFAULT_INSTRUCTIONS)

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
        self.assertEqual((info["payoneer"], info["providers"], info["manual"], info["card"]), (True, ["Payoneer"], True, None))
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

    def test_the_pages_use_it(self):
        signup = (PKG / "www" / "reckonerp_signup.html").read_text(encoding="utf-8")
        page = (PKG / "www" / "reckonerp_subscription.html").read_text(encoding="utf-8")
        self.assertIn("if (info.payoneer)", signup)
        self.assertIn("sub.pay_providers or payment_providers", page)
        self.assertLess(page.index("{% if payoneer %}"), page.index('{% elif pay_show == "usd" %}'))
        with platform_modules("signup_i18n") as (_f, (i18n,)):
            tables = [v for v in vars(i18n).values() if isinstance(v, dict) and "en" in v and "bn" in v]
            for key in ("pay_payoneer", "pay_payoneer_text", "pay_payoneer_email", "pay_payoneer_submit"):
                self.assertTrue(any(key in t["en"] and key in t["bn"] and t["en"][key] != t["bn"][key] for t in tables), key)


if __name__ == "__main__":
    unittest.main()

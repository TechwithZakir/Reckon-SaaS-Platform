"""Dollar plans are sold by card, except those with Sales AI Agent; services never are (no database)."""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import Mock

from frappe_stub import _Dict, platform_modules
from test_signup_page_unit import _page_context

PKG = Path(__file__).resolve().parents[1] / "reckon_saas_platform"


def plan(module, currency="USD", covered=""):
    return _Dict(name="P", plan_name="P", saas_module=module, currency=currency, covered_modules=covered, price=10, billing_cycle="Monthly",
                 trial_days=15, paddle_price_id="pri_1", paddle_environment="sandbox")


def text(*parts):
    return PKG.joinpath(*parts).read_text(encoding="utf-8")


class CardSalesTests(unittest.TestCase):
    def test_every_dollar_plan_but_the_ai_ones_is_sold_by_card(self):
        with platform_modules("paddle") as (frappe, (paddle,)):
            frappe.settings.update(paddle_enabled=1, paddle_environment="Sandbox")
            frappe.settings["passwords"] = {"paddle_api_key": "x"}
            for row in (plan("accounts"), plan("crm"), plan("reckonerp", covered="accounts\nhrms\ncrm")):
                self.assertTrue(paddle.card_payment_available(row))
            for row in (plan("sales_agent"), plan("commerce_agent"), plan("reckonerp", covered="hrms\nsales_agent"), plan("reckonerp", covered="hrms,commerce_agent"), plan("accounts", "BDT")):
                self.assertFalse(paddle.card_payment_available(row))

    def test_an_ai_plan_never_reaches_the_paddle_catalog(self):
        with platform_modules("paddle") as (frappe, (paddle,)):
            frappe.settings.update(paddle_enabled=1, paddle_environment="Sandbox")
            frappe.settings["passwords"] = {"paddle_api_key": "x"}
            with self.assertRaisesRegex(Exception, "not sold by card"):
                paddle._sync_plan_doc(plan("sales_agent"))

    def test_the_patch_takes_the_agent_out_of_dollar_suites(self):
        with platform_modules("patches.dollar_suite_without_sales_agent") as (frappe, (patch,)):
            frappe.get_all = Mock(return_value=[_Dict(name="E", covered_modules="accounts\nhrms\nsales_agent\ncrm\ncommerce_agent"), _Dict(name="B", covered_modules="accounts\nhrms\ncrm")])
            frappe.db.set_value, frappe.db.sql, frappe.clear_cache, patch.refresh_description = Mock(), Mock(), Mock(), Mock()
            patch.execute()
            self.assertEqual(frappe.get_all.call_args.kwargs["filters"]["currency"], ["!=", "BDT"])
            frappe.db.set_value.assert_called_once_with("SaaS Plan", "E", "covered_modules", "accounts\nhrms\ncrm")

    def test_signup_lists_the_dollar_ai_plan(self):
        module = _Dict(name="sales_agent", module_name="Sales AI Agent", description="", features="")
        with platform_modules("www.reckonerp_signup") as (frappe, (page,)):
            context = _page_context(page, frappe, {"module": "sales_agent"}, modules=(module,), plans=(plan("sales_agent"), plan("sales_agent", "BDT")))
        self.assertEqual({c["cur"] for c in context.plan_cards}, {"BDT", "USD"})

    def test_the_pages_say_services_are_optional_and_not_sold_by_card(self):
        with platform_modules("card_sales", "legal_pages", "marketing") as (_f, (cs, legal, marketing)):
            for slug in ("payment-policy", "terms-and-conditions"):
                self.assertIn(cs.NOTE, str(legal.PAGES[slug]["sections"]))
            for note in (cs.NOTE, cs.SERVICES_NOTE):
                self.assertIn("optional", note)
                self.assertIn("not by card", note)
                self.assertNotEqual(marketing.marketing_bn.translate(note), note)
        for page in ("reckon_pricing.html", "reckon_modules.html"):
            self.assertIn("m.card_note_line()", text("www", page))
        signup = text("www", "reckonerp_signup.html")
        self.assertIn('<aside class="rk-quote" data-cur-only="BDT"', signup)
        self.assertNotIn("data-usd", signup)


if __name__ == "__main__":
    unittest.main()

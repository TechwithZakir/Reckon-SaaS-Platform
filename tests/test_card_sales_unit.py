"""Only software subscriptions are sold by card: AI marketing plans and services are quoted instead (no database)."""

from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import Mock

import jinja2
from frappe_stub import _Dict, platform_modules
from test_signup_page_unit import _page_context

PKG = Path(__file__).resolve().parents[1] / "reckon_saas_platform"


def plan(module="accounts", currency="USD", covered="", **values):
    return _Dict(name="P", plan_name="P", saas_module=module, currency=currency, covered_modules=covered, price=10, billing_cycle="Monthly",
                 trial_days=15, paddle_price_id="pri_1", paddle_environment="sandbox", **values)


def text(*parts):
    return PKG.joinpath(*parts).read_text(encoding="utf-8")


class CardSalesTests(unittest.TestCase):
    def test_which_plans_are_quoted(self):
        with platform_modules("card_sales") as (_f, (cs,)):
            self.assertTrue(cs.quote_only(plan("sales_agent")))
            self.assertTrue(cs.quote_only(plan("reckonerp", covered="hrms\nsales_agent\ncrm")))
            self.assertFalse(cs.quote_only(plan("reckonerp", covered="accounts\nhrms\ncrm")))
            self.assertFalse(cs.quote_only(plan("sales_agent", "BDT")))
            self.assertFalse(cs.quote_only(plan("accounts")))

    def test_paddle_neither_sells_nor_lists_a_quoted_plan(self):
        with platform_modules("paddle", "saas") as (frappe, (paddle, _saas)):
            frappe.settings.update(paddle_enabled=1, paddle_environment="Sandbox")
            frappe.settings["passwords"] = {"paddle_api_key": "x"}
            self.assertTrue(paddle.card_payment_available(plan("accounts")))
            self.assertFalse(paddle.card_payment_available(plan("sales_agent")))
            self.assertFalse(paddle.plan_needs_sync(plan("sales_agent")))
            with self.assertRaisesRegex(Exception, "not sold by card"):
                paddle._sync_plan_doc(plan("sales_agent"))

    def test_the_server_refuses_a_quoted_plan_and_takes_the_others(self):
        with platform_modules("saas") as (_f, (saas,)):
            with self.assertRaisesRegex(Exception, "contact us for a quote"):
                saas._assert_sold_online(plan("sales_agent"))
            saas._assert_sold_online(plan("sales_agent", "BDT"))
            saas._assert_sold_online(plan("crm"))
        self.assertEqual(text("saas.py").count("    _assert_sold_online(plan_row)\n"), 2)  # signup and adding a module

    def test_signup_lists_no_quoted_plan(self):
        module = _Dict(name="sales_agent", module_name="Sales AI Agent", description="", features="")
        with platform_modules("www.reckonerp_signup") as (frappe, (page,)):
            context = _page_context(page, frappe, {"module": "sales_agent"}, modules=(module,), plans=(plan("sales_agent"), plan("sales_agent", "BDT")))
        self.assertEqual({c["cur"] for c in context.plan_cards}, {"BDT"})

    def test_a_quoted_plan_shows_its_price_with_contact_us(self):
        source = text("templates", "marketing", "macros.html")
        env = jinja2.Environment()
        env.globals.update(tr=lambda s: s, u=lambda s: s, whatsapp_number="880", learning_ready=True)
        rows = [{"name": n, "id": n, "quote_only": q, "price_text": "$15 per month", "trial_days": 15, "features": []} for n, q in (("Agent", True), ("Books", False))]
        module = env.from_string(source).make_module({"tr": lambda s: s, "u": lambda s: s, "whatsapp_number": "880", "learning_ready": True})
        out = str(module.plan_cards({"key": "m", "plans": rows, "plan_sets": [{"cur": "USD", "cycle": "Monthly", "plans": rows}]}))
        agent, books = out.split("<h3>Books</h3>")
        self.assertIn("$15 per month", agent)
        self.assertIn("Contact us for a quote", agent)
        self.assertNotIn("reckonerp-signup", agent)
        self.assertNotIn("free trial", agent)
        self.assertIn("reckonerp-signup", books)

    def test_no_schema_offer_for_a_quoted_plan(self):
        with platform_modules("marketing") as (_f, (marketing,)):
            rows = [{"name": "A", "price": 15.0, "currency": "USD", "quote_only": True}, {"name": "B", "price": 10.0, "currency": "USD"}]
            self.assertEqual([o["name"] for o in marketing.plan_offers("https://x", {"key": "m", "plans": rows})], ["B"])

    def test_added_modules_leave_out_quoted_plans(self):
        with platform_modules("saas", "marketing") as (frappe, (saas, marketing)):
            frappe.db.get_value = Mock(return_value="USD")
            saas._open_module_keys = Mock(return_value=set())
            quoted, sold = {"name": "Q", "cycle": "Monthly", "quote_only": True}, {"name": "S", "cycle": "Monthly"}
            module = {"tagline": "", "url": "/x"}
            marketing.get_modules = Mock(return_value=[
                {**module, "key": "a", "name": "A", "plans": [sold], "plans_by_currency": {"USD": [quoted]}},
                {**module, "key": "b", "name": "B", "plans": [sold], "plans_by_currency": {"USD": [sold, quoted]}},
            ])
            name = next(n for n in dir(saas) if callable(getattr(saas, n)) and "offered.append" in _source(getattr(saas, n)))
            offered = getattr(saas, name)("Co")
        self.assertEqual([(m["key"], [p["name"] for p in m["plans"]]) for m in offered], [("b", ["S"])])

    def test_the_pages_say_what_is_sold_by_card(self):
        with platform_modules("card_sales", "legal_pages", "marketing") as (_f, (cs, legal, marketing)):
            for slug in ("payment-policy", "terms-and-conditions"):
                self.assertIn(cs.NOTE, str(legal.PAGES[slug]["sections"]))
            for note in (cs.NOTE, cs.SERVICES_NOTE):
                self.assertNotEqual(marketing.marketing_bn.translate(note), note)
        for page in ("reckon_pricing.html", "reckon_modules.html"):
            self.assertIn("m.card_note_line()", text("www", page))
        signup = text("www", "reckonerp_signup.html")
        self.assertIn('<aside class="rk-quote" data-cur-only="BDT"', signup)
        self.assertNotIn("data-usd", signup)


def _source(function) -> str:
    import inspect

    try:
        return inspect.getsource(function)
    except (OSError, TypeError):
        return ""


if __name__ == "__main__":
    unittest.main()

"""Policy pages, the payment footer and the Pay in currency chooser."""

from __future__ import annotations

import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "reckon_saas_platform"


def text(*parts):
    return (PKG.joinpath(*parts)).read_text(encoding="utf-8")


class LegalPagesTests(unittest.TestCase):
    def test_the_policies_exist_with_the_company_contact(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("legal_pages", PKG / "legal_pages.py")
        legal = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(legal)
        self.assertEqual(set(legal.PAGES), {"terms-and-conditions", "privacy-policy", "refund-policy", "payment-policy", "security"})
        self.assertEqual(legal.CONTACT_EMAIL, "info@reckon.tech")
        for slug, page in legal.PAGES.items():
            self.assertTrue(page["sections"], slug)
        hooks = text("hooks.py")
        for slug in legal.PAGES:
            self.assertIn(f'"/{slug}"', hooks)

    def test_footers_link_the_policies_and_mention_every_payment_way(self):
        footer = text("templates", "marketing", "pay_footer.html")
        for needle in ("/terms-and-conditions", "/security", "/payment-policy", "/refund-policy", "/privacy-policy", "info@reckon.tech",
                       "bKash", "Nagad", "Rocket", "Bank transfer", "Visa", "PayPal", "Apple Pay",
                       "developer.paddle.com/concepts/payment-methods"):
            self.assertIn(needle, footer)
        self.assertIn("pay_footer.html", text("www", "reckonerp_signup.html"))
        self.assertIn("pay_footer.html", text("www", "reckonerp_subscription.html"))
        # Paddle approves a website only when it links its terms, privacy notice and refund policy.
        for link in ("/terms-and-conditions", "/privacy-policy", "/refund-policy"):
            self.assertIn(link, text("templates", "marketing", "footer.html"))
        self.assertIn('href="/terms-and-conditions"', text("www", "reckonerp_signup.html"))

    def test_checkout_opens_in_the_chosen_currencys_country(self):
        for page in ("reckonerp_signup.html", "reckonerp_subscription.html"):
            self.assertIn("countryCode", text("www", page))
        self.assertIn("PAY_CURRENCIES", text("paddle.py"))

    def test_usd_plans_do_not_offer_bank_or_wallet_payment(self):
        self.assertIn('info["manual"]', text("saas.py"))
        self.assertIn("more.hidden = info.manual === false", text("www", "reckonerp_signup.html"))
        self.assertIn('sub.currency != "BDT"', text("www", "reckonerp_subscription.html"))

    def test_each_policy_has_its_own_at_a_glance_facts(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("legal_pages", PKG / "legal_pages.py")
        legal = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(legal)
        self.assertEqual(set(legal.GLANCE), set(legal.PAGES))
        self.assertEqual(len({tuple(v) for v in map(tuple, legal.GLANCE.values())}), len(legal.PAGES))

    def test_each_policy_has_its_own_page_so_none_is_served_from_anothers_cache(self):
        hooks = text("hooks.py")
        for slug, mod in (("terms-and-conditions", "reckon_terms"), ("privacy-policy", "reckon_privacy_policy"), ("refund-policy", "reckon_refund_policy"),
                          ("payment-policy", "reckon_payment_policy"), ("security", "reckon_security")):
            self.assertIn(f'"/{slug}", "to_route": "{mod}"', hooks)
            self.assertIn(slug, text("www", mod + ".py"))
            self.assertTrue((PKG / "www" / (mod + ".html")).exists())

    def test_plans_sync_to_paddle_when_saved_and_prices_add_tax_on_top(self):
        self.assertIn("paddle.queue_plan_sync", text("hooks.py"))
        self.assertIn("TaxMode.External", text("paddle.py"))
        self.assertIn("paddle.sync_all_plans", text("hooks.py"))  # hourly catch-up
        self.assertIn("paddle.archive_deleted_plan_price", text("hooks.py"))

    def test_every_plan_lists_ask_ai(self):
        self.assertIn("paddle.ensure_ask_ai_feature", text("hooks.py"))
        self.assertIn("add_ask_ai_to_plans", text("patches.txt"))
        self.assertIn("Aura AI Assistance: agentic support", text("marketing.py"))
        self.assertIn("with_ask_ai(", text("marketing.py"))  # plan and module feature lists
        self.assertIn("EVERY_PLAN_LABELS", text("marketing.py"))  # pricing comparison rows

    def test_an_unpaid_invoice_has_a_pay_button(self):
        html = text("www", "reckonerp_subscription.html")
        self.assertIn('inv.status == "Unpaid"', html)
        self.assertIn("data-invoice-pay", html)

    def test_signup_lists_ask_ai_as_the_last_line_of_what_the_plan_includes(self):
        html = text("www", "reckonerp_signup.html")
        self.assertIn("data-always", html)
        self.assertIn("always.map(", html)
        self.assertNotIn('class="rk-note"', html)

    def test_the_subscription_page_has_no_open_app_buttons_and_the_signup_footer_is_styled(self):
        html = text("www", "reckonerp_subscription.html")
        self.assertNotIn("Open {{ sub.module_name", html)
        self.assertNotIn("pay_apps", html)
        chrome = text("templates", "marketing", "chrome.css")
        for needle in (".foot-seo", ".foot-svc", ".foot-co"):
            self.assertIn(needle, chrome)  # the signup page loads chrome.css, not the full marketing stylesheet


if __name__ == "__main__":
    unittest.main()

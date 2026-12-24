"""The billing period and price a visitor sees on signup are the ones the form sends."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import jinja2
from frappe_stub import _Dict, platform_modules
from test_signup_page_unit import _page_context

PKG = Path(__file__).resolve().parents[1] / "reckon_saas_platform"
HTML = (PKG / "www" / "reckonerp_signup.html").read_text(encoding="utf-8")
ACCOUNTS = _Dict(name="accounts", module_name="ReckonBooks", description="", features="")
CRM = _Dict(name="crm", module_name="Reckon CRM", description="", features="")


def plan(**values):
    row = _Dict(name="Basic (USD)", plan_name="Basic (USD)", saas_module="accounts", currency="USD", price=10, billing_cycle="Monthly",
                trial_days=15, features="ask_ai\nUp to 5 WhatsApp users", allow_yearly_payment=1, yearly_months_charged=10, yearly_price=100,
                allow_pos_addon=1, pos_addon_price=5, pos_addon_yearly_price=60)
    row.update(values)
    return row


def picker_inputs(context) -> list[dict]:
    """The plan radios of the page without ?module=, as the browser gets them."""
    start = HTML.index("{% for plan in plan_cards %}")
    block = HTML[start:HTML.index("{% endfor %}\n              </div>\n              {% endif %}", start)] + "{% endfor %}"
    out = jinja2.Environment().from_string(block).render(**context)
    return [dict(re.findall(r'([\w-]+)="([^"]*)"', tag)) for tag in re.findall(r"<input[^>]*>", out)]


class GeneralSignupPageTests(unittest.TestCase):
    def test_every_card_carries_its_own_price_period_and_pos_price(self):
        with platform_modules("www.reckonerp_signup") as (frappe, (page,)):
            context = _page_context(page, frappe, {}, modules=(ACCOUNTS, CRM), plans=(plan(), plan(name="CRM", plan_name="CRM", saas_module="crm")))
        radios = [r for r in picker_inputs(context) if r["value"] == "Basic (USD)"]
        self.assertEqual([(r["data-cycle"], float(r["data-amount"]), float(r["data-pos-amount"])) for r in radios],
                         [("Monthly", 10.0, 5.0), ("Yearly", 100.0, 60.0)])
        for radio in radios:
            self.assertEqual((radio["data-cur"], radio["data-symbol"], radio["data-pd-name"]), ("USD", "$", "Basic (USD)"))
            self.assertTrue(radio["data-pos"])

    def test_a_feature_key_is_shown_in_words_and_written_text_is_kept(self):
        with platform_modules("www.reckonerp_signup") as (frappe, (page,)):
            context = _page_context(page, frappe, {}, modules=(ACCOUNTS, CRM), plans=(plan(),))
        features = context.plan_cards[0]["features"]
        self.assertNotIn("ask_ai", features)
        self.assertIn("Up to 5 WhatsApp users", features)

    def test_choosing_a_module_refreshes_the_total_and_the_period(self):
        self.assertIn('moduleSelect.addEventListener("change", function () { syncCycle(); syncStart(); });', HTML)


class PlanLinkTests(unittest.TestCase):
    def test_pricing_links_name_the_billing_period(self):
        source = "{% import 'macros.html' as m with context %}{{ m.plan_compare(mod) }}"
        env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(PKG / "templates" / "marketing")))
        row = {"id": "Basic (USD)", "name": "Basic", "price_text": "$1", "features": []}
        sets = [{"cur": "USD", "cycle": c, "plans": [row], "matrix": {"plans": [row], "rows": []}} for c in ("Monthly", "Yearly")]
        for mod in ({"key": "accounts", "name": "A", "comparison_sets": sets}, {"key": "accounts", "name": "A", "plan_sets": sets, "plans": []}):
            out = env.from_string(source).render(mod=mod, u=lambda x: x, tr=lambda x: x)
            links = re.findall(r'href="([^"]*reckonerp-signup[^"]*)"', out)
            self.assertEqual([x.rsplit("cycle=", 1)[-1] for x in links], ["Monthly", "Yearly"])

    def test_signup_reads_the_period_from_the_link_and_announces_the_choice(self):
        block = HTML[HTML.index("const wantedPlan"):HTML.index("function setStep")]
        self.assertIn('asked.get("cycle")', block)
        self.assertIn('pick.dispatchEvent(new Event("change"', block)  # so the period, total and POS follow the card
        chrome = (PKG / "templates" / "marketing" / "chrome_js.html").read_text(encoding="utf-8")
        self.assertIn(".get('cycle')", chrome)


class VisiblePlanTests(unittest.TestCase):
    def test_a_switch_of_currency_or_period_never_leaves_a_hidden_plan_selected(self):
        chrome = (PKG / "templates" / "marketing" / "chrome_js.html").read_text(encoding="utf-8")
        paint = chrome[chrome.index("function paint()"):chrome.index("function showCur")]
        self.assertIn("reckon:plan-set", paint)
        self.assertIn('document.addEventListener("reckon:plan-set", ensurePlanSelected);', HTML)

    def test_the_period_is_set_again_just_before_the_form_is_sent(self):
        submit = HTML[HTML.index('form.addEventListener("submit"'):HTML.index("saas.public_signup")]
        self.assertIn("syncCycle();", submit)


class TaxAndLanguageTests(unittest.TestCase):
    NOTE = "Prices are before tax. VAT or sales tax for your country is added when you pay."

    def test_pages_with_prices_say_tax_is_added(self):
        macros = (PKG / "templates" / "marketing" / "macros.html").read_text(encoding="utf-8")
        self.assertIn(self.NOTE, macros)
        for name in ("reckon_pricing.html", "reckon_modules.html"):
            self.assertIn("m.price_note()", (PKG / "www" / name).read_text(encoding="utf-8"))
        with platform_modules("marketing") as (_f, (marketing,)):
            self.assertNotEqual(marketing.marketing_bn.translate(self.NOTE), self.NOTE)

    def test_signup_total_says_tax_is_added_on_card_plans(self):
        self.assertIn('data-tax-note="{{ t.tax_note|e }}"', HTML)
        self.assertIn('taka ? "" : totalBox.getAttribute("data-tax-note")', HTML)
        with platform_modules("signup_i18n") as (_f, (i18n,)):
            self.assertNotEqual(i18n.get_strings("en")["tax_note"], i18n.get_strings("bn")["tax_note"])
            chrome = (PKG / "templates" / "marketing" / "chrome_js.html").read_text(encoding="utf-8")
            self.assertIn(i18n.LANGUAGE_COOKIE + "=", chrome)  # a language picked on any page is kept at signup


if __name__ == "__main__":
    unittest.main()

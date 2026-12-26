"""Modules and features in the owner's order; on the pricing page each in a section that opens and closes."""

from __future__ import annotations

import re
import unittest
from unittest.mock import Mock, patch

from frappe_stub import REPO_ROOT, _Dict, platform_modules
from test_i18n_theme_currency_unit import BASE, plan, request_path
from test_marketing_site_unit import _modules, jinja2

# The order the apps register their modules in on the live site, plus one the owner's order does not name.
KEYS = ["distribution", "accounts", "sales_agent", "crm", "hrms", "reckonerp", "new_module"]
WANTED = ["sales_agent", "reckonerp", "accounts", "crm", "hrms", "distribution", "new_module"]


def definitions():
    # Labels say nothing about the key: modules are matched by key.
    return [{"key": k, "label": f"Label {i}", "description": f"Module {i}.", "subscription_features": []} for i, k in enumerate(KEYS)]


def plans():
    yearly = {**plan("Basic", 5000, "BDT"), "cycle": "Yearly", "price_text": "৳5,000 per year"}
    usd = {**plan("Basic USD", 5, "USD"), "paddle_price": "pri_test", "amount_text": "$5"}
    return [plan("Pro", 900, "BDT"), plan("Basic", 500, "BDT"), yearly, usd]


class PricingOrderTests(unittest.TestCase):
    def test_modules_follow_the_owners_order_everywhere_and_unlisted_ones_come_last(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            marketing.get_plans = Mock(return_value={k: plans() for k in KEYS})
            modules = _modules(marketing, frappe, definitions())
            page = marketing.pricing_page(BASE, modules)
            home, listing = marketing.home_page(BASE, modules), marketing.modules_page(BASE, modules)
            context = _Dict()
            request_path(frappe, "/")
            marketing.shared_context(context, modules)
            slugs = [f["slug"] for f in marketing.FEATURE_LIST]
            wanted_slugs = list(marketing.FEATURE_ORDER)
        for shown in (page["priced"], modules, home["modules"], listing["modules"], context.nav_modules):
            self.assertEqual([m["key"] for m in shown], WANTED)
        self.assertEqual(slugs, wanted_slugs)  # every feature has a place in the order
        self.assertEqual([f["slug"] for f in home["features"]], wanted_slugs)

    def test_the_signup_picker_uses_the_same_order(self):
        with platform_modules("www.reckonerp_signup", "marketing") as (frappe, (signup, _marketing)):
            rows = {
                "SaaS Module": [_Dict(name=k, module_name=k, description="", features="") for k in sorted([*KEYS, "pos", "no_plans"])],
                "SaaS Plan": [_Dict(saas_module=k) for k in [*KEYS, "pos"]],
            }
            frappe.get_all = Mock(side_effect=lambda doctype, **_kw: rows[doctype])
            with patch("reckon_saas_platform.module_registry.addon_keys", return_value={"pos"}):
                shown = [m["key"] for m in signup.get_signup_modules()]
            self.assertEqual(shown, WANTED)  # neither the add-on nor the module without a plan


@unittest.skipUnless(jinja2, "jinja2 is not installed")
class PricingSectionTests(unittest.TestCase):
    def render(self, path):
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.utils.nowdate = Mock(return_value="2026-12-24")
            marketing.get_plans = Mock(return_value={k: plans() for k in KEYS})
            modules = _modules(marketing, frappe, definitions())
            request_path(frappe, path)
            context = _Dict()
            marketing.apply_context(context, marketing.pricing_page(BASE, modules), modules)
            env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(REPO_ROOT)))
            return env.get_template("reckon_saas_platform/www/reckon_pricing.html").render(**context)

    def sections(self, html):
        return re.findall(r'<details class="price-mod" id="module-([a-z_]+)"( open)?>\s*<summary>(.*?)</summary>(.*?)</details>', html, re.S)

    def test_each_module_is_a_section_and_only_the_first_starts_open(self):
        for path in ("/pricing", "/bn/pricing"):
            found = self.sections(self.render(path))
            self.assertEqual([key for key, *_ in found], WANTED)
            self.assertEqual([bool(is_open) for _key, is_open, *_ in found], [True] + [False] * 6)

    def test_plans_of_closed_modules_stay_in_the_page(self):
        for key, _open, _summary, body in self.sections(self.render("/pricing")):
            self.assertIn(f"/reckonerp-signup?module={key}&amp;", body)
            self.assertIn("৳900 per month", body)
            self.assertIn(f'href="/modules/{key}"', body)

    def test_summary_has_the_name_and_cheapest_price_for_every_currency_and_period(self):
        for _key, _open, summary, _body in self.sections(self.render("/pricing")):
            self.assertRegex(summary, r"<h2>Label \d</h2>")
            self.assertNotIn("<a ", summary)  # a link inside the control would confuse keyboard and screen reader users
            prices = re.findall(r'<span class="cur-set[^"]*" data-cur="(\w+)" data-cycle="(\w+)"[^>]*>(.*?)</span>', summary)
            self.assertEqual(prices, [("BDT", "Monthly", "From ৳500 per month"), ("BDT", "Yearly", "From ৳5,000 per year"), ("USD", "Monthly", "From $5 per month")])
            self.assertIn('data-paddle-price="pri_test" data-amount="$5"', summary)  # local currency, as in the plans

    def test_bangla_summary(self):
        _key, _open, summary, body = self.sections(self.render("/bn/pricing"))[0]
        self.assertIn("প্রতি মাসে ৳500 থেকে শুরু", summary)
        self.assertNotIn("From ", summary)
        self.assertIn("সম্পর্কে জানুন", body)

    def test_a_link_to_a_module_opens_it(self):
        html = self.render("/pricing")
        self.assertIn("hashchange", html)
        self.assertIn("details.price-mod", html)

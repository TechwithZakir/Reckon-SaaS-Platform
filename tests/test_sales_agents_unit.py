"""The Sales AI Agent's five agents: on the home page and its own page, in both languages, with honest limits."""

from __future__ import annotations

import unittest

import test_i18n_theme_currency_unit as i18n_pages
from frappe_stub import platform_modules
from test_marketing_site_unit import BASE, _modules, all_pages

try:
    import jinja2
except ModuleNotFoundError:
    jinja2 = None

AGENTS = ["Sales Agent", "Conversations Agent", "Content and Media Agent", "Commerce Agent", "Campaign Agent"]


def _module(mods):
    return next(m for m in mods if m["key"] == "sales_agent")


class SalesAgentCopyTests(unittest.TestCase):
    def test_no_public_page_limits_the_product_to_b2b(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe)  # the fixture still carries the old stored description
            text = repr([dict(p) for p in all_pages(marketing, modules)]) + marketing.llms_full_txt(BASE, modules) + " ".join(marketing.marketing_bn.BN)
        self.assertNotIn("B2B", text)

    def test_a_description_the_vendor_wrote_still_wins(self):
        with platform_modules("module_content") as (_frappe, (content,)):
            self.assertEqual(content.current_description("sales_agent", "Our own words"), "Our own words")
            self.assertNotIn("B2B", content.current_description("sales_agent", "Find, research and qualify B2B customers in Bangladesh, then"))
            self.assertEqual(content.current_description("crm", "Leads."), "Leads.")
            self.assertEqual(content.current_description("crm", None), "")

    def test_agents_are_complete_translated_and_have_an_icon(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            module = _module(_modules(marketing, frappe))
            bn = marketing.marketing_bn.BN
            for agent in module["agents"]:
                self.assertIn(agent["icon"], marketing.GLYPHS)
                for line in (agent["name"], agent["title"], agent["text"], agent["mode"], *agent["points"]):
                    self.assertIn(line, bn)
        self.assertEqual([a["name"] for a in module["agents"]], AGENTS)
        self.assertEqual(module["features"][:5], AGENTS)

    def test_the_answers_state_what_the_agents_do_not_do(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            faqs = dict(_module(_modules(marketing, frappe))["faqs"])
        self.assertIn("Only if you allow it", faqs["Will it message people without approval?"])
        self.assertIn("you publish it yourself", faqs["Which social networks can it publish to?"])
        self.assertTrue(faqs["Can the Commerce Agent change or refund an order?"].startswith("No."))


@unittest.skipUnless(jinja2, "jinja2 is not installed")
class SalesAgentPageTests(unittest.TestCase):
    def render(self, path, build):
        return i18n_pages.BanglaPageTests.render(self, path, build)[1]

    def test_the_home_page_shows_the_agents_above_everything_else(self):
        for path, link in (("/", "/modules/sales_agent"), ("/bn", "/bn/modules/sales_agent")):
            html = self.render(path, lambda m, mods: m.home_page(BASE, mods))
            self.assertEqual(html.count('<article class="agent">'), 5, path)
            self.assertLess(html.index('id="agents-h"'), html.index('id="ai-h"'))
            self.assertIn(f'href="{link}"', html)

    def test_the_home_page_leaves_them_out_when_the_module_is_not_on_sale(self):
        html = self.render("/", lambda m, mods: m.home_page(BASE, [x for x in mods if x["key"] != "sales_agent"]))
        self.assertNotIn("agents-h", html)

    def test_only_the_sales_agent_page_lists_agents(self):
        page = self.render("/modules/sales_agent", lambda m, mods: m.module_page(BASE, _module(mods), mods))
        other = self.render("/modules/accounts", lambda m, mods: m.module_page(BASE, next(x for x in mods if x["key"] == "accounts"), mods))
        self.assertEqual(page.count('<article class="agent">'), 5)
        self.assertNotIn('class="agent"', other)

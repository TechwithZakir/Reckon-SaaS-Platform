"""Aura AI on the public site: the cards, the plan table lines and their limits, in both languages."""

from __future__ import annotations

import unittest
from unittest.mock import Mock

import test_i18n_theme_currency_unit as i18n_pages
from frappe_stub import _Dict, platform_modules
from test_marketing_site_unit import BASE

try:
    import jinja2
except ModuleNotFoundError:
    jinja2 = None


class AuraCopyTests(unittest.TestCase):
    def test_every_line_has_an_icon_and_a_bangla_version(self):
        with platform_modules("marketing", "aura_content") as (_frappe, (marketing, aura)):
            bn = marketing.marketing_bn
            lines = [*aura.AURA_POINTS, *(c[k] for c in aura.AURA_CARDS for k in ("title", "text"))]
            for key in ("accounts", "crm", "hrms", "sales_agent"):
                lines += [r["feature"] for r in aura.plan_rows(key, {"ai_fill": 1})]
            for line in lines:
                self.assertIn(line, bn.BN)
            for card in aura.AURA_CARDS:
                self.assertIn(card["icon"], marketing.GLYPHS)
            self.assertNotEqual(bn.translate("20 a day per person"), "20 a day per person")

    def test_a_plan_lists_only_what_its_module_and_switches_give(self):
        with platform_modules("aura_content") as (_frappe, (aura,)):
            def names(key, **plan):
                return [r["feature"] for r in aura.plan_rows(key, plan)]

            self.assertFalse(any("forecast" in n or "approve" in n for n in names("hrms", ai_fill=1)))
            self.assertFalse(any("forecast" in n for n in names("crm", ai_fill=1)))
            self.assertNotIn(aura.FILL_ROW, names("crm", ai_fill=1))
            self.assertNotIn(aura.FILL_ROW, names("accounts"))  # plans without the switch promise nothing
            on, off = (aura.plan_rows("accounts", {"ai_fill": v, "ai_fill_limit": 20})[-1] for v in (1, 0))
            self.assertEqual((on["included"], on["value"]), (True, "20 a day per person"))
            self.assertFalse(off["included"])

    def test_the_lines_follow_the_aura_line_and_never_repeat_the_vendors_own(self):
        with platform_modules("marketing") as (_frappe, (marketing,)):
            own = {"feature": "Aura AI: reports by email, daily, weekly or monthly", "included": False, "value": ""}
            plan = {"name": "A", "comparison": [{"feature": "Books", "included": True, "value": ""}, own], "ai_fill": 1}
            rows = marketing.comparison_matrix([plan], "accounts")["rows"]
            names = [r["feature"] for r in rows]
            self.assertEqual(marketing.comparison_matrix([{"name": "A", "comparison": [], "features": []}], "accounts")["rows"], [])
        self.assertEqual(names.count(own["feature"]), 1)
        self.assertFalse(rows[names.index(own["feature"])]["cells"][0]["included"])
        self.assertEqual(names[names.index(marketing.ASK_AI_LABEL) + 1], "Aura AI: figures, charts and tables from your own records")

    def test_the_answers_say_what_it_cannot_do_and_where_data_goes(self):
        with platform_modules("marketing") as (_frappe, (marketing,)):
            faqs = dict(marketing.get_feature("aura-ai-assistant")["faqs"])
        self.assertIn("cannot delete records, make payments", faqs["What can Aura AI not do?"])
        self.assertIn("sent to the AI provider", faqs["Where does my data go when I ask a question?"])


@unittest.skipUnless(jinja2, "jinja2 is not installed")
class AuraPageTests(unittest.TestCase):
    def test_home_and_pricing_show_the_six_cards_in_both_languages(self):
        for path, build in (("/", lambda m, mods: m.home_page(BASE, mods)), ("/pricing", lambda m, mods: m.pricing_page(BASE, mods))):
            for prefix in ("", "/bn"):
                address = (prefix + path).rstrip("/") or "/"
                html = i18n_pages.BanglaPageTests.render(self, address, build)[1]
                self.assertEqual(html.count('<article class="aura-card">'), 6, address)
                self.assertIn(f'href="{prefix}/features/aura-ai-assistant"', html)
                self.assertEqual("Reports by email" in html, not prefix, address)


class DecemberPlanRowsTests(unittest.TestCase):
    def run_patch(self, start, times=1):
        with platform_modules("patches.sales_agent_plans_december_features", "marketing") as (frappe, (patch, marketing)):
            rows = [_Dict(name=f"r{i}", feature=f, idx=i) for i, f in enumerate(start, 1)]
            frappe.get_all = lambda dt, **_k: ["Sales Agent Basic"] if dt == "SaaS Plan" else sorted(rows, key=lambda r: r.idx)
            frappe.db.set_value = lambda _dt, name, field, value, **_k: next(r for r in rows if r.name == name).update({field: value})
            frappe.get_doc = lambda d: _Dict(insert=lambda **_k: rows.append(_Dict(d, name=f"n{len(rows)}")))
            frappe.clear_cache = Mock()
            for _ in range(times):
                patch.execute()
            for text in patch.ROWS:
                self.assertIn(text, marketing.marketing_bn.BN)
            rows.sort(key=lambda r: r.idx)
            self.assertEqual([r.idx for r in rows], list(range(1, len(rows) + 1)))
            return [r.feature for r in rows], list(patch.ROWS)

    def test_new_rows_come_after_the_agents_once(self):
        start = ["Sales Agent: x", "Help Center in English and Bangla", "Free trial"]
        for times in (1, 2):
            names, new = self.run_patch(start, times)
            self.assertEqual(names, [*start[:2], *new, "Free trial"])

    def test_rows_already_there_stay_and_an_empty_plan_stays_empty(self):
        names, new = self.run_patch([" your logo on pictures and videos", "Free trial"])
        self.assertEqual(len(names), 2 + len(new) - 1)
        self.assertEqual(self.run_patch([])[0], [])


if __name__ == "__main__":
    unittest.main()

"""The animated feature explainers: every module and feature has one, in both languages, in the page's own words."""

from __future__ import annotations

import re
import unittest

import test_i18n_theme_currency_unit as i18n_pages
from frappe_stub import platform_modules
from test_marketing_site_unit import BASE

try:
    import jinja2
except ModuleNotFoundError:
    jinja2 = None

KINDS = {"rows", "flow", "bars", "board", "cal", "route", "chat", "doc", "switch", "ask"}
CODES = {"kind", "tone", "days"}  # not shown as text
# Product names, plain figures and text that is already Bangla read the same in both languages.
SAME = re.compile(r"Reckon(Books| HRMS| CRM)|Messenger|Facebook( Messenger)?|Instagram|LinkedIn|WhatsApp|English|INV-\d+|[\d৳,.:%/ ]*|.*[\u0980-\u09e5].*")


def _texts(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if key not in CODES:
                yield from _texts(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _texts(item)


class TourContentTests(unittest.TestCase):
    def tours(self, marketing, tours):
        for key in [*tours._MODULES, "commerce_agent"]:
            module = {"key": key, "name": "X", "benefits": (marketing.MODULE_COPY.get(key) or {}).get("benefits")}
            yield key, tours.for_module(module)
        for feature in marketing.FEATURE_LIST:
            yield feature["slug"], tours.for_feature(feature)

    def test_every_tour_is_complete_and_translated(self):
        with platform_modules("marketing", "feature_tours") as (_f, (marketing, tours)):
            missing = set()
            for name, tour in self.tours(marketing, tours):
                self.assertGreaterEqual(len(tour["steps"]), 3, name)
                if name in tours._MODULES:
                    self.assertEqual(len(tour["steps"]), len(tours._MODULES[name]), name)  # no step lost its text
                self.assertEqual(len({s["title"] for s in tour["steps"]}), len(tour["steps"]), name)
                for step in tour["steps"]:
                    self.assertTrue(step["title"] and step["text"], name)
                    self.assertIn(step["scene"]["kind"], KINDS)
                missing |= {t for t in _texts(tour["steps"]) if not SAME.fullmatch(t) and t not in marketing.marketing_bn.BN}
            missing |= {t for t in _texts([x["scene"] for x in tours.SHOWCASE.values()]) if not SAME.fullmatch(t) and t not in marketing.marketing_bn.BN}
            missing |= {t for t in _texts([tours.AURA_CARD["tagline"], tours.AURA_CARD["mini"]["scene"]]) if t and t not in marketing.marketing_bn.BN}
            self.assertEqual(missing, set())

    def test_signup_explains_signing_up_first_and_then_the_module(self):
        with platform_modules("marketing", "feature_tours") as (_f, (marketing, tours)):
            hrms = {"key": "hrms", "name": "Reckon HRMS", "tagline": "HR"}
            unknown = {"key": "payroll_plus", "name": "Payroll Plus", "tagline": "Pay"}
            one = tours.for_signup(hrms, [hrms], True)
            self.assertEqual([s["title"] for s in one["steps"]], ["How to sign up", *(s["title"] for s in tours.for_module(hrms)["steps"])])
            self.assertIn("Verify", one["steps"][0]["scene"]["stages"])
            self.assertNotIn("Verify", tours.for_signup(hrms, [], False)["steps"][0]["scene"]["stages"])
            every = tours.for_signup(None, [hrms, unknown], True)
            self.assertEqual([s["title"] for s in every["steps"]], ["How to sign up", "Reckon HRMS"])
            self.assertEqual(len(tours.for_signup(unknown, [], True)["steps"]), 1)
            for text in filter(None, [one["heading"], *_texts(one["steps"][0])]):
                self.assertIn(text, marketing.marketing_bn.BN)

    def test_every_feature_has_a_tour_and_an_unknown_module_keeps_its_banner(self):
        with platform_modules("marketing", "feature_tours") as (_f, (marketing, tours)):
            self.assertEqual(set(tours._FEATURES), {f["slug"] for f in marketing.FEATURE_LIST})
            self.assertIsNone(tours.for_module({"key": "payroll_plus", "name": "Payroll Plus", "benefits": []}))


@unittest.skipUnless(jinja2, "jinja2 is not installed")
class TourPageTests(unittest.TestCase):
    render = i18n_pages.BanglaPageTests.render

    def test_module_and_feature_pages_show_the_tour_once(self):
        pages = {
            "/modules/distribution": lambda m, mods: m.module_page(BASE, next(x for x in mods if x["key"] == "distribution"), mods),
            "/features/roles-and-security": lambda m, _mods: m.feature_page(BASE, m.get_feature("roles-and-security")),
        }
        for path, build in pages.items():
            for lang in ("", "/bn"):
                _page, html, _m = self.render(lang + path, build)
                self.assertEqual(html.count("data-tour aria-label"), 1, lang + path)
                self.assertEqual(html.count("data-ft-step"), html.count("data-ft-frame>") + 1)  # the script names the button once
                self.assertNotIn('class="banner"', html)
                self.assertNotIn("{name}", html)


    def test_lists_and_home_use_small_pictures_instead_of_the_old_drawings(self):
        pages = {
            "/": (lambda m, mods: m.home_page(BASE, mods), lambda m, mods: len(mods) + 5),
            "/modules": (lambda m, mods: m.modules_page(BASE, mods), lambda m, mods: len(mods) + 1),
            "/features": (lambda m, _mods: m.features_page(BASE), lambda m, _mods: len(m.FEATURE_LIST)),
        }
        for path, (build, count) in pages.items():
            expected = []
            _page, html, _m = self.render(path, lambda m, mods, build=build, count=count, expected=expected: (expected.append(count(m, mods)), build(m, mods))[1])
            self.assertEqual(html.count('class="ft ft-mini"'), expected[0], path)
            self.assertNotIn("illus-", html, path)
            self.assertEqual(html.count("ft-card ft-ask"), 0 if path == "/features" else 1, path)
            if path != "/features":
                cards = html[: html.index("ft-card ft-ask")].rsplit('<ul class="grid">', 1)[1]
                self.assertEqual(cards.count('class="card"'), 3, path)  # third in the list

    def test_the_modules_menu_and_footer_list_have_the_assistant_third(self):
        for prefix in ("", "/bn"):
            _page, html, _m = self.render(prefix or "/", lambda m, mods: m.home_page(BASE, mods))
            before = html.split(">Ask Aura AI</a>")
            self.assertEqual(len(before), 3, prefix)  # the menu and the footer
            for part in before[:2]:
                items = part.rsplit("<div", 1)[1]
                self.assertEqual(items.count(f'<a href="{prefix}/modules/'), 2, prefix)
                self.assertTrue(items.endswith(f'href="{prefix}/features/aura-ai-assistant"'), prefix)


if __name__ == "__main__":
    unittest.main()

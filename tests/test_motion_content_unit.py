"""The animated stories on the public site: complete data, both languages, and only on the pages that use them."""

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

KINDS = {"doc", "rows", "chat", "kpi", "board", "approve", "post"}
# Plain figures read the same in both languages.
FIGURE = re.compile(r"[\d৳,.:%→ ]*")


def _texts(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if key != "kind":
                yield from _texts(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _texts(item)


class MotionContentTests(unittest.TestCase):
    def test_every_story_is_complete_and_translated(self):
        with platform_modules("marketing", "motion_content") as (_frappe, (marketing, motion)):
            for name, story in motion.MOTIONS.items():
                self.assertGreaterEqual(len(story["steps"]), 4, name)
                for step in story["steps"]:
                    self.assertIn(step["kind"], KINDS)
                    if step["kind"] == "board":
                        self.assertLess(step["at"], len(step["cols"]))
            missing = [t for t in _texts(motion.MOTIONS) if not FIGURE.fullmatch(t) and t not in marketing.marketing_bn.BN]
            self.assertEqual(missing, [])

    def test_every_mapped_page_exists(self):
        with platform_modules("marketing", "motion_content") as (_frappe, (marketing, motion)):
            for slug in motion.FEATURE_MOTION:
                self.assertTrue(marketing.get_feature(slug), slug)
            self.assertLessEqual({*motion.FEATURE_MOTION.values(), *motion.MODULE_MOTION.values()}, set(motion.MOTIONS))
            self.assertIsNone(motion.for_module("hrms"))


@unittest.skipUnless(jinja2, "jinja2 is not installed")
class MotionPageTests(unittest.TestCase):
    render = i18n_pages.BanglaPageTests.render

    def _feature(self, slug):
        return lambda m, _mods: m.feature_page(BASE, m.get_feature(slug))

    def test_home_shows_four_stories_in_both_languages(self):
        for path, title in (("/", "How the CRM works"), ("/bn", "CRM কীভাবে কাজ করে")):
            _page, html, _m = self.render(path, lambda m, mods: m.home_page(BASE, mods))
            self.assertEqual(html.count("data-motion aria-label"), 4)
            self.assertIn(title, html)
            self.assertIn("prefers-reduced-motion: reduce", html)
            self.assertEqual(html.count('class="mo-f mo-chat on"') + html.count('class="mo-f mo-doc on"') + html.count('class="mo-f mo-board on"') + html.count('class="mo-f mo-rows on"'), 4)

    def test_ai_feature_pages_have_a_story_and_other_pages_carry_no_motion_code(self):
        for slug in ("aura-ai-assistant", "ai-assisted-selling", "ai-agent-development", "modular-erp"):
            _page, html, _m = self.render(f"/features/{slug}", self._feature(slug))
            self.assertEqual(html.count("data-motion aria-label"), 1, slug)
        _page, html, _m = self.render("/features/roles-and-security", self._feature("roles-and-security"))
        self.assertNotIn("data-motion", html)
        self.assertNotIn("@keyframes mo-", html)

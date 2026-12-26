"""The animated "Ask AI" demos on the public site: complete data, both languages, real agents, one on every page."""

from __future__ import annotations

import re
import unittest
from unittest.mock import Mock

import test_i18n_theme_currency_unit as i18n_pages
from frappe_stub import _Dict, platform_modules
from test_marketing_site_unit import BASE, REPO_ROOT, _modules

try:
    import jinja2
except ModuleNotFoundError:
    jinja2 = None

KINDS = {"rows", "kpi", "approve", "post", "none"}
# Plain figures read the same in both languages, and so do file names and text that is already Bangla.
SAME = re.compile(r"WhatsApp|[\d৳,.:%/→ ]*|[\w-]+\.pdf|.*[\u0980-\u09e5].*")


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
    def test_every_demo_is_complete_and_translated(self):
        with platform_modules("marketing", "motion_content") as (_frappe, (marketing, motion)):
            for name, story in motion.MOTIONS.items():
                self.assertGreaterEqual(len(story["turns"]), 2, name)
                for turn in story["turns"]:
                    self.assertIn(turn["kind"], KINDS)
                    self.assertTrue(turn["ask"] and turn["agent"] and turn["work"] and turn["reply"], name)
                    self.assertEqual("done" in turn, turn["kind"] == "approve", turn["ask"])
            missing = [t for t in _texts(motion.MOTIONS) if not SAME.fullmatch(t) and t not in marketing.marketing_bn.BN]
            self.assertEqual(missing, [])

    def test_the_sales_demo_shows_the_products_real_agents(self):
        with platform_modules("module_content", "motion_content") as (_frappe, (content, motion)):
            self.assertEqual([t["agent"] for t in motion.MOTIONS["sales"]["turns"]], content.agent_names("sales_agent"))
            real = {*content.agent_names("sales_agent")}
            for story in motion.MOTIONS.values():
                for turn in story["turns"]:
                    self.assertTrue(turn["agent"] in real or turn["agent"].startswith(("Aura AI", "Your ")), turn["agent"])

    def test_every_feature_and_industry_has_its_own_demo(self):
        with platform_modules("marketing", "motion_content", "industries") as (_frappe, (marketing, motion, industries)):
            self.assertEqual(set(motion.FEATURE_MOTION), {f["slug"] for f in marketing.FEATURE_LIST})
            for industry in industries.INDUSTRIES:
                self.assertIn(industry["slug"], motion.MOTIONS)
            self.assertLessEqual({*motion.FEATURE_MOTION.values(), *motion.MODULE_MOTION.values()}, set(motion.MOTIONS))

    def test_customers_never_read_about_tenants(self):
        with platform_modules("module_content", "marketing") as (_frappe, (content, marketing)):
            for old, new in content.PLAIN_DESCRIPTIONS.items():
                shown = content.current_description("crm", old)
                self.assertEqual(shown, new)
                self.assertNotIn("tenant", shown)
                self.assertIn(new, marketing.marketing_bn.BN)
            self.assertEqual(content.current_description("crm", "Written by the vendor."), "Written by the vendor.")


@unittest.skipUnless(jinja2, "jinja2 is not installed")
class MotionPageTests(unittest.TestCase):
    render = i18n_pages.BanglaPageTests.render

    def test_every_page_has_one_demo_and_home_has_four(self):
        pages = {
            "/": lambda m, mods: m.home_page(BASE, mods),
            "/features": lambda m, _mods: m.features_page(BASE),
            "/features/roles-and-security": lambda m, _mods: m.feature_page(BASE, m.get_feature("roles-and-security")),
            "/modules": lambda m, mods: m.modules_page(BASE, mods),
            "/industries": lambda m, _mods: m.industries_page(BASE),
            "/pricing": lambda m, mods: m.pricing_page(BASE, mods),
            "/faq": lambda m, mods: m.faq_page(BASE, mods),
            "/integrations": lambda m, _mods: m.integrations_page(BASE),
        }
        for path, build in pages.items():
            for lang in ("", "/bn"):
                _page, html, _m = self.render((lang + path).rstrip("/") or "/", build)
                self.assertEqual(html.count("data-motion aria-label"), 4 if path == "/" else 1, lang + path)
                self.assertIn("prefers-reduced-motion: reduce", html)
                self.assertEqual(html.count('class="mo-f on"'), 4 if path == "/" else 1)
                self.assertNotIn("{agent}", html)
                self.assertIn("aura-ai-mark.webp", html)
                self.assertIn("Message Aura AI…" if not lang else "Aura AI-কে লিখুন…", html)  # drawn as the product's own window
                self.assertEqual("How can I help with ReckonERP?" in html, not lang)

    def test_every_module_and_industry_page_has_a_demo(self):
        with platform_modules("marketing", "industries") as (frappe, (marketing, industries)):
            frappe.utils.nowdate = Mock(return_value="2026-11-05")
            modules = _modules(marketing, frappe)
            env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(REPO_ROOT)))
            pages = [("reckon_modules", marketing.module_page(BASE, m, modules)) for m in modules]
            pages += [("reckon_industries", marketing.industry_page(BASE, i, modules)) for i in industries.INDUSTRIES]
            for template, page in pages:
                context = _Dict()
                marketing.apply_context(context, page, modules)
                html = env.get_template(f"reckon_saas_platform/www/{template}.html").render(**context)
                self.assertEqual(html.count("data-motion aria-label"), 1, page["path"])

    def test_blog_pages_have_a_demo(self):
        source = (REPO_ROOT / "reckon_saas_platform/www/reckon_blog.html").read_text(encoding="utf-8")
        self.assertIn("mo.band(page.motion)", source)
        self.assertIn("mo.story(page.motion)", source)
        with platform_modules("marketing", "blog") as (_frappe, (_marketing, blog)):
            article = {"slug": "a", "title": "A", "url": "/blog/a", "summary": "S", "module": "crm", "body": "Text", "published": "2026-11-05",
                       "category": "Guide", "keywords": "", "image": "", "modified": "2026-11-05", "updated": "2026-11-05", "author": ""}
            self.assertIn("leads", blog.article_page(BASE, article, [article])["motion"]["title"])
            self.assertTrue(blog.blog_page(BASE, [article])["motion"])

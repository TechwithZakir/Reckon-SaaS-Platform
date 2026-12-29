"""The Sales AI Agent posts and the Aura AI module posts: publish rules, structure, links, product claims and the seed."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

from frappe_stub import platform_modules

PKG = Path(__file__).resolve().parents[1] / "reckon_saas_platform"
BASE = "https://example.test"
MODS = (
    "marketing", "seo", "seo_agent", "blog", "blog_agent", "blog_seed", "blog_html", "blog_guides", "blog_ai_guides",
    "blog_sales_agent_guides", "blog_aura_module_guides", "module_content",
)
AURA = "/features/aura-ai-assistant"


def load():
    ctx = platform_modules(*MODS)
    frappe, mods = ctx.__enter__()
    return ctx, frappe, dict(zip(MODS, mods, strict=True))


class ContentTests(unittest.TestCase):
    def setUp(self):
        ctx, self.frappe, self.by = load()
        self.addCleanup(ctx.__exit__, None, None, None)
        self.sales = self.by["blog_sales_agent_guides"].SALES_AGENT_GUIDES
        self.aura = self.by["blog_aura_module_guides"].AURA_MODULE_GUIDES
        self.posts = self.sales + self.aura
        self.older = self.by["blog_seed"].POSTS + self.by["blog_guides"].GUIDES + self.by["blog_ai_guides"].AI_GUIDES

    def test_ten_new_posts_that_pass_the_publish_rules(self):
        agent, clean = self.by["blog_agent"], self.by["blog_html"]
        self.assertEqual((len(self.sales), len(self.aura)), (5, 5))
        self.assertEqual(len({p["slug"] for p in self.posts} | {p["slug"] for p in self.older}), 34)  # no clash
        self.assertEqual(len({p["title"] for p in self.posts} | {p["title"] for p in self.older}), 34)
        for post in self.posts:
            slug = post["slug"]
            self.assertRegex(slug, r"^[a-z0-9][a-z0-9-]{2,78}$")
            self.assertTrue(20 <= len(post["title"]) <= 58, f"{slug}: {len(post['title'])}")
            self.assertTrue(70 <= len(post["summary"]) <= 160, f"{slug}: {len(post['summary'])}")
            words = len(re.findall(r"\w+", clean.plain_text(post["body"])))
            self.assertTrue(800 <= words <= 2200, f"{slug}: {words} words")
            self.assertIsNone(agent.FORBIDDEN_ARTICLE.search(post["title"] + post["summary"] + post["body"]), slug)
            self.assertNotIn("http://", post["body"], slug)
            self.assertFalse(agent.cliches(post["body"]), f"{slug}: {agent.cliches(post['body'])}")
            self.assertIn(post["category"], self.by["blog"].CATEGORIES)

    def test_structure_matches_the_other_posts(self):
        blog, clean = self.by["blog"], self.by["blog_html"]
        for post in self.posts:
            body = post["body"]
            self.assertTrue(body.startswith("<p><strong>Short answer:</strong>"), post["slug"])
            self.assertEqual(body.count("<table>"), 1, post["slug"])
            headings = re.findall(r"<h2>(.*?)</h2>", body)
            for needed in ("The problem", "The solution: a practical path", "Where ReckonERP fits", "Conclusion", "Frequently asked questions"):
                self.assertIn(needed, headings, post["slug"])
            self.assertEqual(headings[0], post["story_title"], post["slug"])
            self.assertGreaterEqual(len(blog.extract_faqs(clean.sanitize_html(body))), 4, post["slug"])

    def test_links_resolve_and_each_post_links_its_module_and_aura_ai(self):
        slugs = {p["slug"] for p in self.posts} | {p["slug"] for p in self.older}
        known = {
            "/pricing", "/faq", "/integrations", "/industries", "/reckonerp-signup", "/features/modular-erp",
            "/features/aura-ai-assistant", "/features/ai-assisted-selling", "/features/ai-agent-development",
            "/industries/fmcg-distribution", "/modules/distribution", "/modules/accounts", "/modules/hrms",
            "/modules/crm", "/modules/sales_agent",
        } | {f"/blog/{s}" for s in slugs}
        for post in self.posts:
            links = re.findall(r'href="(/[^"]*)"', post["body"])
            for link in links:
                self.assertIn(link, known, f"{post['slug']}: {link}")
            self.assertIn(AURA, links, post["slug"])
            if post["module"]:
                self.assertIn(f"/modules/{post['module']}", links, post["slug"])
        for post in self.sales:
            self.assertEqual(post["module"], "sales_agent")
            self.assertIn("/features/ai-assisted-selling", post["body"], post["slug"])

    def test_no_competitors_framework_names_or_invented_numbers(self):
        for post in self.posts:
            text = post["body"].lower()
            self.assertNotRegex(text, r"frappe|odoo|\bsap\b|oracle|netsuite|zoho|salesforce|microsoft dynamics", post["slug"])
            self.assertNotRegex(post["body"], r"\d+\s?%", post["slug"])  # no statistics we cannot back
            self.assertNotRegex(post["body"], r"[৳$€]\s?\d", post["slug"])  # no invented prices

    def test_each_sales_post_names_its_agent_as_the_module_page_does(self):
        names = [a["name"] for a in self.by["module_content"].MODULE_DETAILS["sales_agent"]["agents"]]
        self.assertEqual(len(names), 5)
        for post, name in zip(self.sales, names, strict=True):
            self.assertIn(f"The {name}", post["fits"][0], post["slug"])

    def test_aura_ai_claims_follow_the_module(self):
        fits = {p["slug"]: " ".join(p["fits"]) for p in self.aura}
        hr = fits["ai-assistant-for-hr-and-payroll"]
        self.assertIn("cannot run payroll", hr)
        self.assertNotIn("approval card", hr)  # nothing in HR is created from an approval card
        self.assertNotIn("orecast", hr)  # forecasts belong to the modules that keep books
        self.assertNotIn("orecast", fits["ai-assistant-for-crm-and-sales-teams"])
        for slug in ("ai-assistant-for-accounting-software", "ai-assistant-for-distribution-and-inventory"):
            self.assertIn("at least six full months of invoices", fits[slug], slug)
        self.assertIn("never places an order", fits["ai-assistant-for-distribution-and-inventory"])
        self.assertIn("cannot delete records, make payments, post journal entries", fits["ai-assistant-for-accounting-software"])
        self.assertIn("nothing changes in your records until you review and approve it", fits["self-service-erp-implementation-with-ai"])

    def test_styles_are_options_of_the_cover_style_field(self):
        import json

        doctype = json.loads((PKG / "seo_agent_studio" / "doctype" / "seo_article" / "seo_article.json").read_text(encoding="utf-8"))
        field = next(f for f in doctype["fields"] if f["fieldname"] == "cover_style")
        valid = {option for option in field["options"].split("\n") if option}
        for post in self.posts + self.by["blog_ai_guides"].AI_GUIDES:
            self.assertIn(post["style"], valid, post["slug"])  # a style outside the Select options fails the insert


class SeedTests(unittest.TestCase):
    def test_drafts_are_created_once_with_covers_and_never_published(self):
        ctx, frappe, by = load()
        self.addCleanup(ctx.__exit__, None, None, None)
        frappe.utils.get_url = Mock(return_value=BASE + "/")
        existing = {"ai-campaign-agent-email-sms-whatsapp"}
        frappe.db.exists = Mock(side_effect=lambda doctype, name=None: name in existing)
        made, covers = [], []
        frappe.get_doc = Mock(side_effect=lambda values: Mock(insert=lambda ignore_permissions=False: made.append(values)))
        frappe.db.set_value = Mock()
        image = type("Image", (), {"attach_cover": staticmethod(lambda slug, title, category, style=None: covers.append((slug, category, style)) or "/files/c.webp")})
        sys.modules["reckon_saas_platform.blog_image"] = image
        created = by["blog_sales_agent_guides"].seed_sales_agent_guides() + by["blog_aura_module_guides"].seed_aura_module_guides()
        self.assertEqual(len(created), 9)
        self.assertNotIn("ai-campaign-agent-email-sms-whatsapp", created)
        for values in made:
            self.assertEqual((values["doctype"], values["status"], values["source"]), ("SEO Article", "Draft", "Manual"))
            self.assertIn(f"{BASE}/blog/{values['slug']}", values["promo_kit"])
        self.assertEqual(len(covers), 9)

    def test_the_patch_is_registered_after_the_first_ai_posts_and_publishes_nothing(self):
        patches = (PKG / "patches.txt").read_text(encoding="utf-8")
        self.assertIn("reckon_saas_platform.patches.seed_agent_and_module_blog_drafts", patches)
        self.assertTrue(patches.index("seed_ai_guide_blog_drafts") < patches.index("seed_agent_and_module_blog_drafts"))
        patch = (PKG / "patches" / "seed_agent_and_module_blog_drafts.py").read_text(encoding="utf-8")
        self.assertIn("seed_sales_agent_guides()", patch)
        self.assertIn("seed_aura_module_guides()", patch)
        for name in ("blog_sales_agent_guides.py", "blog_aura_module_guides.py"):
            self.assertNotIn("Published", (PKG / name).read_text(encoding="utf-8"), name)


if __name__ == "__main__":
    unittest.main()

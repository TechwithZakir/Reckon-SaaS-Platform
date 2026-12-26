"""Database-free tests for the ready-made copies of the public marketing pages."""

from __future__ import annotations

import ast
import re
import sys
import unittest
from types import ModuleType
from unittest.mock import patch

from frappe_stub import REPO_ROOT, _Dict, platform_modules

PKG = REPO_ROOT / "reckon_saas_platform"


def frappe_website(prefix="website_page::"):
    """The parts of Frappe the renderer builds on."""

    class TemplatePage:
        builds = 0

        def __init__(self, path, http_status_code=None):
            self.path, self.http_status_code, self.template_path = path, http_status_code or 200, ""
            self.set_template_path()

        def set_template_path(self):
            self.template_path = f"www/{self.path}.html"

        def can_render(self):
            return bool(self.template_path)

        def get_html(self):
            type(self).builds += 1
            return f"page {type(self).builds}"

        def build_response(self, html, headers=None):
            return html, headers

    names = ("frappe.website", "frappe.website.page_renderers", "frappe.website.page_renderers.template_page", "frappe.website.utils")
    stubs = {name: ModuleType(name) for name in names}
    stubs[names[2]].TemplatePage = TemplatePage
    if prefix:
        stubs[names[3]].WEBSITE_PAGE_CACHE_PREFIX = prefix
    return stubs


def visit(frappe, path, method="GET", no_cache=False, user="Guest", **args):
    frappe.session.user = user
    frappe.local.response = _Dict()
    frappe.local.request = _Dict(path=path, method=method, args=args, cache_control=_Dict(no_cache=no_cache))


class PageCacheTest(unittest.TestCase):
    def setUp(self):
        for context in (patch.dict(sys.modules, frappe_website()), platform_modules("page_cache")):
            value = context.__enter__()
            self.addCleanup(context.__exit__, None, None, None)
        self.frappe, (self.module,) = value
        self.module.marketing.site_base = lambda: "https://example.test"

    def page(self, name, path, **kwargs):
        visit(self.frappe, path, **kwargs)
        return self.module.PublicPage(name, 200)

    def test_each_address_is_built_once_and_kept_apart(self):
        first = self.page("reckon_features", "/features/a").render()
        self.assertEqual(self.page("reckon_features", "/features/a/").render(), first)
        self.assertTrue(self.frappe.local.response.from_cache)
        self.assertNotEqual(self.page("reckon_features", "/features/b").render()[0], first[0])
        self.assertNotEqual(self.page("reckon_features", "/bn/features/a").render()[0], first[0])
        self.assertIn("max-age=300", first[1]["Cache-Control"])

    def test_ad_links_share_the_copy_and_other_parameters_skip_it(self):
        first = self.page("reckon_pricing", "/pricing").render()
        ad = self.page("reckon_pricing", "/pricing", fbclid="x", utm_source="facebook")
        self.assertTrue(ad.can_render())
        self.assertEqual(ad.render(), first)
        # ``slug`` in the query would choose another page, so it must never reach the shared copy.
        for name in ("slug", "lang", "_lang", "utm_source2"):
            self.assertFalse(self.page("reckon_features", "/features", **{name: "x"}).can_render(), name)

    def test_only_guests_reading_a_public_page_are_served(self):
        self.assertTrue(self.page("index", "/").can_render())
        self.assertFalse(self.page("index", "/", user="owner@example.test").can_render())
        self.assertFalse(self.page("index", "/", method="POST").can_render())
        self.assertFalse(self.page("reckon_features", "/features/A").can_render())
        for name in ("reckonerp_signup", "reckon_invoice", "reckonerp_subscription", "reckonerp_pay", "reckonerp_team", "login"):
            page = self.page(name, f"/{name}")
            self.assertFalse(page.can_render(), name)
            self.assertEqual(page.template_path, "", name)  # no file search either
        self.frappe.conf.developer_mode = 1
        self.assertFalse(self.page("index", "/").can_render())

    def test_clearing_the_website_cache_and_a_hard_reload_rebuild_the_page(self):
        first = self.page("reckon_blog", "/blog/a").render()
        fresh = self.page("reckon_blog", "/blog/a", no_cache=True).render()
        self.assertNotEqual(fresh, first)
        self.assertEqual(self.page("reckon_blog", "/blog/a").render(), fresh)
        self.frappe.cache.delete_keys("website_page::")  # what clear_website_cache does
        self.assertNotEqual(self.page("reckon_blog", "/blog/a").render(), fresh)

    def test_a_missing_page_is_not_kept(self):
        page = self.page("reckon_features", "/features/none")

        def missing():
            raise self.frappe.DoesNotExistError

        page.get_html = missing
        with self.assertRaises(self.frappe.DoesNotExistError):
            page.render()
        self.assertEqual(self.frappe.cache.store, {})

    def test_the_list_matches_the_routes_and_leaves_out_uncached_pages(self):
        hooks = (PKG / "hooks.py").read_text()
        self.assertIn("reckon_saas_platform.page_cache.PublicPage", hooks)
        rules = next(
            ast.literal_eval(node.value)
            for node in ast.parse(hooks).body
            if isinstance(node, ast.Assign) and node.targets[0].id == "website_route_rules"
        )
        routed = {rule["to_route"] for rule in rules if (PKG / "www" / f"{rule['to_route']}.html").exists()}
        private = {name for name in routed if re.search(r"no_cache\s*=\s*1", (PKG / "www" / f"{name}.py").read_text())}
        self.assertEqual(self.module.PUBLIC_PAGES, routed - private | {"index"})


class Frappe15Test(unittest.TestCase):
    def test_nothing_is_kept_where_the_copies_could_not_be_cleared(self):
        with patch.dict(sys.modules, frappe_website(prefix=None)), platform_modules("page_cache") as (frappe, (module,)):
            visit(frappe, "/")
            self.assertFalse(module.PublicPage("index", 200).can_render())


if __name__ == "__main__":
    unittest.main()

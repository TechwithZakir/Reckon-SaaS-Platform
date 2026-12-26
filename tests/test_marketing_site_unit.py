"""Database-free tests for the public marketing site: pages, SEO data, links and crawler files."""

from __future__ import annotations

import json
import re
import unittest
from html.parser import HTMLParser
from unittest.mock import Mock

from frappe_stub import REPO_ROOT, _Dict, platform_modules

try:
    import jinja2
except ModuleNotFoundError:  # CI installs only ruff; the render tests run where jinja2 exists.
    jinja2 = None

BASE = "https://example.test"
PKG = REPO_ROOT / "reckon_saas_platform"

# The three real registrations (labels and feature keys as the product apps publish them).
DEFINITIONS = [
    {
        "key": "distribution",
        "label": "Distribution SaaS",
        "description": "Multi-language SR/DSR distribution for FMCG businesses.",
        "subscription_features": ["dsr_routes", "bangla_pwa", "unknown_future_feature"],
    },
    {
        "key": "accounts",
        "label": "Accounts",
        "description": "Sales, purchase, stock and accounting for any small business.",
        "subscription_features": ["stock_and_warehouses"],
    },
    {
        "key": "sales_agent",
        "label": "Sales AI Agent",
        "description": "Find, research and qualify B2B customers in Bangladesh.",
        "subscription_features": ["frappe_crm_sync"],
    },
]


def _modules(marketing, frappe, definitions=DEFINITIONS, disabled=(), records=()):
    """Modules as the site would list them; ``records`` are SaaS Module rows."""
    frappe.get_installed_apps = Mock(return_value=["app"])
    frappe.get_hooks = Mock(return_value=[dict(d) for d in definitions])
    frappe.db.exists = Mock(return_value=True)
    rows = [_Dict(name=name, enabled=0) for name in disabled]
    rows += [_Dict({"enabled": 1, **row}) for row in records]
    frappe.get_all = Mock(return_value=rows)
    return marketing.get_modules()


def all_pages(marketing, modules):
    pages = [
        marketing.home_page(BASE, modules),
        marketing.features_page(BASE),
        marketing.modules_page(BASE, modules),
        marketing.integrations_page(BASE),
        marketing.industries_page(BASE),
    ]
    pages += [marketing.feature_page(BASE, f) for f in marketing.FEATURE_LIST]
    pages += [marketing.industry_page(BASE, i, modules) for i in __import__("reckon_saas_platform.industries", fromlist=["x"]).INDUSTRIES]
    pages += [marketing.module_page(BASE, m, modules) for m in modules]
    return pages


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs, self.h1 = [], 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h1":
            self.h1 += 1
        if tag in ("a", "img", "link") and (attrs.get("href") or attrs.get("src")):
            self.hrefs.append(attrs.get("href") or attrs.get("src"))


class MarketingDataTests(unittest.TestCase):
    def test_site_never_names_the_framework(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe)
            pages = all_pages(marketing, modules)
            text = json.dumps(pages, default=str) + marketing.llms_txt(BASE, modules)
            text += marketing.robots_txt(BASE) + marketing.sitemap_xml(BASE, modules)
        self.assertNotIn("frappe", text.lower())

    def test_family_products_are_listed_on_the_modules_page(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe)
            page = marketing.modules_page(BASE, modules)
            llms = marketing.llms_txt(BASE, modules)
            slugs = {f["slug"] for f in marketing.FEATURE_LIST}
        names = [a["name"] for a in page["family"]]
        for expected in ("Aura AI Assistance", "Reckon CRM", "Reckon Constructions", "Reckon Real Estate", "Reckon HRMS"):
            self.assertIn(expected, names)
            self.assertIn(expected, llms)
        for app in page["family"]:
            if app.get("url"):
                self.assertIn(app["url"].rsplit("/", 1)[1], slugs)

    def test_signed_in_users_go_to_desk_or_their_saas_page_not_the_marketing_page(self):
        with platform_modules("marketing", "saas", "saas_security", "tenant_security", "module_registry") as (
            frappe,
            (marketing, saas, security, tenant, registry),
        ):
            hooks = {"get_website_user_home_page": []}
            frappe.get_hooks = Mock(side_effect=lambda name, app_name=None: hooks.get(name, []))
            self.assertIsNone(marketing.landing_for_user("Guest"))
            self.assertIsNone(marketing.landing_for_user(None))

            # Administrator always goes to Desk, even though it counts as a vendor.
            security.is_vendor_user = Mock(return_value=True)
            self.assertEqual(marketing.landing_for_user("Administrator"), "/desk")

            # A tenant user goes where the platform has always sent them.
            security.is_vendor_user = Mock(return_value=False)
            tenant.get_user_companies = Mock(return_value=["Acme"])
            saas.get_user_home_page = Mock(return_value="app/distribution")
            self.assertEqual(marketing.landing_for_user("owner@example.test"), "/app/distribution")
            saas.get_user_home_page = Mock(return_value="reckonerp-subscription")
            self.assertEqual(marketing.landing_for_user("owner@example.test"), "/reckonerp-subscription")

            # A vendor superuser (not Administrator) goes to the module's workspace too.
            security.is_vendor_user = Mock(return_value=True)
            tenant.get_user_companies = Mock(return_value=[])
            registry.get_landing_workspace = Mock(return_value="app/distribution")
            self.assertEqual(marketing.landing_for_user("vendor@example.test"), "/app/distribution")

            # Other users with no tenant company go to Desk.
            security.is_vendor_user = Mock(return_value=False)
            self.assertEqual(marketing.landing_for_user("staff@example.test"), "/desk")

            # A module app that claims the user wins, and bare routes get a leading slash.
            hooks["get_website_user_home_page"] = ["x.home"]
            frappe.get_attr = Mock(return_value=lambda user: "desk/sales-agent")
            self.assertEqual(marketing.landing_for_user("rep@example.test"), "/desk/sales-agent")

    def test_home_page_redirects_signed_in_users(self):
        import importlib.util

        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.Redirect = type("Redirect", (Exception,), {})
            frappe.session = _Dict(user="owner@example.test")
            frappe.local.flags = _Dict()
            marketing.landing_for_user = Mock(return_value="/desk/distribution")
            spec = importlib.util.spec_from_file_location("home_page_under_test", PKG / "www" / "index.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            with self.assertRaises(frappe.Redirect):
                module.get_context(_Dict())
            self.assertEqual(frappe.local.flags.redirect_location, "/desk/distribution")

    def test_login_branding_matches_the_landing_page_unless_kept_by_hand(self):
        with platform_modules("install", "marketing") as (frappe, (install, marketing)):
            stored = {
                ("Website Settings", "app_name"): "Frappe",
                ("Website Settings", "app_logo"): "/assets/frappe/images/frappe-framework-logo.svg",
                ("Website Settings", "footer_logo"): "",
                ("Website Settings", "footer_powered"): "Powered by ERPNext",
                ("Website Settings", "copyright"): "My Own Company",
                ("Website Settings", "favicon"): "",
                ("System Settings", "app_name"): "ERPNext",
            }
            frappe.db.exists = Mock(return_value=True)
            frappe.get_meta = Mock(return_value=Mock(has_field=Mock(return_value=True)))
            frappe.db.get_single_value = Mock(side_effect=lambda dt, field: stored[(dt, field)])
            frappe.db.set_single_value = Mock(side_effect=lambda dt, field, value: stored.update({(dt, field): value}))

            frappe.conf = _Dict(reckon_saas_keep_branding=1)
            install.ensure_site_branding()
            frappe.db.set_single_value.assert_not_called()

            frappe.conf = _Dict()
            install.ensure_site_branding()
            self.assertEqual(stored[("Website Settings", "app_name")], "ReckonERP")
            self.assertEqual(stored[("System Settings", "app_name")], "ReckonERP")
            self.assertEqual(stored[("Website Settings", "app_logo")], marketing.LOGO)
            self.assertEqual(stored[("Website Settings", "footer_logo")], marketing.LOGO)
            self.assertEqual(stored[("Website Settings", "footer_powered")], "Powered by ReckonERP")
            self.assertEqual(stored[("Website Settings", "copyright")], "Reckon Technologies Ltd.")
            self.assertEqual(stored[("Website Settings", "favicon")], marketing.ICON)
            frappe.db.set_single_value.reset_mock()
            install.ensure_site_branding()
            frappe.db.set_single_value.assert_not_called()

    def test_login_page_script_uses_the_landing_page_brand(self):
        script = (PKG / "public" / "js" / "reckon_login.js").read_text(encoding="utf-8")
        for expected in ("ReckonERP", "reckonerp-logo.webp", "Powered by ReckonERP", "Reckon Technologies Ltd."):
            self.assertIn(expected, script)
        self.assertTrue((PKG / "public" / "css" / "reckon_login.css").exists())
        hooks = (PKG / "hooks.py").read_text(encoding="utf-8")
        for expected in ("reckon_login.js", "reckon_login.css", "website_user_home_page", "redirect_signed_in_home"):
            self.assertIn(expected, hooks)

    def test_home_hook_returns_the_module_page_and_does_not_loop(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            marketing.landing_for_user = Mock(return_value="/desk/distribution")
            self.assertEqual(marketing.website_user_home_page("owner@example.test"), "/desk/distribution")
            self.assertFalse(frappe.flags.reckon_saas_home_chain)
            frappe.flags.reckon_saas_home_chain = True
            self.assertIsNone(marketing.website_user_home_page("owner@example.test"))

    def test_signed_in_visit_to_the_root_gets_an_uncached_302(self):
        class Response:
            status_code = 200
            headers = {}
            body = b"page"

            def set_data(self, data):
                self.body = data

        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.session = _Dict(user="owner@example.test")
            marketing.landing_for_user = Mock(return_value="/desk/distribution")
            for path in ("/", "/index"):
                response = Response()
                response.headers = {}
                marketing.redirect_signed_in_home(response, _Dict(path=path, method="GET"))
                self.assertEqual(response.status_code, 302, path)
                self.assertEqual(response.headers["Location"], "/desk/distribution")
                self.assertEqual(response.headers["Cache-Control"], "no-store")
            # Other pages, other methods and guests are left alone.
            for request in (_Dict(path="/features", method="GET"), _Dict(path="/", method="POST")):
                response = Response()
                response.headers = {}
                marketing.redirect_signed_in_home(response, request)
                self.assertEqual(response.status_code, 200)
            marketing.landing_for_user = Mock(return_value=None)
            response = Response()
            response.headers = {}
            marketing.redirect_signed_in_home(response, _Dict(path="/", method="GET"))
            self.assertEqual(response.status_code, 200)

    def test_signup_text_stays_readable_in_dark_mode(self):
        signup = (PKG / "www" / "reckonerp_signup.html").read_text(encoding="utf-8")
        # Headings must not fall back to the framework's near-black default.
        self.assertIn(".rk-page h1, .rk-page h2, .rk-page h3, .rk-page h4 { color: var(--rk-ink); }", signup)
        self.assertIn("::placeholder { color: var(--mut)", signup)
        self.assertIn(".rk-lang a.is-active { background: var(--brand); color: var(--on); }", signup)
        self.assertNotIn("var(--rk-card)4", signup)  # a colour replaced halfway through its hex digits
        dark = signup[signup.index("@media (prefers-color-scheme: dark) {", signup.index(".rk-page ::placeholder")):]
        for selector in (".rk-chip", ".rk-alert.is-error", ".rk-alert.is-info"):
            self.assertIn(selector, dark)

    def test_tracking_ids_are_validated_and_unset_means_off(self):
        good = _Dict(
            google_tag_manager_id="GTM-ABC1234", google_analytics_id="G-ABCDEF1234", meta_pixel_id="123456789012345",
            google_site_verification="abcDEF_123-xyz9", bing_site_verification="A1B2C3D4E5F6A7B8", meta_domain_verification="x" * 12,
            tracking_consent="Ask visitors first",
        )
        evil = _Dict(
            google_tag_manager_id="GTM-X'><script>", google_analytics_id="UA-1", meta_pixel_id="12ab",
            google_site_verification='x"><script>alert(1)</script>', bing_site_verification="", meta_domain_verification=None,
            tracking_consent="Load immediately",
        )
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.get_cached_doc = Mock(return_value=good)
            tracking = marketing.get_tracking()
            self.assertEqual((tracking["gtm"], tracking["ga4"], tracking["pixel"]), ("GTM-ABC1234", "G-ABCDEF1234", "123456789012345"))
            self.assertTrue(tracking["enabled"] and tracking["consent"])
            frappe.get_cached_doc = Mock(return_value=evil)
            tracking = marketing.get_tracking()
            self.assertFalse(tracking["enabled"])
            self.assertEqual([tracking[k] for k in ("gtm", "ga4", "pixel", "verify_google", "verify_bing", "verify_meta")], [""] * 6)
            self.assertFalse(tracking["consent"])  # "Load immediately"
            frappe.get_cached_doc = Mock(side_effect=RuntimeError("no settings"))
            tracking = marketing.get_tracking()
            self.assertFalse(tracking["enabled"])
            self.assertTrue(tracking["consent"])  # unsaved settings still ask first

    def test_public_address_comes_from_settings_or_a_known_request_host(self):
        def request(host, proto=None):
            return _Dict(host=host, scheme="http", headers={"X-Forwarded-Proto": proto} if proto else {})

        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.utils.get_url = Mock(return_value="https://old.example.test/")
            frappe.local.site = "app.example.test"
            frappe.conf = _Dict(host_name="https://old.example.test")
            frappe.get_cached_doc = Mock(return_value=_Dict(public_website_url="https://www.example.test/"))
            self.assertEqual(marketing.site_base(), "https://www.example.test")

            frappe.get_cached_doc = Mock(return_value=_Dict(public_website_url="javascript:alert(1)"))
            frappe.local.request = request("app.example.test", "https")
            self.assertEqual(marketing.site_base(), "https://app.example.test")
            # The site was renamed: its configured host is old.example.test but visitors use app2.
            frappe.local.request = request("app2.example.test", "https")
            self.assertEqual(marketing.site_base(), "https://app2.example.test")
            frappe.local.request = request("evil.test")  # an unrelated domain is never trusted
            self.assertEqual(marketing.site_base(), "https://old.example.test")
            frappe.conf = _Dict(host_name="https://old.example.test", reckon_saas_public_hosts=["evil.test"])
            frappe.local.request = request("evil.test", "http")
            self.assertEqual(marketing.site_base(), "http://evil.test")

    def test_sitemap_builds_itself_from_the_registry_with_lastmod(self):
        record = {"name": "accounts", "module_name": "Accounts", "description": "d", "features": "", "modified": "2026-11-01 10:00:00"}
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe, records=[record])
            xml = marketing.sitemap_xml(BASE, modules)
        self.assertIn(f"<loc>{BASE}/modules/accounts</loc><lastmod>2026-11-01</lastmod>", xml)
        self.assertIn(f"<loc>{BASE}/modules/distribution</loc>", xml)
        self.assertIn(f'<xhtml:link rel="alternate" hreflang="bn" href="{BASE}/bn/modules/distribution"/>', xml)  # each page names its Bangla twin
        self.assertIn(f"<loc>{BASE}/faq</loc>", xml)

    def test_faq_page_and_llms_full_cover_the_questions(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe)
            page = marketing.faq_page(BASE, modules)
            full = marketing.llms_full_txt(BASE, modules)
            llms = marketing.llms_txt(BASE, modules)
        questions = [q for g in page["groups"] for q, _a in g["faqs"]]
        self.assertEqual(len(questions), len(set(questions)))
        self.assertIn("How does pricing work?", questions)
        self.assertEqual(json.loads(page["jsonld"][0])["@type"], "FAQPage")
        self.assertEqual(len(json.loads(page["jsonld"][0])["mainEntity"]), len(questions))
        self.assertIn("**How does pricing work?**", full)
        self.assertIn(f"{BASE}/modules/distribution", full)
        self.assertNotIn("frappe", full.lower())
        self.assertIn("/llms-full.txt", llms)

    def test_home_page_lists_official_profiles_as_same_as(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.get_cached_doc = Mock(return_value=_Dict(social_profiles="https://www.linkedin.com/company/x\njavascript:alert(1)\nhttps://a.b/c d"))
            profiles = marketing.get_profiles()
            home = marketing.home_page(BASE, _modules(marketing, frappe), None, profiles)
        self.assertEqual(profiles, ["https://www.facebook.com/reckontechnologies/", "https://share.google/JA0itouXUgeC46uB4", "https://www.linkedin.com/company/x"])
        self.assertEqual(json.loads(home["jsonld"][0])["sameAs"], profiles)

    def test_seo_check_flags_problems_and_fingerprints_content(self):
        with platform_modules("marketing", "seo") as (frappe, (marketing, seo)):
            modules = _modules(marketing, frappe)
            pages = seo.collect_pages(BASE, modules)
            self.assertEqual(seo.check_pages(pages), [])
            paths = marketing.public_paths(modules)
            first = seo.fingerprint(pages, paths)
            self.assertEqual(first, seo.fingerprint(pages, paths))
            broken = [dict(p) for p in pages]
            broken[1]["title"] = broken[0]["title"]
            broken[2]["description"] = "short"
            broken[3]["h1"] = " "
            issues = seo.check_pages(broken)
            self.assertTrue(any("repeats" in i for i in issues))
            self.assertTrue(any("description is 5 characters" in i for i in issues))
            self.assertTrue(any("missing main heading" in i for i in issues))
            self.assertNotEqual(first, seo.fingerprint(broken, paths))
            self.assertNotEqual(first, seo.fingerprint(pages, paths + ["/new"]))

    def test_refresh_runs_each_time_and_only_notifies_when_enabled_and_changed(self):
        with platform_modules("marketing", "seo") as (frappe, (marketing, seo)):
            _modules(marketing, frappe)
            frappe.utils.now_datetime = Mock(return_value="now")
            frappe.utils.cint = lambda v: int(v or 0)
            frappe.get_cached_doc = Mock(return_value=_Dict())
            frappe.enqueue = Mock()
            stored = {"seo_content_hash": "", "indexnow_enabled": 0}
            frappe.db.get_single_value = Mock(side_effect=lambda dt, field: stored.get(field))
            frappe.db.set_single_value = Mock(side_effect=lambda dt, field, value: stored.update({field: value}))
            frappe.get_installed_apps = Mock(return_value=["app"])
            frappe.get_hooks = Mock(return_value=[dict(d) for d in DEFINITIONS])
            frappe.get_all = Mock(return_value=[])

            result = seo.refresh_seo("migrate")
            self.assertTrue(result["changed"])
            self.assertEqual(result["issues"], [])
            self.assertIn("OK:", stored["seo_status"])
            self.assertEqual(stored["seo_url_count"], result["pages"])
            frappe.enqueue.assert_not_called()  # IndexNow is off by default

            again = seo.refresh_seo("daily")
            self.assertFalse(again["changed"])  # nothing new to say

            stored["indexnow_enabled"] = 1
            stored["seo_content_hash"] = "stale"
            seo.refresh_seo("migrate")
            frappe.enqueue.assert_called_once()
            self.assertEqual(frappe.enqueue.call_args.args[0], "reckon_saas_platform.seo.notify_search_engines")

            # A failure is logged, never raised into a migrate.
            frappe.db.exists = Mock(side_effect=RuntimeError("db down"))
            self.assertEqual(seo.refresh_seo("daily"), {})
            frappe.log_error.assert_called()

    def test_indexnow_notice_needs_the_switch_a_public_https_address_and_its_key(self):
        with platform_modules("marketing", "seo") as (frappe, (marketing, seo)):
            _modules(marketing, frappe)
            frappe.utils.now_datetime = Mock(return_value="now")
            frappe.utils.cint = lambda v: int(v or 0)
            stored = {"indexnow_enabled": 0, "indexnow_key": ""}
            frappe.db.get_single_value = Mock(side_effect=lambda dt, field: stored.get(field))
            frappe.db.set_single_value = Mock(side_effect=lambda dt, field, value: stored.update({field: value}))
            frappe.get_cached_doc = Mock(return_value=_Dict(public_website_url="https://www.example.test"))
            frappe.requests.post = Mock(return_value=_Dict(status_code=200))
            self.assertFalse(seo.notify_search_engines())
            frappe.requests.post.assert_not_called()

            stored["indexnow_enabled"] = 1
            frappe.get_cached_doc = Mock(return_value=_Dict(public_website_url="http://localhost:8000"))
            self.assertFalse(seo.notify_search_engines())
            frappe.requests.post.assert_not_called()

            frappe.get_cached_doc = Mock(return_value=_Dict(public_website_url="https://www.example.test"))
            self.assertTrue(seo.notify_search_engines())
            payload = frappe.requests.post.call_args.kwargs["json"]
            self.assertEqual(payload["host"], "www.example.test")
            self.assertEqual(payload["keyLocation"], f"https://www.example.test/{payload['key']}.txt")
            self.assertRegex(payload["key"], r"^[a-f0-9]{32}$")
            self.assertIn("https://www.example.test/modules/distribution", payload["urlList"])
            self.assertEqual(stored["seo_last_notified"], "now")

    def test_site_targets_an_international_audience(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe)
            home = marketing.home_page(BASE, modules)
            org = json.loads(home["jsonld"][0])
            questions = [q for q, _a in home["faqs"]]
            pages = all_pages(marketing, modules)
        self.assertEqual(org["areaServed"], ["Bangladesh", "Worldwide"])
        self.assertEqual(org["address"]["addressCountry"], "BD")
        self.assertEqual(org["knowsLanguage"], ["en", "bn"])
        self.assertIn("Can I use ReckonERP outside Bangladesh?", questions)
        # Bangladesh is the home market in titles; the site still says it serves companies worldwide.
        self.assertIn("Bangladesh", home["title"])
        self.assertIn("worldwide", home["description"])
        self.assertLessEqual(len(home["title"]), 60)
        self.assertTrue(70 <= len(home["description"]) <= 160)
        for page in pages:
            if page["path"].startswith("/modules/"):
                self.assertLessEqual(len(page["title"]), 70, page["path"])

    def test_modules_come_from_the_registry(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe)
        self.assertEqual([m["key"] for m in modules], ["distribution", "accounts", "sales_agent"])
        distribution = modules[0]
        self.assertEqual(distribution["url"], "/modules/distribution")
        self.assertEqual(
            distribution["features"],
            ["DSR route planning and delivery tracking", "Multi-language mobile app", "Unknown future feature", "Aura AI Assistance: agentic support", "Multi currency", "Multi language", "Multi branch", "Multi warehouse"],
        )
        self.assertTrue(distribution["benefits"])

    def test_module_switched_off_for_sale_has_no_page(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe, disabled=["accounts"])
        self.assertEqual([m["key"] for m in modules], ["distribution", "sales_agent"])

    def test_vendor_edited_module_record_wins_over_the_hook(self):
        record = {
            "name": "accounts",
            "module_name": "Reckon Books",
            "description": "Edited by the vendor.",
            "features": "stock_and_warehouses\ncustom_thing",
        }
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe, records=[record])
        accounts = modules[1]
        self.assertEqual(accounts["name"], "Reckon Books")
        self.assertEqual(accounts["description"], "Edited by the vendor.")
        self.assertEqual(accounts["features"], ["Stock and warehouses", "Custom thing", "Aura AI Assistance: agentic support", "Multi currency", "Multi language", "Multi branch", "Multi warehouse"])

    def test_apps_can_publish_integrations(self):
        published = [
            {"name": "Acme Pay", "group": "email", "glyph": "billing", "color": "#123456"},
            {"name": "whatsapp", "group": "messaging"},
            {"name": "Odd", "group": "nope", "glyph": "bad", "color": "red", "mark": "ab"},
        ]
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.get_installed_apps = Mock(return_value=["app"])
            frappe.get_hooks = Mock(return_value=[published])
            items = marketing.get_integrations()
            builtin = len(marketing.INTEGRATIONS_LIST)
        self.assertEqual(len(items), builtin + 2)
        acme = next(i for i in items if i["name"] == "Acme Pay")
        self.assertEqual((acme["group"], acme["glyph"], acme["color"]), ("email", "billing", "#123456"))
        odd = next(i for i in items if i["name"] == "Odd")
        self.assertEqual((odd["group"], odd["mark"], odd["color"]), ("platform", "ab", "#475569"))

    def test_module_without_written_copy_still_gets_a_page(self):
        extra = {"key": "payroll", "label": "Payroll", "description": "Pay your team."}
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe, definitions=[extra])
            page = marketing.module_page(BASE, modules[0], modules)
        self.assertEqual(page["h1"], "Payroll")
        self.assertEqual(page["canonical"], f"{BASE}/modules/payroll")

    def test_titles_and_descriptions_are_unique_and_sized(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            pages = all_pages(marketing, _modules(marketing, frappe))
        titles = [p["title"] for p in pages]
        descriptions = [p["description"] for p in pages]
        self.assertEqual(len(set(titles)), len(titles))
        self.assertEqual(len(set(descriptions)), len(descriptions))
        for page in pages:
            self.assertLessEqual(len(page["title"]), 70, page["title"])
            self.assertTrue(50 <= len(page["description"]) <= 160, page["description"])
            self.assertEqual(page["canonical"], BASE + page["path"])

    def test_json_ld_is_valid_and_matches_the_page(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe)
            home = marketing.home_page(BASE, modules)
            module = marketing.module_page(BASE, modules[0], modules)
            features = marketing.features_page(BASE)
        kinds = lambda page: [json.loads(b)["@type"] for b in page["jsonld"]]  # noqa: E731
        self.assertEqual(kinds(home), ["Organization", "ProfessionalService", "WebSite", "SoftwareApplication", "FAQPage"])
        self.assertEqual(json.loads(home["jsonld"][0])["email"], "hello@reckon.tech")
        self.assertEqual(kinds(module), ["SoftwareApplication", "FAQPage", "BreadcrumbList"])
        self.assertEqual(kinds(features), ["BreadcrumbList"])
        crumbs = json.loads(module["jsonld"][-1])["itemListElement"]
        self.assertEqual([c["position"] for c in crumbs], [1, 2, 3])
        self.assertEqual(crumbs[-1]["item"], f"{BASE}/modules/distribution")

    def test_json_ld_cannot_close_the_script_tag(self):
        with platform_modules("marketing") as (_frappe, (marketing,)):
            text = marketing.dumps_ld({"name": "</script><b>"})
        self.assertNotIn("</", text)
        self.assertEqual(json.loads(text)["name"], "</script><b>")

    def test_sitemap_lists_every_public_page_on_the_given_domain(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            modules = _modules(marketing, frappe)
            xml = marketing.sitemap_xml(BASE, modules)
            paths = marketing.public_paths(modules)
        locs = re.findall(r"<loc>([^<]+)</loc>", xml)
        roots = ("features", "modules", "industries", "pricing", "faq", "integrations")
        expected = []
        for p in paths:
            expected.append(BASE + p)
            if p == "/" or p.split("/")[1] in roots:
                expected.append(BASE + ("/bn" if p == "/" else "/bn" + p))  # every translated page has a Bangla twin
        self.assertEqual(locs, expected)
        self.assertIn(f"{BASE}/reckonerp-signup", locs)
        self.assertIn(f"{BASE}/modules/sales_agent", locs)
        self.assertEqual(len(locs), len(set(locs)))

    def test_robots_welcomes_search_and_ai_crawlers_and_hides_the_app(self):
        with platform_modules("marketing") as (_frappe, (marketing,)):
            text = marketing.robots_txt(BASE)
        for agent in ("*", "Googlebot", "GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended"):
            self.assertIn(f"User-agent: {agent}\n", text)
        self.assertIn("Allow: /\n", text)
        self.assertIn("Disallow: /app/\n", text)
        self.assertIn("Disallow: /app$\n", text)
        for private in ("/desk", "/api", "/login", "/me", "/update-password"):
            self.assertIn(f"Disallow: {private}\n", text)
        self.assertNotIn("Disallow: /\n", text)
        self.assertTrue(text.rstrip().endswith(f"Sitemap: {BASE}/sitemap.xml"))

    def test_llms_txt_summarises_the_product_with_absolute_links(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            text = marketing.llms_txt(BASE, _modules(marketing, frappe))
        self.assertTrue(text.startswith("# ReckonERP\n\n> "))
        for expected in ("/modules/distribution", "/features/modular-erp", "/integrations", "/reckonerp-signup"):
            self.assertIn(f"]({BASE}{expected})", text)

    def test_integrations_cover_the_sales_agent_channels(self):
        with platform_modules("marketing") as (_frappe, (marketing,)):
            names = {i["name"] for i in marketing.INTEGRATIONS_LIST}
            glyphs = marketing.GLYPHS
            items = marketing.INTEGRATIONS_LIST
        for expected in (
            "WhatsApp", "Facebook Messenger", "Instagram", "LinkedIn", "Twilio", "Brevo",
            "Twilio SendGrid", "Email", "Google Search", "Google Places", "BulkSMSBD",
        ):
            self.assertIn(expected, names)
        for item in items:
            self.assertTrue(item.get("mark") or item["glyph"] in glyphs, item)
            self.assertRegex(item["color"], r"^#[0-9a-f]{6}$")

    def test_feature_slugs_are_unique_url_safe_and_have_icons(self):
        with platform_modules("marketing") as (_frappe, (marketing,)):
            slugs = [f["slug"] for f in marketing.FEATURE_LIST]
            icons = [f["icon"] for f in marketing.FEATURE_LIST]
            glyphs = marketing.GLYPHS
        self.assertEqual(len(set(slugs)), len(slugs))
        for slug in slugs:
            self.assertRegex(slug, r"^[a-z0-9-]+$")
        self.assertTrue(set(icons) <= set(glyphs))

    def test_requested_reads_the_rule_match_or_the_url(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.form_dict = _Dict(slug="Modular-ERP")
            self.assertEqual(marketing.requested("slug"), "modular-erp")
            frappe.form_dict = _Dict()
            frappe.local.request = _Dict(path="/modules/distribution")
            self.assertEqual(marketing.requested("slug"), "distribution")
            frappe.local.request = _Dict(path="/modules")
            self.assertEqual(marketing.requested("slug"), "")


class MarketingWiringTests(unittest.TestCase):
    def test_routes_and_home_page_are_declared(self):
        hooks = (PKG / "hooks.py").read_text(encoding="utf-8")
        self.assertIn('home_page = "index"', hooks)
        for source, target in (
            ("/features/<slug>", "reckon_features"),
            ("/modules/<slug>", "reckon_modules"),
            ("/integrations", "reckon_integrations"),
            ("/sitemap.xml", "reckon_sitemap.xml"),
            ("/robots.txt", "reckon_robots.txt"),
            ("/llms.txt", "reckon_llms.txt"),
            ("/llms-full.txt", "reckon_llms_full.txt"),
            ("/faq", "reckon_faq"),
            ("/<key>.txt", "reckon_indexnow_key.txt"),
            ("/reckonerp-signup", "reckonerp_signup"),
        ):
            self.assertIn(f'{{"from_route": "{source}", "to_route": "{target}"}}', hooks)
            if not target.endswith((".xml", ".txt")):
                self.assertTrue((PKG / "www" / f"{target}.html").exists(), target)
        for name in ("index", "reckon_sitemap", "reckon_robots", "reckon_llms"):
            self.assertTrue((PKG / "www" / f"{name}.py").exists(), name)

    def test_signup_page_exists_for_the_signup_link(self):
        self.assertTrue((PKG / "www" / "reckonerp_signup.html").exists())

    def test_no_production_domain_is_hard_coded(self):
        scanned = [PKG / "marketing.py", *(PKG / "templates" / "marketing").iterdir()]
        scanned += [p for p in (PKG / "www").glob("*") if p.stem.startswith(("index", "reckon_"))]
        for path in scanned:
            if path.suffix not in (".py", ".html", ".css", ".txt", ".xml"):
                continue
            text = path.read_text(encoding="utf-8")
            # The company's own website is a deliberate outbound link, not this site's address.
            text = text.replace("https://www.reckon.tech/", "").replace("hello@reckon.tech", "")
            self.assertNotRegex(text, r"https?://[a-z0-9.-]*reckon", path.name)
            self.assertNotIn("distribution.reckon", text, path.name)
            self.assertNotIn("app.reckon", text, path.name)

    def test_machine_readable_pages_only_echo_a_body(self):
        for name in ("reckon_sitemap.xml", "reckon_robots.txt", "reckon_llms.txt"):
            self.assertEqual((PKG / "www" / name).read_text(encoding="utf-8").strip(), "{{ body }}")


@unittest.skipUnless(jinja2, "jinja2 is not installed")
class MarketingRenderTests(unittest.TestCase):
    def _render(self, template, page, modules, marketing):
        env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(REPO_ROOT)))
        context = _Dict()
        marketing.apply_context(context, page, modules)
        return env.get_template(f"reckon_saas_platform/www/{template}.html").render(**context)

    def test_every_page_renders_one_h1_and_only_resolving_links(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.utils.nowdate = Mock(return_value="2026-11-05")
            modules = _modules(marketing, frappe)
            known = set(marketing.public_paths(modules)) | {"/", "/login", marketing.SIGNUP, "/blog", "/blog/rss.xml", "/llms.txt", "/terms-and-conditions", "/security", "/payment-policy", "/refund-policy", "/privacy-policy"}
            known |= {("/bn" if p == "/" else "/bn" + p) for p in list(known) if p == "/" or p.split("/")[1] in ("features", "modules", "industries", "pricing", "faq", "integrations")}
            rendered = []
            for page in all_pages(marketing, modules):
                if page["path"] == "/":
                    template = "index"
                elif page["path"].startswith("/features"):
                    template = "reckon_features"
                elif page["path"].startswith("/modules"):
                    template = "reckon_modules"
                elif page["path"].startswith("/industries"):
                    template = "reckon_industries"
                else:
                    template = "reckon_integrations"
                rendered.append((page, self._render(template, page, modules, marketing)))
            asset_root = PKG / "public"
        for page, html in rendered:
            parser = _Links()
            parser.feed(html)
            self.assertEqual(parser.h1, 1, page["path"])
            self.assertIn(f'<link rel="canonical" href="{page["canonical"]}">', html)
            self.assertIn('property="og:title"', html)
            self.assertIn('name="twitter:card"', html)
            self.assertIn("application/ld+json", html)
            self.assertEqual(html.count("<title>"), 1)
            self.assertNotIn("frappe", html.lower(), page["path"])
            for href in parser.hrefs:
                if href.startswith(("#", "mailto:", "https://wa.me/", "https://www.reckon.tech/", "https://share.google/", "https://www.facebook.com/", "https://drive.google.com/file/d/")):
                    continue
                if href.startswith("/assets/reckon_saas_platform/"):
                    target = asset_root / href.split("?")[0].removeprefix("/assets/reckon_saas_platform/")
                    self.assertTrue(target.exists(), f"{page['path']}: {href}")
                    continue
                if href.startswith(BASE):
                    href = href.removeprefix(BASE)
                path = href.split("?")[0]
                self.assertTrue(path in known, f"{page['path']}: broken link {href}")
            self.assertIn('href="/reckonerp-signup', html)
            self.assertIn('href="/login"', html)

    def test_home_page_has_marquees_with_pause_and_reduced_motion(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.utils.nowdate = Mock(return_value="2026-11-05")
            modules = _modules(marketing, frappe)
            html = self._render("index", marketing.home_page(BASE, modules), modules, marketing)
        self.assertEqual(html.count("data-marquee "), 2)
        self.assertIn("data-marquee-toggle", html)
        self.assertIn("prefers-reduced-motion", html)
        self.assertIn('loading="lazy"', html)
        for name in ("WhatsApp", "Facebook Messenger", "Brevo", "Twilio SendGrid"):
            self.assertIn(name, html)

    def test_branding_contact_footer_faqs_and_chat(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.utils.nowdate = Mock(return_value="2026-11-05")
            modules = _modules(marketing, frappe)
            page = marketing.home_page(BASE, modules)
            html = self._render("index", page, modules, marketing)
            asset_root = PKG / "public" / "images"
        self.assertEqual(page["h1"], "Your AI-Powered ERP: Understands, Decides & Acts.")
        self.assertIn("Understands, Decides &amp; Acts.", html)
        self.assertIn("Invoices, orders, stock and people", html)
        self.assertIn("prefers-color-scheme: dark", html)
        self.assertIn("marketing-hero-dark.webp", html)
        for name in ("marketing-hero.webp", "marketing-hero-dark.webp", "reckonerp-logo.webp", "reckonerp-logo-512.png", "reckonerp-icon-64.png"):
            self.assertTrue((asset_root / name).exists(), name)
        self.assertIn("reckonerp-logo-192.webp", html)
        self.assertIn(f"{BASE}/assets/reckon_saas_platform/images/reckonerp-logo-512.png", html)
        self.assertIn('href="https://www.reckon.tech/"', html)
        self.assertIn('href="mailto:hello@reckon.tech"', html)
        self.assertIn('href="https://wa.me/8801325009955"', html)
        self.assertIn("+8801325-009955", html)
        self.assertIn('class="foot-logo"', html)
        self.assertEqual(html.count('<span class="ic">'), 6)  # website, mail, WhatsApp, address, Facebook, Google Business Profile
        self.assertIn("Google Business Profile", html)
        self.assertIn("Uttara, Dhaka, Bangladesh", html)
        self.assertIn('rel="me noopener"', html)
        self.assertNotIn("<strong>Mail Address</strong>", html)  # icon-only; the label is for screen readers
        self.assertIn('<span class="sr">Mail Address: </span>', html)
        self.assertIn("data-chat", html)
        self.assertIn("Continue on WhatsApp", html)
        questions = " ".join(q for q, _a in page["faqs"]).lower()
        for topic in ("deployed", "pricing", "implementation", "ai and integration", "on our own servers", "licences", "help"):
            self.assertIn(topic, questions)
        faq_text = " ".join(a for _q, a in page["faqs"])
        self.assertIn("dedicated", faq_text)
        self.assertIn("on-premises", faq_text)
        self.assertIn("additional", faq_text)

    def test_tracking_tags_appear_only_when_configured_and_wait_for_consent(self):
        settings = _Dict(
            google_tag_manager_id="GTM-ABC1234", google_analytics_id="", meta_pixel_id="123456789012345",
            google_site_verification="abcDEF_123-xyz9", bing_site_verification="", meta_domain_verification="",
            tracking_consent="Ask visitors first",
        )
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.utils.nowdate = Mock(return_value="2026-11-05")
            modules = _modules(marketing, frappe)
            frappe.get_cached_doc = Mock(return_value=_Dict())
            off = self._render("index", marketing.home_page(BASE, modules), modules, marketing)
            frappe.get_cached_doc = Mock(return_value=settings)
            on = self._render("index", marketing.home_page(BASE, modules), modules, marketing)
        for needle in ("googletagmanager", "fbevents", "google-site-verification", "data-consent"):
            self.assertNotIn(needle, off, needle)
        self.assertIn('<meta name="google-site-verification" content="abcDEF_123-xyz9">', on)
        self.assertIn('rel="alternate" hreflang="x-default"', on)
        self.assertIn("GTM-ABC1234", on)
        self.assertIn("123456789012345", on)
        self.assertIn("data-consent", on)
        self.assertIn("Decline", on)
        # The loaders are inside a function that only runs after consent.
        self.assertLess(on.index("function load()"), on.index("googletagmanager.com/gtm.js"))
        self.assertIn("if(!T.consent||home||saved===", on)

    def test_text_from_modules_is_escaped(self):
        hostile = [{"key": "x1", "label": "<script>alert(1)</script>", "description": "d"}]
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.utils.nowdate = Mock(return_value="2026-11-05")
            modules = _modules(marketing, frappe, definitions=hostile)
            html = self._render("reckon_modules", marketing.module_page(BASE, modules[0], modules), modules, marketing)
        self.assertNotIn("alert(1)</script>", html)
        self.assertIn("&lt;script&gt;alert(1)", html)

class LocalSeoTests(unittest.TestCase):
    def test_local_business_data_has_address_phone_hours_map_and_profile(self):
        with platform_modules("marketing") as (frappe, (marketing,)):
            frappe.get_cached_doc = Mock(return_value=_Dict(social_profiles=""))
            home = marketing.home_page(BASE, _modules(marketing, frappe), None, marketing.get_profiles())
        local = next(json.loads(b) for b in home["jsonld"] if '"ProfessionalService"' in b)
        self.assertEqual(local["name"], "ReckonERP by Reckon Technologies Ltd.")
        self.assertEqual(local["address"]["addressLocality"], "Dhaka")
        self.assertEqual(local["address"]["streetAddress"], "Uttara")
        self.assertEqual(local["telephone"], "+8801325-009955")
        self.assertEqual((local["openingHoursSpecification"]["opens"], local["openingHoursSpecification"]["closes"]), ("09:00", "19:00"))
        self.assertEqual(local["openingHoursSpecification"]["dayOfWeek"], ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"])
        self.assertTrue(local["hasMap"].startswith("https://share.google/"))
        self.assertIn("https://www.facebook.com/reckontechnologies/", local["sameAs"])

    def test_technology_question_names_no_framework_vendor(self):
        with platform_modules("marketing") as (_frappe, (marketing,)):
            answer = dict(marketing.HOME_FAQS)["What technology is ReckonERP built on?"]
        for needle in ("Python", "MariaDB", "Redis", "WebSockets", "REST API", "Anthropic Claude", "OpenAI-compatible", "RAG", "MCP"):
            self.assertIn(needle, answer)
        self.assertNotIn("frappe", answer.lower())


class ImageAltTests(unittest.TestCase):
    def test_no_marketing_template_ships_an_image_with_empty_alt(self):
        for path in list((PKG / "www").glob("*.html")) + list((PKG / "templates" / "marketing").glob("*.html")):
            self.assertNotIn('alt=""', path.read_text(encoding="utf-8"), path.name)

class TrackingLoaderTests(unittest.TestCase):
    def test_ga4_loads_alongside_tag_manager_like_the_company_site(self):
        source = (PKG / "templates" / "marketing" / "tracking.html").read_text(encoding="utf-8")
        self.assertNotIn("else if(T.ga4)", source)
        self.assertIn("if(T.gtm){", source)
        self.assertIn("if(T.ga4){", source)
        self.assertIn("if(T.pixel&&!(T.gtm&&T.pixel_in_gtm)){", source)  # loaded by the site unless the container owns it
        self.assertIn("timeZone==='Asia/Dhaka'", source)  # Bangladesh visitors skip the banner, others are asked first  # the container owns the Pixel when Tag Manager is set

class PerformanceAssetTests(unittest.TestCase):
    def test_small_logo_and_hero_variants_exist_and_are_smaller(self):
        images = PKG / "public" / "images"
        self.assertLess((images / "reckonerp-logo-192.webp").stat().st_size, (images / "reckonerp-logo.webp").stat().st_size)
        for name in ("marketing-hero-640.webp", "marketing-hero-dark-640.webp"):
            self.assertLess((images / name).stat().st_size, (images / name.replace("-640", "")).stat().st_size, name)

    def test_home_hero_offers_a_phone_sized_image_and_keeps_its_priority(self):
        html = (PKG / "www" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(html.count("640w"), 2)  # light and dark sources
        self.assertIn('fetchpriority="high"', html)
        self.assertIn('width="1280" height="860"', html)  # reserved space, so no layout shift


if __name__ == "__main__":
    unittest.main()


class LandingResponsiveTests(unittest.TestCase):
    """The header must not wrap onto two rows, and phone layouts must not scroll sideways."""

    def setUp(self):
        base = PKG / "templates" / "marketing"
        self.chrome = (base / "chrome.css").read_text(encoding="utf-8")
        self.style = (base / "style.css").read_text(encoding="utf-8")

    def test_header_switches_to_the_menu_button_before_it_would_wrap(self):
        # The full English header row is about 1220px wide; the menu button takes over below 1260px.
        self.assertIn("header.top .wrap{width:min(1320px,100% - 32px)}", self.chrome)
        self.assertIn("@media(max-width:1260px){", self.chrome)
        self.assertIn("@media(min-width:1261px){", self.chrome)
        self.assertNotIn("@media(max-width:900px){", self.chrome)

    def test_blog_swipe_row_contains_its_screen_reader_labels(self):
        row = self.style.split(".home-blog .grid{grid-template-columns:none", 1)[1].split("}", 1)[0]
        self.assertIn("overflow-x:auto", row)
        self.assertIn("position:relative", row)

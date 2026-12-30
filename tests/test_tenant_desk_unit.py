"""What a tenant sees and can reach in the Desk: its own apps, Subscription, Team; and payment clean-up."""

from __future__ import annotations

import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import Mock, patch

from frappe_stub import _Dict, platform_modules

PKG = Path(__file__).resolve().parents[1] / "reckon_saas_platform"
MODULES = [
    {"key": "accounts", "app": "reckon_accounts_saas"},
    {"key": "crm", "app": "reckon_crm"},
    {"key": "hrms", "app": "reckon_hrms"},
]


class TenantAppsTests(unittest.TestCase):
    def allowed(self, held, companies=("Acme",), bypass=False):
        with platform_modules("desk_apps", "saas") as (_frappe, (desk_apps, saas)):
            with patch.object(desk_apps, "get_saas_modules", return_value=[_Dict(m) for m in MODULES]), \
                    patch.object(desk_apps, "get_user_companies", return_value=list(companies)), \
                    patch.object(desk_apps, "user_can_bypass_tenant", return_value=bypass), \
                    patch.object(saas, "_open_module_keys", return_value=set(held)):
                return desk_apps.allowed_apps_for_user("u@x.test")

    def test_a_tenant_sees_only_the_apps_of_its_modules(self):
        self.assertEqual(self.allowed({"accounts"}), {"reckon_accounts_saas"})
        self.assertEqual(self.allowed({"accounts", "crm"}), {"reckon_accounts_saas", "reckon_crm"})
        self.assertEqual(self.allowed(set()), set())  # nothing held: nothing offered

    def test_vendor_staff_and_users_without_a_company_are_not_restricted(self):
        self.assertIsNone(self.allowed({"accounts"}, bypass=True))
        self.assertIsNone(self.allowed({"accounts"}, companies=()))

    def test_bootinfo_takes_other_apps_off_the_apps_menu_and_flags_the_admin(self):
        with platform_modules("desk_apps") as (_frappe, (desk_apps,)):
            boot = _Dict(app_data=[
                {"app_name": "erpnext", "on_apps_screen": True, "dock": ["x"]},
                {"app_name": "reckon_accounts_saas", "on_apps_screen": True, "dock": ["y"]},
                {"app_name": "crm", "on_apps_screen": True, "dock": []},
            ])
            with patch.object(desk_apps, "allowed_apps_for_user", return_value={"reckon_accounts_saas"}), \
                    patch.object(desk_apps, "is_company_admin", return_value=True):
                desk_apps.filter_bootinfo(boot)
            self.assertEqual([a["on_apps_screen"] for a in boot["app_data"]], [False, True, False])
            self.assertEqual(boot["app_data"][0]["dock"], ["x"])  # only the menu changes; nothing else is removed
            self.assertTrue(boot["reckon_company_admin"])

            untouched = _Dict(app_data=[{"app_name": "erpnext", "on_apps_screen": True}])
            with patch.object(desk_apps, "allowed_apps_for_user", return_value=None), \
                    patch.object(desk_apps, "is_company_admin", return_value=False):
                desk_apps.filter_bootinfo(untouched)
            self.assertTrue(untouched["app_data"][0]["on_apps_screen"])

    def test_frappe_crm_and_hr_are_hidden_for_everyone_once_the_reckon_apps_replace_them(self):
        with platform_modules("desk_apps") as (frappe, (desk_apps,)):
            frappe.get_installed_apps = lambda: ["frappe", "crm", "hrms", "reckon_crm", "reckon_hrms"]
            boot = _Dict(app_data=[{"app_name": n, "on_apps_screen": True} for n in ("crm", "hrms", "reckon_crm", "reckon_hrms", "erpnext")])
            with patch.object(desk_apps, "allowed_apps_for_user", return_value=None), patch.object(desk_apps, "is_company_admin", return_value=False):
                desk_apps.filter_bootinfo(boot)  # vendor staff are not restricted, yet the superseded tiles are still hidden
            self.assertEqual({a["app_name"]: a["on_apps_screen"] for a in boot["app_data"]},
                             {"crm": False, "hrms": False, "reckon_crm": True, "reckon_hrms": True, "erpnext": True})
            # Without Reckon CRM installed, Frappe CRM is the only CRM tile and stays.
            frappe.get_installed_apps = lambda: ["frappe", "crm", "hrms", "reckon_hrms"]
            self.assertEqual(desk_apps.superseded_apps(), {"hrms"})

    def test_the_accounts_engine_tile_is_hidden_once_reckonbooks_is_installed(self):
        with platform_modules("desk_apps") as (frappe, (desk_apps,)):
            frappe.get_installed_apps = lambda: ["frappe", "reckon_accounts", "reckon_accounts_saas"]
            self.assertEqual(desk_apps.superseded_apps(), {"reckon_accounts"})
            frappe.get_installed_apps = lambda: ["frappe", "reckon_accounts"]
            self.assertEqual(desk_apps.superseded_apps(), set())

    def test_a_broken_filter_never_breaks_the_desk(self):
        with platform_modules("desk_apps") as (frappe, (desk_apps,)):
            frappe.log_error = Mock()
            with patch.object(desk_apps, "is_company_admin", side_effect=RuntimeError("boom")):
                desk_apps.filter_bootinfo(_Dict(app_data=[]))
            frappe.log_error.assert_called_once()

    def test_hooks_wire_the_filter_and_the_team_route(self):
        hooks = (PKG / "hooks.py").read_text(encoding="utf-8")
        self.assertIn('extend_bootinfo = "reckon_saas_platform.desk_apps.filter_bootinfo"', hooks)
        self.assertIn('"frappe.apps.get_apps": "reckon_saas_platform.desk_apps.get_apps"', hooks)
        self.assertIn('{"from_route": "/reckonerp-team", "to_route": "reckonerp_team"}', hooks)


class DeskGuardTests(unittest.TestCase):
    def guarded(self, active_keys):
        modules = [
            _Dict(key="accounts", label="Accounts"),
            _Dict(key="hrms", label="Reckon HRMS", desk_guard=True),
            _Dict(key="crm", label="Reckon CRM", desk_guard=True),
        ]
        with platform_modules("desk_module_guard", "saas") as (_frappe, (guard, saas)):
            with patch.object(guard, "get_saas_modules", return_value=modules), \
                    patch.object(guard, "get_user_companies", return_value=["Acme"]), \
                    patch.object(guard, "user_can_bypass_tenant", return_value=False), \
                    patch.object(saas, "is_subscription_active", side_effect=lambda company, key: key in active_keys):
                module = guard.guarded_module_for_user("u@x.test")
        return module.get("key") if module else None

    def test_a_company_with_only_a_guarded_module_is_kept_inside_it(self):
        self.assertEqual(self.guarded({"hrms"}), "hrms")

    def test_a_second_module_lifts_the_guard_even_when_it_is_not_a_guarded_one(self):
        # Accounts plus HRMS used to be shut inside HRMS: "Your subscription covers Reckon HRMS only."
        self.assertIsNone(self.guarded({"accounts", "hrms"}))
        self.assertIsNone(self.guarded({"hrms", "crm"}))

    def test_an_unguarded_module_alone_is_not_restricted_here(self):
        self.assertIsNone(self.guarded({"accounts"}))
        self.assertIsNone(self.guarded(set()))


class LandingAppTests(unittest.TestCase):
    def landing(self, subscribed, current):
        modules = [_Dict(key=k, app=a) for k, a in subscribed]
        with platform_modules("team", "desk_module_guard") as (frappe, (team, guard)):
            frappe.db.get_value = Mock(return_value=current)
            frappe.db.set_value = Mock()
            with patch.object(guard, "subscribed_modules_for_user", return_value=modules):
                team._sync_landing_app("u@x.test")
            return frappe.db.set_value

    def test_a_distribution_only_company_lands_on_the_distribution_app_not_accounts(self):
        set_value = self.landing([("distribution", "reckon_distribution")], None)
        set_value.assert_called_once_with("User", "u@x.test", "default_app", "reckon_distribution", update_modified=False)

    def test_a_default_app_that_is_still_subscribed_is_kept(self):
        set_value = self.landing([("accounts", "reckon_accounts_saas"), ("hrms", "reckon_hrms")], "reckon_hrms")
        set_value.assert_not_called()

    def test_a_stale_default_app_is_replaced_by_a_subscribed_one(self):
        set_value = self.landing([("distribution", "reckon_distribution")], "reckon_accounts")
        set_value.assert_called_once()


class SignupStartModeTests(unittest.TestCase):
    def subscription(self, start_mode, trial_days=15):
        with platform_modules("saas") as (frappe, (saas,)):
            frappe.get_doc = Mock(side_effect=lambda values: Mock(insert=Mock(return_value=values)))
            frappe.utils.nowdate = Mock(return_value="2026-11-15")
            saas.nowdate = Mock(return_value="2026-11-15")
            doc = _Dict(name="REG-1", billing_cycle="Monthly", start_mode=start_mode, saas_module="crm")
            plan = _Dict(name="CRM Basic (USD)", saas_module="crm", plan_version="1", price=5, currency="USD", trial_days=trial_days, grace_days=5)
            plan.get = lambda key, default=None: plan[key] if key in plan else default
            return saas._create_registration_subscription(doc, plan, "Acme", "a@x.test")

    def test_free_trial_opens_a_trial_and_pay_now_has_none(self):
        trial = self.subscription("Free Trial")
        self.assertEqual((trial["status"], trial["trial_end_date"] is not None), ("Trial", True))
        paying = self.subscription("Pay Now")
        self.assertEqual((paying["status"], paying["trial_end_date"]), ("Pending", None))

    def test_the_form_offers_the_choice_only_for_a_plan_with_a_trial_and_the_backend_reads_it(self):
        html = (PKG / "www" / "reckonerp_signup.html").read_text(encoding="utf-8")
        for needle in ('name="start_mode" value="trial"', 'name="start_mode" value="pay"', "data-trial-days=", 'data-label-pay="{{ t.submit_pay|e }}"'):
            self.assertIn(needle, html)
        saas = (PKG / "saas.py").read_text(encoding="utf-8")
        self.assertIn('"start_mode": "Pay Now" if', saas)
        self.assertIn("billing_cycle = cycle_for(plan_row, billing_cycle)", saas)  # a plan bills monthly, or yearly when it offers that and the buyer chose it
        import json

        data = json.loads((PKG / "saas_platform" / "doctype" / "saas_registration" / "saas_registration.json").read_text(encoding="utf-8"))
        self.assertEqual(next(f for f in data["fields"] if f["fieldname"] == "start_mode")["options"].split(chr(10)), ["Free Trial", "Pay Now"])


class AccountAreaTests(unittest.TestCase):
    def test_subscription_and_team_share_one_header_with_tabs(self):
        header = (PKG / "templates" / "account" / "header.html").read_text(encoding="utf-8")
        for needle in ("/reckonerp-subscription", "/reckonerp-team", "aria-current", "/logout"):
            self.assertIn(needle, header)
        for page in ("reckonerp_subscription", "reckonerp_team"):
            html = (PKG / "www" / f"{page}.html").read_text(encoding="utf-8")
            self.assertIn("templates/account/header.html", html)
            self.assertNotIn("<style>", html)  # one stylesheet, the same look as the website
        css = (PKG / "public" / "css" / "saas_portal.css").read_text(encoding="utf-8")
        self.assertIn('data-theme="dark"', css)


class ModuleChoiceScopeTests(unittest.TestCase):
    def test_only_modules_whose_app_honours_the_page_are_offered_as_choices(self):
        with platform_modules("team_catalog") as (_f, (catalog,)):
            self.assertEqual(set(catalog.MODULE_ACCESS_AWARE), {"accounts", "crm", "hrms", "sales_agent"})

    def test_company_modules_leave_out_the_others(self):
        with platform_modules("team", "saas") as (frappe, (team, saas)):
            mods = [_Dict(key="accounts", label="Accounts"), _Dict(key="sales_agent", label="Sales Agent"), _Dict(key="pos", label="POS")]
            with patch.object(team, "get_saas_modules", return_value=mods), patch.object(saas, "_open_module_keys", return_value={"accounts", "sales_agent", "pos"}),                     patch.object(saas, "module_label", side_effect=lambda k, *a: k):
                self.assertEqual([m["key"] for m in team.company_modules("Acme")], ["accounts", "sales_agent"])
                self.assertEqual(team.other_modules("Acme"), ["pos"])


class SignupMobileTests(unittest.TestCase):
    def test_numbers_need_a_country_code_and_non_bangladesh_numbers_are_accepted(self):
        with platform_modules("sms") as (_f, (sms,)):
            ok = sms.normalize_international_mobile
            self.assertEqual(ok("+880 1712-345678"), "8801712345678")
            self.assertEqual(ok("008801712345678"), "8801712345678")
            self.assertEqual(ok("+1 (555) 123-4567"), "15551234567")
            self.assertEqual(ok("+44 7911 123456"), "447911123456")
            for bad in ("01712345678", "1712345678", "", None, "+0123456789", "+880 2 1234567", "+1234567", "+1234567890123456", "+12ab34567890"):
                self.assertIsNone(ok(bad), bad)  # no country code, a bad Bangladesh mobile, or not 8 to 15 digits

    def test_signup_always_asks_for_the_number_and_sends_the_sms_code_to_bangladesh_numbers_only(self):
        source = (PKG / "saas.py").read_text(encoding="utf-8")
        self.assertIn("normalize_international_mobile(owner_phone or \"\")", source)
        self.assertIn('phone.startswith("880")', source)
        html = (PKG / "www" / "reckonerp_signup.html").read_text(encoding="utf-8")
        field = html[html.index('id="owner_phone"'):][:420]
        self.assertIn(" required>", field)
        self.assertIn("+8801XXXXXXXXX", field)
        self.assertNotIn("optional", html[html.index('<label for="owner_phone">'):][:120])


class WhatsAppNumberTests(unittest.TestCase):
    def test_whatsapp_links_work_for_bangladesh_and_international_numbers(self):
        with platform_modules("sms") as (_f, (sms,)):
            wa = sms.whatsapp_number
            self.assertEqual(wa("01712345678"), "8801712345678")  # older signups, local form
            self.assertEqual(wa("8801712345678"), "8801712345678")
            self.assertEqual(wa("15551234567"), "15551234567")  # stored as digits with the country code
            self.assertEqual(wa("+44 7911 123456"), "447911123456")
            for bad in ("", None, "phone", "123", "+0123456789"):
                self.assertEqual(wa(bad), "", bad)

    def test_the_vendors_whatsapp_link_uses_it(self):
        source = (PKG / "invoices.py").read_text(encoding="utf-8")
        self.assertIn("whatsapp_number(invoice.get(\"customer_phone\")", source)
        self.assertIn("normalize_bd_mobile(invoice.get(\"customer_phone\")", source)  # the SMS stays Bangladesh-only


class MobileMenuTests(unittest.TestCase):
    def test_the_header_collapses_behind_a_menu_button_on_narrow_screens(self):
        base = PKG / "templates" / "marketing"
        header = (base / "header.html").read_text(encoding="utf-8")
        self.assertIn('class="nav-toggle"', header)
        self.assertIn('aria-controls="site-menu"', header)
        self.assertIn('class="bar-menu" id="site-menu"', header)
        self.assertEqual(header.count("<nav"), 2)  # main navigation and language, both inside the collapsible block
        self.assertLess(header.index('id="site-menu"'), header.index('<nav class="main"'))
        css = (base / "chrome.css").read_text(encoding="utf-8")
        self.assertIn("header.top.menu-open .bar-menu{display:flex}", css)
        self.assertIn(".bar-menu{display:contents}", css)  # desktop layout is untouched
        js = (base / "chrome_js.html").read_text(encoding="utf-8")
        for needle in ("aria-expanded", "menu-open", "Escape"):
            self.assertIn(needle, js)


NL = chr(10)


class SuiteTests(unittest.TestCase):
    def test_a_suite_subscription_covers_its_modules_for_every_app(self):
        with platform_modules("saas") as (frappe, (saas,)):
            frappe.get_all.return_value = [_Dict(saas_module="reckonerp", covered_modules=NL.join(["accounts", "hrms", "sales_agent"]))]
            self.assertEqual(saas.get_company_module_keys("Co"), ["accounts", "hrms", "reckonerp", "sales_agent"])
            self.assertEqual(saas._company_module_keys("Co"), {"reckonerp", "accounts", "hrms", "sales_agent"})  # each module is seeded
            plan = _Dict(saas_module="reckonerp", covered_modules=NL.join(["hrms", "accounts", "reckonerp"]))
            self.assertEqual(saas.plan_covered_modules(plan), ["accounts", "hrms"])
            self.assertEqual(saas.plan_covered_modules(_Dict(saas_module="crm", covered_modules=None)), [])

    def test_a_new_subscription_carries_the_plans_covered_modules(self):
        with platform_modules("saas") as (frappe, (saas,)):
            frappe.get_doc = Mock(side_effect=lambda values: Mock(insert=Mock(return_value=values)))
            saas.nowdate = Mock(return_value="2026-11-16")
            plan = _Dict(name="ReckonERP Enterprise", saas_module="reckonerp", plan_version="1", price=5000, currency="BDT", trial_days=15, grace_days=5, covered_modules=NL.join(["accounts", "hrms", "sales_agent"]))
            plan.get = lambda key, default=None: plan[key] if key in plan else default
            sub = saas._create_registration_subscription(_Dict(name="REG-1", billing_cycle="Monthly", start_mode="Free Trial"), plan, "Acme", "a@x.test")
        self.assertEqual((sub["saas_module"], sub["covered_modules"]), ("reckonerp", NL.join(["accounts", "hrms", "sales_agent"])))

    def test_the_suite_is_registered_last_so_it_is_never_the_default_module(self):
        with platform_modules("module_registry") as (frappe, (registry,)):
            frappe.get_installed_apps = Mock(return_value=["reckon_saas_platform", "reckon_distribution"])
            frappe.get_hooks = Mock(side_effect=lambda hook, app_name=None: [{"key": "reckonerp", "bundle": True}] if app_name == "reckon_saas_platform" else [{"key": "distribution"}])
            keys = [m["key"] for m in registry.get_saas_modules()]
        self.assertEqual(keys, ["distribution", "reckonerp"])

    def test_the_suite_definition_and_plan_field_ship(self):
        import json

        from reckon_saas_platform import suite

        definition = suite.get_module_definition()
        self.assertEqual((definition["key"], definition["bundle"]), ("reckonerp", True))
        self.assertIn("reckon_saas_platform.suite.get_module_definition", (PKG / "hooks.py").read_text(encoding="utf-8"))
        plan = json.loads((PKG / "saas_platform" / "doctype" / "saas_plan" / "saas_plan.json").read_text(encoding="utf-8"))
        self.assertIn("covered_modules", [f["fieldname"] for f in plan["fields"]])


class LocalCurrencyNoteTests(unittest.TestCase):
    def test_card_payers_are_told_checkout_shows_their_local_currency(self):
        pricing = (PKG / "www" / "reckon_pricing.html").read_text(encoding="utf-8")
        self.assertIn("{% if paddle_public %}", pricing[pricing.index("data-local-currency") - 80 : pricing.index("data-local-currency")])
        self.assertIn("local currency", pricing)
        self.assertIn("Outside the US? Checkout shows your local currency", (PKG / "www" / "reckonerp_subscription.html").read_text(encoding="utf-8"))
        with platform_modules("marketing") as (_f, (marketing,)):
            text = "Paying by card from another country? Checkout shows the price in your local currency, and you can change your country there to pick another."
            self.assertNotEqual(marketing.marketing_bn.translate(text), text)  # Bangla for the pricing page


class AddModulePlansTests(unittest.TestCase):
    def test_plans_group_by_billing_period_and_tier_with_short_labels(self):
        with platform_modules("saas") as (_frappe, (saas,)):
            plans = [
                {"name": "Standard - Accounts (USD, Yearly)", "cycle": "Yearly"},
                {"name": "Basic - Accounts (USD)", "cycle": "Monthly"},
                {"name": "Enterprise (USD)", "cycle": "Monthly"},
                {"name": "Sales Agent Standard (USD)", "cycle": "Monthly"},
            ]
            groups = saas.plan_cycles(plans)
        self.assertEqual([g["cycle"] for g in groups], ["Monthly", "Yearly"])  # monthly first
        self.assertEqual([p["tier"] for p in groups[0]["plans"]], ["Basic", "Enterprise", "Standard"])
        self.assertEqual(groups[1]["plans"][0]["tier"], "Standard")

    def test_the_subscription_page_has_tabs_and_a_monthly_yearly_choice_per_module(self):
        html = (PKG / "www" / "reckonerp_subscription.html").read_text(encoding="utf-8")
        for needle in ('data-tab="plans"', 'data-tab="modules"', 'data-panel="setup"', "data-cycle-set=", "data-add-module=", "mod.cycles"):
            self.assertIn(needle, html)


class DeskPagesTests(unittest.TestCase):
    def test_a_module_page_is_reachable_by_direct_address_when_the_module_lists_it(self):
        from reckon_saas_platform.desk_paths import classify, is_allowed

        kind, value = classify("/desk/reckon-hrms-setup")
        self.assertFalse(is_allowed(kind, value, ["Employee"], ["Reckon HRMS"]))  # the old behaviour: refused
        self.assertTrue(is_allowed(kind, value, ["Employee"], ["Reckon HRMS"], ["reckon-hrms-setup"]))
        self.assertFalse(is_allowed(kind, "some-other-page", ["Employee"], ["Reckon HRMS"], ["reckon-hrms-setup"]))


class TenantMenuTests(unittest.TestCase):
    def test_migrate_adds_subscription_and_team_once(self):
        with platform_modules("install") as (frappe, (install,)):
            settings = Mock()
            settings.get = Mock(return_value=[])
            frappe.db.exists = Mock(return_value=True)
            frappe.get_single = Mock(return_value=settings)
            frappe.get_meta = Mock(return_value=Mock(has_field=Mock(return_value=True)))
            install.ensure_subscription_menu()
            rows = [call.args[1] for call in settings.append.call_args_list]
            self.assertEqual([(r["item_label"], r["route"]) for r in rows], [("Subscription", "/reckonerp-subscription"), ("Team", "/reckonerp-team")])
            self.assertIn("Reckon Vendor Superuser", rows[0]["condition"])
            self.assertIn("frappe.boot.reckon_company_admin", rows[1]["condition"])  # Team is for the company admin
            settings.save.assert_called_once()

            # a site that already has Subscription gets only Team; one that has both gets nothing
            partial = Mock()
            partial.get = Mock(return_value=[_Dict(route="/reckonerp-subscription")])
            frappe.get_single = Mock(return_value=partial)
            install.ensure_subscription_menu()
            self.assertEqual([c.args[1]["route"] for c in partial.append.call_args_list], ["/reckonerp-team"])
            done = Mock()
            done.get = Mock(return_value=[_Dict(route="/reckonerp-subscription"), _Dict(route="/reckonerp-team")])
            frappe.get_single = Mock(return_value=done)
            install.ensure_subscription_menu()
            done.append.assert_not_called()
            done.save.assert_not_called()


class TeamPageTests(unittest.TestCase):
    def overview(self, assignments, access_rows):
        with platform_modules("team", "saas", "tenant_security") as (frappe, (team, saas, security)):
            def get_all(doctype, **kw):
                if doctype == "Tenant Module Access":
                    return [_Dict(r) for r in access_rows.get(kw["filters"]["parent"], [])]
                return [_Dict(a) for a in assignments]

            frappe.get_all = Mock(side_effect=get_all)
            frappe.db.get_value = Mock(return_value="Person")
            modules = [{"key": "accounts", "name": "Accounts", "choices": ["Manager", "Accountant"]}, {"key": "hrms", "name": "HRMS", "choices": ["HR Manager"]}]
            with patch.object(security, "company_user_limit", return_value=5), patch.object(team, "company_modules", return_value=modules),                     patch.object(team, "other_modules", return_value=["Sales AI Agent"]):
                return team.team_overview("Acme")

    def test_overview_lists_each_persons_modules_and_roles_and_the_plan_limit(self):
        overview = self.overview(
            [
                dict(name="TUA-1", user="a@x.test", role_profile="Company Admin", module_role=""),
                dict(name="TUA-2", user="b@x.test", role_profile="Company Manager", module_role=""),
                dict(name="TUA-3", user="c@x.test", role_profile="Company Manager", module_role=""),
            ],
            {"TUA-3": [dict(module="accounts", role_profile="Accountant", module_role="")]},
        )
        self.assertEqual((overview["used"], overview["limit"]), (3, 5))
        self.assertEqual(overview["other_modules"], ["Sales AI Agent"])  # listed, not offered as a choice
        by_user = {m["user"]: m["access"] for m in overview["members"]}
        self.assertEqual(by_user["a@x.test"], {"accounts": "Admin", "hrms": "Admin"})
        self.assertEqual(by_user["b@x.test"], {"accounts": "All access", "hrms": "All access"})  # no module list: as before
        self.assertEqual(by_user["c@x.test"], {"accounts": "Accountant"})  # only the module they were given

    def test_a_persons_module_and_role_resolve_from_the_catalog_not_from_the_browser(self):
        modules = [_Dict(key="accounts"), _Dict(key="hrms")]
        with platform_modules("team") as (frappe, (team,)):
            frappe.throw = Mock(side_effect=ValueError("refused"))
            with patch.object(team, "get_saas_modules", return_value=modules),                     patch.object(team, "company_modules", return_value=[{"key": "accounts"}, {"key": "hrms"}]):
                rows = team.resolve_access("Acme", [{"module": "accounts", "choice": "Accountant"}, {"module": "hrms", "choice": "HR Manager"}, {"module": "accounts", "choice": "Manager"}])
                self.assertEqual(rows, [
                    {"module": "accounts", "role_profile": "Accountant", "module_role": ""},
                    {"module": "hrms", "role_profile": "Company Manager", "module_role": "HR Manager"},
                ])  # a repeated module counts once
                for bad in ([{"module": "crm", "choice": "Manager"}], [{"module": "accounts", "choice": "Owner"}], []):
                    with self.assertRaisesRegex(ValueError, "refused"):
                        team.resolve_access("Acme", bad)

    def test_module_profile_gives_each_app_the_persons_role_in_its_module(self):
        with platform_modules("team") as (frappe, (team,)):
            frappe.db.get_value = Mock(return_value="TUA-1")
            frappe.get_all = Mock(return_value=[_Dict(module="accounts", role_profile="Accountant", module_role="")])
            self.assertEqual(team.module_profile("u@x.test", "Acme", "accounts", "Company Manager"), {"role_profile": "Accountant", "module_role": ""})
            self.assertIsNone(team.module_profile("u@x.test", "Acme", "crm", "Company Manager"))  # not given crm
            self.assertEqual(team.module_profile("u@x.test", "Acme", "crm", "Company Admin")["role_profile"], "Company Admin")  # admin: everything
            frappe.get_all = Mock(return_value=[])
            self.assertEqual(team.module_profile("u@x.test", "Acme", "crm", "Company Manager")["role_profile"], "Company Manager")  # no list: as before

    def test_page_is_for_the_company_admin_and_never_trusts_the_browser_for_the_company(self):
        code = (PKG / "www" / "reckonerp_team.py").read_text(encoding="utf-8")
        self.assertIn("team._admin_company(frappe.session.user)", code)
        self.assertIn('frappe.session.user == "Guest"', code)
        html = (PKG / "www" / "reckonerp_team.html").read_text(encoding="utf-8")
        for needle in ('"/api/method/reckon_saas_platform.team." + method', "X-Frappe-CSRF-Token", "data-remove=", "overview.limit and overview.used >= overview.limit"):
            self.assertIn(needle, html)
        self.assertNotIn("company:", html.split("<script>")[1])  # the company comes from the session on the server
        team = (PKG / "team.py").read_text(encoding="utf-8")
        self.assertIn('"send_welcome_email": _welcome_email_flag()', team)


class PaymentCleanupTests(unittest.TestCase):
    def test_card_payment_closes_only_unreported_placeholder_payments(self):
        with platform_modules("paddle") as (frappe, (paddle,)):
            frappe.get_all = Mock(return_value=["PAY-7"])
            paddle._close_placeholder_payments("SUB-1", "PAY-8", "txn_1")
            kwargs = frappe.get_all.call_args.kwargs
            self.assertEqual(kwargs["filters"], {"subscription": "SUB-1", "status": "Pending Verification", "name": ["!=", "PAY-8"]})
            self.assertEqual(kwargs["or_filters"], [["gateway_reference", "is", "not set"], ["gateway_reference", "=", ""]])
            doctype, name, values = frappe.db.set_value.call_args.args
            self.assertEqual((doctype, name, values["status"]), ("SaaS Payment", "PAY-7", "Rejected"))
            self.assertIn("txn_1", values["notes"])
        source = (PKG / "paddle.py").read_text(encoding="utf-8")
        self.assertLess(source.index("verify_payment(payment_name"), source.index("_close_placeholder_payments(row.name"))


class AddModuleCurrencyTests(unittest.TestCase):
    def test_add_a_module_offers_plans_in_the_companys_currency(self):
        with platform_modules("saas", "marketing") as (frappe, (saas, marketing)):
            usd, bdt = [{"name": "CRM Basic (USD)"}], [{"name": "CRM Basic"}]
            modules = [
                {"key": "crm", "name": "CRM", "tagline": "t", "plans": bdt, "plans_by_currency": {"BDT": bdt, "USD": usd}, "url": "/modules/crm"},
                {"key": "hrms", "name": "HRMS", "tagline": "t", "plans": bdt, "plans_by_currency": {"BDT": bdt}, "url": "/modules/hrms"},
                {"key": "accounts", "name": "Accounts", "tagline": "t", "plans": bdt, "plans_by_currency": {"BDT": bdt}, "url": "/a"},
            ]
            frappe.db.get_value = Mock(return_value="USD")
            with patch.object(saas, "_open_module_keys", return_value={"accounts"}), \
                    patch.object(marketing, "get_modules", return_value=modules):
                offered = {m["key"]: m["plans"] for m in saas.get_addable_modules("Acme")}
        self.assertEqual(offered, {"crm": usd, "hrms": bdt})  # USD where the module has it, else its default plans


if __name__ == "__main__":
    unittest.main()


class SharedCatalogAndReportTests(unittest.TestCase):
    def test_shared_query_shows_own_rows_and_the_vendor_catalog_and_nothing_else(self):
        with platform_modules("tenant_security") as (frappe, (security,)):
            frappe.db.escape = lambda v: "'" + v + "'"
            with patch.object(security, "user_can_bypass_tenant", return_value=False), \
                    patch.object(security, "require_tenant", return_value=security.TenantContext(user="u", company="Acme")):
                sql = security.get_tenant_shared_query("u", "Leave Type")
            self.assertIn("`tabLeave Type`.`company` = 'Acme'", sql)
            self.assertIn("ifnull(`tabLeave Type`.`company`, '') = ''", sql)

    def test_the_catalog_is_read_only_for_tenants(self):
        with platform_modules("tenant_security") as (_frappe, (security,)):
            catalog, own, other = _Dict(company=""), _Dict(company="Acme"), _Dict(company="Other")
            with patch.object(security, "user_can_bypass_tenant", return_value=False), \
                    patch.object(security, "get_user_companies", return_value=["Acme"]), \
                    patch.object(security, "has_tenant_owned_permission", side_effect=lambda d, user=None, permission_type=None: d.company == "Acme"):
                self.assertTrue(security.has_tenant_shared_permission(catalog, "u", "read"))
                self.assertFalse(security.has_tenant_shared_permission(catalog, "u", "write"))
                self.assertTrue(security.has_tenant_shared_permission(catalog, "u", "create"))  # stamped before saving
                self.assertTrue(security.has_tenant_shared_permission(own, "u", "write"))
                self.assertFalse(security.has_tenant_shared_permission(other, "u", "read"))
                self.assertFalse(security.has_tenant_shared_permission(other, "u", "write"))

    def test_the_right_arrives_as_ptype_the_way_frappe_calls_hooks(self):
        with platform_modules("tenant_security") as (_frappe, (security,)):
            with patch.object(security, "user_can_bypass_tenant", return_value=False), \
                    patch.object(security, "get_user_companies", return_value=["Acme"]):
                self.assertFalse(security.has_tenant_shared_permission(_Dict(company=""), user="u", ptype="write", debug=False))
                self.assertTrue(security.has_tenant_shared_permission(_Dict(company="Acme"), user="u", ptype="write"))

    def test_a_tenants_report_runs_for_its_own_company_whatever_the_browser_says(self):
        import json

        with platform_modules("desk_module_guard", "tenant_security") as (frappe, (guard, security)):
            frappe.local.request = Mock(path="/api/method/frappe.desk.query_report.run")
            frappe.local.form_dict = _Dict(filters=json.dumps({"company": "Other", "from_date": "2026-01-01"}))
            with patch.object(security, "tenant_company_or_none", return_value="Acme"):
                guard.pin_report_company()
            self.assertEqual(json.loads(frappe.local.form_dict["filters"]), {"company": "Acme", "from_date": "2026-01-01"})
            frappe.local.request = Mock(path="/api/method/frappe.client.get_list")
            frappe.local.form_dict = _Dict(filters=json.dumps({"company": "Other"}))
            with patch.object(security, "tenant_company_or_none", return_value="Acme"):
                guard.pin_report_company()
            self.assertEqual(json.loads(frappe.local.form_dict["filters"])["company"], "Other")  # other calls are not this hook's job
            frappe.local.request = Mock(path="/api/method/frappe.desk.query_report.run")
            frappe.local.form_dict = _Dict(filters=json.dumps({"company": "Other"}))
            with patch.object(security, "tenant_company_or_none", return_value=None):
                guard.pin_report_company()  # vendor staff: untouched
            self.assertEqual(json.loads(frappe.local.form_dict["filters"])["company"], "Other")

class BootDefaultCompanyTests(unittest.TestCase):
    def test_a_tenant_opens_on_its_own_company_not_the_systems(self):
        with platform_modules("desk_apps", "tenant_security") as (_frappe, (apps, security)):
            boot = {"sysdefaults": {"company": "Vendor Ltd."}}
            with patch.object(security, "tenant_company_or_none", return_value="Acme"):
                apps._default_company_to_tenant(boot)
            self.assertEqual(boot["sysdefaults"]["company"], "Acme")
            boot = {"sysdefaults": {"company": "Vendor Ltd."}}
            with patch.object(security, "tenant_company_or_none", return_value=None):
                apps._default_company_to_tenant(boot)
            self.assertEqual(boot["sysdefaults"]["company"], "Vendor Ltd.")


class DefaultPreferencesTests(unittest.TestCase):
    def test_every_list_form_and_report_toggle_is_switched_on(self):
        with platform_modules("team") as (frappe, (team,)):
            frappe.db.has_column.return_value = True
            frappe.db.exists.return_value = True
            team.apply_default_preferences("a@b.test")
            args = frappe.db.set_value.call_args[0]
            self.assertEqual(args[:2], ("User", "a@b.test"))
            self.assertEqual(set(args[2]), set(team.DEFAULT_PREFERENCES))
            self.assertTrue(all(v == 1 for v in args[2].values()))


class TenantAuditTests(unittest.TestCase):
    def _audit(self):
        import importlib.util
        from pathlib import Path

        path = Path(__file__).resolve().parents[1] / "reckon_saas_platform" / "tenant_audit.py"
        spec = importlib.util.spec_from_file_location("tenant_audit_under_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_an_unscoped_doctype_is_reported(self):
        audit = self._audit()
        found = audit.find_unscoped(
            ["Invoice", "Open Thing", "Half Thing", "Row", "Country", "Ref"],
            query_hooks={"Invoice": "q", "Half Thing": "q"},
            permission_hooks={"Invoice": "p"},
            child_tables=["Row"], reference=["Ref"])
        self.assertEqual(found, [("Half Thing", "no permission rule"), ("Open Thing", "no row filter and no permission rule")])

    def test_a_single_record_needs_only_a_permission_rule(self):
        audit = self._audit()
        self.assertEqual(audit.find_unscoped(["Some Settings"], {}, {"Some Settings": "p"}, singles=["Some Settings"]), [])
        self.assertEqual(audit.find_unscoped(["Some Settings"], {}, {}, singles=["Some Settings"]),
                         [("Some Settings", "no permission rule")])


class ReckonRailsCarryTheNavigationTests(unittest.TestCase):
    """The apps the Reckon apps replace keep their code and lose their rails.

    Declared centrally here rather than in each Reckon app: Frappe merges ``code_only_modules``
    across apps, and this is the one place that knows the whole replacement.
    """

    def hook(self):
        from reckon_saas_platform import hooks

        return hooks.code_only_modules

    def test_the_stock_rails_name_a_reckon_heir(self):
        expected = {
            "Accounts SaaS": {"Accounts", "Selling", "Buying", "Stock"},
            "Reckon HRMS": {
                "HR", "HR Setup", "Expenses", "Leaves", "Payroll", "Performance",
                "Recruitment", "Shift and Attendance", "Tax and Benefits", "Tenure",
            },
            "Reckon CRM": {"CRM", "FCRM", "Lead Syncing", "Domain Enrichment"},
        }
        for heir, modules in expected.items():
            for module in modules:
                self.assertEqual(self.hook().get(module), [heir], module)

    def test_modules_with_no_reckon_rail_keep_their_own(self):
        """Naming an heir that does not list them would move them somewhere with no way back."""
        for module in ("Manufacturing", "Projects", "Quality Management", "Assets", "Support"):
            self.assertNotIn(module, self.hook())

    def test_every_heir_is_a_reckon_rail(self):
        """A typo here is silent: an heir nobody can see is skipped, and the module dead-ends."""
        heirs = {heir for value in self.hook().values() for heir in value}
        self.assertEqual(heirs, {"Accounts SaaS", "Reckon HRMS", "Reckon CRM"})


class PlatformUserTenantTests(unittest.TestCase):
    """A platform user is forbidden a Tenant User Assignment, so resolving must not need one.

    Without this, ``user_can_bypass_tenant`` said Administrator may look anywhere while
    ``resolve_tenant`` refused it, and every desk page that resolves a tenant answered 403.
    """

    @contextmanager
    def tenant_security(self, bypass=True, default=None, companies=()):
        with platform_modules("tenant_security") as (frappe, (ts,)):
            frappe.defaults.get_global_default.return_value = default
            frappe.db.exists.return_value = bool(default)
            frappe.get_all.return_value = list(companies)
            with patch.object(ts, "get_user_companies", return_value=[]), \
                    patch.object(ts, "user_can_bypass_tenant", return_value=bypass):
                yield ts

    def test_a_platform_user_without_an_assignment_falls_back_to_the_default_company(self):
        with self.tenant_security(default="Acme Ltd") as ts:
            self.assertEqual(ts.resolve_tenant("admin@x.test").company, "Acme Ltd")

    def test_the_only_company_is_used_when_the_site_names_no_default(self):
        with self.tenant_security(default=None, companies=["Solo Ltd"]) as ts:
            self.assertEqual(ts.resolve_tenant("admin@x.test").company, "Solo Ltd")

    def test_several_companies_and_no_default_still_refuse_rather_than_guess(self):
        with self.tenant_security(default=None, companies=["A Ltd", "B Ltd"]) as ts:
            with self.assertRaises(ts.TenantResolutionError):
                ts.resolve_tenant("admin@x.test")

    def test_a_tenant_user_without_an_assignment_is_still_refused(self):
        with self.tenant_security(bypass=False, default="Acme Ltd") as ts:
            with self.assertRaises(ts.TenantResolutionError):
                ts.resolve_tenant("u@x.test")

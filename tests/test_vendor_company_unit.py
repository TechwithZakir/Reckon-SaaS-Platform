"""The vendor's own company holds every module, needs no subscription and is never held back."""

import pathlib
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from frappe_stub import platform_modules  # noqa: E402

VENDOR = "Reckon Technologies Ltd."
MODULES = [{"key": "accounts"}, {"key": "crm"}, {"key": "distribution"}, {"key": "hrms"}]


class VendorCompanyTests(unittest.TestCase):
    def _with(self, *names):
        return platform_modules("vendor", *names)

    def test_vendor_company_name_and_site_override(self):
        with self._with() as (frappe, (vendor,)):
            self.assertTrue(vendor.is_vendor_company(VENDOR))
            self.assertFalse(vendor.is_vendor_company("Acme Ltd"))
            self.assertFalse(vendor.is_vendor_company(None))
            frappe.conf["reckon_vendor_company"] = "Acme Ltd"
            self.assertTrue(vendor.is_vendor_company("Acme Ltd"))
            self.assertFalse(vendor.is_vendor_company(VENDOR))

    def test_vendor_holds_every_registered_module_without_subscriptions(self):
        with self._with("saas") as (frappe, (vendor, saas)):
            with patch("reckon_saas_platform.module_registry.get_saas_modules", return_value=MODULES):
                frappe.get_all.return_value = []
                self.assertEqual(saas.get_company_module_keys(VENDOR), ["accounts", "crm", "distribution", "hrms"])
                self.assertEqual(saas._open_module_keys(VENDOR), {"accounts", "crm", "distribution", "hrms"})
                self.assertTrue(saas.is_subscription_active(VENDOR))
                self.assertTrue(saas.is_subscription_active(VENDOR, "crm"))
                self.assertFalse(saas.is_subscription_active(VENDOR, "not_a_module"))

    def test_a_module_added_later_is_held_too(self):
        with self._with("saas") as (frappe, (vendor, saas)):
            with patch("reckon_saas_platform.module_registry.get_saas_modules", return_value=MODULES + [{"key": "pos"}]):
                self.assertTrue(saas.is_subscription_active(VENDOR, "pos"))

    def test_vendor_needs_no_seed_job_or_subscription_to_operate(self):
        with self._with("saas") as (frappe, (vendor, saas)):
            frappe.db.exists.return_value = None
            saas.assert_operational_access(VENDOR)  # no exception
            self.assertTrue(saas.has_operational_access(VENDOR))

    def test_other_companies_still_need_a_subscription(self):
        with self._with("saas") as (frappe, (vendor, saas)):
            frappe.db.exists.return_value = None
            frappe.get_all.return_value = []
            self.assertFalse(saas.has_operational_access("Acme Ltd"))
            self.assertFalse(saas.is_subscription_active("Acme Ltd", "crm"))
            self.assertEqual(saas.get_company_module_keys("Acme Ltd"), [])

    def test_vendor_staff_get_ai_fill_without_a_plan(self):
        with self._with("plan_limits") as (frappe, (vendor, plan_limits)):
            with patch.object(plan_limits, "user_can_bypass_tenant", return_value=False), patch.object(
                plan_limits, "get_user_companies", return_value=[VENDOR]
            ):
                self.assertEqual(plan_limits.ai_fill_policy("staff@reckon.tech"),
                                 {"enabled": True, "daily_limit": None, "create": True})
            with patch.object(plan_limits, "user_can_bypass_tenant", return_value=False), patch.object(
                plan_limits, "get_user_companies", return_value=["Acme Ltd"]
            ):
                frappe.get_all.return_value = []
                self.assertFalse(plan_limits.ai_fill_policy("u@acme.test")["enabled"])


class AdminCompanyFilterAssetTests(unittest.TestCase):
    def test_script_is_included_and_limited_to_vendor_admins(self):
        root = pathlib.Path(__file__).resolve().parents[1] / "reckon_saas_platform"
        hooks = (root / "hooks.py").read_text(encoding="utf-8")
        self.assertIn("js/admin_company_filter.js", hooks)
        script = (root / "public" / "js" / "admin_company_filter.js").read_text(encoding="utf-8")
        self.assertIn("reckon_tenant_company", script)  # tenants never get it
        self.assertIn("System Manager", script)
        self.assertIn('options === "Company"', script)


if __name__ == "__main__":
    unittest.main()

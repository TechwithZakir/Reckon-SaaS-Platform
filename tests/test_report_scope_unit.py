"""A tenant's report runs for its own Company, whatever address or saved filter starts it (no Frappe site)."""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from frappe_stub import _Dict, platform_modules

PKG = Path(__file__).resolve().parents[1] / "reckon_saas_platform"
RUN = "frappe.desk.query_report.run"

spec = importlib.util.spec_from_file_location("desk_paths_under_test", PKG / "desk_paths.py")
desk_paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(desk_paths)


class CalledMethodsTests(unittest.TestCase):
    def test_every_way_of_naming_the_method_is_seen(self):
        for path, cmd in (
            (f"/api/method/{RUN}", None), (f"/api/v1/method/{RUN}", None), (f"/api/v2/method/{RUN}", None),
            (f"/api/method/{RUN}/", None), (f"/api/method/{RUN}/x", None), (f"/api/v2/method/{RUN}/", None),
            (f"//api//method//{RUN}", None), ("/api/method/frappe%2Edesk.query_report.run", None),
            ("/", RUN), ("/api/method/frappe.ping", RUN), ("/app", f" {RUN} "),
        ):
            self.assertIn(RUN, desk_paths.called_methods(path, cmd), (path, cmd))

    def test_other_addresses_name_no_report(self):
        for path in ("", None, "/", "/api", "/api/v2", "/api/method", "/api/resource/Report/x", "/app/query-report/x"):
            self.assertEqual(desk_paths.called_methods(path), set(), path)


class RequestPinTests(unittest.TestCase):
    def test_the_filter_is_corrected_on_every_address(self):
        with platform_modules("desk_module_guard", "tenant_security") as (frappe, (guard, security)):
            for path, cmd in ((f"/api/v2/method/{RUN}", None), (f"/api/method/{RUN}/x", None), ("/api/method/frappe.ping", RUN)):
                frappe.local.request = Mock(path=path)
                frappe.local.form_dict = _Dict(filters=json.dumps({"company": "Other"}), cmd=cmd)
                with patch.object(security, "tenant_company_or_none", return_value="Acme"):
                    guard.pin_report_company()
                self.assertEqual(json.loads(frappe.local.form_dict["filters"])["company"], "Acme", path)


class ReportRunTests(unittest.TestCase):
    def run_report(self, filters, company="Acme", companies=("Acme",), kind="script"):
        with platform_modules("report_scope") as (_frappe, (scope,)):
            class Report:
                def execute_script_report(self, filters):
                    return filters

                execute_query_report = execute_script_report

            class Tenant(scope.TenantReportMixin, Report):
                pass

            with patch.object(scope, "tenant_company_or_none", return_value=company), \
                    patch.object(scope, "get_user_companies", return_value=list(companies)):
                return getattr(Tenant(), f"execute_{kind}_report")(filters)

    def test_script_and_query_reports_run_for_the_own_company(self):
        for kind in ("script", "query"):
            self.assertEqual(self.run_report({"company": "Other", "month": 1}, kind=kind), {"company": "Acme", "month": 1})
            for empty in (None, [], {}):
                self.assertEqual(self.run_report(empty, kind=kind), {"company": "Acme"})

    def test_filters_that_are_not_a_set_of_names_are_refused(self):
        with self.assertRaisesRegex(Exception, "not valid"):
            self.run_report([["company", "=", "Other"]])

    def test_vendor_staff_and_the_callers_own_filters_are_not_changed(self):
        self.assertEqual(self.run_report({"company": "Other"}, company=None, companies=()), {"company": "Other"})
        sent = {"company": "Other"}
        self.run_report(sent)
        self.assertEqual(sent, {"company": "Other"})

    def test_someone_with_several_companies_may_only_name_one_of_them(self):
        both = ("Acme", "Beta")
        self.assertEqual(self.run_report({"company": "Beta"}, company=None, companies=both), {"company": "Beta"})
        for filters in ({"company": "Other"}, {"company": ["Other"]}, {}, None):
            with self.assertRaisesRegex(Exception, "one of your own companies"):
                self.run_report(filters, company=None, companies=both)

    def test_the_rule_is_installed_on_frappes_report(self):
        hooks = (PKG / "hooks.py").read_text(encoding="utf-8")
        self.assertIn('extend_doctype_class = {"Report": ["reckon_saas_platform.report_scope.TenantReportMixin"]}', hooks)


if __name__ == "__main__":
    unittest.main()

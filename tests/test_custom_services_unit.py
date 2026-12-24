"""One-time services the vendor sends to a customer: invoiced apart from the plan (no database)."""

from __future__ import annotations

import datetime
import unittest
from pathlib import Path
from unittest.mock import Mock

import jinja2
from frappe_stub import _Dict, platform_modules

PKG = Path(__file__).resolve().parents[1] / "reckon_saas_platform"
MODS = ("marketing", "saas", "invoices", "custom_services")


def text(*parts):
    return PKG.joinpath(*parts).read_text(encoding="utf-8")


class Base(unittest.TestCase):
    def env(self, vendor=True, **sub):
        ctx = platform_modules(*MODS)
        frappe, (_marketing, saas, invoices, services) = ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        day = datetime.date.fromisoformat
        services.nowdate = Mock(return_value="2026-12-24")
        services.add_days = lambda d, n: day(str(d)) + datetime.timedelta(days=n)
        services.getdate = lambda d: day(str(d))
        services.flt = lambda v, p=None: round(float(v or 0), p or 2)
        invoices._require_vendor = Mock(side_effect=None if vendor else frappe.PermissionError("no"))
        invoices._owner = Mock(return_value={"name": "Rahim", "email": "r@example.test", "phone": ""})
        frappe.db.get_single_value = Mock(return_value=None)
        subscription = _Dict({"name": "SUB-1", "company": "Co", "currency": "USD", "status": "Active", "saas_module": "crm", **sub})
        self.made = []

        def get_doc(arg, *a, **kw):
            if isinstance(arg, dict):
                doc = _Dict(arg, name="INV-9")
                doc.insert = Mock()
                self.made.append(doc)
                return doc
            return subscription

        frappe.get_doc = Mock(side_effect=get_doc)
        frappe.enqueue = Mock()
        return frappe, saas, invoices, services


class SendTests(Base):
    def test_a_dollar_service_is_one_time_and_has_no_plan_period(self):
        frappe, _s, _i, services = self.env()
        out = services.send_custom_service("SUB-1", " Setup ", "83", "Two sessions", "2026-12-31")
        doc = self.made[0]
        self.assertEqual((doc.invoice_type, doc.service_label, doc.amount, doc.vat_amount, doc.due_date), ("Custom Service", "Setup", 83.0, 0.0, "2026-12-31"))
        self.assertNotIn("period_start", doc)
        self.assertNotIn("plan", doc)
        self.assertEqual(out["invoice"], "INV-9")
        self.assertEqual(frappe.enqueue.call_args.args[0], "reckon_saas_platform.custom_services.deliver")

    def test_a_taka_service_carries_vat(self):
        _f, _s, _i, services = self.env(currency="BDT")
        services.send_custom_service("SUB-1", "Setup", 10000)
        self.assertEqual((self.made[0].net_amount, self.made[0].vat_amount, self.made[0].amount), (10000.0, 500.0, 10500.0))

    def test_bad_input_and_closed_subscriptions_are_refused(self):
        for args, sub in (
            (("", 5), {}), (("x" * 141, 5), {}), (("A", 0), {}), (("A", -4), {}), (("A", 5, "d" * 1001), {}),
            (("A", 5, "", "2026-12-01"), {}), (("A", 5), {"status": "Cancelled"}),
        ):
            _f, _s, _i, services = self.env(**sub)
            with self.assertRaisesRegex(Exception, "[a-z]"):
                services.send_custom_service("SUB-1", *args)
            self.assertEqual(self.made, [])

    def test_only_the_vendor_sends_lists_and_settles(self):
        frappe, _s, _i, services = self.env(vendor=False)
        for call in (lambda: services.send_custom_service("SUB-1", "A", 5), lambda: services.service_options("SUB-1"), lambda: services.mark_service_paid("INV-9")):
            with self.assertRaises(frappe.PermissionError):
                call()

    def test_packages_are_offered_in_the_subscription_currency(self):
        frappe, _s, _i, services = self.env()
        for currency, first in (("USD", 83.0), ("BDT", 10000.0)):
            frappe.db.get_value = Mock(return_value=currency)
            self.assertEqual(services.service_options("SUB-1")["packages"][0]["amount"], first)

    def test_a_site_without_the_new_fields_keeps_its_invoices_and_cannot_send(self):
        frappe, _s, invoices, services = self.env()
        frappe.get_all = Mock(return_value=[])
        for has, expected in ((True, True), (False, False)):
            frappe.db.has_column = Mock(return_value=has)
            invoices.invoices_for_company("Co")
            self.assertEqual("invoice_type" in frappe.get_all.call_args.kwargs["fields"], expected)
        with self.assertRaisesRegex(Exception, "migrate"):
            services.send_custom_service("SUB-1", "A", 5)
        self.assertEqual(self.made, [])


class PaymentTests(Base):
    def report(self, row, **kw):
        frappe, saas, _i, services = self.env()
        saas.resolve_tenant = Mock(return_value=_Dict(company="Co"))
        frappe.db.get_value = Mock(return_value=row)
        frappe.db.set_value = Mock()
        args = {"invoice": "INV-9", "reference": "TRX1", "provider": "Wire Transfer", **kw}
        try:
            services.report_service_payment(**args)
        except Exception:
            self.assertFalse(frappe.db.set_value.called)
            return None
        return frappe.db.set_value.call_args.args

    def row(self, **kw):
        return _Dict({"name": "INV-9", "company": "Co", "invoice_type": "Custom Service", "status": "Unpaid", "currency": "USD", **kw})

    def test_the_customer_reports_a_payment_for_their_own_open_service(self):
        self.assertEqual(self.report(self.row())[2]["reported_reference"], "TRX1")
        for row, kw in (
            (self.row(company="Other"), {}), (self.row(invoice_type="Subscription"), {}), (self.row(status="Paid"), {}), (None, {}),
            (self.row(), {"reference": " "}), (self.row(), {"reference": "x" * 141}), (self.row(), {"provider": "bKash"}), (self.row(), {"invoice": ["like", "%"]}),
        ):
            self.assertIsNone(self.report(row, **kw))
        self.assertIsNotNone(self.report(self.row(currency="BDT"), provider="bKash"))
        self.assertIsNotNone(self.report(self.row(), provider="Payoneer"))
        self.assertIsNone(self.report(self.row(currency="BDT"), provider="Payoneer"))

    def test_marking_paid_settles_only_the_service(self):
        frappe, saas, _i, services = self.env()
        doc = _Dict(name="INV-9", invoice_type="Custom Service", status="Unpaid")
        doc.save = Mock()
        frappe.get_doc = Mock(return_value=doc)
        saas.verify_payment = Mock()
        services.mark_service_paid("INV-9")
        services.mark_service_paid("INV-9")
        self.assertEqual((doc.status, doc.paid_on), ("Paid", "2026-12-24"))
        self.assertEqual((doc.save.call_count, frappe.enqueue.call_count), (1, 1))
        self.assertFalse(saas.verify_payment.called)
        for wrong in (_Dict(invoice_type="Subscription", status="Unpaid"), _Dict(invoice_type="Custom Service", status="Cancelled")):
            frappe.get_doc = Mock(return_value=wrong)
            with self.assertRaisesRegex(Exception, "[a-z]"):
                services.mark_service_paid("X")

    def test_a_plan_payment_never_settles_a_service(self):
        frappe, _s, invoices, _c = self.env()
        frappe.db.get_value = Mock(return_value=None)
        invoices.mark_paid("SUB-1", "PAY-1")
        self.assertEqual(frappe.db.get_value.call_args.args[1]["period_start"], ["is", "set"])
        self.assertIn('"status": "Unpaid", "period_start": ["is", "set"]}):', text("paddle.py"))

    def test_a_locked_customer_can_still_report(self):
        with platform_modules("saas_gate") as (_f, (gate,)):
            self.assertIn("reckon_saas_platform.custom_services.report_service_payment", gate.EXEMPT_METHODS)


class PageTests(Base):
    def test_the_invoice_shows_the_service_once_without_a_period(self):
        frappe, _s, invoices, _c = self.env()
        doc = _Dict(name="INV-9", invoice_type="Custom Service", service_label="Setup <b>", service_details="Two sessions", service_amount=83, net_amount=83,
                    amount=83, currency="USD", status="Unpaid", access_key="a" * 32, due_date="2026-12-31", issue_date="2026-12-24", customer_name="Rahim", customer_email="r@example.test")
        html = jinja2.Environment().from_string(text("templates", "saas_invoice.html")).render(**invoices.invoice_context(doc))
        self.assertEqual(html.count("Setup &lt;b&gt;"), 1)
        self.assertIn("One-time", html)
        self.assertIn("Two sessions", html)
        self.assertNotIn("None", html)
        self.assertNotIn("Monthly", html)
        self.assertIn("Payoneer payment request", html)
        self.assertNotIn("bKash", html)
        self.assertNotIn("unlock", html)

    def test_the_subscription_page_never_pays_the_plan_for_a_service(self):
        page = text("www", "reckonerp_subscription.html")
        self.assertLess(page.index('inv.custom %}'), page.index("elif inv.status == \"Unpaid\" and inv.subscription"))
        self.assertIn('service ? "custom_services.report_service_payment" : "saas.submit_payment_reference"', page)
        self.assertIn("svc.details|e", page)


if __name__ == "__main__":
    unittest.main()

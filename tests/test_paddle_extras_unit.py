"""Card payments: the yearly price, extras (POS, training), refunds, retries, renewals and payment links."""

from __future__ import annotations

import importlib.util
import json
import unittest
from datetime import date
from unittest.mock import Mock, patch

from frappe_stub import REPO_ROOT, _Dict, platform_modules

APP = REPO_ROOT / "reckon_saas_platform"
HAS_SDK = importlib.util.find_spec("paddle_billing") is not None
if HAS_SDK:
    import paddle_billing  # noqa: F401  before the frappe stub replaces ``requests``

PLAN = dict(
    name="Basic USD", plan_name="Basic", plan_version="1", saas_module="accounts", currency="USD", price=10, billing_cycle="Monthly",
    allow_yearly_payment=1, yearly_months_charged=10, yearly_price=100, paddle_environment="sandbox", paddle_price_id="pri_m",
    paddle_yearly_price_id="pri_y", allow_pos_addon=1, pos_addon_price=5, pos_addon_yearly_price=0,
)
SUB = dict(
    name="SUB-1", company="Acme", company_admin="o@acme.test", plan="Basic USD", saas_module="accounts", billing_cycle="Monthly",
    currency="USD", status="Trial", pos_addon=0, service_amount=0, discount_amount=0, grace_days=3,
)
MODS = ("paddle", "saas", "tenant_security", "plan_billing", "invoices")


def pos_item(amount="500"):
    return {"price": {"id": "pri_x1", "custom_data": {"saas_extra": "pos"}, "unit_price": {"amount": amount, "currency_code": "USD"}}}


def service_item(amount="8300"):
    return {"price": {"id": "pri_x2", "custom_data": {"saas_extra": "service"}, "unit_price": {"amount": amount, "currency_code": "USD"}}}


class Base(unittest.TestCase):
    """A database that returns only the fields asked for, so a field nobody reads shows up as missing."""

    def setUp(self):
        ctx = platform_modules(*MODS)
        self.frappe, mods = ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        self.paddle, self.saas, self.tenant, _pb, self.invoices = mods
        self.frappe.settings.update(paddle_enabled=1, paddle_environment="Sandbox", paddle_client_token="test_" + "a" * 27)
        self.frappe.settings["passwords"] = {"paddle_api_key": "pdl_sdbx_apikey_x"}
        self.rows = {"SaaS Plan": dict(PLAN), "SaaS Subscription": dict(SUB)}
        self.exists = {}
        self.frappe.db.get_value = Mock(side_effect=self._get_value)
        self.frappe.db.exists = Mock(side_effect=lambda dt, *a, **k: self.exists.get(dt))
        self.frappe.db.set_value = Mock()
        self.frappe.get_all = Mock(side_effect=lambda dt, *a, **k: [self.rows[dt][k["pluck"]]] if dt == "SaaS Plan" else [])

    def _get_value(self, doctype, name, fields="name", *args, **kwargs):
        row = self.rows.get(doctype)
        if row is None or (isinstance(name, dict) and any(row.get(k) != v for k, v in name.items())):
            return None
        if isinstance(fields, str):
            return row.get(fields)
        return _Dict(row) if fields == ["*"] else _Dict({f: row.get(f) for f in fields})

    def written(self, doctype):
        out = {}
        for call in self.frappe.db.set_value.call_args_list:
            if call.args[0] == doctype:
                out.update(call.args[2])
        return out


class CheckoutTests(Base):
    def checkout(self, preview=0, **sub):
        self.rows["SaaS Subscription"].update(sub)
        with patch.object(self.tenant, "resolve_tenant", return_value=_Dict(company="Acme")), \
                patch.object(self.saas, "_require_company_admin"), \
                patch.object(self.paddle, "_api_create_transaction", return_value="txn_new") as create:
            return self.paddle.create_checkout("SUB-1", preview), create

    def test_a_yearly_subscriber_is_charged_the_yearly_price(self):
        self.assertEqual(self.checkout(billing_cycle="Yearly")[0]["price_id"], "pri_y")
        self.assertEqual(self.checkout(billing_cycle="Monthly")[0]["price_id"], "pri_m")

    def test_the_plan_alone_opens_its_price_without_a_transaction(self):
        result, create = self.checkout()
        self.assertIsNone(result["transaction_id"])
        create.assert_not_called()

    def test_pos_and_training_are_charged_and_the_coupon_is_for_the_plan(self):
        result, create = self.checkout(pos_addon=1, service_label="Training", service_amount=83, discount_amount=1, billing_cycle="Yearly")
        self.assertEqual(result["transaction_id"], "txn_new")
        price, extras, discount, custom, currency, cycle = create.call_args.args
        self.assertEqual((price, discount, currency, cycle), ("pri_y", 1.0, "USD", "Yearly"))
        self.assertEqual([(e["kind"], e["amount"], e["recurring"]) for e in extras], [("pos", 50.0, True), ("service", 83.0, False)])
        self.assertEqual(custom, {"saas_subscription": "SUB-1", "company": "Acme"})

    def test_training_and_the_coupon_are_for_the_first_payment_only(self):
        self.exists["SaaS Payment"] = "PAY-1"
        _result, create = self.checkout(pos_addon=1, service_amount=83, discount_amount=1)
        self.assertEqual([e["kind"] for e in create.call_args.args[1]], ["pos"])
        self.assertEqual(create.call_args.args[2], 0)

    def test_a_price_preview_makes_no_transaction(self):
        result, create = self.checkout(preview="1", pos_addon=1)
        self.assertTrue(result["has_extras"])
        create.assert_not_called()

    def test_a_signup_with_extras_gets_a_transaction_and_only_while_it_waits(self):
        row = dict(name="REG-1", status="Awaiting Payment", plan="Basic USD", billing_cycle="Monthly", pos_addon=1,
                   service_label="Training", service_amount=83, coupon=None)
        self.rows["SaaS Registration"] = row
        with patch.object(self.paddle, "_api_create_transaction", return_value="txn_s") as create:
            self.assertEqual(self.paddle.create_signup_checkout("REG-1"), {"transaction_id": "txn_s"})
            self.assertEqual(create.call_args.args[3], {"registration": "REG-1"})
            row["status"] = "Active"
            with self.assertRaisesRegex(Exception, "not waiting"):
                self.paddle.create_signup_checkout("REG-1")

    def test_the_signup_page_shows_the_whole_first_payment(self):
        self.rows["SaaS Registration"] = dict(plan="Basic USD", billing_cycle="Monthly", pos_addon=1, service_label="Training", service_amount=83)
        info = self.saas.signup_payment_info("REG-1")
        self.assertIn("98.00", info["amount"])
        self.assertEqual(info["plan"], "Basic + Point of Sale (POS) + Training")
        self.assertTrue(info["card"]["has_extras"])


@unittest.skipUnless(HAS_SDK, "paddle-python-sdk is not installed")
class TransactionRequestTests(Base):
    def test_the_request_has_every_line_and_a_discount_on_the_plan_only(self):
        client = Mock()
        client.transactions.create.return_value.id = "txn_1"
        extras = self.paddle.checkout_extras(_Dict(pos_addon=1, service_label="Training", service_amount=83), "Basic USD", "Monthly")
        with patch.object(self.paddle, "_client", return_value=client):
            self.assertEqual(self.paddle._api_create_transaction("pri_m", extras, 1, {"registration": "REG-1"}, "USD", "Monthly"), "txn_1")
        from paddle_billing.Json import PayloadEncoder

        body = json.loads(json.dumps(client.transactions.create.call_args.args[0], cls=PayloadEncoder))
        self.assertEqual(body["items"][0], {"price_id": "pri_m", "quantity": 1})
        pos, service = body["items"][1]["price"], body["items"][2]["price"]
        self.assertEqual((pos["unit_price"], pos["billing_cycle"]), ({"amount": "500", "currency_code": "USD"}, {"interval": "month", "frequency": 1}))
        self.assertEqual((service["unit_price"]["amount"], service["billing_cycle"]), ("8300", None))
        self.assertEqual((body["discount"]["amount"], body["discount"]["restrict_to"], body["currency_code"]), ("100", ["pri_m"], "USD"))


class PaymentTests(Base):
    def pay(self, items, end="2027-01-24T00:00:00Z", **sub):
        self.rows["SaaS Subscription"].update(sub)
        self.frappe.get_doc.return_value.insert.return_value.name = "PAY-9"
        data = {"id": "txn_1", "subscription_id": "sub_1", "currency_code": "USD", "items": items,
                "custom_data": {"saas_subscription": "SUB-1", "company": "Acme"},
                "details": {"totals": {"grand_total": "9800"}}, "billing_period": {"starts_at": "2026-12-24T00:00:00Z", "ends_at": end}}
        with patch.object(self.saas, "verify_payment") as verify, patch.object(self.invoices, "create_invoice") as invoice:
            self.paddle.apply_event({"event_type": "transaction.completed", "data": data})
        return verify, invoice

    def test_all_lines_paid_is_verified(self):
        verify, _i = self.pay([{"price": {"id": "pri_m"}}, pos_item(), service_item()], pos_addon=1, service_amount=83)
        verify.assert_called_once()

    def test_a_missing_or_cheaper_extra_waits_for_the_vendor(self):
        for items in ([{"price": {"id": "pri_m"}}], [{"price": {"id": "pri_m"}}, pos_item("100")]):
            verify, _i = self.pay(items, pos_addon=1)
            verify.assert_not_called()
            stored = self.frappe.get_doc.call_args.args[0]
            self.assertEqual(stored["status"], "Pending Verification")
            self.assertIn("without Point of Sale", stored["notes"])

    def test_a_signup_paid_without_its_extras_is_kept_for_review(self):
        self.rows["SaaS Registration"] = dict(status="Awaiting Payment", plan="Basic USD", billing_cycle="Monthly", pos_addon=1)
        data = {"id": "txn_1", "subscription_id": "sub_1", "custom_data": {"registration": "REG-1"}, "items": [{"price": {"id": "pri_m"}}]}
        with patch.object(self.saas, "mark_registration_paid") as paid:
            with self.assertRaisesRegex(Exception, "without Point of Sale"):
                self.paddle._apply_transaction(data)
            data["items"].append(pos_item())
            self.assertTrue(self.paddle._apply_transaction(data))
            paid.assert_called_once()

    def test_a_card_renewal_makes_the_invoice_it_settles_once(self):
        self.exists["SaaS Payment"] = "PAY-1"
        values = dict(paddle_subscription_id="sub_1", status="Active", end_date="2026-12-24")
        verify, invoice = self.pay([{"price": {"id": "pri_m"}}], **values)
        invoice.assert_called_once_with("SUB-1", period_start="2026-12-25", due_date="2026-12-25")
        verify.assert_called_once()
        _v, invoice = self.pay([{"price": {"id": "pri_m"}}], end="2026-12-24T00:00:00Z", **values)
        invoice.assert_not_called()  # an upgrade charge inside the paid period

    def update(self, items, **sub):
        self.rows["SaaS Subscription"].update(paddle_subscription_id="sub_1", **sub)
        self.frappe.db.set_value.reset_mock()
        self.paddle.apply_event({"event_type": "subscription.updated", "occurred_at": "2026-12-24T00:00:00Z",
                                 "data": {"id": "sub_1", "status": "active", "items": items}})
        return self.written("SaaS Subscription")

    def test_a_yearly_subscription_stays_yearly_and_a_real_switch_is_followed(self):
        self.assertNotIn("plan", self.update([{"price": {"id": "pri_y"}}], billing_cycle="Yearly"))
        switched = self.update([{"price": {"id": "pri_m"}}, pos_item()], billing_cycle="Yearly")
        self.assertEqual((switched["billing_cycle"], switched["price"]), ("Monthly", 15.0))


class RefundTests(Base):
    def adjust(self, **values):
        self.rows["SaaS Payment"] = dict(name="PAY-1", gateway_provider="Paddle", gateway_reference="txn_1", subscription="SUB-1",
                                         company="Acme", status="Verified", amount=10, currency="USD", notes="Paid.", creation="2026-12-01")
        self.rows["SaaS Payment"].update(values.pop("payment", {}))
        self.rows["SaaS Subscription"].update(status="Active", end_date="2027-01-20", trial_end_date=None, start_date="2026-12-01")
        self.frappe.db.set_value.reset_mock()
        data = {"id": "adj_1", "transaction_id": "txn_1", "action": "refund", "status": "approved", "type": "full",
                "currency_code": "USD", "totals": {"total": "1000"}, **values}
        return self.paddle.apply_event({"event_type": "adjustment.updated", "data": data})

    def test_a_full_refund_or_chargeback_ends_the_access_it_paid_for(self):
        for action in ("refund", "chargeback"):
            self.assertTrue(self.adjust(action=action))
            self.assertEqual(self.written("SaaS Payment")["status"], "Refunded")
            values = self.written("SaaS Subscription")
            self.assertEqual(values["status"], "Expired")
            state = self.saas.subscription_billing_state({**self.rows["SaaS Subscription"], **values})
            self.assertFalse(state["access"])

    def test_a_running_trial_goes_on_after_a_refund(self):
        self.rows["SaaS Subscription"]["trial_end_date"] = None
        with patch.dict(SUB):
            original = self._get_value

            def with_trial(doctype, name, fields="name", *a, **k):
                row = original(doctype, name, fields, *a, **k)
                if doctype == "SaaS Subscription" and isinstance(row, dict):
                    row["trial_end_date"] = date(2999, 1, 1)
                return row

            self.frappe.db.get_value.side_effect = with_trial
            self.adjust()
        self.assertEqual(self.written("SaaS Subscription")["status"], "Trial")

    def test_access_stays_for_a_part_refund_a_pending_one_and_an_older_period(self):
        self.adjust(type="partial", totals={"total": "200"})
        self.assertNotIn("status", self.written("SaaS Payment"))
        self.assertEqual(self.written("SaaS Subscription"), {})
        self.assertFalse(self.adjust(status="pending_approval"))
        self.assertFalse(self.adjust(action="credit"))
        self.exists["SaaS Payment"] = "PAY-2"  # a later payment covers today
        self.adjust()
        self.assertEqual(self.written("SaaS Payment")["status"], "Refunded")
        self.assertEqual(self.written("SaaS Subscription"), {})

    def test_the_same_refund_is_applied_once_and_never_verified_again(self):
        self.assertTrue(self.adjust(payment={"notes": "adj_1 refund: USD 10 in full", "status": "Refunded"}))
        self.frappe.db.set_value.assert_not_called()

    def test_a_refund_before_its_payment_is_retried(self):
        with self.assertRaisesRegex(Exception, "No payment"):
            self.adjust(transaction_id="txn_other")


class RetryAndRenewalTests(Base):
    def test_events_are_retried_in_the_background_a_few_times(self):
        self.frappe.get_all = Mock(return_value=["evt_1"])
        self.paddle.retry_events()
        filters = self.frappe.get_all.call_args.kwargs["filters"]
        self.assertEqual((filters["status"], filters["attempts"]), (["in", ["Received", "Failed"]], ["<", 5]))
        self.assertEqual(self.frappe.enqueue.call_args.kwargs["event_id"], "evt_1")
        self.assertIn("reckon_saas_platform.paddle.retry_events", (APP / "hooks.py").read_text(encoding="utf-8"))

    def test_only_a_card_that_will_be_charged_silences_invoices_and_reminders(self):
        renews = self.invoices.renews_by_card
        card = {"paddle_subscription_id": "sub_1", "paddle_status": "active"}
        self.assertTrue(renews(card))
        for other in ({}, {**card, "paddle_status": "canceled"}, {**card, "paddle_scheduled_change": "cancel on 2027-01-01"}):
            self.assertFalse(renews(other))


class PageTests(unittest.TestCase):
    def test_paddle_is_initialized_once_on_the_signup_page(self):
        html = (APP / "www/reckonerp_signup.html").read_text(encoding="utf-8")
        self.assertEqual(html.count("window.Paddle.Initialize("), 1)
        self.assertIn("reckon_saas_platform.paddle.create_signup_checkout", html)

    def test_payment_links_open_without_a_login(self):
        with platform_modules("www.reckonerp_subscription") as (frappe, (page,)):
            frappe.Redirect = type("Redirect", (Exception,), {})
            frappe.session.user = "Guest"
            for value, target in (("txn_01mak1knqvz3hrqmt64yfbmg8e", "/reckonerp-pay?_ptxn=txn_01mak1knqvz3hrqmt64yfbmg8e"),
                                  ("//evil.test", "/login"), (None, "/login")):
                frappe.form_dict = _Dict(_ptxn=value)
                frappe.local.flags = _Dict()
                with self.assertRaises(frappe.Redirect):
                    page.get_context(_Dict())
                self.assertEqual(frappe.local.flags.redirect_location, target)
        self.assertIn('{"from_route": "/reckonerp-pay", "to_route": "reckonerp_pay"}', (APP / "hooks.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

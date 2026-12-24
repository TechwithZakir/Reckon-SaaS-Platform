"""Custom services sent to a customer after signup: training, setup, custom development and the like.

A vendor user opens the customer's SaaS Subscription and clicks "Send Custom Service". That makes a one-time SaaS
Invoice of type "Custom Service", emails it, and shows it on the customer's Subscription page. The customer pays by
Payoneer, wire transfer or mobile wallet and enters the reference there; the vendor checks it and clicks "Mark as Paid".

It is kept apart from the plan's own billing: it has no period, makes no SaaS Payment, never extends or blocks the
subscription, and is never charged through Paddle, which does not sell services (see card_sales).
"""

from __future__ import annotations

import secrets

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, flt, getdate, nowdate

INVOICE = "SaaS Invoice"
CUSTOM = "Custom Service"
MAX_LABEL = 140
MAX_DETAILS = 1000
MAX_REFERENCE = 140
DEFAULT_DUE_DAYS = 7


def ready() -> bool:
    """False on a site that shares this code but has not been migrated to the custom service fields yet."""
    return bool(frappe.db.has_column(INVOICE, "invoice_type"))


def _require_ready() -> None:
    if not ready():
        frappe.throw(_("Custom services need a site update (bench migrate) first."))


def is_custom(invoice) -> bool:
    return (invoice.get("invoice_type") or "") == CUSTOM


def providers_for(currency: str | None) -> list[str]:
    """How a service can be paid: the Bangladeshi wallets go with Taka only."""
    from reckon_saas_platform.saas import PAYMENT_PROVIDERS

    return list(PAYMENT_PROVIDERS) if currency == "BDT" else ["Payoneer", "Wire Transfer", "Other"]


def pay_instructions(currency: str | None) -> str:
    """How to pay for a service. Outside Taka: a Payoneer request or a wire transfer, and the vendor emails either by hand."""
    from reckon_saas_platform import invoices

    after = "then open your Subscription page and enter the payment reference. We email your receipt once we have checked the payment."
    if currency != "BDT":
        return f"We will email you a Payoneer payment request for this invoice, or our bank details if you prefer a wire transfer. Pay it, {after}"
    return invoices._setting("invoice_payment_instructions") or f"Pay by bKash, Nagad, Rocket or bank transfer using the details we gave you, {after}"


@frappe.whitelist()
def service_options(subscription: str) -> dict:
    """For the vendor's dialog: the subscription's currency, and the listed packages priced in it."""
    from reckon_saas_platform import invoices, services

    invoices._require_vendor()
    _require_ready()
    currency = frappe.db.get_value("SaaS Subscription", subscription, "currency") or "BDT"
    key = {"BDT": "amount", "USD": "usd"}.get(currency)
    packages = [{"label": o["label"], "amount": o[key]} for o in services.options() if key and o.get(key)]
    return {"currency": currency, "packages": packages, "due_date": str(add_days(nowdate(), DEFAULT_DUE_DAYS))}


@frappe.whitelist(methods=["POST"])
def send_custom_service(subscription: str, label: str, amount: float | str, details: str | None = None, due_date: str | None = None) -> dict:
    """Vendor button: invoice a one-time service and send it to the customer. ``amount`` is before VAT."""
    from reckon_saas_platform import invoices, vat
    from reckon_saas_platform.saas import CLOSED_SUBSCRIPTION_STATUSES

    invoices._require_vendor()
    _require_ready()
    label, details = str(label or "").strip(), str(details or "").strip()
    price = flt(amount, 2)
    due = getdate(due_date) if due_date else getdate(add_days(nowdate(), DEFAULT_DUE_DAYS))
    if not label or len(label) > MAX_LABEL:
        frappe.throw(_("Enter the service name (up to {0} characters).").format(MAX_LABEL))
    if len(details) > MAX_DETAILS:
        frappe.throw(_("Keep the details under {0} characters.").format(MAX_DETAILS))
    if not price > 0:
        frappe.throw(_("Enter an amount greater than zero."))
    if due < getdate(nowdate()):
        frappe.throw(_("The due date cannot be in the past."))
    sub = frappe.get_doc("SaaS Subscription", subscription)
    if sub.status in CLOSED_SUBSCRIPTION_STATUSES:
        frappe.throw(_("This subscription is closed."))

    owner = invoices._owner(sub)
    rate = vat.configured_rate()
    net, vat_amount, total = vat.with_vat(price, sub.currency, rate)
    invoice = frappe.get_doc(
        {
            "doctype": INVOICE,
            "invoice_type": CUSTOM,
            "subscription": sub.name,
            "company": sub.company,
            "registration": sub.get("registration"),
            "saas_module": sub.get("saas_module"),
            "customer_name": owner["name"],
            "customer_email": owner["email"],
            "customer_phone": owner["phone"],
            "issue_date": nowdate(),
            "due_date": str(due),
            "currency": sub.currency,
            "net_amount": net,
            "vat_rate": vat.vat_rate(sub.currency, rate),
            "vat_amount": vat_amount,
            "amount": total,
            "service_label": label,
            "service_amount": net,
            "service_details": details,
            "status": "Unpaid",
            "access_key": secrets.token_hex(16),
        }
    )
    invoice.insert(ignore_permissions=True)
    frappe.enqueue("reckon_saas_platform.custom_services.deliver", invoice=invoice.name, queue="short", enqueue_after_commit=True)
    return {"invoice": invoice.name, "amount": invoices.money(total, sub.currency), "email": owner["email"]}


def deliver(invoice: str) -> None:
    """Background job: email the invoice, and text its link where SMS is set up."""
    from reckon_saas_platform import invoices

    doc = frappe.get_doc(INVOICE, invoice)
    invoices.send_email(doc)
    invoices.send_sms_link(doc)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def report_service_payment(invoice: str, reference: str, provider: str | None = None) -> dict:
    """The customer enters the reference of their payment for a service, for the vendor to check."""
    from reckon_saas_platform.saas import resolve_tenant

    tenant = resolve_tenant()
    reference = reference.strip() if isinstance(reference, str) else ""
    row = (
        frappe.db.get_value(INVOICE, invoice, ["name", "company", "invoice_type", "status", "currency"], as_dict=True)
        if isinstance(invoice, str) and invoice
        else None
    )
    if not row or row.company != tenant.company or not is_custom(row):
        frappe.throw(_("Invoice not found."), frappe.PermissionError)
    if row.status != "Unpaid":
        frappe.throw(_("This invoice is not waiting for a payment."))
    if not reference or len(reference) > MAX_REFERENCE:
        frappe.throw(_("Please enter the payment transaction reference."))
    if provider not in providers_for(row.currency):
        frappe.throw(_("Please select a payment method."))
    frappe.db.set_value(INVOICE, row.name, {"reported_provider": provider, "reported_reference": reference, "reported_on": nowdate()})
    return {"ok": True, "message": _("Thank you. We will check your payment and send you a receipt.")}


@frappe.whitelist(methods=["POST"])
def mark_service_paid(name: str) -> dict:
    """Vendor button, after checking the money arrived: settle the invoice and email the receipt."""
    from reckon_saas_platform import invoices

    invoices._require_vendor()
    doc = frappe.get_doc(INVOICE, name, for_update=True)
    if not is_custom(doc):
        frappe.throw(_("Plan invoices are settled by verifying their payment."))
    if doc.status == "Cancelled":
        frappe.throw(_("This invoice is cancelled."))
    if doc.status != "Paid":
        doc.status = "Paid"
        doc.paid_on = nowdate()
        doc.save(ignore_permissions=True)
        frappe.enqueue("reckon_saas_platform.invoices.send_receipt", invoice=doc.name, queue="short", enqueue_after_commit=True)
    return {"status": doc.status}

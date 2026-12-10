"""Point of Sale as a checkbox on a ReckonBooks plan, not a plan of its own.

A plan with "Subscribers Can Add POS" shows a checkbox on the subscription page. Ticking it puts the ``pos`` module on the
subscription (``covered_modules``) and adds the plan's add-on price to the subscription price, so the next invoice carries
it. Unticking reverses both. The ``pos`` module itself is only an entitlement: it has no plan to buy.
"""

from __future__ import annotations

import frappe
from frappe import _

MODULE = "pos"
CLOSED = ("Expired", "Cancelled")


def addon_price(plan, cycle: str | None) -> float:
    """The add-on price for a billing cycle: its own yearly price, else the monthly price times the months charged."""
    monthly = float(plan.get("pos_addon_price") or 0)
    if (cycle or "Monthly") != "Yearly":
        return monthly
    yearly = float(plan.get("pos_addon_yearly_price") or 0)
    return yearly or monthly * (int(plan.get("yearly_months_charged") or 0) or 12)


def offered(plan) -> bool:
    return bool(plan and plan.get("allow_pos_addon") and float(plan.get("pos_addon_price") or 0) > 0)


def covered_with(text: str | None, on: bool) -> str | None:
    """``covered_modules`` text with ``pos`` added or taken out, one key per line."""
    keys = [k for k in str(text or "").split() if k and k != MODULE]
    if on:
        keys.append(MODULE)
    return "\n".join(keys) or None


def offer_for(subscription) -> dict | None:
    """What the subscription page shows for the checkbox, or None when this subscription's plan does not offer POS."""
    from reckon_saas_platform.plan_billing import PLAN_FIELDS

    if not subscription.get("plan"):
        return None
    plan = frappe.db.get_value("SaaS Plan", subscription.get("plan"), [*PLAN_FIELDS, "allow_pos_addon", "pos_addon_price", "pos_addon_yearly_price"], as_dict=True)
    if not offered(plan):
        return None
    price = addon_price(plan, subscription.get("billing_cycle"))
    return {"on": bool(subscription.get("pos_addon")), "price": price, "currency": plan.currency, "cycle": subscription.get("billing_cycle") or "Monthly"}


@frappe.whitelist(methods=["POST"])
def set_pos_addon(subscription: str, enabled=1):
    """A company admin ticks or unticks POS on their subscription."""
    from reckon_saas_platform.desk_apps import is_company_admin
    from reckon_saas_platform.plan_billing import plan_variant
    from reckon_saas_platform.saas import resolve_tenant

    tenant = resolve_tenant()
    if not is_company_admin():
        frappe.throw(_("Only a company admin can change the subscription."), frappe.PermissionError)
    row = frappe.db.get_value("SaaS Subscription", subscription, ["name", "company", "status", "plan", "billing_cycle", "price", "covered_modules", "pos_addon", "paddle_subscription_id"], as_dict=True) if subscription else None
    if not row or row.company != tenant.company:
        frappe.throw(_("Subscription not found."), frappe.PermissionError)
    if row.status in CLOSED:
        frappe.throw(_("This subscription is closed. Please contact support."))
    on = str(enabled).lower() not in ("0", "false", "", "none")
    if bool(row.pos_addon) == on:
        return {"ok": True, "pos_addon": on, "price": row.price}
    if row.paddle_subscription_id:
        frappe.throw(_("This subscription is billed to a card. Contact support to add Point of Sale."))
    plan = frappe.db.get_value("SaaS Plan", row.plan, ["allow_pos_addon", "pos_addon_price", "pos_addon_yearly_price", "yearly_months_charged"], as_dict=True)
    if on and not offered(plan):
        frappe.throw(_("This plan does not offer Point of Sale."))
    extra = addon_price(plan, row.billing_cycle)
    base = float(plan_variant(row.plan, row.billing_cycle).price or 0)
    frappe.db.set_value(
        "SaaS Subscription",
        row.name,
        {"pos_addon": 1 if on else 0, "covered_modules": covered_with(row.covered_modules, on), "price": base + extra if on else base},
    )
    frappe.clear_cache()
    return {"ok": True, "pos_addon": on, "price": base + extra if on else base}

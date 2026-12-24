from __future__ import annotations

import re

import frappe

from reckon_saas_platform import invoices, paddle, payoneer
from reckon_saas_platform.constants import VENDOR_COMPANY
from reckon_saas_platform.saas import (
    PAYMENT_PROVIDERS,
    get_addable_modules,
    get_subscription_summary,
)
from reckon_saas_platform.tenant_security import TenantResolutionError

BILLING_LABELS = {
    "trial": "Free trial",
    "active": "Active",
    "grace": "Payment due",
    "blocked": "Locked",
}


def get_context(context):
    # Payment links Paddle makes (?_ptxn=...) land here; whoever pays may not have a login, so they get their own page.
    transaction = str(frappe.form_dict.get("_ptxn") or "")
    if re.fullmatch(r"txn_[a-z0-9]{10,40}", transaction):
        frappe.local.flags.redirect_location = f"/reckonerp-pay?_ptxn={transaction}"
        raise frappe.Redirect

    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/login"
        raise frappe.Redirect

    context.no_cache = 1
    context.title = "Subscription and Payment"
    context.account_tab = "subscription"
    _account_context(context)
    context.company_info = VENDOR_COMPANY
    context.payment_providers = PAYMENT_PROVIDERS
    try:
        context.summary = frappe._dict(get_subscription_summary())
    except TenantResolutionError:
        context.summary = frappe._dict({"status": "Missing", "company": "", "modules": []})
    context.subscriptions = [subscription_card(row) for row in context.summary.get("modules") or []]
    company = context.summary.get("company") or ""
    context.invoices = []
    context.addable = []
    context.can_add_modules = False
    if company:
        context.invoices = _safely(lambda: invoices.invoices_for_company(company), [])
        context.addable = _safely(lambda: get_addable_modules(company), [])
        context.can_add_modules = _safely(lambda: _is_company_admin(company), False)
    by_subscription = {}
    context.services_due = [i for i in context.invoices if i.get("custom") and i["status"] == "Unpaid"]
    for invoice in context.invoices:
        if invoice.get("custom"):
            continue  # a one-time service, not this plan's bill
        by_subscription.setdefault(invoice["subscription"], invoice)
    for card in context.subscriptions:
        card["invoice"] = by_subscription.get(card["name"])
    context.paddle_environment = ""
    if company and context.can_add_modules:
        context.paddle_environment = _safely(lambda: _add_card_payment(context.subscriptions), "")
    context.pay_currencies = [dict(c) for c in paddle.PAY_CURRENCIES]
    currencies = {card["currency"] for card in context.subscriptions if card.get("currency")}
    context.pay_show = "bdt" if currencies == {"BDT"} else ("usd" if currencies and "BDT" not in currencies else "both")
    for card in context.subscriptions:
        plan = _safely(lambda card=card: payoneer.for_record(card), card)
        card["by_transfer"] = payoneer.pays_plan(plan)
        card["pay_providers"] = payoneer.plan_providers(plan)
    context.transfer_names = [card["module_name"] for card in context.subscriptions if card["by_transfer"]]
    context.other_ways = not context.subscriptions or any(not card["by_transfer"] for card in context.subscriptions)
    context.payoneer_text = payoneer.PLAN_TEXT
    context.payment_instructions = _safely(lambda: invoices._setting("invoice_payment_instructions"), "") or invoices.DEFAULT_INSTRUCTIONS
    context.product = " · ".join(card["module_name"] for card in context.subscriptions if card["module_name"])
    return context


def _safely(fn, default):
    """A problem in an optional section must not take the whole Subscription page down."""
    try:
        return fn()
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Subscription page section")
        return default


PADDLE_STATUS_LABELS = {
    "active": "Card payments on",
    "trialing": "Card payments on",
    "past_due": "Card payment failed; Paddle will retry",
    "paused": "Card payments paused",
    "canceled": "Card payments cancelled",
}


def _add_card_payment(cards: list[dict]) -> str:
    """Mark the cards a company admin can pay by card through Paddle.

    Returns the Paddle environment for Paddle.js, or "" when no card can be paid that way.
    """
    if not paddle.is_enabled():
        return ""
    offered = False
    for card in cards:
        details = frappe.db.get_value(
            "SaaS Subscription",
            card["name"],
            ["paddle_subscription_id", "paddle_customer_id", "paddle_status", "paddle_scheduled_change", "service_label", "service_amount"],
            as_dict=True,
        ) or {}
        from reckon_saas_platform.plan_billing import plan_variant

        plan = plan_variant(card["plan"], card.get("billing_cycle")) if card.get("plan") else None
        status = details.get("paddle_status") or ""
        card_live = bool(details.get("paddle_subscription_id")) and status in paddle.LIVE_PADDLE_STATUSES
        card["paddle"] = {
            "status_label": PADDLE_STATUS_LABELS.get(status, status) if details.get("paddle_subscription_id") else "",
            "scheduled_change": details.get("paddle_scheduled_change") or "",
            "can_manage": bool(details.get("paddle_customer_id")),
            # The card is being charged each cycle: there is nothing to report by hand.
            "live": card_live,
        }
        card["card_payment"] = bool(
            card.get("can_pay") and plan and not card_live and paddle.card_payment_available(plan)
        )
        if card["card_payment"] and details.get("service_amount") and not paddle._has_verified_payment(card["name"]):
            card["service_due"] = f"{details.get('service_label') or 'training'} ({invoices.money(details['service_amount'], card['currency'])})"
        offered = offered or card["card_payment"] or card["paddle"]["can_manage"]
    return paddle.environment() if offered else ""


def _is_company_admin(company: str) -> bool:
    return (
        frappe.db.get_value(
            "Tenant User Assignment", {"user": frappe.session.user, "company": company, "active": 1}, "role_profile"
        )
        == "Company Admin"
    )


def _pos_offer(row: dict):
    from reckon_saas_platform.pos_addon import offer_for

    return offer_for(row)


def subscription_card(row: dict) -> dict:
    """One module's subscription as the page shows it."""
    billing = row.get("billing") or {}
    state = billing.get("state") or "blocked"
    if state == "trial":
        detail = f"Trial ends on {billing.get('trial_end_date')}"
    elif state == "active":
        detail = f"Paid until {billing['paid_until']}" if billing.get("paid_until") else "Active"
    elif state == "grace":
        detail = f"Pay by {billing.get('grace_end')} to keep access"
    elif billing.get("dues") and row.get("status") != "Pending":
        detail = "Payment overdue. Pay to unlock your workspace."
    else:
        detail = "Your workspace opens when your payment is verified."
    payment = row.get("payment") or {}
    return {
        "name": row.get("name"),
        "module": row.get("saas_module") or "",
        "module_name": row.get("module_name") or row.get("saas_module") or "",
        "plan": row.get("plan") or "",
        "status": row.get("status") or "",
        "price": row.get("price"),
        "currency": row.get("currency") or "",
        "billing_cycle": row.get("billing_cycle") or "Monthly",
        "state": state,
        "state_label": BILLING_LABELS.get(state, state),
        "detail": detail,
        "dues": bool(billing.get("dues")),
        "access": bool(billing.get("access")),
        "landing_route": row.get("landing_route") or "",
        "payment": payment,
        "payment_pending": payment.get("status") == "Pending Verification",
        # Paying is open in a trial, with dues, or before the first payment.
        "can_pay": row.get("status") not in {"Suspended", "Cancelled"},
        # Filled in by _add_card_payment for company admins when Paddle is set up.
        "card_payment": False,
        "paddle": {},
        "pos": _pos_offer(row),
    }


def _account_context(context) -> None:
    """What the shared account header needs: whether to show Team, and where Open app goes."""
    from reckon_saas_platform.desk_apps import is_company_admin
    context.is_company_admin = _safely(is_company_admin, False)
    context.app_home = _safely(_app_home, "/desk")


def _app_home() -> str:
    from reckon_saas_platform.marketing import landing_for_user

    route = landing_for_user(frappe.session.user) or ""
    return route if route.startswith("/") else "/" + route if route else "/desk"

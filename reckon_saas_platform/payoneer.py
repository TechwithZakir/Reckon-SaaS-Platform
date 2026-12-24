"""Dollar plans that are not paid by card: by a Payoneer payment request or a wire transfer.

That is every plan Paddle does not sell (card_sales.not_by_card), and all dollar plans while card payment is switched off.
The vendor sends the Payoneer request, or the bank details, by hand; the site is not connected to Payoneer. At signup the
customer gives the email to send it to. On the Subscription page they enter the reference of what they paid. Either way
the payment waits for the vendor to verify it.
"""

from __future__ import annotations

NAME = "Payoneer"
WIRE = "Wire Transfer"
WAYS = (NAME, WIRE)
SIGNUP_TEXT = (
    "Choose Payoneer or wire transfer, and enter the email address to send the payment request or our bank details to. "
    "Your workspace opens once we have received the payment."
)
PLAN_TEXT = (
    "We will email you a Payoneer payment request, or our bank details if you prefer a wire transfer. Pay it, then open your "
    "Subscription page and enter the payment reference. We unlock your workspace once we have received the payment."
)


def pays_plan(plan) -> bool:
    """True for a plan priced outside Taka that is not, or not at the moment, paid by card. Needs its currency and modules."""
    from reckon_saas_platform import paddle
    from reckon_saas_platform.card_sales import not_by_card

    currency = (plan or {}).get("currency")
    return bool(currency) and currency != "BDT" and (not_by_card(plan) or not paddle.is_enabled())


def for_record(record) -> dict:
    """The plan facts :func:`pays_plan` needs, for an invoice or a subscription card (which name their plan)."""
    import frappe

    if (record.get("currency") or "BDT") == "BDT":
        return {"currency": record.get("currency")}  # Taka plans are never affected
    modules = frappe.db.get_value("SaaS Plan", record.get("plan"), ["saas_module", "covered_modules"], as_dict=True) if record.get("plan") else None
    modules = modules or {}
    return {
        "currency": record.get("currency"),
        "saas_module": modules.get("saas_module") or record.get("saas_module") or record.get("module"),
        "covered_modules": modules.get("covered_modules"),
    }


def plan_providers(plan) -> list[str]:
    from reckon_saas_platform.saas import PAYMENT_PROVIDERS

    return [*WAYS, "Other"] if pays_plan(plan) else list(PAYMENT_PROVIDERS)


def plan_instructions(plan) -> str:
    from reckon_saas_platform import invoices

    if pays_plan(plan):
        return PLAN_TEXT
    return invoices._setting("invoice_payment_instructions") or invoices.DEFAULT_INSTRUCTIONS

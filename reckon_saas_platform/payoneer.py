"""How a dollar plan is paid while card payment (Paddle) is switched off: by a Payoneer payment request.

The vendor sends the request by hand from their Payoneer account; the site is not connected to Payoneer. At signup the
customer gives the email to send it to. On the Subscription page they enter the reference of what they paid. Either way
the payment waits for the vendor to verify it. With card payment on, dollar plans are paid by card and none of this shows.
"""

from __future__ import annotations

NAME = "Payoneer"
SIGNUP_TEXT = (
    "We will email you a Payoneer payment request for this amount. Enter the email address to send it to. "
    "Your workspace opens once we have received the payment."
)
PLAN_TEXT = (
    "We will email you a Payoneer payment request. Pay it, then open your Subscription page and enter the payment reference. "
    "We unlock your workspace once we have received the payment."
)


def pays_plan(currency: str | None) -> bool:
    """True for a plan priced outside Taka while cards are off."""
    from reckon_saas_platform import paddle

    return bool(currency) and currency != "BDT" and not paddle.is_enabled()


def plan_providers(currency: str | None) -> list[str]:
    from reckon_saas_platform.saas import PAYMENT_PROVIDERS

    return [NAME, "Bank Transfer", "Other"] if pays_plan(currency) else list(PAYMENT_PROVIDERS)


def plan_instructions(currency: str | None) -> str:
    from reckon_saas_platform import invoices

    if pays_plan(currency):
        return PLAN_TEXT
    return invoices._setting("invoice_payment_instructions") or invoices.DEFAULT_INSTRUCTIONS

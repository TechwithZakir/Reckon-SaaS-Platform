"""What is sold by card, in code and as the pricing pages, terms and payment policy state it.

Card payments go through Paddle. Its policy rules out automated social media marketing, SMS and message-app marketing
and human services, so the modules below, and any plan that includes one, are paid by Payoneer or wire transfer instead
(payoneer.py). Training packages go with Taka plans only (services.amount_in); other services are invoiced separately.
"""

from __future__ import annotations

NOT_BY_CARD = frozenset({"sales_agent", "commerce_agent"})

NOTE = (
    "Plans priced in US dollars are software subscriptions, paid by card through Paddle, except Sales AI Agent, which is paid by Payoneer or wire transfer. "
    "Implementation, training and custom development are optional: we quote and invoice them separately, and outside Bangladesh they are paid by Payoneer or wire transfer, not by card."
)
SERVICES_NOTE = "These services are optional: your plan works without them. We quote and invoice them separately. Outside Bangladesh they are paid by Payoneer or wire transfer, not by card."


def not_by_card(plan) -> bool:
    """True for a plan outside Taka whose module, or a module it includes, is never sold through Paddle."""
    if not plan or (plan.get("currency") or "").upper() in ("", "BDT"):
        return False
    covered = str(plan.get("covered_modules") or "").replace(",", " ").split()
    return not NOT_BY_CARD.isdisjoint({plan.get("saas_module") or "", *covered})

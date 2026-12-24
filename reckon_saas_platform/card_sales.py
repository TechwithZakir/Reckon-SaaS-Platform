"""What may be sold by card.

Card payments go through Paddle, which sells software subscriptions only. Its rules leave out AI that creates
content and human services, so the modules below, and any plan that includes one, are not sold in a card currency.
Their dollar price is still shown, with "Contact us" in place of signup. Taka plans are not affected.
"""

from __future__ import annotations

NOT_BY_CARD = frozenset({"sales_agent", "commerce_agent"})

NOTE = (
    "Card payment is for software subscriptions only: ReckonBooks, Distribution, Reckon CRM, Reckon HRMS, and ReckonERP Basic and Standard. "
    "Sales AI Agent, Commerce Agent, ReckonERP Enterprise, and implementation, training and custom development are not sold by card. Contact us for a quote."
)
SERVICES_NOTE = "These services are optional. We quote and invoice them separately, and they are not sold by card."


def quote_only(plan) -> bool:
    """True for a plan priced in a card currency whose module, or a module it includes, is not sold by card."""
    currency = (plan.get("currency") or "").upper()
    if currency in ("", "BDT"):
        return False
    covered = str(plan.get("covered_modules") or "").split()
    return not NOT_BY_CARD.isdisjoint({plan.get("saas_module") or "", *covered})

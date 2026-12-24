"""ReckonERP plans outside Taka are sold by card through Paddle, which does not sell Sales AI Agent (card_sales.py).

It comes out of those plans; customers take it as its own subscription. Taka plans and existing subscriptions are untouched.
"""

import frappe

from reckon_saas_platform.card_sales import NOT_BY_CARD
from reckon_saas_platform.patches.reckonerp_module_description import execute as refresh_description

AGENT_ROW = "Reckon Sales AI Agent"


def execute():
    for plan in frappe.get_all("SaaS Plan", filters={"saas_module": "reckonerp", "currency": ["!=", "BDT"]}, fields=["name", "covered_modules"]):
        listed = (plan.covered_modules or "").replace(",", "\n").split()
        kept = [key for key in listed if key not in NOT_BY_CARD]
        if kept != listed:
            frappe.db.set_value("SaaS Plan", plan.name, "covered_modules", "\n".join(kept))
        frappe.db.sql(
            "update `tabSaaS Plan Feature` set included = 0, value = '' where parent = %s and feature = %s",
            (plan.name, AGENT_ROW),
        )
    refresh_description()
    frappe.clear_cache()

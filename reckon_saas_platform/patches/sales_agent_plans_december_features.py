"""Sales Agent plans: add what the agents gained in December 2026, after the lines already describing the agents."""

import frappe

ROWS = (
    "Media Autopilot: daily picture posts from your topics",
    "Your logo on pictures and videos",
    "Coverage map and lead source results",
    "Meetings with calendar links",
)
AFTER = "help center in english and bangla"


def execute():
    for plan in frappe.get_all("SaaS Plan", filters={"saas_module": "sales_agent"}, pluck="name"):
        rows = frappe.get_all(
            "SaaS Plan Feature",
            filters={"parent": plan, "parenttype": "SaaS Plan", "parentfield": "comparison_features"},
            fields=["name", "feature"],
            order_by="idx asc",
        )
        if not rows:
            continue  # a plan without comparison lines shows its feature list instead
        names = [(r.feature or "").strip().casefold() for r in rows]
        missing = [text for text in ROWS if text.casefold() not in names]
        if not missing:
            continue
        at = names.index(AFTER) + 1 if AFTER in names else len(rows)
        for idx, row in enumerate(rows[at:], start=at + len(missing) + 1):
            frappe.db.set_value("SaaS Plan Feature", row.name, "idx", idx, update_modified=False)
        for idx, text in enumerate(missing, start=at + 1):
            frappe.get_doc({
                "doctype": "SaaS Plan Feature", "parent": plan, "parenttype": "SaaS Plan",
                "parentfield": "comparison_features", "idx": idx, "feature": text, "included": 1, "value": "",
            }).insert(ignore_permissions=True)
    frappe.clear_cache()

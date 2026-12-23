"""Sales Agent plans: list the five agents, and include the Commerce Agent module so every plan gives what it lists.

The Commerce Agent is a module of its own, so without it in Also Includes Modules a customer could not open its pages.
"""

import frappe

from reckon_saas_platform.module_content import MODULE_DETAILS

COMMERCE = "commerce_agent"
# Rows that described only the first agent; the five agent rows replace them.
RETIRED = {
    "lead discovery campaigns",
    "website research with evidence",
    "rule-based lead scoring",
    "crm sync",
    "email sequences with approval",
    "ai research and drafting",
    "messaging channels",
}
EXTRA_ROWS = (
    "Automatic posting to Facebook Page and LinkedIn",
    "Follow-up series with opt-outs and daily limits",
    "Help Center in English and Bangla",
)


def agent_rows(with_commerce: bool) -> list[str]:
    rows = MODULE_DETAILS["sales_agent"]["inclusions"]
    return [*(r for r in rows if with_commerce or not r.startswith("Commerce Agent")), *EXTRA_ROWS]


def with_module(text: str | None, key: str) -> str:
    keys = [m.strip() for m in (text or "").replace(",", "\n").splitlines() if m.strip()]
    return "\n".join(keys if key in keys else [*keys, key])


def execute():
    has_commerce = bool(frappe.db.get_value("SaaS Module", COMMERCE, "enabled"))
    new_rows = agent_rows(has_commerce)
    for plan in frappe.get_all("SaaS Plan", filters={"saas_module": "sales_agent"}, fields=["name", "covered_modules"]):
        if has_commerce:
            covered = with_module(plan.covered_modules, COMMERCE)
            if covered != (plan.covered_modules or ""):
                frappe.db.set_value("SaaS Plan", plan.name, "covered_modules", covered)
        rows = frappe.get_all(
            "SaaS Plan Feature",
            filters={"parent": plan.name, "parenttype": "SaaS Plan", "parentfield": "comparison_features"},
            fields=["name", "feature"],
            order_by="idx asc",
        )
        present = {(r.feature or "").strip().casefold() for r in rows}
        kept = [r for r in rows if (r.feature or "").strip().casefold() not in RETIRED]
        missing = [text for text in new_rows if text.casefold() not in present]
        for row in rows:
            if row not in kept:
                frappe.db.delete("SaaS Plan Feature", {"name": row.name})
        for idx, row in enumerate(kept, start=len(missing) + 1):
            frappe.db.set_value("SaaS Plan Feature", row.name, "idx", idx, update_modified=False)
        for idx, text in enumerate(missing, start=1):
            frappe.get_doc({
                "doctype": "SaaS Plan Feature", "parent": plan.name, "parenttype": "SaaS Plan",
                "parentfield": "comparison_features", "idx": idx, "feature": text, "included": 1, "value": "",
            }).insert(ignore_permissions=True)
    frappe.clear_cache()

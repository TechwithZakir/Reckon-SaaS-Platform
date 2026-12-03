"""Add the Company field to the User form and place the logins that name a company but have no assignment.

Logins with module roles and no company yet are left alone: a person sets their Company on the User form.
"""

import frappe

from reckon_saas_platform.user_assignment import (
    COMPANY_FIELD,
    ensure_assignment,
    ensure_company_field,
)


def execute():
    if not frappe.db.exists("DocType", "Tenant User Assignment"):
        return
    ensure_company_field()
    for user in frappe.get_all("User", filters={"enabled": 1, COMPANY_FIELD: ["is", "set"]}, pluck="name"):
        try:
            ensure_assignment(user)
        except Exception:
            frappe.log_error(title=f"assign_logins_without_company: {user}")

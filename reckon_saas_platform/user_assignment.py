"""Place a login in its company from the Company field on the User form.

The Tenant User Assignment (TUA) is what puts a person inside one company. A login made on the plain User
form with module roles ticked by hand has none: Frappe lets it read, but every create, edit and delete is
refused ("You need the 'create' permission"), because the platform sees no company for it.

So the User form has a Company field. Saving a User with a Company and no assignment creates the
assignment, with the module access its roles already say, and only for modules that company holds. It
never widens a role and never moves a login that already has an assignment. A company admin may only
place people in their own company; platform staff may place anyone.
"""

from __future__ import annotations

import frappe

COMPANY_FIELD = "reckon_company"
# A role named "<module prefix> <kind>" is that module's base role. Employee is the self-service level.
BASE_KINDS = ("Admin", "Manager", "User", "Employee")


def ensure_company_field() -> None:
    """Add the Company field to the User form (migrate)."""
    from frappe.custom.doctype.custom_field.custom_field import create_custom_field

    if not frappe.db.exists("Custom Field", {"dt": "User", "fieldname": COMPANY_FIELD}):
        create_custom_field("User", {
            "fieldname": COMPANY_FIELD, "label": "Company", "fieldtype": "Link", "options": "Company",
            "insert_after": "email", "in_standard_filter": 1,
            "description": "The company this person works in. Saving it gives them access to that company's modules.",
        })


def choice_for_role(module: dict, roles: set[str], choices: list[dict]) -> dict | None:
    """The team choice of a module that the roles a login already holds amount to, or None.

    A shared role a choice maps to (for example HR Manager) names that choice. Otherwise a base role of the
    module (Reckon CRM User) names the module's first choice, or its default self-service choice for Employee.
    """
    role_map = module.get("tenant_role_map") or {}
    for choice in choices:
        mapped = role_map.get(choice.get("module_role") or "")
        if mapped and mapped in roles:
            return choice
    prefix = module.get("tenant_role_prefix")
    kinds = [kind for kind in BASE_KINDS if f"{prefix} {kind}" in roles]
    if not kinds:
        return None
    if kinds == ["Employee"]:
        default = module.get("tenant_default_role")
        return next((c for c in choices if c.get("module_role") == default), None)
    return choices[0] if choices else None


def access_rows(modules: list[dict], roles: set[str], is_active, company: str, choices_of) -> list[dict]:
    """Module-access rows for the modules the roles name and the company really holds."""
    rows = []
    for module in modules:
        if not is_active(company, module["key"]):
            continue
        choice = choice_for_role(module, roles, choices_of(module))
        if choice:
            rows.append({"module": module["key"], "role_profile": choice["role_profile"], "module_role": choice["module_role"]})
    return rows


def may_place_in(company: str, caller_bypasses: bool, caller_admin_companies: list[str]) -> bool:
    """Platform staff place anyone; a company admin only their own company's people."""
    return bool(caller_bypasses or company in caller_admin_companies)


def _caller_may_place_in(company: str) -> bool:
    from reckon_saas_platform.tenant_security import user_can_bypass_tenant

    admin_of = frappe.get_all(
        "Tenant User Assignment",
        filters={"user": frappe.session.user, "active": 1, "role_profile": "Company Admin"}, pluck="company",
    )
    return may_place_in(company, user_can_bypass_tenant(frappe.session.user), admin_of)


def ensure_assignment(user: str, company: str | None = None) -> str | None:
    """Create the assignment for a login that names a company and has none. Returns its name, or None."""
    from reckon_saas_platform.saas import is_subscription_active
    from reckon_saas_platform.team import tenant_modules
    from reckon_saas_platform.team_catalog import choices_for
    from reckon_saas_platform.tenant_security import (
        TENANT_FORBIDDEN_ROLES,
        assert_user_limit_allows,
        has_active_tenant_assignment,
    )

    if not user or user in {"Guest", "Administrator"}:
        return None
    company = company or frappe.db.get_value("User", user, COMPANY_FIELD)
    if not company or not frappe.db.get_value("User", user, "enabled") or not frappe.db.exists("Company", company):
        return None
    if frappe.db.exists("Tenant User Assignment", {"user": user}):
        return None  # already placed, active or ended: never override what someone decided
    roles = set(frappe.get_roles(user))
    if roles & set(TENANT_FORBIDDEN_ROLES) or has_active_tenant_assignment(user):
        return None  # platform staff stay outside tenants
    rows = access_rows(tenant_modules(), roles, is_subscription_active, company, choices_for)
    if not rows:
        return None
    assert_user_limit_allows(company, user)
    doc = frappe.get_doc({
        "doctype": "Tenant User Assignment", "user": user, "company": company,
        "role_profile": "Company Manager", "active": 1, "is_default": 1,
        "module_role": rows[0]["module_role"] if len(rows) == 1 else "",
    })
    for row in rows:
        doc.append("module_access", row)
    doc.flags.ignore_permissions = True
    doc.insert()
    return doc.name


def user_saved(doc, method=None) -> None:
    """User on_update hook: a Company on the form places the login."""
    company = doc.get(COMPANY_FIELD)
    if company and not doc.is_new() and _caller_may_place_in(company):
        ensure_assignment(doc.name, company)

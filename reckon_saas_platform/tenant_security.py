from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from reckon_saas_platform.constants import TENANT_BYPASS_ROLES, TENANT_FORBIDDEN_ROLES


class TenantResolutionError(frappe.PermissionError):
    pass


class CrossCompanyAccessError(frappe.PermissionError):
    pass


@dataclass(frozen=True)
class TenantContext:
    user: str
    company: str


def user_can_bypass_tenant(user: str | None = None) -> bool:
    user = user or frappe.session.user
    if user == "Administrator":
        return True

    roles = set(frappe.get_roles(user))
    if not roles.intersection(TENANT_BYPASS_ROLES):
        return False
    # A tenant login never bypasses isolation, even if it was somehow granted a
    # platform role. Validation prevents that state; this is the backstop.
    return not has_active_tenant_assignment(user)


def has_active_tenant_assignment(user: str | None) -> bool:
    if not user or user in {"Guest", "Administrator"}:
        return False
    return bool(frappe.db.exists("Tenant User Assignment", {"user": user, "active": 1}))


def validate_user_tenant_roles(doc, method=None) -> None:
    """User ``validate`` hook: a tenant login cannot hold platform roles."""
    if doc.name in {"Guest", "Administrator"} or doc.is_new():
        return
    roles = {row.role for row in doc.get("roles") or []}
    forbidden = roles.intersection(TENANT_FORBIDDEN_ROLES)
    if forbidden and has_active_tenant_assignment(doc.name):
        frappe.throw(
            _("User {0} has an active tenant assignment and cannot hold {1}.").format(
                doc.name, ", ".join(sorted(forbidden))
            ),
            frappe.PermissionError,
        )


def assert_user_has_no_platform_roles(user: str) -> None:
    """Tenant User Assignment validation counterpart of :func:`validate_user_tenant_roles`."""
    if user == "Administrator":
        frappe.throw(_("Administrator cannot be assigned to a tenant."), frappe.PermissionError)
    forbidden = set(frappe.get_roles(user)).intersection(TENANT_FORBIDDEN_ROLES)
    if forbidden:
        frappe.throw(
            _("User {0} holds {1} and cannot be assigned to a tenant company.").format(
                user, ", ".join(sorted(forbidden))
            ),
            frappe.PermissionError,
        )


def get_tenant_role_violations() -> list[dict]:
    """Users with an active tenant assignment who also hold a platform role."""
    if not frappe.db.exists("DocType", "Tenant User Assignment"):
        return []
    assignments = frappe.get_all(
        "Tenant User Assignment",
        filters={"active": 1},
        fields=["name", "user", "company"],
        order_by="user asc",
    )
    users = sorted({row.user for row in assignments if row.user})
    if not users:
        return []
    held = frappe.get_all(
        "Has Role",
        filters={
            "parenttype": "User",
            "parent": ["in", users],
            "role": ["in", sorted(TENANT_FORBIDDEN_ROLES)],
        },
        fields=["parent", "role"],
    )
    roles_by_user: dict[str, set[str]] = {}
    for row in held:
        roles_by_user.setdefault(row.parent, set()).add(row.role)

    violations = []
    for row in assignments:
        if row.user in roles_by_user:
            violations.append(
                {
                    "user": row.user,
                    "company": row.company,
                    "assignment": row.name,
                    "roles": sorted(roles_by_user[row.user]),
                }
            )
    return violations


def audit_tenant_role_violations() -> list[dict]:
    """``after_migrate`` audit. Lists violations; it does not change any user."""
    violations = get_tenant_role_violations()
    if not violations:
        return violations
    lines = [
        f"{row['user']} ({row['company']}, {row['assignment']}): {', '.join(row['roles'])}"
        for row in violations
    ]
    message = (
        "Tenant users holding platform roles. Remove the role or deactivate the "
        "Tenant User Assignment:\n" + "\n".join(lines)
    )
    print(message)
    frappe.log_error(title="Tenant users hold platform roles", message=message)
    return violations


def get_user_companies(user: str | None = None, active_only: bool = True) -> list[str]:
    user = user or frappe.session.user
    filters: dict[str, object] = {"user": user}
    if active_only:
        filters["active"] = 1

    rows = frappe.get_all(
        "Tenant User Assignment",
        filters=filters,
        fields=["company", "valid_from", "valid_to"],
        order_by="is_default desc, creation asc",
    )

    today = getdate(nowdate())
    companies: list[str] = []
    for row in rows:
        if row.valid_from and getdate(row.valid_from) > today:
            continue
        if row.valid_to and getdate(row.valid_to) < today:
            continue
        if row.company not in companies:
            companies.append(row.company)

    return companies


def default_tenant_company() -> str | None:
    """The company a platform user falls back to: the site's default, or the only one there is.

    A platform user is never assigned to a tenant -- ``assert_user_has_no_platform_roles`` forbids
    it for Administrator outright -- so without this they have no company at all, and every page
    that resolves a tenant refuses them even though :func:`user_can_bypass_tenant` says they may
    look anywhere. That is what a fresh site met: the desk's own home pages answered 403.

    None where the site has no company yet, or has several and names no default; the caller then
    raises as before, because guessing between tenants would be worse than refusing.
    """
    default = frappe.defaults.get_global_default("company")
    if default and frappe.db.exists("Company", default):
        return default

    companies = frappe.get_all("Company", pluck="name", limit=2)
    return companies[0] if len(companies) == 1 else None


def resolve_tenant(user: str | None = None, company: str | None = None) -> TenantContext:
    user = user or frappe.session.user

    if user in {"Guest", None}:
        raise TenantResolutionError(_("Guest users do not have a tenant context."))

    companies = get_user_companies(user)

    if company:
        if company not in companies and not user_can_bypass_tenant(user):
            raise TenantResolutionError(_("User is not assigned to company {0}.").format(company))
        return TenantContext(user=user, company=company)

    if len(companies) == 1:
        return TenantContext(user=user, company=companies[0])

    if not companies:
        # A platform user cannot hold an assignment, so fall back to the default company rather
        # than refuse someone who is allowed to look anywhere.
        if user_can_bypass_tenant(user):
            fallback = default_tenant_company()
            if fallback:
                return TenantContext(user=user, company=fallback)
        raise TenantResolutionError(_("User has no active tenant company assignment."))

    raise TenantResolutionError(_("User has multiple tenant company assignments."))


def require_tenant(user: str | None = None, company: str | None = None) -> TenantContext:
    return resolve_tenant(user=user, company=company)


def assert_company_matches_tenant(company: str, user: str | None = None) -> None:
    tenant = require_tenant(user=user, company=company)
    if tenant.company != company:
        raise TenantResolutionError(_("Company does not match tenant context."))


def bind_doc_to_tenant(doc, user: str | None = None) -> None:
    user = user or frappe.session.user
    if user_can_bypass_tenant(user):
        return

    if not hasattr(doc, "company"):
        raise TenantResolutionError(_("Tenant-owned documents must have a Company field."))

    tenant = require_tenant(user=user, company=getattr(doc, "company", None) or None)
    if doc.is_new() and not getattr(doc, "company", None):
        doc.company = tenant.company

    if doc.company != tenant.company:
        raise CrossCompanyAccessError(_("Document company does not match tenant context."))


def validate_tenant_company_immutable(doc) -> None:
    if doc.is_new() or not hasattr(doc, "company"):
        return

    previous_company = frappe.db.get_value(doc.doctype, doc.name, "company")
    if previous_company and previous_company != doc.company:
        frappe.throw(_("Company cannot be changed after insert."))


def validate_tenant_owned_doc(doc, user: str | None = None) -> None:
    validate_tenant_company_immutable(doc)
    bind_doc_to_tenant(doc, user=user)


def get_tenant_owned_query(user: str | None = None, doctype: str | None = None) -> str:
    user = user or frappe.session.user
    if user_can_bypass_tenant(user):
        return ""

    doctype = doctype or "Tenant Security Test Record"
    try:
        tenant = require_tenant(user=user)
    except TenantResolutionError:
        # Fail closed: a user without one resolvable Company sees no rows, not an error.
        return "1=0"
    return f"`tab{doctype}`.`company` = {frappe.db.escape(tenant.company)}"


def has_tenant_owned_permission(doc, user: str | None = None, permission_type: str | None = None, ptype=None, **_ignored) -> bool:
    permission_type = permission_type or ptype  # Frappe passes the right as ptype
    user = user or frappe.session.user
    if user_can_bypass_tenant(user):
        return True

    if permission_type in {"create", "write", "delete", "submit", "cancel", "amend"}:
        return getattr(doc, "company", None) in get_user_companies(user)

    try:
        assert_company_matches_tenant(getattr(doc, "company", None), user=user)
    except TenantResolutionError:
        return False
    return True


def get_tenant_shared_query(user: str | None = None, doctype: str | None = None) -> str:
    """Own company's rows, plus the vendor's shared catalog rows (no Company) for reading.

    For reference masters such as Leave Type: the vendor seeds a common set every tenant may use, and a
    tenant's own additions belong to its company alone.
    """
    user = user or frappe.session.user
    if user_can_bypass_tenant(user):
        return ""
    doctype = doctype or "Tenant Security Test Record"
    try:
        tenant = require_tenant(user=user)
    except TenantResolutionError:
        return "1=0"
    table = f"`tab{doctype}`"
    return f"({table}.`company` = {frappe.db.escape(tenant.company)} or ifnull({table}.`company`, '') = '')"


def has_tenant_shared_permission(doc, user: str | None = None, permission_type: str | None = None, ptype=None, **_ignored) -> bool:
    permission_type = permission_type or ptype  # Frappe passes the right as ptype
    """Read: own rows and shared catalog rows. Change: own company's rows only; the catalog is read-only."""
    user = user or frappe.session.user
    if user_can_bypass_tenant(user):
        return True
    company = getattr(doc, "company", None)
    if permission_type == "create" and not company:
        return True  # a new row is stamped with the tenant's company before it is saved
    if permission_type in {"create", "write", "delete", "submit", "cancel", "amend"}:
        return bool(company) and company in get_user_companies(user)
    if not company:
        return True
    return has_tenant_owned_permission(doc, user=user, permission_type=permission_type)


def tenant_company_or_none(user: str | None = None) -> str | None:
    """The session user's Company, or ``None`` for vendor staff and users without exactly one."""
    user = user or frappe.session.user
    if user in {"Guest", "Administrator"} or user_can_bypass_tenant(user):
        return None
    companies = get_user_companies(user)
    return companies[0] if len(companies) == 1 else None


def get_tenant_doc(doctype: str, name: str, user: str | None = None):
    doc = frappe.get_doc(doctype, name)
    if not has_tenant_owned_permission(doc, user=user, permission_type="read"):
        raise CrossCompanyAccessError(_("Not permitted for tenant company."))
    return doc


def guard_api_company(company: str | None = None, user: str | None = None) -> TenantContext:
    return require_tenant(user=user, company=company)


def guarded_link_search(
    doctype: str,
    txt: str = "",
    searchfield: str = "name",
    user: str | None = None,
    fields: Iterable[str] | None = None,
) -> list[dict]:
    tenant = require_tenant(user=user)
    return frappe.get_all(
        doctype,
        filters={"company": tenant.company, searchfield: ["like", f"%{txt}%"]},
        fields=list(fields or ["name", "company"]),
    )


def guarded_export_rows(doctype: str, user: str | None = None) -> list[dict]:
    tenant = require_tenant(user=user)
    return frappe.get_all(doctype, filters={"company": tenant.company}, fields=["name", "company"])


def guarded_background_job_company(company: str, user: str | None = None) -> str:
    return guard_api_company(company=company, user=user).company


def assert_file_belongs_to_tenant(attached_to_doctype: str, attached_to_name: str, user: str | None = None) -> None:
    doc = get_tenant_doc(attached_to_doctype, attached_to_name, user=user)
    assert_company_matches_tenant(doc.company, user=user)


def get_tenant_user_assignment_query(user: str | None = None) -> str:
    user = user or frappe.session.user
    if user_can_bypass_tenant(user):
        return ""

    escaped_user = frappe.db.escape(user)
    return f"`tabTenant User Assignment`.`user` = {escaped_user}"


def has_tenant_user_assignment_permission(doc, user: str | None = None, permission_type: str | None = None, ptype=None, **_ignored) -> bool:
    permission_type = permission_type or ptype  # Frappe passes the right as ptype
    user = user or frappe.session.user
    if user_can_bypass_tenant(user):
        return True

    if permission_type in {"create", "write", "delete", "submit", "cancel", "amend"}:
        return False

    return getattr(doc, "user", None) == user


def _load_module_overrides() -> None:
    """Apply module overrides of CRM's company rules when those modules are installed.

    Reckon CRM replaces CRM's owner-only lead and deal rules for tenant users. Importing it here
    makes that override apply in every process that loads tenant rules, not only web requests.
    """
    try:
        import importlib

        if "reckon_crm" in frappe.get_installed_apps():
            importlib.import_module("reckon_crm")
    except Exception:  # no site, or the module is not installed: nothing to override
        return


_load_module_overrides()


LIVE_SUBSCRIPTION_STATUSES = ("Pending", "Trial", "Active", "Due", "Grace")


def company_user_limit(company: str) -> int | None:
    """The company's user limit from its live subscriptions' plans, or ``None`` when unlimited."""
    from reckon_saas_platform.entitlements import effective_user_limit

    plans = frappe.get_all(
        "SaaS Subscription",
        filters={"company": company, "status": ["in", LIVE_SUBSCRIPTION_STATUSES]},
        pluck="plan",
        ignore_permissions=True,
    )
    return effective_user_limit([frappe.db.get_value("SaaS Plan", plan, "max_users") for plan in plans if plan])


def assert_user_limit_allows(company: str | None, user: str | None) -> None:
    """Refuse to give a new person access when the company is already at its plan's user limit."""
    if not company or not user:
        return
    limit = company_user_limit(company)
    if not limit:
        return
    people = set(frappe.get_all("Tenant User Assignment", filters={"company": company, "active": 1}, pluck="user"))
    if user in people:
        return  # already counted
    if len(people) >= limit:
        frappe.throw(
            _("Your plan allows {0} users and all of them are in use. Remove a user or move to a larger plan to add more.").format(limit),
            title=_("User limit reached"),
        )

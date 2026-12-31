"""Keeps every report a tenant runs inside its own Company, at the point where the report's code or query runs.

Standard reports run raw queries for whatever Company their filters name. The request hook in
``desk_module_guard`` corrects the filters of a normal page request, but a report can also be started from
another API address, from a saved report's own filters or in the background, so the rule is enforced here too.
"""

from __future__ import annotations

import frappe

from reckon_saas_platform.tenant_security import get_user_companies, tenant_company_or_none


def own_company_filters(filters, user: str | None = None):
    """The filters with Company forced to the tenant's own. Vendor staff's filters are returned unchanged."""
    company = tenant_company_or_none(user)
    if not company:
        if len(get_user_companies(user)) > 1:
            return _one_of(filters, get_user_companies(user))
        return filters
    if filters and not isinstance(filters, dict):
        frappe.throw(frappe._("Report filters are not valid."), frappe.ValidationError)
    return {**(filters or {}), "company": company}


def _one_of(filters, companies: list[str]):
    """Someone with several companies picks one of them; any other Company is refused."""
    chosen = filters.get("company") if isinstance(filters, dict) else None
    if chosen not in companies:
        frappe.throw(frappe._("Choose one of your own companies for this report."), frappe.PermissionError)
    return filters


class TenantReportMixin:
    """Added to Frappe's Report (``extend_doctype_class``)."""

    def execute_script_report(self, filters):
        return super().execute_script_report(own_company_filters(filters))

    def execute_query_report(self, filters):
        return super().execute_query_report(own_company_filters(filters))

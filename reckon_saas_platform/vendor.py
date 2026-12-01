"""The vendor's own company: Reckon Technologies Ltd. holds every module, always.

The vendor's staff work in their own company like any tenant (scoped to it by a Tenant User
Assignment), but the company needs no subscription, seed job, plan or payment: every module the
platform registers, now or later, is open to it, without user or AI limits.

The name comes from ``reckon_vendor_company`` in site_config, else ``VENDOR_COMPANY["name"]``.
"""

from __future__ import annotations

import frappe

from reckon_saas_platform.constants import VENDOR_COMPANY


def vendor_company_name() -> str:
    return (frappe.conf.get("reckon_vendor_company") or VENDOR_COMPANY["name"] or "").strip()


def is_vendor_company(company: str | None) -> bool:
    return bool(company) and company == vendor_company_name()


def all_module_keys() -> set[str]:
    """Every module the platform registers (from the installed apps' ``reckon_saas_modules`` hooks)."""
    from reckon_saas_platform.module_registry import get_saas_modules

    return {module["key"] for module in get_saas_modules() if module.get("key")}

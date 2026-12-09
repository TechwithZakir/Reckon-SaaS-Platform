"""Which modules of a company a person was actually given.

A Tenant User Assignment may list module access rows (the Team page). No rows means every module of the
company at the person's one role, and a Company Admin always has every module. Everything that asks which
modules a person has (landing app, desk guard, other apps' role sync) goes through here, so a company that
holds every module, like the vendor's own, does not hand every module to every person.
"""

from __future__ import annotations

import frappe


def modules_given(user: str, company: str) -> set[str] | None:
    """The module keys the person was given in the company, or None for all of them."""
    assignment = frappe.db.get_value(
        "Tenant User Assignment", {"user": user, "company": company, "active": 1}, ["name", "role_profile"], as_dict=True
    )
    if not assignment or assignment.role_profile == "Company Admin":
        return None
    rows = frappe.get_all(
        "Tenant Module Access", filters={"parenttype": "Tenant User Assignment", "parent": assignment.name},
        pluck="module", parent_doctype="Tenant User Assignment", ignore_permissions=True,
    )
    return with_followers(set(rows), _follows_map()) if rows else None


def with_followers(given: set[str], follows: dict[str, str]) -> set[str]:
    """Add the add-on modules that follow a module the person was given (POS follows ReckonBooks).

    An add-on has no team-page tick of its own: whoever has the module it follows has it once the company holds it.
    """
    return given | {key for key, parent in follows.items() if parent in given}


def _follows_map() -> dict[str, str]:
    from reckon_saas_platform.module_registry import get_saas_modules

    return {m.get("key"): m.get("follows") for m in get_saas_modules() if m.get("key") and m.get("follows")}


def user_has_module(user: str, company: str, module_key: str) -> bool:
    given = modules_given(user, company)
    return given is None or module_key in given


def narrow(keys: list[str], given: set[str] | None) -> list[str]:
    return list(keys) if given is None else [key for key in keys if key in given]


def landing_module(given: list[str], registry_order: list[str], default_key: str | None) -> str | None:
    """The module a person lands in when the default module is not one of theirs, else None (use the default)."""
    if not given or default_key in given:
        return None
    return next((key for key in registry_order if key in given), None)

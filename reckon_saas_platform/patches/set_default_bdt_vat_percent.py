"""Taka subscriptions carry 5% VAT: store the default in Platform Settings, where an unset Percent would read as 0."""

import frappe


def execute():
    if not frappe.get_meta("SaaS Platform Settings").has_field("bdt_vat_percent"):
        return
    stored = frappe.db.sql(
        "select value from `tabSingles` where doctype = 'SaaS Platform Settings' and field = 'bdt_vat_percent'"
    )
    if not stored:
        frappe.db.set_single_value("SaaS Platform Settings", "bdt_vat_percent", 5)

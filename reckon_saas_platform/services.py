"""One-time implementation, training and support packages sold with a plan.

The list lives in Platform Settings ("Implementation and Training Options"), one line per package:
``label = taka amount``. Packages are sold on Taka plans only: dollar plans are paid by card, and Paddle does not sell
services (see card_sales). A dollar amount after ``|`` is still read, but only as a reference for quotes.
A signup picks one by its label and may skip it; the amount always comes from the list here, never from the browser.
The package is charged once, on the subscription's first invoice, and carries VAT on Taka plans like the plan does.
"""

from __future__ import annotations

DEFAULT_TEXT = """Training and support (5 days) = 10000 | 83
Training and support (10 days) = 20000 | 167
Training and support (30 days) = 50000 | 417
Training and support (60 days) = 100000 | 833"""
CURRENCY = "BDT"


def _number(text: str) -> float | None:
    try:
        value = float(text.replace(",", "").strip())
    except ValueError:
        return None
    return value if value > 0 else None


def parse(text: str | None) -> list[dict]:
    """``[{"label", "amount" (BDT), "usd" (or None)}]`` from the lines; lines that are not valid are skipped."""
    options: list[dict] = []
    for line in str(text or "").splitlines():
        label, sep, amounts = line.rpartition("=")
        label = label.strip()
        taka, _bar, dollars = amounts.partition("|")
        value = _number(taka)
        if sep and label and value:
            options.append({"label": label, "amount": value, "usd": _number(dollars) if dollars.strip() else None})
    return options


def configured_text() -> str:
    import frappe

    try:
        value = frappe.db.get_single_value("SaaS Platform Settings", "service_packages")
    except Exception:
        value = None
    return value if value not in (None, "") else DEFAULT_TEXT


def options() -> list[dict]:
    return parse(configured_text())


def amount_in(option: dict, currency: str | None) -> float:
    """What the package costs in a plan currency, or 0 when it is not offered in that currency (Taka plans only)."""
    if (currency or "") == CURRENCY:
        return float(option.get("amount") or 0)
    return 0.0


def find(label: str | None, currency: str | None = None) -> dict | None:
    wanted = str(label or "").strip()
    found = next((o for o in options() if o["label"] == wanted), None) if wanted else None
    return found if found and (currency is None or amount_in(found, currency)) else None

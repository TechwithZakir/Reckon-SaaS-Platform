"""One-time implementation, training and support packages sold with a Taka plan.

The list lives in Platform Settings ("Implementation and Training Options"), one ``label = amount`` per line, so it can be
changed without a release. A signup picks one by its label; the amount always comes from the list here, never from the
browser. The package is charged once, on the subscription's first invoice, and carries VAT like the plan does.
"""

from __future__ import annotations

DEFAULT_TEXT = """Training and support (5 days) = 10000
Training and support (10 days) = 20000
Training and support (30 days) = 50000
Training and support (60 days) = 100000"""
CURRENCY = "BDT"


def parse(text: str | None) -> list[dict]:
    """``[{"label", "amount"}]`` from ``label = amount`` lines; lines that are not valid are skipped."""
    options: list[dict] = []
    for line in str(text or "").splitlines():
        label, sep, amount = line.rpartition("=")
        label = label.strip()
        try:
            value = float(amount.replace(",", "").strip())
        except ValueError:
            continue
        if sep and label and value > 0:
            options.append({"label": label, "amount": value})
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


def find(label: str | None) -> dict | None:
    wanted = str(label or "").strip()
    return next((o for o in options() if o["label"] == wanted), None) if wanted else None

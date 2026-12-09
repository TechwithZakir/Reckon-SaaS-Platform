"""VAT on Taka subscriptions.

Every BDT plan price is listed without VAT; VAT is added on top at the Platform Settings rate (5% unless changed),
on the invoice and on the payment that is due. Other currencies are charged through Paddle, which adds tax itself.
"""

from __future__ import annotations

DEFAULT_RATE = 5.0
VAT_CURRENCIES = frozenset({"BDT"})


def vat_rate(currency: str | None, configured: float | int | str | None = None) -> float:
    """The VAT percent for a currency: the configured rate for Taka, none for anything else."""
    if (currency or "").upper() not in VAT_CURRENCIES:
        return 0.0
    try:
        rate = float(configured) if configured not in (None, "") else DEFAULT_RATE
    except (TypeError, ValueError):
        rate = DEFAULT_RATE
    return max(rate, 0.0)


def with_vat(net: float, currency: str | None, configured: float | int | str | None = None) -> tuple[float, float, float]:
    """``(net, vat, total)`` for an amount before VAT, rounded to the paisa."""
    net = round(float(net or 0), 2)
    rate = vat_rate(currency, configured)
    vat = round(net * rate / 100, 2)
    return net, vat, round(net + vat, 2)


def configured_rate() -> float | None:
    """The rate set in Platform Settings (``None`` when unset, so the default applies)."""
    import frappe

    try:
        value = frappe.db.get_single_value("SaaS Platform Settings", "bdt_vat_percent")
        return float(value) if value not in (None, "") else None
    except Exception:  # no such field yet (before migrate), or no database
        return None


def vat_text(currency: str | None) -> str:
    """"5% VAT" for a currency that carries it, else an empty string."""
    rate = vat_rate(currency, configured_rate())
    return f"{rate:g}% VAT" if rate else ""

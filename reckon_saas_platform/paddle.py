"""Card payments and auto-renewal through Paddle Billing.

Paddle is offered only for plans priced in a currency Paddle supports (USD and
others; never BDT). Those plans keep the manual bKash / bank flow as well.

* ``sync_plan`` (vendor) creates the module's Paddle product and the plan's price.
* ``create_checkout`` (tenant admin) hands Paddle.js what it needs to open checkout.
* ``webhook`` (Paddle) verifies the signature, stores the event once and queues it.
* ``retry_events`` (hourly) runs events again that failed or were never picked up.
* ``process_event`` applies it: a completed transaction is a verified SaaS Payment
  whose period ends where Paddle's billing period ends; subscription events keep
  the Paddle id, status and scheduled change on the SaaS Subscription; a full refund or
  chargeback marks the payment refunded and ends the access it bought.

The Paddle SDK (``paddle-python-sdk``) is imported only where it is used, so the
rest of the app keeps working on a bench where it is not installed yet.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, add_to_date, cint, getdate, now_datetime, nowdate

from reckon_saas_platform.card_sales import not_by_card
from reckon_saas_platform.constants import HARD_BLOCKED_STATUSES

EVENT_DOCTYPE = "Paddle Webhook Event"
PROVIDER = "Paddle"
SIGNATURE_HEADER = "Paddle-Signature"
# Currencies Paddle Billing charges in (paddle_billing.Entities.Shared.CurrencyCode).
SUPPORTED_CURRENCIES = frozenset(
    "USD EUR GBP JPY AUD CAD CHF HKD SGD SEK ARS BRL CLP CNY COP CZK DKK HUF ILS INR "
    "KRW MXN NOK NZD PEN PLN RUB THB TRY TWD UAH VND ZAR".split()
)
# Paddle amounts are in the lowest unit, except these, which have no minor unit in Paddle.
ZERO_DECIMAL_CURRENCIES = frozenset({"JPY", "KRW", "CLP"})
CYCLE_TO_PADDLE = {"Monthly": ("month", 1), "Quarterly": ("month", 3), "Yearly": ("year", 1)}
# Paddle subscription statuses that mean the card is still being charged.
LIVE_PADDLE_STATUSES = frozenset({"active", "trialing", "past_due"})
HANDLED_EVENTS = frozenset(
    {
        "transaction.completed",
        "subscription.created",
        "subscription.updated",
        "subscription.activated",
        "subscription.past_due",
        "subscription.paused",
        "subscription.resumed",
        "subscription.canceled",
        "adjustment.created",
        "adjustment.updated",
    }
)
# Marks a checkout line that is not the plan itself (custom_data of its price): "pos" or "service".
EXTRA_KEY = "saas_extra"
# A failed event is tried again by the hourly job this many times in all; after that the vendor reviews it.
MAX_EVENT_ATTEMPTS = 5


# Paddle chooses the currency from the buyer's country. A buyer who wants another currency picks one here, and
# checkout opens for that country (they can still change the country there; tax follows the country entered).
PAY_CURRENCIES = (
    {"code": "", "name": "Automatic (your location)", "country": ""},
    {"code": "USD", "name": "US dollar", "country": "US"},
    {"code": "EUR", "name": "Euro", "country": "DE"},
    {"code": "GBP", "name": "Pound sterling", "country": "GB"},
    {"code": "AUD", "name": "Australian dollar", "country": "AU"},
    {"code": "CAD", "name": "Canadian dollar", "country": "CA"},
    {"code": "SGD", "name": "Singapore dollar", "country": "SG"},
    {"code": "INR", "name": "Indian rupee", "country": "IN"},
    {"code": "JPY", "name": "Japanese yen", "country": "JP"},
    {"code": "CHF", "name": "Swiss franc", "country": "CH"},
    {"code": "NZD", "name": "New Zealand dollar", "country": "NZ"},
    {"code": "SEK", "name": "Swedish krona", "country": "SE"},
    {"code": "ZAR", "name": "South African rand", "country": "ZA"},
)


class PaddleNotConfigured(frappe.ValidationError):
    pass


class PaddleEventError(Exception):
    """An event that is genuine but cannot be applied; the vendor reviews it."""


# Settings


def _settings():
    from reckon_saas_platform.saas import get_signup_settings

    return get_signup_settings()


def _password(settings, fieldname: str) -> str:
    try:
        return settings.get_password(fieldname, raise_exception=False) or ""
    except Exception:
        return ""


def credential_name(field: str, env: str | None = None) -> str:
    """The settings field holding a Paddle credential for an environment: ``paddle_api_key`` is the Sandbox one,
    ``paddle_live_api_key`` the Production one. Both sets stay saved, so switching environment never retypes a key."""
    return field.replace("paddle_", "paddle_live_", 1) if (env or environment()) == "production" else field


def environment() -> str:
    """``sandbox`` or ``production``; anything unset counts as sandbox."""
    value = (_settings().get("paddle_environment") or "Sandbox").strip().lower()
    return "production" if value == "production" else "sandbox"


def is_enabled() -> bool:
    settings = _settings()
    return bool(cint(settings.get("paddle_enabled"))) and bool(_password(settings, credential_name("paddle_api_key")))


def supports_currency(currency: str | None) -> bool:
    return (currency or "").upper() in SUPPORTED_CURRENCIES


def to_lowest_unit(amount, currency: str) -> str:
    """A plan price as Paddle's amount string: ``25`` USD is ``"2500"``, ``1200`` JPY is ``"1200"``."""
    value = Decimal(str(amount or 0))
    if currency.upper() not in ZERO_DECIMAL_CURRENCIES:
        value *= 100
    value = value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    if value <= 0:
        frappe.throw(_("The plan price must be more than zero to sell it through Paddle."))
    return str(int(value))


def from_lowest_unit(amount, currency: str) -> float:
    value = Decimal(str(amount or 0))
    if (currency or "").upper() not in ZERO_DECIMAL_CURRENCIES:
        value /= 100
    return float(value)


def plan_price_id(plan) -> str | None:
    """The plan's Paddle price, but only when it belongs to the configured environment."""
    if not plan or not plan.get("paddle_price_id"):
        return None
    if (plan.get("paddle_environment") or "") != environment():
        return None
    return plan.get("paddle_price_id")


def card_payment_available(plan) -> bool:
    return is_enabled() and supports_currency(plan.get("currency")) and not not_by_card(plan) and bool(plan_price_id(plan))


# Paddle API (the only place the SDK is used for API calls)


def _client():
    settings = _settings()
    if not cint(settings.get("paddle_enabled")):
        frappe.throw(_("Paddle is switched off in SaaS Platform Settings."), PaddleNotConfigured)
    api_key = _password(settings, credential_name("paddle_api_key"))
    if not api_key:
        frappe.throw(_("Add the Paddle API key for the {0} environment in SaaS Platform Settings.").format(environment()), PaddleNotConfigured)
    from paddle_billing import Client, Environment, Options

    return Client(api_key, options=Options(Environment(environment())))


def _api_create_product(name: str, description: str | None, saas_module: str) -> str:
    from paddle_billing.Entities.Shared import CustomData, TaxCategory
    from paddle_billing.Resources.Products.Operations import CreateProduct

    product = _client().products.create(
        CreateProduct(
            name=name,
            tax_category=TaxCategory("saas"),
            description=description or None,
            custom_data=CustomData({"saas_module": saas_module}),
        )
    )
    return product.id


def _api_create_price(
    product_id: str, name: str, description: str, amount: str, currency: str, cycle: str, plan: str
) -> str:
    from paddle_billing.Entities.Shared import (
        CurrencyCode,
        CustomData,
        Duration,
        Interval,
        Money,
        PriceQuantity,
        TaxMode,
    )
    from paddle_billing.Resources.Prices.Operations import CreatePrice

    interval, frequency = CYCLE_TO_PADDLE[cycle]
    price = _client().prices.create(
        CreatePrice(
            description=description,
            name=name,
            product_id=product_id,
            unit_price=Money(amount, CurrencyCode(currency)),
            billing_cycle=Duration(Interval(interval), frequency),
            tax_mode=TaxMode.External,  # listed prices exclude tax; Paddle adds it on top where it applies
            quantity=PriceQuantity(1, 1),  # one subscription per company: no quantity picker at checkout
            custom_data=CustomData({"saas_plan": plan}),
        )
    )
    return price.id


def _api_create_transaction(price_id: str, extras: list[dict], discount: float, custom_data: dict, currency: str, cycle: str) -> str:
    """An unpaid Paddle transaction for the plan plus its extras; Paddle.js opens checkout for its id.

    The extras' prices are made here, on the server, so the browser can neither drop nor change them.
    The coupon comes off the plan only, never off the extras.
    """
    from paddle_billing.Entities.Discounts import DiscountType
    from paddle_billing.Entities.Shared import (
        CurrencyCode,
        CustomData,
        Duration,
        Interval,
        Money,
        PriceQuantity,
        TaxCategory,
        TaxMode,
    )
    from paddle_billing.Resources.Transactions.Operations import CreateTransaction
    from paddle_billing.Resources.Transactions.Operations.Create import (
        TransactionCreateItem,
        TransactionCreateItemWithPrice,
    )
    from paddle_billing.Resources.Transactions.Operations.Discount.TransactionNonCatalogDiscount import (
        TransactionNonCatalogDiscount,
    )
    from paddle_billing.Resources.Transactions.Operations.Price import (
        TransactionNonCatalogPriceWithProduct,
        TransactionNonCatalogProduct,
    )

    interval, frequency = CYCLE_TO_PADDLE[cycle]
    items: list = [TransactionCreateItem(price_id, 1)]
    for extra in extras:
        items.append(
            TransactionCreateItemWithPrice(
                TransactionNonCatalogPriceWithProduct(
                    name=extra["label"],
                    description=extra["label"],
                    unit_price=Money(to_lowest_unit(extra["amount"], currency), CurrencyCode(currency)),
                    product=TransactionNonCatalogProduct(name=extra["product"], tax_category=TaxCategory(extra["tax_category"])),
                    billing_cycle=Duration(Interval(interval), frequency) if extra["recurring"] else None,
                    tax_mode=TaxMode.External,
                    quantity=PriceQuantity(1, 1),
                    custom_data=CustomData({EXTRA_KEY: extra["kind"]}),
                ),
                1,
            )
        )
    options = {}
    if discount > 0:
        options = {
            "currency_code": CurrencyCode(currency),  # Paddle requires it with a discount made on the spot
            "discount": TransactionNonCatalogDiscount(
                amount=to_lowest_unit(discount, currency),
                description="Coupon, first payment",
                type=DiscountType.Flat,
                recur=False,
                restrict_to=[price_id],
            ),
        }
    return _client().transactions.create(CreateTransaction(items=items, custom_data=CustomData(custom_data), **options)).id


def _api_create_discount(coupon) -> str:
    """A Paddle discount with the coupon's value: first payment only, applied by id (never typed at checkout)."""
    from paddle_billing.Entities.Discounts import DiscountType
    from paddle_billing.Entities.Shared import CurrencyCode
    from paddle_billing.Resources.Discounts.Operations import CreateDiscount

    percent = coupon.get("discount_type") == "Percent"
    operation = CreateDiscount(
        amount=f"{float(coupon.get('percent') or 0):g}" if percent else to_lowest_unit(coupon.get("amount"), coupon.get("currency")),
        description=f"SaaS coupon {coupon.get('name')}",
        type=DiscountType.Percentage if percent else DiscountType.Flat,
        enabled_for_checkout=False,
        recur=False,
        currency_code=None if percent else CurrencyCode(coupon.get("currency")),
        usage_limit=int(coupon.get("max_redemptions") or 0) or None,
    )
    return _client().discounts.create(operation).id


def coupon_signature(coupon) -> str:
    return ":".join(str(coupon.get(k) or "") for k in ("discount_type", "percent", "amount", "currency", "max_redemptions")) + ":" + environment()


def coupon_discount_id(coupon) -> str | None:
    """The Paddle discount for this coupon in the current environment, when it has been created."""
    if coupon and coupon.get("paddle_discount_id") and (coupon.get("paddle_environment") or "").endswith(":" + environment()):
        return coupon.get("paddle_discount_id")
    return None


def sync_coupon(name: str) -> None:
    """Create the Paddle discount for a coupon (or a new one when its value changed). Never raises."""
    try:
        if not is_enabled():
            return
        coupon = frappe.db.get_value("SaaS Coupon", name, ["*"], as_dict=True)
        if not coupon or not coupon.get("enabled"):
            return
        signature = coupon_signature(coupon)
        if coupon.get("paddle_discount_id") and coupon.get("paddle_environment") == signature:
            return
        discount_id = _api_create_discount(coupon)
        frappe.db.set_value("SaaS Coupon", name, {"paddle_discount_id": discount_id, "paddle_environment": signature}, update_modified=False)
    except Exception:
        frappe.log_error(frappe.get_traceback(), f"Paddle coupon sync {name}")


def queue_coupon_sync(doc, method=None) -> None:
    frappe.enqueue("reckon_saas_platform.paddle.sync_coupon", name=doc.name, queue="short", enqueue_after_commit=True)


def _api_archive_price(price_id: str) -> None:
    from paddle_billing.Entities.Shared import Status
    from paddle_billing.Resources.Prices.Operations import UpdatePrice

    _client().prices.update(price_id, UpdatePrice(status=Status.Archived))


def _api_portal_urls(customer_id: str, subscription_id: str | None) -> dict:
    from paddle_billing.Resources.CustomerPortalSessions.Operations import (
        CreateCustomerPortalSession,
    )

    session = _client().customer_portal_sessions.create(
        customer_id,
        CreateCustomerPortalSession(subscription_ids=[subscription_id] if subscription_id else []),
    )
    urls = {"overview": session.urls.general.overview}
    for row in session.urls.subscriptions or []:
        if row.id == subscription_id:
            urls["cancel"] = row.cancel_subscription
            urls["update_payment_method"] = row.update_subscription_payment_method
    return urls


# Catalog


def price_signature(plan) -> str:
    """What the Paddle price was made from; a change means a new price is needed."""
    return ":".join(
        [
            environment(),
            (plan.get("currency") or "").upper(),
            to_lowest_unit(plan.get("price"), plan.get("currency") or ""),
            plan.get("billing_cycle") or "Monthly",
        ]
    )


@frappe.whitelist(methods=["POST"])
def sync_plan(plan: str) -> dict:
    """Create (or replace) the Paddle product and price for one SaaS Plan. Vendor only.

    Paddle prices cannot change amount after a sale, so a changed price, currency
    or billing cycle archives the old Paddle price and creates a new one. Card
    subscriptions already running keep their old price.
    """
    from reckon_saas_platform.saas import _require_vendor

    _require_vendor()
    return _sync_plan_doc(frappe.get_doc("SaaS Plan", plan))


def plan_needs_sync(doc) -> bool:
    """A card-currency plan whose Paddle price is missing or was made from different values."""
    if not (supports_currency(doc.get("currency")) and doc.get("saas_module") and doc.get("billing_cycle") in CYCLE_TO_PADDLE):
        return False
    if not_by_card(doc):
        return False  # never put in the Paddle catalog
    from reckon_saas_platform.plan_billing import variant_of, yearly_offered

    current = bool(
        doc.get("paddle_price_id")
        and doc.get("paddle_environment") == environment()
        and doc.get("paddle_price_signature") == price_signature(doc)
    )
    if yearly_offered(doc):
        yearly = variant_of(doc, "Yearly")
        current = current and bool(
            yearly.paddle_price_id and yearly.paddle_price_signature == price_signature(yearly)
        )
    return not current


def queue_plan_sync(doc, method=None) -> None:
    """doc_event on SaaS Plan: push a changed price to Paddle in the background, only once Paddle is switched on."""
    try:
        if not (is_enabled() and plan_needs_sync(doc)):
            return
        frappe.enqueue(
            "reckon_saas_platform.paddle.sync_plan_in_background", plan=doc.name, enqueue_after_commit=True, queue="short"
        )
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Queue Paddle plan sync")


ASK_AI_FEATURE = "ask_ai"


def ensure_ask_ai_feature(doc, method=None) -> None:
    """Every plan of every module includes Aura AI Assistance (Aura AI agentic support); add the line when a plan lacks it."""
    lines = [line for line in str(doc.get("features") or "").splitlines() if line.strip()]
    if ASK_AI_FEATURE not in (line.strip() for line in lines):
        doc.features = chr(10).join([*lines, ASK_AI_FEATURE])


def sync_all_plans() -> None:
    """Hourly catch-up: any card-currency plan whose Paddle price is missing or out of date is synced.

    Covers plans created before Paddle was switched on, a failed earlier sync, and a change made by import or
    patch, which skip the save hook.
    """
    try:
        if not is_enabled():
            return
        for name in frappe.get_all("SaaS Plan", pluck="name"):
            sync_plan_in_background(name)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Paddle plan catch-up sync")


def archive_deleted_plan_price(doc, method=None) -> None:
    """A deleted plan must not leave a live Paddle price that checkout could still use."""
    try:
        if is_enabled() and doc.get("paddle_environment") == environment():
            for price_id in (doc.get("paddle_price_id"), doc.get("paddle_yearly_price_id")):
                if price_id:
                    _api_archive_price(price_id)
    except Exception:
        frappe.log_error(frappe.get_traceback(), f"Archive Paddle price for deleted plan {doc.name}")


def sync_plan_in_background(plan: str) -> None:
    try:
        doc = frappe.get_doc("SaaS Plan", plan)
        if plan_needs_sync(doc):
            _sync_plan_doc(doc)
    except Exception:
        frappe.log_error(frappe.get_traceback(), f"Paddle plan sync {plan}")


def _sync_plan_doc(doc) -> dict:
    currency = (doc.get("currency") or "").upper()
    if not supports_currency(currency):
        frappe.throw(
            _("Paddle cannot charge in {0}. Card payment is for plans priced in USD or another Paddle currency.").format(
                currency or "-"
            )
        )
    if not_by_card(doc):
        frappe.throw(_("This plan is not sold by card: it is, or includes, a module Paddle does not sell."))
    cycle = doc.get("billing_cycle") or "Monthly"
    if cycle not in CYCLE_TO_PADDLE:
        frappe.throw(_("Unsupported billing cycle: {0}").format(cycle))
    if not doc.get("saas_module"):
        frappe.throw(_("Set the plan's Module before syncing it to Paddle."))

    env = environment()
    signature = price_signature(doc)
    if doc.get("paddle_price_id") and doc.get("paddle_environment") == env and doc.get("paddle_price_signature") == signature:
        _sync_yearly_price(doc, env, currency)
        return {"price_id": doc.paddle_price_id, "product_id": _module_product(doc.saas_module, env), "created": False}

    product_id = _module_product(doc.saas_module, env)
    old_price = doc.get("paddle_price_id") if doc.get("paddle_environment") == env else None
    price_id = _api_create_price(
        product_id,
        name=doc.get("plan_name") or doc.name,
        description=f"{doc.get('plan_name') or doc.name} ({cycle}, {currency})",
        amount=to_lowest_unit(doc.get("price"), currency),
        currency=currency,
        cycle=cycle,
        plan=doc.name,
    )
    frappe.db.set_value(
        "SaaS Plan",
        doc.name,
        {"paddle_price_id": price_id, "paddle_environment": env, "paddle_price_signature": signature},
    )
    if old_price and old_price != price_id:
        try:
            _api_archive_price(old_price)
        except Exception:
            # The new price is saved; an old price left active only shows up in the Paddle catalog.
            frappe.log_error(frappe.get_traceback(), f"Archive Paddle price {old_price}")
    _sync_yearly_price(doc, env, currency)
    return {"price_id": price_id, "product_id": product_id, "created": True}


def _sync_yearly_price(doc, env: str, currency: str) -> None:
    """The yearly option of a Monthly plan has its own Paddle price (a yearly billing cycle), made from the same product."""
    from reckon_saas_platform.plan_billing import variant_of, yearly_offered

    stored_env = doc.get("paddle_environment")
    old_id = doc.get("paddle_yearly_price_id") if stored_env == env else None
    if not yearly_offered(doc):
        # The option was switched off: retire its Paddle price so checkout cannot use it.
        if old_id:
            frappe.db.set_value("SaaS Plan", doc.name, {"paddle_yearly_price_id": None, "paddle_yearly_price_signature": None})
            try:
                _api_archive_price(old_id)
            except Exception:
                frappe.log_error(frappe.get_traceback(), f"Archive Paddle price {old_id}")
        return
    yearly = variant_of(doc, "Yearly")
    signature = price_signature(yearly)
    if old_id and doc.get("paddle_yearly_price_signature") == signature:
        return
    price_id = _api_create_price(
        _module_product(doc.saas_module, env),
        name=f"{doc.get('plan_name') or doc.name} (Yearly)",
        description=f"{doc.get('plan_name') or doc.name} (Yearly, {currency})",
        amount=to_lowest_unit(yearly.price, currency),
        currency=currency,
        cycle="Yearly",
        plan=doc.name,
    )
    frappe.db.set_value("SaaS Plan", doc.name, {"paddle_yearly_price_id": price_id, "paddle_yearly_price_signature": signature})
    if old_id and old_id != price_id:
        try:
            _api_archive_price(old_id)
        except Exception:
            frappe.log_error(frappe.get_traceback(), f"Archive Paddle price {old_id}")


def _module_product(saas_module: str, env: str) -> str:
    row = frappe.db.get_value(
        "SaaS Module",
        saas_module,
        ["name", "module_name", "description", "paddle_product_id", "paddle_product_environment"],
        as_dict=True,
    )
    if not row:
        frappe.throw(_("SaaS Module {0} not found.").format(saas_module))
    if row.get("paddle_product_id") and row.get("paddle_product_environment") == env:
        return row.paddle_product_id
    product_id = _api_create_product(row.get("module_name") or row.name, row.get("description"), row.name)
    frappe.db.set_value(
        "SaaS Module", row.name, {"paddle_product_id": product_id, "paddle_product_environment": env}
    )
    return product_id


# Extras: what a checkout charges besides the plan


def checkout_extras(row, plan_name: str | None, cycle: str | None, first_payment: bool = True) -> list[dict]:
    """The extra lines of a signup or subscription: the POS add-on every cycle, a training package once."""
    extras = []
    if cint(row.get("pos_addon")):
        from reckon_saas_platform import pos_addon

        plan = frappe.db.get_value(
            "SaaS Plan", plan_name, ["allow_pos_addon", "pos_addon_price", "pos_addon_yearly_price", "yearly_months_charged"], as_dict=True
        ) or {}
        amount = pos_addon.addon_price(plan, cycle)
        if amount > 0:
            extras.append({"kind": "pos", "label": "Point of Sale (POS)", "product": "Point of Sale (POS) add-on",
                           "amount": amount, "recurring": True, "tax_category": "saas"})
    service = float(row.get("service_amount") or 0)
    if first_payment and service > 0:
        extras.append({"kind": "service", "label": row.get("service_label") or "Implementation and training",
                       "product": "Implementation and training", "amount": service, "recurring": False, "tax_category": "standard"})
    return extras


def _paid_items(items) -> tuple[set[str], dict[str, tuple[int, str]]]:
    """A Paddle event's items as the plan price ids and the extras paid: ``{kind: (lowest unit amount, currency)}``."""
    prices: set[str] = set()
    extras: dict[str, tuple[int, str]] = {}
    for item in items or []:
        price = item.get("price") or {}
        kind = (price.get("custom_data") or {}).get(EXTRA_KEY)
        if kind:
            unit = price.get("unit_price") or {}
            extras[kind] = (cint(unit.get("amount")), (unit.get("currency_code") or "").upper())
        elif price.get("id"):
            prices.add(price["id"])
    return prices, extras


def _unpaid_extras(due: list[dict], items, currency: str | None) -> list[str]:
    """Labels of the extras that were due but are missing from what was paid, or paid at less than their price."""
    _prices, paid = _paid_items(items)
    missing = []
    for extra in due:
        amount, paid_currency = paid.get(extra["kind"], (0, ""))
        if paid_currency != (currency or "").upper() or amount < int(to_lowest_unit(extra["amount"], currency or "")):
            missing.append(extra["label"])
    return missing


def _has_verified_payment(subscription: str) -> bool:
    return bool(frappe.db.exists("SaaS Payment", {"subscription": subscription, "status": "Verified"}))


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=60 * 60)
def create_signup_checkout(registration: str) -> dict:
    """The Paddle transaction for a Pay Now signup that has extras. The plan alone needs none: checkout opens its price."""
    from reckon_saas_platform import coupons
    from reckon_saas_platform.plan_billing import plan_variant

    row = (
        frappe.db.get_value(
            "SaaS Registration", registration,
            ["name", "status", "plan", "billing_cycle", "pos_addon", "service_label", "service_amount", "coupon"], as_dict=True,
        )
        if isinstance(registration, str) and registration
        else None
    )
    if not row or row.status != "Awaiting Payment":
        frappe.throw(_("This signup is not waiting for a payment."))
    plan = plan_variant(row.plan, row.billing_cycle)
    if not plan or not card_payment_available(plan):
        frappe.throw(_("Card payment is not available for this plan."))
    cycle = plan.billing_cycle or "Monthly"
    coupon = frappe.db.get_value(coupons.DOCTYPE, row.coupon, ["*"], as_dict=True) if row.coupon else None
    discount = coupons.discount_for(coupon, plan.price, plan.currency) if coupon else 0
    transaction = _api_create_transaction(
        plan_price_id(plan), checkout_extras(row, row.plan, cycle), discount, {"registration": row.name}, plan.currency, cycle
    )
    return {"transaction_id": transaction}


# Tenant: checkout and customer portal


def _tenant_subscription(subscription: str):
    """The tenant admin's own subscription, with its plan, or an error."""
    from reckon_saas_platform.saas import _require_company_admin
    from reckon_saas_platform.tenant_security import resolve_tenant

    tenant = resolve_tenant()
    _require_company_admin(tenant)
    row = (
        frappe.db.get_value(
            "SaaS Subscription",
            subscription,
            ["name", "company", "company_admin", "plan", "billing_cycle", "status", "paddle_subscription_id", "paddle_customer_id",
             "paddle_status", "pos_addon", "service_label", "service_amount", "discount_amount"],
            as_dict=True,
        )
        if isinstance(subscription, str) and subscription
        else None
    )
    if not row or row.company != tenant.company:
        frappe.throw(_("Subscription not found."), frappe.PermissionError)
    return row


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60 * 60)
def create_checkout(subscription: str, preview: int | str = 0) -> dict:
    """Everything Paddle.js needs to open checkout for one of the tenant's subscriptions.

    With extras (POS, or training on the first payment) checkout opens a transaction made here, so
    every line is charged. ``preview`` only shows a price, so it makes no transaction.

    The price comes from the plan on the server. The webhook checks the paid price
    belongs to the subscription's module before it extends anything.
    """
    row = _tenant_subscription(subscription)
    if row.status in HARD_BLOCKED_STATUSES:
        frappe.throw(_("This subscription is closed. Please contact support."))
    if row.get("paddle_subscription_id") and (row.get("paddle_status") or "") in LIVE_PADDLE_STATUSES:
        frappe.throw(_("This subscription is already paid by card. Use Manage card to change or cancel it."))
    from reckon_saas_platform.plan_billing import plan_variant

    plan = plan_variant(row.plan, row.get("billing_cycle"))
    if not plan or not card_payment_available(plan):
        frappe.throw(_("Card payment is not available for this plan."))
    settings = _settings()
    client_token = (settings.get(credential_name("paddle_client_token")) or "").strip()
    if not client_token:
        frappe.throw(_("Card payment is not set up yet. Please contact support."), PaddleNotConfigured)
    email = frappe.db.get_value("User", row.company_admin, "email") if row.get("company_admin") else None
    discount_id = None
    coupon_name = frappe.db.get_value("SaaS Subscription", row.name, "coupon")
    first_payment = not _has_verified_payment(row.name)
    if coupon_name and first_payment:
        discount_id = coupon_discount_id(frappe.db.get_value("SaaS Coupon", coupon_name, ["*"], as_dict=True))
    cycle = plan.billing_cycle or "Monthly"
    custom_data = {"saas_subscription": row.name, "company": row.company}
    extras = checkout_extras(row, row.plan, cycle, first_payment)
    transaction_id = None
    if extras and not cint(preview):
        discount = float(row.get("discount_amount") or 0) if first_payment else 0
        transaction_id = _api_create_transaction(plan_price_id(plan), extras, discount, custom_data, plan.currency, cycle)
    return {
        "transaction_id": transaction_id,
        "has_extras": bool(extras),
        "discount_id": discount_id,
        "environment": environment(),
        "client_token": client_token,
        "price_id": plan_price_id(plan),
        "customer_email": email or None,
        "custom_data": custom_data,
    }


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60 * 60)
def get_portal_url(subscription: str) -> dict:
    """A short-lived Paddle customer portal link to change the card or cancel."""
    row = _tenant_subscription(subscription)
    if not row.get("paddle_customer_id"):
        frappe.throw(_("This subscription is not paid by card."))
    return _api_portal_urls(row.paddle_customer_id, row.get("paddle_subscription_id"))


# Webhook


class _SignedRequest:
    """The shape paddle_billing's Verifier reads: ``headers`` and raw ``body`` bytes."""

    def __init__(self, headers: dict, body: bytes):
        self.headers = headers
        self.body = body


def verify_signature(headers, body: bytes, secret: str) -> bool:
    """Paddle's HMAC signature over the raw body, with the SDK's 5-second replay window."""
    if not secret or not body:
        return False
    header = headers.get(SIGNATURE_HEADER) if headers else None
    if not header:
        return False
    from paddle_billing.Notifications import Secret, Verifier

    try:
        return bool(Verifier().verify(_SignedRequest({SIGNATURE_HEADER: header}, body), Secret(secret)))
    except (ValueError, TypeError):
        # A malformed header is a failed check, never a server error.
        return False


@frappe.whitelist(allow_guest=True, methods=["POST"])
def webhook():
    """Paddle notification endpoint. Verifies, records once, queues, and answers fast."""
    request = getattr(frappe, "request", None)
    body = request.get_data(cache=True) if request is not None else b""
    secret = _password(_settings(), credential_name("paddle_webhook_secret"))
    if not verify_signature(request.headers if request is not None else {}, body, secret):
        frappe.local.response["http_status_code"] = 401
        return {"ok": False}

    try:
        event = json.loads(body)
    except ValueError:
        frappe.local.response["http_status_code"] = 400
        return {"ok": False}
    event_id = event.get("event_id") if isinstance(event, dict) else None
    if not event_id:
        frappe.local.response["http_status_code"] = 400
        return {"ok": False}

    if record_event(event, body):
        frappe.enqueue(
            "reckon_saas_platform.paddle.process_event",
            event_id=event_id,
            queue="short",
            enqueue_after_commit=True,
        )
    return {"ok": True}


def record_event(event: dict, body: bytes) -> bool:
    """Store a verified event. False when it was already stored (a redelivery)."""
    event_id = event["event_id"]
    if frappe.db.exists(EVENT_DOCTYPE, event_id):
        return False
    try:
        frappe.get_doc(
            {
                "doctype": EVENT_DOCTYPE,
                "event_id": event_id,
                "event_type": event.get("event_type") or "",
                "occurred_at": _naive_utc(event.get("occurred_at")),
                "status": "Received",
                "payload": body.decode("utf-8") if isinstance(body, bytes) else body,
            }
        ).insert(ignore_permissions=True)
    except frappe.DuplicateEntryError:
        return False
    return True


@frappe.whitelist(methods=["POST"])
def reprocess_event(event_id: str):
    """Run a failed event again after the vendor fixed its cause. System Manager only."""
    if "System Manager" not in frappe.get_roles():
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return process_event(event_id)


def retry_events() -> None:
    """Hourly: queue events again that failed, or that were stored but never picked up (a lost background job).

    Processing is safe to repeat, and most failures pass by themselves: a workspace still being created, or a
    refund that arrived before the payment it is about. Each event gets MAX_EVENT_ATTEMPTS tries in all.
    """
    try:
        names = frappe.get_all(
            EVENT_DOCTYPE,
            filters={"status": ["in", ["Received", "Failed"]], "attempts": ["<", MAX_EVENT_ATTEMPTS],
                     "creation": ["<", add_to_date(now_datetime(), minutes=-10)]},
            pluck="name",
            order_by="occurred_at asc",
            limit=200,
            ignore_permissions=True,
        )
        for name in names:
            frappe.enqueue(
                "reckon_saas_platform.paddle.process_event", event_id=name, queue="short",
                job_id=f"paddle-event::{name}", deduplicate=True,
            )
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Retry Paddle events")


def process_event(event_id: str) -> str:
    # Locked, so a retry and the first run can never both apply the same event.
    doc = frappe.get_doc(EVENT_DOCTYPE, event_id, for_update=True)
    if doc.status == "Processed":
        return doc.status
    doc.attempts = cint(doc.get("attempts")) + 1
    try:
        event = json.loads(doc.payload or "{}")
        handled = apply_event(event)
        doc.status = "Processed" if handled else "Ignored"
        doc.error = None
    except PaddleEventError as exc:
        doc.status = "Failed"
        doc.error = str(exc)
    except Exception:
        doc.status = "Failed"
        doc.error = frappe.get_traceback()[-2000:]
        frappe.log_error(frappe.get_traceback(), f"Paddle event {event_id}")
    doc.processed_on = now_datetime()
    doc.save(ignore_permissions=True)
    return doc.status


def apply_event(event: dict) -> bool:
    event_type = event.get("event_type") or ""
    data = event.get("data") or {}
    if event_type not in HANDLED_EVENTS:
        return False
    if event_type == "transaction.completed":
        return _apply_transaction(data, event.get("event_id"))
    if event_type.startswith("adjustment."):
        return _apply_adjustment(data)
    return _apply_subscription(data, event.get("occurred_at"))


def _registration_paid(registration: str, data: dict, event_id: str | None) -> bool:
    """The first payment of a Pay Now signup: it unlocks creating the workspace, once it is for the plan chosen."""
    from reckon_saas_platform import saas

    row = frappe.db.get_value("SaaS Registration", registration, ["status", "plan", "subscription", "billing_cycle", "pos_addon", "service_label", "service_amount"], as_dict=True)
    if not row:
        raise PaddleEventError(f"No signup {registration}; review and refund in Paddle.")
    if row.subscription or row.status in {"Provisioning", "Pending Payment", "Active"}:
        return True  # already handled: a replayed event
    if row.status != "Awaiting Payment":
        raise PaddleEventError(f"Signup {registration} is {row.status}, not waiting for a payment; review and refund in Paddle.")
    paid, _extras = _paid_items(data.get("items"))
    from reckon_saas_platform.plan_billing import plan_variant

    plan = plan_variant(row.plan, row.billing_cycle)
    if not paid or paid != {plan_price_id(plan)}:
        raise PaddleEventError(f"Paddle price(s) {sorted(paid)} are not the price of {row.plan}; review and refund in Paddle.")
    missing = _unpaid_extras(checkout_extras(row, row.plan, plan.get("billing_cycle")), data.get("items"), plan.get("currency"))
    if missing:
        raise PaddleEventError(f"Signup {registration} was paid without {', '.join(missing)}; review it, or refund in Paddle.")
    saas.mark_registration_paid(registration, PROVIDER, data.get("id"), event_id)
    return True


def finish_registration_payment(registration: str) -> None:
    """After a Pay Now signup's workspace exists: apply its card payment, then replay what Paddle sent meanwhile."""
    row = frappe.db.get_value("SaaS Registration", registration, ["subscription", "company", "payment_event"], as_dict=True)
    if not row or not row.subscription:
        return
    events = frappe.get_all(
        "Paddle Webhook Event",
        filters={"payload": ["like", f"%{registration}%"]},
        fields=["name", "status"],
        order_by="occurred_at asc",
        ignore_permissions=True,
    )
    for event in events:
        try:
            if event.name == row.payment_event:
                data = (json.loads(frappe.db.get_value(EVENT_DOCTYPE, event.name, "payload") or "{}")).get("data") or {}
                custom = data.get("custom_data") or {}
                data["custom_data"] = {**custom, "saas_subscription": row.subscription, "company": row.company}
                _apply_transaction(data)
            elif event.status == "Failed":
                process_event(event.name)
        except Exception:
            frappe.log_error(frappe.get_traceback(), f"Paddle signup payment {registration}")


def _find_saas_subscription(custom_data: dict | None, paddle_subscription_id: str | None):
    """The SaaS Subscription an event is about: by the Paddle id, else by checkout custom data."""
    fields = ["name", "company", "plan", "saas_module", "billing_cycle", "currency", "status", "end_date", "paddle_subscription_id",
              "paddle_updated_at", "pos_addon", "service_label", "service_amount"]
    if paddle_subscription_id:
        row = frappe.db.get_value(
            "SaaS Subscription", {"paddle_subscription_id": paddle_subscription_id}, fields, as_dict=True
        )
        if row:
            return row
    custom_data = custom_data or {}
    registration = custom_data.get("registration")
    if registration and not custom_data.get("saas_subscription"):
        # A Pay Now signup paid before its workspace existed: find the subscription it became.
        made = frappe.db.get_value("SaaS Registration", registration, "subscription")
        if not made:
            raise PaddleEventError(f"The workspace for {registration} is still being created; this event is processed again when it is ready.")
        custom_data = {"saas_subscription": made, "company": frappe.db.get_value("SaaS Subscription", made, "company")}
    name = custom_data.get("saas_subscription")
    if not name:
        return None
    row = frappe.db.get_value("SaaS Subscription", name, fields, as_dict=True)
    if not row or row.company != custom_data.get("company"):
        raise PaddleEventError(f"Checkout data names subscription {name} of another company.")
    if row.get("paddle_subscription_id") and paddle_subscription_id and row.paddle_subscription_id != paddle_subscription_id:
        raise PaddleEventError(
            f"{name} is already linked to Paddle subscription {row.paddle_subscription_id}, not {paddle_subscription_id}."
        )
    return row


def _module_price_ids(saas_module: str | None) -> set[str]:
    if not saas_module:
        return set()
    prices: set[str] = set()
    for column in ("paddle_price_id", "paddle_yearly_price_id"):
        prices.update(
            price
            for price in frappe.get_all("SaaS Plan", filters={"saas_module": saas_module}, pluck=column, ignore_permissions=True)
            if price
        )
    return prices


def _apply_transaction(data: dict, event_id: str | None = None) -> bool:
    """A completed (paid) transaction: a verified payment for the period Paddle billed."""
    paddle_subscription_id = data.get("subscription_id")
    if not paddle_subscription_id:
        return False  # A one-off charge; nothing here sells those.
    transaction_id = data.get("id")
    if not transaction_id:
        raise PaddleEventError("Transaction without an id.")
    custom = data.get("custom_data") or {}
    if custom.get("registration") and not custom.get("saas_subscription"):
        return _registration_paid(custom["registration"], data, event_id)
    row = _find_saas_subscription(data.get("custom_data"), paddle_subscription_id)
    if not row:
        raise PaddleEventError(f"No SaaS Subscription for Paddle subscription {paddle_subscription_id}.")

    _check_first_link(row, paddle_subscription_id, data.get("items"))
    _link_paddle_ids(row, paddle_subscription_id, data.get("customer_id"))

    currency = (data.get("currency_code") or "").upper()
    totals = (data.get("details") or {}).get("totals") or {}
    amount = from_lowest_unit(totals.get("grand_total") or totals.get("total") or 0, currency)
    period_end = _date_of((data.get("billing_period") or {}).get("ends_at"))

    payment = frappe.db.get_value(
        "SaaS Payment", {"gateway_provider": PROVIDER, "gateway_reference": transaction_id}, ["name", "status"],
        as_dict=True,
    )
    if payment and payment.status in {"Verified", "Refunded"}:
        return True  # Already applied.
    blocked = row.status in HARD_BLOCKED_STATUSES
    first_payment = not _has_verified_payment(row.name)
    missing = []
    if first_payment and not blocked:
        missing = _unpaid_extras(checkout_extras(row, row.plan, row.get("billing_cycle")), data.get("items"), row.get("currency"))
    if not payment:
        payment_doc = frappe.get_doc(
            {
                "doctype": "SaaS Payment",
                "subscription": row.name,
                "company": row.company,
                "amount": amount,
                "currency": currency,
                "status": "Pending Verification",
                "gateway_provider": PROVIDER,
                "gateway_reference": transaction_id,
                "notes": (
                    "Paid by card through Paddle while the subscription is "
                    f"{row.status}. Verify to reopen it, or refund in Paddle."
                    if blocked
                    else f"Paid by card through Paddle without {', '.join(missing)}. Verify to accept it, or refund in Paddle."
                    if missing
                    else "Paid by card through Paddle."
                ),
            }
        ).insert(ignore_permissions=True)
        payment_name = payment_doc.name
    else:
        payment_name = payment.name
    if blocked or missing:
        # The vendor suspended or cancelled it, or it was paid for less than was ordered: money is recorded,
        # the decision stays theirs.
        return True

    from reckon_saas_platform.saas import invalidate_operational_access_cache, verify_payment

    if not first_payment:
        _ensure_renewal_invoice(row, _date_of((data.get("billing_period") or {}).get("starts_at")), period_end)
    verify_payment(payment_name, reference=transaction_id, period_end=period_end)
    _close_placeholder_payments(row.name, payment_name, transaction_id)
    invalidate_operational_access_cache(row.company)
    return True


def _ensure_renewal_invoice(row, period_start, period_end) -> None:
    """The invoice a card renewal settles. None is sent ahead for card subscribers, since the card pays by itself."""
    try:
        end = getdate(row.end_date) if row.get("end_date") else None
        if not (end and period_end) or period_end <= end:
            return  # Not a new period, for example the difference charged for an upgrade.
        from reckon_saas_platform import invoices

        if frappe.db.exists(invoices.DOCTYPE, {"subscription": row.name, "status": "Unpaid", "period_start": ["is", "set"]}):
            return
        start = getdate(add_days(end, 1))
        start = max(start, period_start) if period_start else start
        invoices.create_invoice(row.name, period_start=str(start), due_date=str(start))
    except Exception:
        # An invoice problem never stops a payment from being applied.
        frappe.log_error(frappe.get_traceback(), f"Renewal invoice for card payment of {row.name}")


def _apply_adjustment(data: dict) -> bool:
    """A refund or chargeback. In full, the payment becomes Refunded and the access it bought ends; in part, it is noted."""
    action, status = data.get("action") or "", data.get("status") or ""
    if action not in {"refund", "chargeback", "chargeback_reverse"} or status not in {"approved", "reversed"}:
        return False  # Credits, warnings, and refunds Paddle has not approved (yet) change nothing here.
    transaction_id, adjustment_id = data.get("transaction_id"), data.get("id")
    payment = frappe.db.get_value(
        "SaaS Payment", {"gateway_provider": PROVIDER, "gateway_reference": transaction_id},
        ["name", "subscription", "company", "status", "amount", "currency", "notes", "creation"], as_dict=True,
    )
    if not payment:
        raise PaddleEventError(f"No payment for Paddle transaction {transaction_id}, which has a {action}.")
    undone = action == "chargeback_reverse" or status == "reversed"
    tag = f"{adjustment_id} {'undone' if undone else action}"
    if tag in (payment.notes or ""):
        return True  # Already applied: Paddle sends created and updated for the same adjustment.
    currency = (data.get("currency_code") or "").upper()
    amount = from_lowest_unit((data.get("totals") or {}).get("total") or 0, currency)
    full = data.get("type") == "full" or (currency == payment.currency and amount >= float(payment.amount or 0) > 0)
    values = {"notes": f"{payment.notes or ''}\n{tag}: {currency} {amount:g}{'' if undone else ' in full' if full else ' in part'}".strip()}
    ends_access = full and not undone and payment.status == "Verified"
    if full and not undone:
        values["status"] = "Refunded"
    frappe.db.set_value("SaaS Payment", payment.name, values)
    if undone:
        note = f"Paddle {adjustment_id}: the {action.replace('_reverse', '')} of {transaction_id} was undone. Review payment {payment.name} and the access."
    elif not full:
        note = f"Paddle {adjustment_id}: part of {transaction_id} was returned by {action} ({currency} {amount:g}). Access is unchanged."
    else:
        note = f"Paddle {adjustment_id}: {transaction_id} was returned in full by {action}. If the customer is leaving, cancel the card subscription in Paddle too."
        # An older period refunded later does not take away the period paid since.
        if ends_access and not frappe.db.exists(
            "SaaS Payment", {"subscription": payment.subscription, "status": "Verified", "creation": [">", payment.creation]}
        ):
            _end_paid_access(payment.subscription)
    try:
        frappe.get_doc("SaaS Subscription", payment.subscription).add_comment("Info", note)
    except Exception:
        pass  # the note is a courtesy; the change itself is saved
    return True


def _end_paid_access(subscription: str) -> None:
    """The money for the current period went back: the paid period is over, without grace days. A running trial goes on."""
    from reckon_saas_platform.saas import (
        invalidate_operational_access_cache,
        subscription_billing_state,
        subscription_status_for_state,
    )

    row = frappe.db.get_value(
        "SaaS Subscription", subscription,
        ["name", "company", "status", "start_date", "end_date", "trial_end_date", "grace_until", "grace_days"], as_dict=True,
    )
    if not row or row.status in HARD_BLOCKED_STATUSES:
        return
    # Grace days are counted from end_date, so it goes back by them as well.
    row.update(status="Expired", end_date=getdate(add_days(nowdate(), -1 - max(cint(row.grace_days), 0))), grace_until=None)
    status = subscription_status_for_state(row, subscription_billing_state(row))
    frappe.db.set_value("SaaS Subscription", subscription, {"status": status, "end_date": row.end_date, "grace_until": None})
    invalidate_operational_access_cache(row.company)


def _close_placeholder_payments(subscription: str, paid_by: str, transaction_id: str) -> None:
    """Close the unpaid payment the signup opened, once the card has paid for the same period.

    Only a payment nobody reported is closed: one with a transaction reference is a real manual
    payment waiting for the vendor, and stays in the queue.
    """
    for name in frappe.get_all(
        "SaaS Payment",
        filters={"subscription": subscription, "status": "Pending Verification", "name": ["!=", paid_by]},
        or_filters=[["gateway_reference", "is", "not set"], ["gateway_reference", "=", ""]],
        pluck="name",
        ignore_permissions=True,
    ):
        frappe.db.set_value(
            "SaaS Payment", name,
            {"status": "Rejected", "notes": f"Not needed: paid by card through Paddle ({transaction_id}, {paid_by})."},
        )


def _apply_subscription(data: dict, occurred_at) -> bool:
    paddle_subscription_id = data.get("id")
    row = _find_saas_subscription(data.get("custom_data"), paddle_subscription_id)
    if not row:
        raise PaddleEventError(f"No SaaS Subscription for Paddle subscription {paddle_subscription_id}.")
    occurred = _naive_utc(occurred_at)
    last = row.get("paddle_updated_at")
    if occurred and last and _as_datetime(last) > occurred:
        return True  # An older event arriving late must not undo a newer state.

    _check_first_link(row, paddle_subscription_id, data.get("items"))
    change = data.get("scheduled_change") or {}
    scheduled = ""
    if change.get("action"):
        when = _date_of(change.get("effective_at"))
        scheduled = f"{change['action']} on {when.isoformat()}" if when else change["action"]
    values = {
        "paddle_subscription_id": paddle_subscription_id,
        "paddle_status": data.get("status") or "",
        "paddle_scheduled_change": scheduled,
        "paddle_updated_at": occurred,
    }
    if data.get("customer_id"):
        values["paddle_customer_id"] = data["customer_id"]
    switched = _plan_for_items(row, data.get("items"))
    if switched:
        # An upgrade or downgrade made in Paddle: the plan, and with it the user and storage limits, follows.
        values.update(
            {
                "plan": switched.name,
                # The POS add-on keeps its own line on the card subscription, so it stays in the price.
                "price": float(switched.price or 0) + _pos_price(data.get("items")),
                "currency": switched.currency,
                "billing_cycle": switched.billing_cycle or "Monthly",
                "plan_version": switched.plan_version or "1",
            }
        )
    frappe.db.set_value("SaaS Subscription", row.name, values)
    if switched:
        from reckon_saas_platform.saas import invalidate_operational_access_cache

        invalidate_operational_access_cache(row.company)
        try:
            frappe.get_doc("SaaS Subscription", row.name).add_comment(
                "Info", f"Plan changed from {row.plan} to {switched.name} by Paddle subscription {paddle_subscription_id}."
            )
        except Exception:
            pass  # the note is a courtesy; the change itself is saved
    # Access follows the paid dates (subscription_billing_state): a canceled or past-due
    # card subscription keeps access to the end of what was paid, then the grace days.
    return True


def _pos_price(items) -> float:
    amount, currency = _paid_items(items)[1].get("pos", (0, ""))
    return from_lowest_unit(amount, currency)


def _plan_for_items(row, items):
    """The SaaS Plan a Paddle subscription now bills, when it is a different plan of the same module.

    ``None`` when nothing should change: the same plan, more than one plan price, or a price that is no
    plan's current price in this environment (a renewal on a price the plan has since replaced).
    """
    price_ids, _extras = _paid_items(items)
    if len(price_ids) != 1 or not row.get("saas_module"):
        return None
    from reckon_saas_platform.plan_billing import variant_of

    price_id = price_ids.pop()
    fields = ["name", "price", "currency", "billing_cycle", "plan_version", "yearly_price", "allow_yearly_payment", "yearly_months_charged"]
    for column, cycle in (("paddle_price_id", None), ("paddle_yearly_price_id", "Yearly")):
        plan = frappe.db.get_value(
            "SaaS Plan", {column: price_id, "saas_module": row.saas_module, "paddle_environment": environment()}, fields, as_dict=True
        )
        if plan:
            plan = variant_of(plan, cycle)
            if plan.name == row.get("plan") and (plan.billing_cycle or "Monthly") == (row.get("billing_cycle") or "Monthly"):
                return None
            return plan
    return None


def _check_first_link(row, paddle_subscription_id: str, items) -> None:
    """Before a Paddle subscription is first linked, make sure it bills one of this module's prices.

    Checkout runs in the browser, so its price could be swapped. Once linked, renewals keep
    whatever price the subscription started on, even after the plan is synced to a new one.
    """
    if row.get("paddle_subscription_id") == paddle_subscription_id:
        return
    price_ids, _extras = _paid_items(items)
    if not price_ids or not price_ids <= _module_price_ids(row.get("saas_module")):
        raise PaddleEventError(
            f"Paddle price(s) {sorted(price_ids)} are not prices of module {row.get('saas_module')}; "
            "review and refund in Paddle."
        )


def _link_paddle_ids(row, paddle_subscription_id: str, customer_id: str | None) -> None:
    values = {}
    if row.get("paddle_subscription_id") != paddle_subscription_id:
        values["paddle_subscription_id"] = paddle_subscription_id
    if customer_id:
        values["paddle_customer_id"] = customer_id
    if values:
        frappe.db.set_value("SaaS Subscription", row.name, values)


def _parse_timestamp(value):
    if not value or not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _naive_utc(value):
    """Paddle's RFC 3339 time as a naive UTC datetime, the way Frappe stores Datetime."""
    return _parse_timestamp(value)


def _date_of(value):
    parsed = _parse_timestamp(value)
    return parsed.date() if parsed else None


def _as_datetime(value):
    if isinstance(value, datetime):
        return value
    return _parse_timestamp(str(value))

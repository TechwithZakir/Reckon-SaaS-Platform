from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from collections import Counter
from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import (
    add_days,
    add_months,
    add_to_date,
    cint,
    get_datetime,
    get_url,
    getdate,
    now_datetime,
    nowdate,
    validate_email_address,
)

from reckon_saas_platform.constants import (
    BILLING_CYCLE_MONTHS,
    CURRENT_SEED_VERSION,
    HARD_BLOCKED_STATUSES,
    OPERATIONAL_ACCESS_CACHE_TTL_SECONDS,
    OTP_MAX_RESENDS,
    PAID_STATUSES,
    REGISTRATION_VERIFICATION_TTL_HOURS,
    SAAS_ACTIVE_STATUSES,
    SIGNUP_RATE_LIMIT_PER_HOUR,
    VERIFY_RATE_LIMIT_PER_HOUR,
)
from reckon_saas_platform.module_registry import (
    get_default_module,
    get_landing_workspace,
    get_module_definition,
    get_seed_handlers,
)
from reckon_saas_platform.recaptcha import (
    is_recaptcha_configured,
    is_simple_sum,
    verify_recaptcha,
    verify_simple_sum,
)
from reckon_saas_platform.saas_security import is_vendor_user
from reckon_saas_platform.sms import (
    is_sms_configured,
    normalize_international_mobile,
    send_sms,
)
from reckon_saas_platform.tenant_security import get_user_companies, resolve_tenant

BILLING_CYCLES = frozenset({"Monthly", "Quarterly", "Yearly"})
MAX_SIGNUP_FIELD_LENGTH = 140
# Control characters and markup never belong in a Company name or User name.
_UNSAFE_NAME_CHARACTERS = re.compile(r"[\x00-\x1f\x7f<>]")
OPERATIONAL_ACCESS_CACHE_PREFIX = "reckon_saas_operational_access"
SETTINGS_DOCTYPE = "SaaS Platform Settings"


class SubscriptionGateError(frappe.PermissionError):
    pass


class SignupValidationError(frappe.ValidationError):
    http_status_code = 400


class SignupConflictError(frappe.ValidationError):
    http_status_code = 409


class SignupUnavailableError(SignupValidationError):
    """Signup is switched on but a required verifier (SMS, captcha) is not configured."""

    http_status_code = 503


class InvalidOTPError(SignupValidationError):
    pass


class OTPThrottledError(frappe.ValidationError):
    http_status_code = 429


class PaymentGatewayAdapter:
    def verify(self, reference: str) -> bool:
        raise NotImplementedError


def _configured_rate_limit(settings_field: str, conf_key: str, default: int) -> int:
    """SaaS Platform Settings first, then site config, then the built-in default."""
    try:
        from_settings = cint(get_signup_settings().get(settings_field))
    except Exception:
        # Settings missing (e.g. before the first migrate): never block signup on it.
        from_settings = 0
    return from_settings or cint(frappe.conf.get(conf_key)) or default


def _signup_rate_limit() -> int:
    return _configured_rate_limit(
        "signup_rate_limit_per_hour", "reckon_saas_signup_rate_limit", SIGNUP_RATE_LIMIT_PER_HOUR
    )


def _verify_rate_limit() -> int:
    return _configured_rate_limit(
        "verify_rate_limit_per_hour", "reckon_saas_verify_rate_limit", VERIFY_RATE_LIMIT_PER_HOUR
    )


RATE_LIMIT_KEY_PREFIX = "rl:reckon_saas_platform.saas."


def get_signup_settings():
    return frappe.get_cached_doc(SETTINGS_DOCTYPE)


def email_verification_required() -> bool:
    """Whether signups must open an emailed link before the tenant is created.

    Only when the setting is on (unset, on an older site before migrate, counts as
    on) and the site can actually send email. Without an outgoing Email Account
    the link could never arrive, so the check is skipped rather than blocking
    every signup; the owner then chooses a password on the signup form.
    """
    value = get_signup_settings().get("require_email_verification")
    required = True if value is None else bool(cint(value))
    return required and is_outgoing_email_configured()


def is_outgoing_email_configured() -> bool:
    """True when ``frappe.sendmail`` has an outgoing account and mail is not muted."""
    # Muted mail resolves to a dummy account that sends nothing.
    if frappe.flags.mute_emails or frappe.conf.get("mute_emails"):
        return False
    try:
        from frappe.email.doctype.email_account.email_account import EmailAccount

        return bool(EmailAccount.find_outgoing())
    except Exception:
        return False


OWNER_PASSWORD_MIN_LENGTH = 8
# Set by provisioning only, once the tenant's own records exist.
REGISTRATION_RESULT_FIELDS = ("company", "company_admin", "subscription", "payment", "provisioning_job")


def _clean_owner_password(password, confirm=None) -> str:
    """Validate the signup password. ``confirm`` is checked unless it is None."""
    password = password if isinstance(password, str) else ""
    if len(password) < OWNER_PASSWORD_MIN_LENGTH:
        frappe.throw(
            _("Password must be at least {0} characters.").format(OWNER_PASSWORD_MIN_LENGTH),
            SignupValidationError,
        )
    if len(password) > 128:
        frappe.throw(_("Password is too long."), SignupValidationError)
    if confirm is not None and confirm != password:
        frappe.throw(_("Passwords do not match."), SignupValidationError)
    return password


def _check_owner_password_policy(password: str, owner_name: str, owner_email: str) -> None:
    """Apply the site's password policy at signup, as Frappe will when it creates the User.

    Checking only at provisioning failed the whole tenant setup after the owner had
    left the page. Same test and inputs as ``User.password_strength_test``.
    """
    from frappe.core.doctype.user.user import test_password_strength

    result = test_password_strength(password, user_data=(owner_name, None, None, owner_email, None)) or {}
    feedback = result.get("feedback") or {}
    if not feedback or feedback.get("password_policy_validation_passed"):
        return
    parts = [feedback.get("warning") or ""] + list(feedback.get("suggestions") or [])
    detail = " ".join(part.strip() for part in parts if part and part.strip())
    message = _("Please choose a stronger password.")
    frappe.throw(f"{message} {detail}".strip(), SignupValidationError)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=_signup_rate_limit, seconds=60 * 60)
def public_signup(
    business_name: str,
    owner_email: str,
    owner_name: str,
    plan: str,
    billing_cycle: str = "Monthly",
    captcha_token: str | None = None,
    owner_phone: str | None = None,
    module: str | None = None,
    owner_password: str | None = None,
    owner_password_confirm: str | None = None,
    start_mode: str | None = None,
    coupon_code: str | None = None,
    pos_addon: str | None = None,
    service_package: str | None = None,
):
    verify_signup_captcha(captcha_token)
    registration = create_registration(
        business_name=business_name,
        owner_email=owner_email,
        owner_name=owner_name,
        plan=plan,
        billing_cycle=billing_cycle,
        owner_phone=owner_phone,
        saas_module=module,
        owner_password=owner_password,
        # The form always posts the confirm field; a missing one must not match.
        owner_password_confirm=owner_password_confirm or "",
        start_mode=start_mode,
        coupon_code=coupon_code,
        pos_addon=pos_addon,
        service_package=service_package,
    )
    send_registration_verification(registration)
    # With both checks switched off there is nothing to wait for.
    _start_provisioning_if_verified(registration)
    phone_required = bool(registration.phone_verification_required)
    email_required = bool(registration.email_verification_required)
    if phone_required and email_required:
        message = _(
            "Signup received. Enter the code we sent by SMS, then open the verification link in your email."
        )
    elif phone_required:
        message = _("Signup received. Enter the code we sent by SMS to continue.")
    elif email_required:
        message = _("Signup received. Check your email and open the verification link to continue.")
    else:
        message = _(
            "Signup received. We are creating your workspace now. Sign in with your email and the password you chose."
        )
    return {
        "ok": True,
        "registration": registration.name,
        "email_verification_required": email_required,
        "phone_verification_required": phone_required,
        "message": message,
    }


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
@rate_limit(limit=_verify_rate_limit, seconds=60 * 60)
def verify_registration_email(key: str):
    registration = confirm_registration_email(key)
    # GET requests are not committed by Frappe; the verification link is a GET.
    frappe.db.commit()
    phone_pending = bool(registration.phone_verification_required and not registration.phone_verified)
    request = getattr(frappe.local, "request", None)
    if request is not None and request.method == "GET":
        from werkzeug.utils import redirect

        query = {"verified": "1", "registration": registration.name}
        if phone_pending:
            query["phone_pending"] = "1"
        if registration.get("saas_module"):
            query["module"] = registration.saas_module
        return redirect(f"/reckonerp-signup?{urlencode(query)}")
    return {
        "ok": True,
        "phone_verification_pending": phone_pending,
        "message": _("Email verified. Enter the SMS code to finish verification.")
        if phone_pending
        else _("Email verified. Your workspace is being prepared."),
    }


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=_verify_rate_limit, seconds=60 * 60)
def verify_registration_phone(registration: str, otp: str):
    try:
        doc = confirm_registration_phone(registration, otp)
    except InvalidOTPError:
        # Keep the failed-attempt count even though this request fails.
        frappe.db.commit()
        raise
    email_pending = not doc.email_verified
    return {
        "ok": True,
        "email_verification_pending": email_pending,
        "message": _("Phone verified. Open the verification link in your email to continue.")
        if email_pending
        else _("Phone verified. Your workspace is being prepared."),
    }


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=_verify_rate_limit, seconds=60 * 60)
def resend_registration_otp(registration: str):
    resend_registration_phone_otp(registration)
    return {"ok": True, "message": _("A new code has been sent by SMS.")}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=_verify_rate_limit, seconds=60 * 60)
def resend_registration_email(registration: str):
    resend_registration_verification_email(registration)
    return {"ok": True, "message": _("A new verification link has been sent to your email.")}


def _status_rate_limit() -> int:
    # The signup page polls this while the owner verifies, so allow more calls.
    return _verify_rate_limit() * 10


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
@rate_limit(limit=_status_rate_limit, seconds=60 * 60)
def get_registration_verification_status(registration: str):
    return registration_verification_status(registration)


REGISTRATION_STAGES = {
    "Pending Verification": "verify",
    "Awaiting Payment": "payment",
    "Provisioning": "provisioning",
    "Pending Payment": "ready",
    "Active": "ready",
    "Failed": "failed",
}


def registration_verification_status(registration: str) -> dict:
    """Progress of a signup for the public page. Only booleans, never contact details."""
    row = None
    if isinstance(registration, str) and registration:
        row = frappe.db.get_value(
            "SaaS Registration",
            registration,
            [
                "status",
                "email_verification_required",
                "email_verified",
                "phone_verification_required",
                "phone_verified",
            ],
            as_dict=True,
        )
    if not row:
        frappe.throw(_("This verification request is invalid or has expired."), SignupValidationError)
    result = {
        "stage": REGISTRATION_STAGES.get(row.status, "closed"),
        "email_required": row.email_verification_required is None
        or bool(row.email_verification_required),
        "email_verified": bool(row.email_verified),
        "phone_required": bool(row.phone_verification_required),
        "phone_verified": bool(row.phone_verified),
    }
    if result["stage"] == "payment":
        result["payment"] = signup_payment_info(registration)
    return result


def resend_registration_verification_email(registration: str):
    """Send a fresh email link. The previous link stops working."""
    invalid = _("This verification request is invalid or has expired.")
    name = None
    if isinstance(registration, str) and registration:
        name = frappe.db.get_value(
            "SaaS Registration",
            {"name": registration, "status": "Pending Verification", "email_verified": 0},
            "name",
        )
    if not name:
        frappe.throw(invalid, SignupValidationError)
    doc = frappe.get_doc("SaaS Registration", name, for_update=True)
    if _verification_expired(doc):
        doc.db_set({"status": "Cancelled", "email_verification_hash": None, "phone_otp_hash": None})
        frappe.throw(invalid, SignupValidationError)

    cooldown_key = f"reckon_saas_email_resend_cooldown::{name}"
    count_key = f"reckon_saas_email_resend_count::{name}"
    if frappe.cache.get_value(cooldown_key):
        frappe.throw(_("Please wait before requesting another email."), OTPThrottledError)
    sent = cint(frappe.cache.get_value(count_key))
    if sent >= OTP_MAX_RESENDS:
        frappe.throw(_("Too many emails requested. Please sign up again later."), OTPThrottledError)

    token = frappe.generate_hash(length=32)
    doc.db_set("email_verification_hash", _hash_token(token))
    _send_verification_email(doc, token)
    cooldown = cint(get_signup_settings().otp_resend_cooldown_seconds) or 60
    frappe.cache.set_value(cooldown_key, 1, expires_in_sec=cooldown)
    frappe.cache.set_value(
        count_key, sent + 1, expires_in_sec=REGISTRATION_VERIFICATION_TTL_HOURS * 3600
    )
    return doc


def verify_signup_captcha(token: str | None) -> None:
    """Run the signup captcha verifiers.

    The simple sum runs when it is the type chosen in SaaS Platform Settings;
    otherwise Google reCAPTCHA runs when its keys are set there. Apps
    can add verifiers with the ``reckon_saas_signup_captcha_verifier`` hook; each
    is called as ``verifier(token=..., ip=...)`` and must return truthy. When
    captcha is required (settings or ``reckon_saas_require_captcha`` in site
    config) and no verifier is available, signups are refused.
    """
    verifiers = []
    if is_simple_sum():
        verifiers.append(verify_simple_sum)
    elif is_recaptcha_configured():
        verifiers.append(verify_recaptcha)
    verifiers.extend(frappe.get_attr(path) for path in frappe.get_hooks("reckon_saas_signup_captcha_verifier") or [])
    if not verifiers:
        if cint(get_signup_settings().require_captcha) or cint(frappe.conf.get("reckon_saas_require_captcha")):
            frappe.throw(_("Signup is temporarily unavailable."), SignupUnavailableError)
        return

    ip = getattr(frappe.local, "request_ip", None)
    for verifier in verifiers:
        if not verifier(token=token, ip=ip):
            frappe.throw(_("Captcha verification failed. Please try again."), SignupValidationError)


@frappe.whitelist()
def verify_payment_manual(payment: str, reference: str | None = None):
    _require_vendor()
    return verify_payment(payment, reference=reference).name


@frappe.whitelist()
def retry_tenant_seed_job(company: str):
    _require_vendor()
    return run_tenant_seed_job(company).name


@frappe.whitelist(methods=["POST"])
def reset_signup_rate_limits() -> int:
    """Clear every IP's signup and verification counters. Vendor only."""
    _require_vendor()
    # frappe.rate_limiter stores counters as ``rl:<method path>:<identity>``.
    keys = frappe.cache.get_keys(RATE_LIMIT_KEY_PREFIX) or []
    if keys:
        frappe.cache.delete_keys(RATE_LIMIT_KEY_PREFIX)
    return len(keys)


@frappe.whitelist()
def retry_registration_provisioning(registration: str):
    _require_vendor()
    status = frappe.db.get_value("SaaS Registration", registration, "status")
    if status != "Failed":
        frappe.throw(_("Only failed registrations can be retried."), SignupValidationError)
    frappe.db.set_value("SaaS Registration", registration, "status", "Provisioning")
    enqueue_registration_provisioning(registration)
    return registration


@frappe.whitelist()
def get_subscription_summary():
    tenant = resolve_tenant()
    subscription = get_company_subscription(tenant.company)
    if not subscription:
        return {"company": tenant.company, "status": "Missing", "modules": []}

    payment = _latest_payment(subscription.name)
    job = frappe.db.get_value(
        "Tenant Provisioning Job",
        {"company": tenant.company, "seed_version": CURRENT_SEED_VERSION},
        ["name", "status", "current_step", "error"],
        as_dict=True,
    )
    modules = get_company_module_subscriptions(tenant.company)
    for row in modules:
        row["payment"] = _latest_payment(row["name"])
        row["landing_route"] = "/" + get_landing_workspace(row.get("saas_module")).lstrip("/")
    billing = subscription_billing_state(subscription)
    return {
        "company": tenant.company,
        "subscription": subscription.name,
        "saas_module": subscription.saas_module,
        "module_name": module_label(subscription.saas_module),
        "status": subscription.status,
        "plan": subscription.plan,
        "price": subscription.price,
        "currency": subscription.currency,
        "end_date": subscription.end_date,
        "grace_until": subscription.grace_until,
        "trial_end_date": subscription.get("trial_end_date"),
        "billing": billing,
        "payment": payment,
        "provisioning": job,
        "modules": modules,
        "has_dues": any(row["billing"]["dues"] for row in modules),
        "operational_access": _has_operational_access(tenant.company),
    }


def _latest_payment(subscription: str):
    return frappe.db.get_value(
        "SaaS Payment",
        {"subscription": subscription},
        ["name", "status", "amount", "currency", "gateway_provider", "gateway_reference"],
        as_dict=True,
        order_by="creation desc",
    )


_EMAIL = re.compile(r"[^@\s<>]+@[^@\s<>]+\.[^@\s<>]{2,}")
PAYMENT_PROVIDERS = ("bKash", "Nagad", "Rocket", "Bank Transfer", "Cash", "Other")
MAX_PAYMENT_REFERENCE_LENGTH = 140


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def submit_payment_reference(subscription: str, reference: str, provider: str | None = None):
    """A tenant reports a payment (e.g. a bKash transaction ID) for the vendor to verify.

    Reachable while the gate blocks the tenant, so a tenant with dues can pay.
    One open payment per subscription: a new reference replaces the old one.
    """
    tenant = resolve_tenant()
    reference = reference.strip() if isinstance(reference, str) else ""
    provider = provider.strip() if isinstance(provider, str) and provider.strip() else "Other"
    if not reference or len(reference) > MAX_PAYMENT_REFERENCE_LENGTH or _UNSAFE_NAME_CHARACTERS.search(
        reference
    ):
        frappe.throw(_("Please enter the payment transaction reference."), SignupValidationError)
    if provider not in (*PAYMENT_PROVIDERS, "Payoneer", "Wire Transfer"):
        frappe.throw(_("Please select a payment method."), SignupValidationError)

    row = frappe.db.get_value(
        "SaaS Subscription",
        subscription,
        ["name", "company", "price", "discount_amount", "service_amount", "currency", "status"],
        as_dict=True,
    ) if isinstance(subscription, str) and subscription else None
    if not row or row.company != tenant.company:
        frappe.throw(_("Subscription not found."), frappe.PermissionError)
    if row.status in HARD_BLOCKED_STATUSES:
        frappe.throw(_("This subscription is closed. Please contact support."), SignupValidationError)

    pending = frappe.db.get_value(
        "SaaS Payment", {"subscription": row.name, "status": "Pending Verification"}, "name"
    )
    if pending:
        payment = frappe.get_doc("SaaS Payment", pending)
        payment.gateway_provider = provider
        payment.gateway_reference = reference
        payment.save(ignore_permissions=True)
    else:
        payment = frappe.get_doc(
            {
                "doctype": "SaaS Payment",
                "subscription": row.name,
                "company": row.company,
                "amount": first_payment_due(row),
                "currency": row.currency,
                "status": "Pending Verification",
                "gateway_provider": provider,
                "gateway_reference": reference,
            }
        ).insert(ignore_permissions=True)
    return {
        "ok": True,
        "payment": payment.name,
        "message": _("Thank you. We will verify your payment and unlock your workspace."),
    }


CLOSED_SUBSCRIPTION_STATUSES = frozenset({"Expired", "Cancelled"})


def _open_module_keys(company: str) -> set[str]:
    """Modules the company already holds through a subscription that is not closed."""
    from reckon_saas_platform.entitlements import parse_covered_modules
    from reckon_saas_platform.vendor import all_module_keys, is_vendor_company

    if is_vendor_company(company):
        return all_module_keys()

    keys: set[str] = set()
    for row in frappe.get_all(
        "SaaS Subscription",
        filters={"company": company},
        fields=["saas_module", "covered_modules", "status"],
        ignore_permissions=True,
    ):
        if row.get("status") in CLOSED_SUBSCRIPTION_STATUSES:
            continue
        if row.get("saas_module"):
            keys.add(row.saas_module)
        keys |= parse_covered_modules(row.get("covered_modules"))
    return keys


def get_addable_modules(company: str) -> list[dict]:
    """Modules on sale that the company does not have yet, with their plans, for the Subscription page."""
    from reckon_saas_platform import marketing

    held = _open_module_keys(company)
    # Offer plans in the currency the company already pays in, where the module has them.
    currency = frappe.db.get_value(
        "SaaS Subscription", {"company": company, "status": ["not in", list(CLOSED_SUBSCRIPTION_STATUSES)]}, "currency"
    )
    return [
        {
            "key": m["key"],
            "name": m["name"],
            "tagline": m["tagline"],
            "plans": (m.get("plans_by_currency") or {}).get(currency) or m["plans"],
            "cycles": plan_cycles((m.get("plans_by_currency") or {}).get(currency) or m["plans"]),
            "url": m["url"],
        }
        for m in marketing.get_modules()
        if m["key"] not in held and m["plans"] and not held & {c for p in m["plans"] for c in p.get("covered", [])}
    ]


CYCLE_ORDER = ("Monthly", "Quarterly", "Yearly")
_TIER_WORDS = re.compile(r"\b(Basic|Starter|Standard|Pro|Professional|Advanced|Enterprise)\b", re.I)


def plan_tier(plan_name: str) -> str:
    """The short tier label of a plan: "Standard - Accounts (USD, Yearly)" is "Standard"."""
    match = _TIER_WORDS.search(plan_name or "")
    return match.group(1).title() if match else re.sub(r"\s*\([^)]*\)\s*$", "", plan_name or "").strip()


def plan_cycles(plans: list[dict]) -> list[dict]:
    """A module's plans as ``[{"cycle": "Monthly", "plans": [...]}, {"cycle": "Yearly", ...}]``, one card per tier."""
    groups: dict[str, list[dict]] = {}
    for plan in plans:
        groups.setdefault(plan.get("cycle") or "Monthly", []).append({**plan, "tier": plan_tier(plan.get("name"))})
    return [
        {"cycle": cycle, "plans": groups[cycle]}
        for cycle in sorted(groups, key=lambda c: CYCLE_ORDER.index(c) if c in CYCLE_ORDER else len(CYCLE_ORDER))
    ]


def _require_company_admin(tenant) -> None:
    role = frappe.db.get_value(
        "Tenant User Assignment", {"user": tenant.user, "company": tenant.company, "active": 1}, "role_profile"
    )
    if role != "Company Admin":
        frappe.throw(_("Only the company admin can add a module."), frappe.PermissionError)


def seed_added_module(company: str, module_key: str) -> bool:
    """Give a new module its starting data. The handlers are get-or-create, so a repeat is safe."""
    savepoint = "reckon_saas_seed_added_module"
    frappe.db.savepoint(savepoint)
    try:
        for handler_path in get_seed_handlers({module_key}):
            frappe.get_attr(handler_path)(company=company, seed_version=CURRENT_SEED_VERSION)
    except Exception:
        _rollback_to(savepoint)
        frappe.log_error(title=f"Seeding {module_key} for {company} failed", message=frappe.get_traceback())
        return False
    return True


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60 * 60)
def add_module_subscription(plan: str, billing_cycle: str | None = None, coupon_code: str | None = None):
    """The company admin subscribes the company to one more module.

    The new module gets its own subscription, payment and invoice. With a trial it opens at once;
    otherwise it opens when the payment is verified (or during the plan's grace days), exactly as at signup.
    """
    tenant = resolve_tenant()
    _require_company_admin(tenant)
    plan_row = (
        frappe.db.get_value(
            "SaaS Plan", plan, ["name", "enabled", "saas_module", "billing_cycle"], as_dict=True
        )
        if isinstance(plan, str) and plan
        else None
    )
    if not plan_row or not plan_row.enabled or not plan_row.saas_module:
        frappe.throw(_("Please select a valid plan."), SignupValidationError)
    module_key = plan_row.saas_module
    if not get_module_definition(module_key) or not frappe.db.get_value("SaaS Module", module_key, "enabled"):
        frappe.throw(_("This module is not available right now."), SignupValidationError)
    open_keys = _open_module_keys(tenant.company)
    if module_key in open_keys:
        frappe.throw(_("Your company already has this module."), SignupValidationError)
    included = plan_covered_modules(frappe.db.get_value("SaaS Plan", plan_row.name, ["saas_module", "covered_modules"], as_dict=True))
    if open_keys & set(included):
        frappe.throw(_("Your company already has a module this plan includes."), SignupValidationError)
    from reckon_saas_platform.plan_billing import cycle_for

    cycle = cycle_for(
        frappe.db.get_value("SaaS Plan", plan_row.name, ["billing_cycle", "allow_yearly_payment", "yearly_months_charged"], as_dict=True),
        billing_cycle,
    )
    coupon = None
    if coupon_code and str(coupon_code).strip():
        from reckon_saas_platform import coupons

        coupon = coupons.get_valid(coupon_code, plan_row.name, cycle).name

    savepoint = "reckon_saas_add_module"
    frappe.db.savepoint(savepoint)
    try:
        plan_doc = frappe.get_doc("SaaS Plan", plan_row.name)
        subscription = _create_registration_subscription(
            frappe._dict(name=None, billing_cycle=cycle, coupon=coupon), plan_doc, tenant.company, tenant.user
        )
        if coupon:
            from reckon_saas_platform import coupons

            coupons.redeem(coupon)
        payment = frappe.get_doc(
            {
                "doctype": "SaaS Payment",
                "subscription": subscription.name,
                "company": tenant.company,
                "amount": first_payment_due(subscription, plan_doc.price),
                "currency": plan_doc.currency,
                "status": "Pending Verification",
            }
        ).insert(ignore_permissions=True)
    except Exception:
        _rollback_to(savepoint)
        raise
    invalidate_operational_access_cache(tenant.company)

    seeded = all([seed_added_module(tenant.company, key) for key in [module_key, *included]])
    try:
        _reconcile_company_users(tenant.company)
    except Exception:
        frappe.log_error(frappe.get_traceback(), f"Reconcile users after adding {module_key}")
    frappe.enqueue(
        "reckon_saas_platform.invoices.issue_and_send",
        subscription=subscription.name,
        queue="short",
        enqueue_after_commit=True,
    )
    opens_now = subscription.status == "Trial"
    return {
        "ok": True,
        "subscription": subscription.name,
        "payment": payment.name,
        "seeded": seeded,
        "message": (
            _("{0} is added with a free trial. Your invoice is on its way.").format(module_label(module_key))
            if opens_now
            else _("{0} is added. Pay the invoice and report the transaction below; it opens once the payment is verified.").format(
                module_label(module_key)
            )
        ),
    }


@frappe.whitelist()
def get_vendor_saas_summary():
    _require_vendor()
    return {
        "modules": frappe.db.count("SaaS Module", {"enabled": 1}),
        "plans": frappe.db.count("SaaS Plan"),
        "registrations": frappe.db.count("SaaS Registration"),
        "registrations_failed": frappe.db.count("SaaS Registration", {"status": "Failed"}),
        "subscriptions": frappe.db.count("SaaS Subscription"),
        "subscriptions_active": frappe.db.count(
            "SaaS Subscription", {"status": ["in", sorted(SAAS_ACTIVE_STATUSES)]}
        ),
        "payments_pending": frappe.db.count("SaaS Payment", {"status": "Pending Verification"}),
        "seed_jobs_pending": frappe.db.count("Tenant Provisioning Job", {"status": ["!=", "Complete"]}),
    }


@frappe.whitelist(methods=["POST"])
def set_plans_enabled(plans, enabled=1) -> dict:
    """Switch plans on or off (vendor only). Switching off hides a plan from pricing and signup; subscriptions already running keep going."""
    _require_vendor()
    if isinstance(plans, str):
        try:
            plans = frappe.parse_json(plans)
        except Exception:
            plans = [plans]
    names = [str(n) for n in (plans or [])][:100]
    value = 1 if int(enabled or 0) else 0
    changed = 0
    for name in names:
        if not frappe.db.exists("SaaS Plan", name):
            continue
        doc = frappe.get_doc("SaaS Plan", name)
        if int(doc.enabled or 0) != value:
            doc.enabled = value
            doc.save(ignore_permissions=True)
            changed += 1
    return {"changed": changed, "enabled": value}


@frappe.whitelist()
def get_vendor_dashboard() -> dict:
    """Everything the vendor dashboards show: Desk page and /reckon-saas-admin.

    Every plan, registration, subscription and payment row carries ``saas_module``
    and its label ``module_name``; subscriptions also carry their ``billing`` state.
    """
    _require_vendor()
    data = _vendor_dashboard_rows()
    labels = get_module_labels()
    for key in ("plans", "registrations", "subscriptions"):
        _with_module_labels(data[key], labels)
    modules_by_subscription = {}
    subscription_names = sorted({p.subscription for p in data["pending_payments"] if p.subscription})
    if subscription_names:
        modules_by_subscription = {
            row.name: row.saas_module
            for row in frappe.get_all(
                "SaaS Subscription",
                filters={"name": ["in", subscription_names]},
                fields=["name", "saas_module"],
                ignore_permissions=True,
            )
        }
    for payment in data["pending_payments"]:
        payment["saas_module"] = modules_by_subscription.get(payment.subscription) or ""
    _with_module_labels(data["pending_payments"], labels)
    for subscription in data["subscriptions"]:
        subscription["billing"] = subscription_billing_state(subscription)
    return data


def _vendor_dashboard_rows() -> dict:
    return {
        "summary": get_vendor_saas_summary(),
        "modules": frappe.get_all(
            "SaaS Module",
            fields=["name", "module_name", "enabled", "app_name", "description"],
            order_by="module_name asc",
            ignore_permissions=True,
        ),
        "module_stats": _module_stats(),
        "plans": frappe.get_all(
            "SaaS Plan",
            fields=[
                "name",
                "plan_name",
                "saas_module",
                "enabled",
                "price",
                "currency",
                "billing_cycle",
                "trial_days",
                "grace_days",
                "allow_yearly_payment",
                "yearly_months_charged",
            ],
            ignore_permissions=True,
            order_by="saas_module asc, price asc",
        ),
        "pending_payments": frappe.get_all(
            "SaaS Payment",
            filters={"status": "Pending Verification"},
            fields=[
                "name",
                "company",
                "amount",
                "currency",
                "gateway_provider",
                "gateway_reference",
                "subscription",
                "creation",
            ],
            ignore_permissions=True,
            order_by="creation desc",
        ),
        "seed_jobs": frappe.get_all(
            "Tenant Provisioning Job",
            fields=["name", "company", "seed_version", "status", "current_step", "error"],
            ignore_permissions=True,
            order_by="modified desc",
            limit=20,
        ),
        "registrations": frappe.get_all(
            "SaaS Registration",
            fields=[
                "name",
                "business_name",
                "owner_email",
                "owner_phone",
                "saas_module",
                "plan",
                "status",
                "email_verified",
                "phone_verification_required",
                "phone_verified",
                "error",
                "company",
                "payment",
                "provisioning_job",
                "creation",
            ],
            ignore_permissions=True,
            order_by="creation desc",
            limit=20,
        ),
        "subscriptions": frappe.get_all(
            "SaaS Subscription",
            fields=[
                "name",
                "company",
                "company_admin",
                "saas_module",
                "plan",
                "status",
                "price",
                "currency",
                "start_date",
                "end_date",
                "trial_end_date",
                "grace_until",
                "grace_days",
            ],
            ignore_permissions=True,
            order_by="modified desc",
            limit=20,
        ),
    }


def _module_stats() -> list[dict]:
    """Per-module plan, registration and active-subscription counts."""
    stats = {}
    for module in frappe.get_all("SaaS Module", fields=["name", "module_name"], ignore_permissions=True):
        stats[module.name] = {
            "module": module.name,
            "module_name": module.module_name,
            "plans": 0,
            "registrations": 0,
            "active_subscriptions": 0,
        }
    queries = (
        ("plans", "SaaS Plan", {}),
        ("registrations", "SaaS Registration", {}),
        ("active_subscriptions", "SaaS Subscription", {"status": ["in", sorted(SAAS_ACTIVE_STATUSES)]}),
    )
    for key, doctype, filters in queries:
        # Count in Python: Frappe v16 rejects SQL functions written as field
        # strings ("count(name)"), and the v16 dict syntax does not exist in v15.
        modules = frappe.get_all(
            doctype, filters=filters, pluck="saas_module", ignore_permissions=True
        )
        for module, total in Counter(modules).items():
            if module in stats:
                stats[module][key] = total
    return list(stats.values())


def get_company_module_subscriptions(company: str) -> list[dict]:
    """The company's latest subscription per module, with whether it is active."""
    rows = frappe.get_all(
        "SaaS Subscription",
        filters={"company": company},
        fields=[
            "name",
            "saas_module",
            "plan",
            "status",
            "billing_cycle",
            "price",
            "currency",
            "start_date",
            "end_date",
            "trial_end_date",
            "grace_until",
            "grace_days",
            "pos_addon",
        ],
        order_by="creation desc",
        ignore_permissions=True,
    )
    latest = {}
    for row in rows:
        latest.setdefault(row.saas_module or "", row)
    labels = get_module_labels()
    result = []
    for row in latest.values():
        billing = subscription_billing_state(row)
        result.append(
            {
                **row,
                "module_name": module_label(row.saas_module, labels),
                "billing": billing,
                "active": billing["access"],
            }
        )
    return result


def get_module_labels() -> dict[str, str]:
    """``{module_key: module_name}`` for every SaaS Module, enabled or not."""
    return {
        row.name: row.module_name or row.name
        for row in frappe.get_all(
            "SaaS Module", fields=["name", "module_name"], ignore_permissions=True
        )
    }


def module_label(module_key: str | None, labels: dict[str, str] | None = None) -> str:
    if not module_key:
        return ""
    labels = get_module_labels() if labels is None else labels
    return labels.get(module_key) or module_key


def _with_module_labels(rows: list[dict], labels: dict[str, str]) -> list[dict]:
    for row in rows:
        row["module_name"] = module_label(row.get("saas_module"), labels)
    return rows


def get_user_home_page(user: str):
    if not user or user == "Guest":
        return "reckonerp-signup"
    if is_vendor_user(user):
        return "reckon-saas-admin"

    companies = get_user_companies(user)
    if len(companies) != 1:
        return "reckonerp-subscription"
    if not has_operational_access(companies[0]):
        return "reckonerp-subscription"
    from reckon_saas_platform.vendor import is_vendor_company

    if is_vendor_company(companies[0]):
        return "desk"  # staff of the admin company hold every module: Desk opens each person's own default app
    # Land in a module the person was given: the default module is only theirs when their access includes it.
    from reckon_saas_platform.module_registry import get_default_module_key, get_saas_modules
    from reckon_saas_platform.user_modules import landing_module

    key = landing_module(get_user_module_keys(user), [m.get("key") for m in get_saas_modules()], get_default_module_key())
    return get_landing_workspace(key)


def create_registration(
    *,
    business_name: str,
    owner_email: str,
    owner_name: str,
    plan: str,
    billing_cycle: str = "Monthly",
    owner_phone: str | None = None,
    saas_module: str | None = None,
    owner_password: str | None = None,
    owner_password_confirm: str | None = None,
    start_mode: str | None = None,
    coupon_code: str | None = None,
    pos_addon: str | None = None,
    service_package: str | None = None,
):
    """Record a signup request without touching Company or User.

    The registration stays ``Pending Verification`` until the owner proves control
    of the email address and, when SaaS Platform Settings require it, of the
    mobile number (SMS one-time code). Only then does :func:`provision_registration`
    create the tenant, and it refuses to reuse any Company or User that exists.
    The email token and SMS code are exposed on ``registration.flags`` only.
    """
    business_name = _clean_name(business_name, _("Business Name"))
    owner_name = _clean_name(owner_name, _("Owner Name"))
    owner_email = _clean_email(owner_email)
    plan = (plan or "").strip() if isinstance(plan, str) else ""
    billing_cycle = (billing_cycle or "Monthly").strip() if isinstance(billing_cycle, str) else ""

    # The mobile number is always required, written with its country code (+880..., +1...).
    phone = normalize_international_mobile(owner_phone or "")
    if not phone:
        frappe.throw(
            _("Enter your mobile number with the country code, for example +8801XXXXXXXXX or +1 555 123 4567."),
            SignupValidationError,
        )
    # The SMS code is sent to Bangladesh numbers only; a number from another country is checked by email.
    phone_required = bool(cint(get_signup_settings().require_phone_verification)) and phone.startswith("880")
    if phone_required and not is_sms_configured():
        frappe.throw(_("Signup is temporarily unavailable."), SignupUnavailableError)

    if billing_cycle not in BILLING_CYCLES:
        frappe.throw(_("Please select a valid billing cycle."), SignupValidationError)
    plan_row = (
        frappe.db.get_value("SaaS Plan", plan, ["enabled", "saas_module", "billing_cycle", "allow_yearly_payment", "yearly_months_charged", "currency"], as_dict=True)
        if plan
        else None
    )
    if not plan_row or not plan_row.enabled:
        frappe.throw(_("Please select a valid SaaS plan."), SignupValidationError)
    from reckon_saas_platform.plan_billing import cycle_for

    billing_cycle = cycle_for(plan_row, billing_cycle)
    if plan_row.saas_module and not frappe.db.get_value("SaaS Module", plan_row.saas_module, "enabled"):
        frappe.throw(_("This module is not available for signup."), SignupValidationError)
    # A module-specific signup page (?module=<key>) may only sell that module's plans.
    if saas_module and isinstance(saas_module, str) and saas_module.strip():
        if plan_row.saas_module != saas_module.strip():
            frappe.throw(_("Please select a plan for this module."), SignupValidationError)

    coupon = None
    if coupon_code and str(coupon_code).strip():
        from reckon_saas_platform import coupons

        coupon = coupons.get_valid(coupon_code, plan, billing_cycle).name

    _assert_signup_identity_available(business_name, owner_email, owner_phone=phone)

    email_required = email_verification_required()
    # Without the email check the address is trusted as typed and no email is
    # sent at all, so the owner signs in with the password chosen here.
    password = None if email_required else _clean_owner_password(owner_password, owner_password_confirm)
    if password:
        _check_owner_password_policy(password, owner_name, owner_email)
    token = frappe.generate_hash(length=32) if email_required else None
    values = {
        "doctype": "SaaS Registration",
        "business_name": business_name,
        "owner_email": owner_email,
        "owner_name": owner_name,
        "owner_phone": phone,
        "plan": plan,
        "saas_module": plan_row.saas_module,
        # A plan bills monthly, or yearly when it offers paying a year at once and the buyer chose that.
        "billing_cycle": billing_cycle,
        "start_mode": "Pay Now" if str(start_mode or "").strip().lower() in ("pay", "pay now", "pay_now") else "Free Trial",
        "status": "Pending Verification",
        "coupon": coupon,
        **_service_terms(service_package, plan_row.get("currency")),
        # Ticked on a plan that offers POS; ignored on any other plan.
        "pos_addon": 1 if (str(pos_addon or "").lower() in ("1", "true", "on", "yes") and _plan_offers_pos(plan)) else 0,
        "email_verification_required": 1 if email_required else 0,
        "email_verified": 0 if email_required else 1,
        "email_verification_hash": _hash_token(token) if token else None,
        "verification_sent_on": now_datetime(),
        "verified_on": None if email_required else now_datetime(),
        "phone_verification_required": 1 if phone_required else 0,
        "phone_verified": 0,
        # Blank, not missing: on insert Frappe fills missing Link fields from the
        # user and global defaults, which put the vendor's own Company here. Only
        # provisioning sets these, to the records it created.
        **{field: "" for field in REGISTRATION_RESULT_FIELDS},
    }
    if password:
        # A Password field: Frappe keeps it encrypted in __Auth, not on the row.
        values["owner_password"] = password
    otp = None
    if phone_required:
        otp = _new_otp()
        values.update(
            {
                "phone_otp_hash": _hash_otp(otp),
                "phone_otp_sent_on": now_datetime(),
                "phone_otp_attempts": 0,
                "phone_otp_resends": 0,
            }
        )
    registration = frappe.get_doc(values).insert(ignore_permissions=True)
    if coupon:
        from reckon_saas_platform import coupons

        coupons.redeem(coupon)
    registration.flags.verification_token = token
    registration.flags.phone_otp = otp
    return registration


def send_registration_verification(registration) -> None:
    """Send the email link and, when required, the SMS code for a new registration."""
    otp = registration.flags.get("phone_otp")
    if otp:
        _send_otp_sms(registration.owner_phone, otp)

    token = registration.flags.get("verification_token")
    if token:
        _send_verification_email(registration, token)


def _send_verification_email(registration, token: str) -> None:
    link = get_url(f"/api/method/reckon_saas_platform.saas.verify_registration_email?key={token}")
    frappe.sendmail(
        recipients=[registration.owner_email],
        subject=_("Verify your Reckon ERP signup"),
        message=_(
            "Hello {0},<br><br>Open this link to verify your email and create the "
            "workspace for {1}:<br><a href=\"{2}\">{2}</a><br><br>The link expires in {3} hours."
        ).format(
            frappe.utils.escape_html(registration.owner_name or registration.owner_email),
            frappe.utils.escape_html(registration.business_name),
            link,
            REGISTRATION_VERIFICATION_TTL_HOURS,
        ),
        reference_doctype="SaaS Registration",
        reference_name=registration.name,
    )


def confirm_registration_email(key: str):
    """Mark the email verified; start provisioning once every check has passed."""
    if not key or not isinstance(key, str):
        frappe.throw(_("The verification link is invalid or has expired."), SignupValidationError)

    name = frappe.db.get_value(
        "SaaS Registration",
        {"email_verification_hash": _hash_token(key), "status": "Pending Verification"},
        "name",
    )
    if not name:
        frappe.throw(_("The verification link is invalid or has expired."), SignupValidationError)

    registration = frappe.get_doc("SaaS Registration", name, for_update=True)
    if _verification_expired(registration):
        registration.db_set({"status": "Cancelled", "email_verification_hash": None})
        frappe.throw(_("The verification link is invalid or has expired."), SignupValidationError)

    registration.db_set(
        {
            "email_verified": 1,
            "verified_on": now_datetime(),
            "email_verification_hash": None,
            "error": "",
        }
    )
    _start_provisioning_if_verified(registration)
    return registration


def confirm_registration_phone(registration: str, otp: str):
    """Check the SMS code. A wrong code counts against the attempt limit."""
    doc = _get_pending_phone_registration(registration)
    settings = get_signup_settings()
    max_attempts = cint(settings.otp_max_attempts) or 5
    if cint(doc.phone_otp_attempts) >= max_attempts:
        frappe.throw(_("Too many incorrect codes. Request a new code."), OTPThrottledError)
    validity = cint(settings.otp_validity_minutes) or 10
    sent_on = doc.phone_otp_sent_on and get_datetime(doc.phone_otp_sent_on)
    if not sent_on or add_to_date(sent_on, minutes=validity) < now_datetime():
        frappe.throw(_("The code has expired. Request a new code."), SignupValidationError)

    if not isinstance(otp, str) or not _otp_matches(otp.strip(), doc.phone_otp_hash):
        doc.db_set("phone_otp_attempts", cint(doc.phone_otp_attempts) + 1)
        frappe.throw(_("The code is not correct."), InvalidOTPError)

    doc.db_set(
        {
            "phone_verified": 1,
            "phone_verified_on": now_datetime(),
            "phone_otp_hash": None,
            "phone_otp_attempts": 0,
        }
    )
    _start_provisioning_if_verified(doc)
    return doc


def resend_registration_phone_otp(registration: str):
    doc = _get_pending_phone_registration(registration)
    settings = get_signup_settings()
    cooldown = cint(settings.otp_resend_cooldown_seconds)
    sent_on = doc.phone_otp_sent_on and get_datetime(doc.phone_otp_sent_on)
    if sent_on and add_to_date(sent_on, seconds=cooldown) > now_datetime():
        frappe.throw(_("Please wait before requesting another code."), OTPThrottledError)
    if cint(doc.phone_otp_resends) >= OTP_MAX_RESENDS:
        frappe.throw(_("Too many codes requested. Please sign up again later."), OTPThrottledError)

    otp = _new_otp()
    doc.db_set(
        {
            "phone_otp_hash": _hash_otp(otp),
            "phone_otp_sent_on": now_datetime(),
            "phone_otp_attempts": 0,
            "phone_otp_resends": cint(doc.phone_otp_resends) + 1,
        }
    )
    _send_otp_sms(doc.owner_phone, otp)
    return doc


def _get_pending_phone_registration(registration: str):
    invalid = _("This verification request is invalid or has expired.")
    if not registration or not isinstance(registration, str):
        frappe.throw(invalid, SignupValidationError)
    name = frappe.db.get_value(
        "SaaS Registration",
        {
            "name": registration,
            "status": "Pending Verification",
            "phone_verification_required": 1,
            "phone_verified": 0,
        },
        "name",
    )
    if not name:
        frappe.throw(invalid, SignupValidationError)
    doc = frappe.get_doc("SaaS Registration", name, for_update=True)
    if _verification_expired(doc):
        doc.db_set({"status": "Cancelled", "email_verification_hash": None, "phone_otp_hash": None})
        frappe.throw(invalid, SignupValidationError)
    return doc


def _start_provisioning_if_verified(registration) -> None:
    if not registration.email_verified:
        return
    if registration.phone_verification_required and not registration.phone_verified:
        return
    if registration.get("start_mode") == "Pay Now":
        # They chose to pay first: the workspace is created once the payment (or its reference) is in.
        registration.db_set("status", "Awaiting Payment")
        return
    registration.db_set("status", "Provisioning")
    enqueue_registration_provisioning(registration.name)


def mark_registration_paid(registration: str, provider: str, reference: str, event_id: str | None = None):
    """A Pay Now signup has paid (or given its transaction reference): create the workspace."""
    doc = frappe.get_doc("SaaS Registration", registration, for_update=True)
    if doc.status != "Awaiting Payment":
        return doc  # already on its way: a repeated payment event or a double click changes nothing
    doc.db_set(
        {
            "payment_provider": provider,
            "payment_reference": reference,
            "payment_event": event_id or "",
            "status": "Provisioning",
        }
    )
    enqueue_registration_provisioning(doc.name)
    return doc


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=_verify_rate_limit, seconds=60 * 60)
def submit_registration_payment(registration: str, provider: str, reference: str):
    """Pay Now by bKash, Nagad, bank transfer and so on: the transaction reference comes first, then the workspace."""
    reference = (reference or "").strip() if isinstance(reference, str) else ""
    if not reference or len(reference) > 140:
        frappe.throw(_("Enter the transaction ID or reference of your payment."), SignupValidationError)
    if provider not in (*PAYMENT_PROVIDERS, "Payoneer", "Wire Transfer"):
        frappe.throw(_("Choose how you paid."), SignupValidationError)
    if provider in ("Payoneer", "Wire Transfer") and not _EMAIL.fullmatch(reference):
        frappe.throw(_("Enter the email address to send the payment request to."), SignupValidationError)
    status = frappe.db.get_value("SaaS Registration", registration, "status") if isinstance(registration, str) and registration else None
    if status != "Awaiting Payment":
        frappe.throw(_("This signup is not waiting for a payment."), SignupValidationError)
    mark_registration_paid(registration, provider, reference)
    return {"ok": True, "message": _("Thank you. We are creating your workspace now; it opens when we verify your payment.")}


def signup_payment_info(registration: str) -> dict:
    """What the signup page needs to take the first payment: the amount, and how to pay."""
    from reckon_saas_platform import invoices, marketing, paddle, payoneer
    from reckon_saas_platform.plan_billing import plan_variant

    row = frappe.db.get_value(
        "SaaS Registration", registration, ["plan", "billing_cycle", "pos_addon", "service_label", "service_amount"], as_dict=True
    )
    plan = plan_variant(row.plan, row.billing_cycle) if row else None
    if not plan:
        return {}
    from reckon_saas_platform import coupons

    coupon = frappe.db.get_value("SaaS Registration", registration, "coupon")
    coupon_row = frappe.db.get_value(coupons.DOCTYPE, coupon, ["*"], as_dict=True) if coupon else None
    discount = coupons.discount_for(coupon_row, plan.price, plan.currency) if coupon_row else 0
    from reckon_saas_platform import vat

    extras = paddle.checkout_extras(row, row.plan, plan.billing_cycle)
    extra = sum(line["amount"] for line in extras)
    due = vat.with_vat(max(float(plan.price or 0) - discount, 0) + extra, plan.currency, vat.configured_rate())[2]
    vat_note = vat.vat_text(plan.currency)
    by_payoneer = payoneer.pays_plan(plan)
    info = {
        "plan": " + ".join([plan.plan_name or plan.name, *(line["label"] for line in extras)]),
        "amount": invoices.money(due, plan.currency) + (f" (incl. {vat_note})" if vat_note else ""),
        "list_amount": invoices.money(float(plan.price or 0) + extra, plan.currency) if discount else "",
        "coupon": coupon if discount else "",
        "billing_cycle": plan.billing_cycle or "Monthly",
        "currency": plan.currency or "",
        "instructions": payoneer.SIGNUP_TEXT if by_payoneer else payoneer.plan_instructions(plan),
        "providers": list(payoneer.WAYS) if by_payoneer else list(PAYMENT_PROVIDERS),
        "payoneer": by_payoneer,
        "card": None,
    }
    public = marketing.paddle_public()
    price_id = paddle.plan_price_id(plan)
    if public and price_id and paddle.card_payment_available(plan):
        info["card"] = {
            "environment": public["environment"],
            "client_token": public["client_token"],
            "price_id": price_id,
            # POS or training: the server makes the transaction (paddle.create_signup_checkout) so every line is charged.
            "has_extras": bool(extras),
            "custom_data": {"registration": registration},
            "currencies": [dict(c) for c in paddle.PAY_CURRENCIES],
            "discount_id": paddle.coupon_discount_id(coupon_row) if discount else None,
        }
    # A plan priced in a card currency (USD) is paid by card only; bank transfer and wallets are for Taka plans.
    info["manual"] = not (info["card"] and plan.currency != "BDT")
    return info


def _send_otp_sms(phone: str, otp: str) -> None:
    validity = cint(get_signup_settings().otp_validity_minutes) or 10
    send_sms(
        phone,
        _("Your Reckon ERP verification code is {0}. It expires in {1} minutes.").format(otp, validity),
    )


def _new_otp() -> str:
    return f"{secrets.randbelow(10**6):06d}"


def _hash_otp(otp: str) -> str:
    salt = secrets.token_hex(8)
    return f"{salt}${hashlib.sha256(f'{salt}:{otp}'.encode()).hexdigest()}"


def _otp_matches(otp: str, stored: str | None) -> bool:
    if not stored or "$" not in stored:
        return False
    salt, digest = stored.split("$", 1)
    candidate = hashlib.sha256(f"{salt}:{otp}".encode()).hexdigest()
    return hmac.compare_digest(candidate, digest)


def enqueue_registration_provisioning(registration: str) -> None:
    frappe.enqueue(
        "reckon_saas_platform.saas.provision_registration",
        queue="long",
        timeout=1800,
        job_id=f"reckon-saas-provision::{registration}",
        deduplicate=True,
        enqueue_after_commit=True,
        registration=registration,
    )


def provision_registration(registration: str):
    """Background job: create the tenant for a verified registration.

    Everything runs inside one savepoint, so a failure leaves no Company, User,
    assignment or billing record behind and the job can simply run again.
    """
    previous_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        return _provision_registration(registration)
    finally:
        frappe.set_user(previous_user)


def _provision_registration(registration: str):
    doc = frappe.get_doc("SaaS Registration", registration, for_update=True)
    if doc.status not in {"Provisioning", "Failed"}:
        return doc
    if not doc.email_verified or (doc.phone_verification_required and not doc.phone_verified):
        frappe.throw(_("Registration {0} is not verified.").format(doc.name), SignupValidationError)

    savepoint = "reckon_saas_provision"
    frappe.db.savepoint(savepoint)
    try:
        _assert_signup_identity_available(
            doc.business_name, doc.owner_email, registration=doc.name, owner_phone=doc.owner_phone
        )
        plan_doc = frappe.get_doc("SaaS Plan", doc.plan)
        company = _create_tenant_company(doc.business_name)
        admin_user = _create_tenant_admin_user(
            doc.owner_email,
            doc.owner_name,
            doc.owner_phone,
            doc.get("saas_module"),
            password=_registration_password(doc),
        )
        # Subscription before the owner's assignment: module apps decide on
        # assignment save which module the company belongs to.
        subscription = _create_registration_subscription(doc, plan_doc, company.name, admin_user.name)
        _assign_company_admin(admin_user.name, company.name)
        payment = frappe.get_doc(
            {
                "doctype": "SaaS Payment",
                "subscription": subscription.name,
                "company": company.name,
                "amount": first_payment_due(subscription, plan_doc.price),
                "currency": plan_doc.currency,
                "status": "Pending Verification",
                **(
                    {"gateway_provider": doc.payment_provider, "gateway_reference": doc.payment_reference}
                    if doc.get("payment_provider") and doc.payment_provider != "Paddle"
                    else {}
                ),
            }
        ).insert(ignore_permissions=True)
        job = ensure_tenant_seed_job(company.name)
    except Exception as exc:
        _rollback_to(savepoint)
        _mark_registration_failed(doc, exc)
        return doc

    doc.db_set(
        {
            "company": company.name,
            "company_admin": admin_user.name,
            "subscription": subscription.name,
            "payment": payment.name,
            "provisioning_job": job.name,
            "status": "Pending Payment",
            "error": "",
        }
    )
    _forget_registration_password(doc)
    if doc.get("payment_provider") == "Paddle":
        # The card was charged before the workspace existed: attach that payment to it, and replay what Paddle sent since.
        frappe.enqueue(
            "reckon_saas_platform.paddle.finish_registration_payment",
            registration=doc.name,
            queue="short",
            enqueue_after_commit=True,
        )
    # The invoice goes out in the background, so a mail or SMS problem never touches the signup.
    frappe.enqueue(
        "reckon_saas_platform.invoices.issue_and_send",
        subscription=subscription.name,
        queue="short",
        enqueue_after_commit=True,
    )
    run_tenant_seed_job(company.name)
    return doc


def _registration_password(doc) -> str | None:
    if not doc.meta.has_field("owner_password"):
        return None
    return doc.get_password("owner_password", raise_exception=False) or None


def _forget_registration_password(doc) -> None:
    """The password is on the User now; keep no copy on the registration."""
    if not doc.meta.has_field("owner_password"):
        return
    from frappe.utils.password import remove_encrypted_password

    remove_encrypted_password(doc.doctype, doc.name, "owner_password")


def _coupon_terms(coupon_code, plan_doc, cycle=None) -> dict:
    """The coupon and the amount it takes off the first payment, for a subscription row."""
    if not coupon_code:
        return {}
    from reckon_saas_platform import coupons

    row = frappe.db.get_value(coupons.DOCTYPE, coupon_code, ["*"], as_dict=True)
    if not row:
        return {}
    from reckon_saas_platform.plan_billing import variant_of

    plan = variant_of(plan_doc, cycle)
    return {"coupon": row.name, "discount_amount": coupons.discount_for(row, plan.price, plan.currency)}


def _service_terms(label, currency) -> dict:
    """The chosen implementation and training package, priced from Settings; only Taka plans carry one."""
    from reckon_saas_platform import services

    option = services.find(label, currency)
    if label and str(label).strip() and not option:
        frappe.throw(_("Please choose a listed implementation and training option."), SignupValidationError)
    return {"service_label": option["label"], "service_amount": services.amount_in(option, currency)} if option else {}


def _plan_offers_pos(plan_name: str) -> bool:
    from reckon_saas_platform import pos_addon

    return pos_addon.offered(frappe.db.get_value("SaaS Plan", plan_name, ["allow_pos_addon", "pos_addon_price"], as_dict=True))


def _create_registration_subscription(doc, plan_doc, company: str, admin_user: str):
    from reckon_saas_platform import pos_addon
    from reckon_saas_platform.plan_billing import variant_of

    with_pos = bool(doc.get("pos_addon")) and pos_addon.offered(plan_doc)
    start = nowdate()
    trial_days = max(cint(plan_doc.get("trial_days")), 0)
    if doc.get("start_mode") == "Pay Now":
        trial_days = 0  # they chose to pay now: no trial, the workspace opens with the first payment
    return frappe.get_doc(
        {
            "doctype": "SaaS Subscription",
            "registration": doc.name,
            "company": company,
            "company_admin": admin_user,
            "plan": plan_doc.name,
            "saas_module": plan_doc.saas_module or doc.get("saas_module"),
            "covered_modules": "\n".join(plan_covered_modules(plan_doc) + (["pos"] if with_pos else [])) or None,
            "pos_addon": 1 if with_pos else 0,
            "service_label": doc.get("service_label") or None,
            "service_amount": float(doc.get("service_amount") or 0),
            "plan_version": plan_doc.plan_version,
            "billing_cycle": doc.billing_cycle,
            # With a trial the tenant works at once; without one Desk opens when
            # the first payment is verified (or during the plan's grace days).
            "status": "Trial" if trial_days else "Pending",
            "trial_end_date": add_days(start, trial_days - 1) if trial_days else None,
            "grace_days": max(cint(plan_doc.get("grace_days")), 0),
            "price": float(variant_of(plan_doc, doc.billing_cycle).price or 0) + (pos_addon.addon_price(plan_doc, doc.billing_cycle) if with_pos else 0),
            "currency": plan_doc.currency,
            "start_date": start,
            **_coupon_terms(doc.get("coupon"), plan_doc, doc.billing_cycle),
        }
    ).insert(ignore_permissions=True)


def _mark_registration_failed(doc, exc: Exception) -> None:
    error = _short_error(exc)
    # Provisioning rolled back, so the registration owns no tenant records.
    doc.db_set({"status": "Failed", "error": error, **{field: None for field in REGISTRATION_RESULT_FIELDS}})
    frappe.log_error(title=f"SaaS registration {doc.name} provisioning failed", message=frappe.get_traceback())


def ensure_tenant_seed_job(company: str, seed_version: str = CURRENT_SEED_VERSION):
    existing = frappe.db.exists(
        "Tenant Provisioning Job",
        {"company": company, "seed_version": seed_version},
    )
    if existing:
        return frappe.get_doc("Tenant Provisioning Job", existing)

    try:
        return frappe.get_doc(
            {
                "doctype": "Tenant Provisioning Job",
                "company": company,
                "seed_version": seed_version,
                "status": "Pending",
                "idempotency_key": f"{company}:{seed_version}",
            }
        ).insert(ignore_permissions=True)
    except frappe.DuplicateEntryError:
        # Another worker created the job between the exists check and insert.
        existing = frappe.db.exists(
            "Tenant Provisioning Job",
            {"company": company, "seed_version": seed_version},
        )
        return frappe.get_doc("Tenant Provisioning Job", existing)


def run_tenant_seed_job(company: str, seed_version: str = CURRENT_SEED_VERSION):
    """Run the module seed handlers for one company, safely re-runnable.

    The job row is locked so two workers cannot seed the same company at once.
    Handler writes run inside a savepoint: on failure they are rolled back, the job
    is marked ``Failed`` with the error, and the job is returned rather than raised
    so the background worker commits that status. Handlers are get-or-create, so a
    retry after a failure (or after a partial run that committed) is safe.
    """
    job = ensure_tenant_seed_job(company, seed_version)
    status = frappe.db.get_value("Tenant Provisioning Job", job.name, "status", for_update=True)
    if status == "Complete":
        job.reload()
        return job

    job.db_set({"status": "Running", "current_step": "generic-defaults", "error": ""})

    savepoint = "reckon_saas_tenant_seed"
    frappe.db.savepoint(savepoint)
    try:
        # Seed only generic non-sensitive placeholders. Do not copy Items, Customers,
        # Suppliers, prices, balances, contacts, or stock.
        for handler_path in get_seed_handlers(_company_module_keys(company)):
            job.db_set("current_step", handler_path)
            frappe.get_attr(handler_path)(company=company, seed_version=seed_version)
    except Exception as exc:
        _rollback_to(savepoint)
        job.db_set({"status": "Failed", "error": _short_error(exc)})
        frappe.log_error(
            title=f"Tenant seed job {job.name} failed for {company}",
            message=frappe.get_traceback(),
        )
        invalidate_operational_access_cache(company)
        return job

    job.db_set(
        {
            "status": "Complete",
            "current_step": "verified",
            "completed_on": nowdate(),
            "error": "",
        }
    )
    invalidate_operational_access_cache(company)
    return job


def _company_module_keys(company: str) -> set[str] | None:
    """Modules the company subscribes to, including those a suite covers; ``None`` (all modules) for legacy rows."""
    keys = _subscribed_module_keys(company)
    return keys or None


def _subscribed_module_keys(company: str) -> set[str]:
    """The primary module of each subscription and every module it also covers."""
    from reckon_saas_platform.entitlements import parse_covered_modules
    from reckon_saas_platform.vendor import all_module_keys, is_vendor_company

    if is_vendor_company(company):
        return all_module_keys()

    keys: set[str] = set()
    for row in frappe.get_all(
        "SaaS Subscription",
        filters={"company": company, "saas_module": ["is", "set"]},
        fields=["saas_module", "covered_modules"],
        ignore_permissions=True,
    ):
        keys.add(row.saas_module)
        keys |= parse_covered_modules(row.get("covered_modules"))
    return keys


def first_payment_due(subscription, price=None) -> float:
    """What the next payment is: the price, less the coupon's discount until a first payment is verified."""
    from reckon_saas_platform import vat

    price = float(subscription.get("price") or price or 0)
    discount = float(subscription.get("discount_amount") or 0)
    if not frappe.db.exists("SaaS Payment", {"subscription": subscription.get("name"), "status": "Verified"}):
        price = max(price - discount, 0) + float(subscription.get("service_amount") or 0)
    # Taka plans are listed without VAT; it is added on top of what is due.
    return vat.with_vat(price, subscription.get("currency"), vat.configured_rate())[2]


def plan_covered_modules(plan) -> list[str]:
    """The other modules a plan gives (its "Also Includes Modules"), without its own module."""
    from reckon_saas_platform.entitlements import parse_covered_modules

    own = plan.get("saas_module")
    return sorted(parse_covered_modules(plan.get("covered_modules")) - {own})


def verify_payment(payment: str, reference: str | None = None, period_end=None):
    """Mark a payment verified and give its subscription the period it pays for.

    ``period_end`` comes from a payment gateway that runs its own billing schedule
    (Paddle's billing period), so the app's dates match the gateway's renewals.
    Without it the period is computed from the plan's billing cycle.
    """
    payment_doc = frappe.get_doc("SaaS Payment", payment)
    if payment_doc.status == "Verified":
        # Verifying twice must not buy a second period.
        return frappe.get_doc("SaaS Subscription", payment_doc.subscription)
    payment_doc.status = "Verified"
    if reference:
        payment_doc.gateway_reference = reference
    payment_doc.verified_on = nowdate()
    payment_doc.save(ignore_permissions=True)

    subscription = frappe.get_doc("SaaS Subscription", payment_doc.subscription)
    subscription.start_date = subscription.start_date or nowdate()
    subscription.end_date = getdate(period_end) if period_end else _next_period_end(subscription)
    subscription.status = "Active"
    subscription.grace_until = None
    subscription.save(ignore_permissions=True)
    _settle_invoice(subscription.name, payment_doc.name)
    _after_payment(subscription)
    return subscription


def _after_payment(subscription) -> None:
    """A verified payment can switch a module on, so refresh the company's users' roles. Never undoes the payment."""
    try:
        _reconcile_company_users(subscription.company)
    except Exception:
        frappe.log_error(frappe.get_traceback(), f"Reconcile users after payment for {subscription.name}")


def _reconcile_company_users(company: str) -> None:
    from reckon_saas_platform.team import reconcile_user

    for user in frappe.get_all("Tenant User Assignment", filters={"company": company, "active": 1}, pluck="user"):
        reconcile_user(user)


def _settle_invoice(subscription: str, payment: str) -> None:
    """Mark the invoice paid and email the receipt. Never lets an invoice problem undo a payment."""
    try:
        from reckon_saas_platform.invoices import mark_paid

        invoice = mark_paid(subscription, payment)
        if invoice:
            frappe.enqueue(
                "reckon_saas_platform.invoices.send_receipt",
                invoice=invoice.name,
                queue="short",
                enqueue_after_commit=True,
            )
    except Exception:
        frappe.log_error(frappe.get_traceback(), f"Settle invoice for {subscription}")


def is_subscription_active(company: str, saas_module: str | None = None) -> bool:
    """True when the company has an active subscription.

    With ``saas_module`` only that module's latest subscription counts. Without
    it, any module's latest subscription being active is enough, so a tenant who
    buys several modules keeps Desk access while one of them is still live.
    The vendor's own company holds every registered module, always.
    """
    from reckon_saas_platform.vendor import all_module_keys, is_vendor_company

    if is_vendor_company(company):
        return not saas_module or saas_module in all_module_keys()
    if saas_module:
        subscription = get_company_subscription(company, saas_module=saas_module)
        return bool(subscription) and _subscription_row_active(subscription)
    return any(row["active"] for row in get_company_module_subscriptions(company))


def _subscription_row_active(subscription) -> bool:
    return subscription_billing_state(subscription)["access"]


def _date(value):
    return getdate(value) if value else None


def subscription_billing_state(subscription, today=None) -> dict:
    """Where a subscription stands on billing, computed from its dates.

    * ``trial``: inside the free trial (``trial_end_date``), nothing paid yet.
    * ``active``: a verified payment covers today (``end_date``), or a legacy
      row with no end date.
    * ``grace``: the trial or paid period is over and a payment is due, but the
      grace period (``grace_days`` after that, or a later ``grace_until``) has
      not ended. The tenant keeps access and sees the dues.
    * ``blocked``: dues after the grace period, never paid and no trial, or the
      vendor suspended or cancelled it. No Desk access until a payment is verified.

    The status field follows this (see :func:`refresh_subscription_statuses`),
    but access is always decided from the dates so a late scheduler cannot
    keep an unpaid tenant in. Only Suspended and Cancelled block by status alone.
    """
    today = getdate(today or nowdate())
    status = subscription.get("status")
    trial_end = _date(subscription.get("trial_end_date"))
    end = _date(subscription.get("end_date"))
    grace_until = _date(subscription.get("grace_until"))
    start = _date(subscription.get("start_date"))
    grace_days = max(cint(subscription.get("grace_days")), 0)

    state = {
        "state": "blocked",
        "access": False,
        "dues": False,
        "trial_end_date": trial_end,
        "paid_until": end if status in PAID_STATUSES else None,
        "grace_end": None,
        "days_left": None,
    }
    if status in HARD_BLOCKED_STATUSES:
        return state

    if status == "Trial" and not trial_end:
        # Trials created before trial_end_date existed ran until end_date.
        trial_end = end
        state["trial_end_date"] = end
        if not end:
            return {**state, "state": "trial", "access": True}
    if status == "Active" and not end:
        return {**state, "state": "active", "access": True}

    paid_until = state["paid_until"]
    if paid_until and today <= paid_until:
        return {**state, "state": "active", "access": True, "days_left": (paid_until - today).days}
    if trial_end and today <= trial_end:
        return {**state, "state": "trial", "access": True, "days_left": (trial_end - today).days}

    # A payment is due. The grace period starts after the last covered day.
    covered = max([day for day in (paid_until, trial_end) if day], default=None)
    if covered is None:
        covered = add_days(start, -1) if start else add_days(today, -1)
    grace_end = getdate(add_days(covered, grace_days))
    if grace_until and grace_until > grace_end:
        grace_end = grace_until
    state.update({"dues": True, "grace_end": grace_end if grace_end > covered else None})
    if today <= grace_end:
        state.update({"state": "grace", "access": True, "days_left": (grace_end - today).days})
    return state


def subscription_status_for_state(subscription, billing: dict) -> str:
    """The status a subscription should show for its billing state."""
    status = subscription.get("status")
    if status in HARD_BLOCKED_STATUSES:
        return status
    if billing["state"] == "active":
        return "Active"
    if billing["state"] == "trial":
        return "Trial"
    if billing["state"] == "grace":
        return "Grace"
    # Never paid and no trial: still waiting for the first payment.
    if status == "Pending" and not billing["trial_end_date"]:
        return "Pending"
    return "Expired"


def refresh_subscription_statuses() -> int:
    """Daily job: move Trial/Active subscriptions to Grace or Expired as dates pass."""
    rows = frappe.get_all(
        "SaaS Subscription",
        filters={"status": ["not in", sorted(HARD_BLOCKED_STATUSES)]},
        fields=[
            "name",
            "company",
            "status",
            "start_date",
            "end_date",
            "trial_end_date",
            "grace_until",
            "grace_days",
        ],
        ignore_permissions=True,
    )
    changed = 0
    for row in rows:
        billing = subscription_billing_state(row)
        status = subscription_status_for_state(row, billing)
        values = {}
        if status != row.status:
            values["status"] = status
        if status == "Grace" and billing["grace_end"] and _date(row.grace_until) != billing["grace_end"]:
            values["grace_until"] = billing["grace_end"]
        if values:
            frappe.db.set_value("SaaS Subscription", row.name, values)
            invalidate_operational_access_cache(row.company)
            changed += 1
    return changed


def _next_period_end(subscription):
    """End of the period a newly verified payment buys.

    It starts after the current paid period or trial when that is still
    running, otherwise today, so paying early never loses days.
    """
    today = getdate(nowdate())
    months = BILLING_CYCLE_MONTHS.get(subscription.get("billing_cycle") or "Monthly", 1)
    base = today
    for day in (
        _date(subscription.get("end_date")) if subscription.get("status") in PAID_STATUSES else None,
        _date(subscription.get("trial_end_date")),
    ):
        if day and day > base:
            base = day
    return getdate(add_months(base, months))


def assert_operational_access(company: str) -> None:
    from reckon_saas_platform.vendor import is_vendor_company

    if is_vendor_company(company):
        return  # the vendor's own company is set up by hand and never billed
    seed_complete = frappe.db.exists(
        "Tenant Provisioning Job",
        {"company": company, "seed_version": CURRENT_SEED_VERSION, "status": "Complete"},
    )
    if not seed_complete:
        raise SubscriptionGateError(_("Tenant seed provisioning is not complete."))
    if not is_subscription_active(company):
        raise SubscriptionGateError(_("Subscription is not active."))


def _has_operational_access(company: str) -> bool:
    try:
        assert_operational_access(company)
    except SubscriptionGateError:
        return False
    return True


def has_operational_access(company: str) -> bool:
    """Cached form of :func:`assert_operational_access` for the request gate.

    The value is cached per company for a few minutes (dates move on by
    themselves) and dropped whenever a SaaS Subscription or Tenant Provisioning
    Job for the company changes.
    """
    if not company:
        return False
    key = _operational_access_cache_key(company)
    cached = frappe.cache.get_value(key)
    if cached is not None:
        return bool(cint(cached))
    allowed = _has_operational_access(company)
    frappe.cache.set_value(
        key, 1 if allowed else 0, expires_in_sec=OPERATIONAL_ACCESS_CACHE_TTL_SECONDS
    )
    return allowed


def invalidate_operational_access_cache(company: str | None) -> None:
    if not company:
        return
    keys = (_operational_access_cache_key(company), _company_modules_cache_key(company))
    for key in keys:
        frappe.cache.delete_value(key)
    # A request may re-cache the old value before this transaction commits.
    after_commit = getattr(frappe.db, "after_commit", None)
    if after_commit is not None:
        after_commit.add(lambda: [frappe.cache.delete_value(key) for key in keys])


def get_company_module_keys(company: str | None) -> list[str]:
    """Modules the company has a subscription for (any status), cached per company.

    Module apps use this to decide whether a tenant user belongs to them, so two
    modules can share one site without their Desk guards fighting.
    """
    if not company:
        return []
    key = _company_modules_cache_key(company)
    cached = frappe.cache.get_value(key)
    if cached is not None:
        return list(cached)
    modules = sorted(_subscribed_module_keys(company))
    frappe.cache.set_value(key, modules, expires_in_sec=OPERATIONAL_ACCESS_CACHE_TTL_SECONDS)
    return modules


def get_user_module_keys(user: str | None = None) -> list[str]:
    """Union of the modules subscribed by the user's active tenant companies."""
    from reckon_saas_platform.user_modules import modules_given, narrow

    user = user or frappe.session.user
    modules: set[str] = set()
    for company in get_user_companies(user):
        modules.update(narrow(get_company_module_keys(company), modules_given(user, company)))
    return sorted(modules)


def get_module_admin_role(saas_module: str | None) -> str | None:
    module = get_module_definition(saas_module) if saas_module else None
    if module and module.get("admin_role"):
        return module["admin_role"]
    default = get_default_module()
    return (default or {}).get("admin_role") or "Reckon Distribution Admin"


def _company_modules_cache_key(company: str) -> str:
    return f"reckon_saas_company_modules::{company}"


def _operational_access_cache_key(company: str) -> str:
    return f"{OPERATIONAL_ACCESS_CACHE_PREFIX}::{company}"


def get_company_subscription(company: str, saas_module: str | None = None):
    """The company's latest subscription, or the latest one covering ``saas_module``.

    A subscription covers its primary module and any listed in ``covered_modules``.
    """
    if not saas_module:
        name = frappe.db.get_value("SaaS Subscription", {"company": company}, "name", order_by="creation desc")
        return frappe.get_doc("SaaS Subscription", name) if name else None
    from reckon_saas_platform.entitlements import subscription_covers

    rows = frappe.get_all(
        "SaaS Subscription",
        filters={"company": company},
        fields=["name", "saas_module", "covered_modules"],
        order_by="creation desc",
    )
    for row in rows:
        if subscription_covers(saas_module, row.saas_module, row.covered_modules):
            return frappe.get_doc("SaaS Subscription", row.name)
    return None


def _assert_signup_identity_available(
    business_name: str,
    owner_email: str,
    registration: str | None = None,
    owner_phone: str | None = None,
) -> None:
    """Refuse any signup that would attach the owner to an existing tenant or login."""
    conflict = _("This business name, email or mobile is already registered. Sign in or contact support.")
    if owner_phone and (
        frappe.db.exists("User", {"mobile_no": owner_phone})
        or frappe.db.exists("User", {"mobile_no": f"0{owner_phone[3:]}"})
    ):
        frappe.throw(conflict, SignupConflictError)
    if frappe.db.exists("Company", business_name) or frappe.db.exists(
        "Company", {"company_name": business_name}
    ):
        frappe.throw(conflict, SignupConflictError)
    if frappe.db.exists("User", owner_email) or frappe.db.exists("User", {"email": owner_email}):
        frappe.throw(conflict, SignupConflictError)

    filters = {"status": ["in", ["Pending Verification", "Provisioning"]]}
    if registration:
        filters["name"] = ["!=", registration]
    or_filters = {"owner_email": owner_email}
    if owner_phone:
        or_filters["owner_phone"] = owner_phone
    for pending in frappe.get_all(
        "SaaS Registration",
        filters=filters,
        or_filters=or_filters,
        fields=["name", "status", "verification_sent_on"],
    ):
        if pending.status == "Pending Verification" and _verification_expired(pending):
            frappe.db.set_value(
                "SaaS Registration",
                pending.name,
                {"status": "Cancelled", "email_verification_hash": None},
            )
            continue
        frappe.throw(
            _("A signup for this email or mobile is already in progress. Finish its verification first."),
            SignupConflictError,
        )


def _verification_expired(registration) -> bool:
    sent_on = registration.get("verification_sent_on")
    if not sent_on:
        return True
    expires_on = add_to_date(get_datetime(sent_on), hours=REGISTRATION_VERIFICATION_TTL_HOURS)
    return expires_on < now_datetime()


def _clean_name(value, label: str) -> str:
    value = value.strip() if isinstance(value, str) else ""
    if not value:
        frappe.throw(_("{0} is required.").format(label), SignupValidationError)
    if len(value) > MAX_SIGNUP_FIELD_LENGTH or _UNSAFE_NAME_CHARACTERS.search(value):
        frappe.throw(_("{0} is not valid.").format(label), SignupValidationError)
    return value


def _clean_email(value) -> str:
    value = value.strip().lower() if isinstance(value, str) else ""
    if not value:
        frappe.throw(_("Owner Email is required."), SignupValidationError)
    if len(value) > MAX_SIGNUP_FIELD_LENGTH or not validate_email_address(value, throw=False):
        frappe.throw(_("Please enter a valid Owner Email."), SignupValidationError)
    return value


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _short_error(exc: Exception) -> str:
    message = frappe.utils.strip_html(str(exc)) if str(exc) else ""
    return f"{type(exc).__name__}: {message}"[:1000]


def _rollback_to(savepoint: str) -> None:
    try:
        frappe.db.rollback(save_point=savepoint)
    except Exception:
        # An implicit commit (e.g. DDL) can drop the savepoint; fall back to a full
        # rollback so no half-written tenant survives.
        frappe.db.rollback()


def _create_tenant_company(company_name: str):
    return frappe.get_doc(
        {
            "doctype": "Company",
            "company_name": company_name,
            "abbr": _unique_abbr(company_name),
            "default_currency": "BDT",
            "country": "Bangladesh",
        }
    ).insert(ignore_permissions=True)


def _create_tenant_admin_user(
    email: str,
    full_name: str,
    mobile_no: str | None = None,
    saas_module: str | None = None,
    password: str | None = None,
):
    """The owner's login. Its first role is the module's ``admin_role``; the
    module app adds the rest when the Tenant User Assignment is saved.

    With the password chosen at signup the owner signs in straight away and no
    email is sent. Otherwise the welcome email carries the set-password link,
    sent only when the site has an outgoing Email Account.
    """
    roles = []
    admin_role = get_module_admin_role(saas_module)
    if admin_role and frappe.db.exists("Role", admin_role):
        roles.append({"role": admin_role})

    values = {
        "doctype": "User",
        "email": email,
        "first_name": full_name or email,
        "send_welcome_email": 0 if password else int(is_outgoing_email_configured()),
        "enabled": 1,
        "roles": roles,
        "mobile_no": mobile_no,
    }
    if password:
        values["new_password"] = password
    user = frappe.get_doc(values)
    if password:
        # Checked against the site's policy at signup; a policy tightened since
        # must not fail a tenant the owner has already been told is on its way.
        user.flags.ignore_password_policy = True
    return user.insert(ignore_permissions=True)


def _assign_company_admin(user: str, company: str):
    existing = frappe.db.exists(
        "Tenant User Assignment",
        {"user": user, "company": company, "active": 1},
    )
    if existing:
        return frappe.get_doc("Tenant User Assignment", existing)
    return frappe.get_doc(
        {
            "doctype": "Tenant User Assignment",
            "user": user,
            "company": company,
            "role_profile": "Company Admin",
            "active": 1,
            "is_default": 1,
        }
    ).insert(ignore_permissions=True)


def _abbr(company_name: str) -> str:
    letters = "".join(part[:1] for part in company_name.split() if part).upper()[:5]
    return letters or "RDS"


def _unique_abbr(company_name: str) -> str:
    base = _abbr(company_name)
    if not frappe.db.exists("Company", {"abbr": base}):
        return base

    for index in range(2, 100):
        suffix = str(index)
        candidate = f"{base[: 5 - len(suffix)]}{suffix}"
        if not frappe.db.exists("Company", {"abbr": candidate}):
            return candidate

    frappe.throw(_("Could not generate a unique company abbreviation."))


def _require_vendor() -> None:
    if not is_vendor_user():
        frappe.throw(_("Only vendor administrators can perform this action."), frappe.PermissionError)

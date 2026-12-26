"""The "are you human" check on public signup.

Four types are supported, chosen in SaaS Platform Settings:

- ``v2 Checkbox``: the "I'm not a robot" widget.
- ``v2 Invisible``: no box; Google shows a picture puzzle only when a visitor looks suspicious.
- ``v3 Invisible``: no widget; Google scores the request and signups below the
  configured minimum score are refused.
- ``Simple Sum``: a small sum ("7 + 4") checked here, with no keys and nothing loaded from
  Google. It stops basic bots only; the signup rate limits do the rest.

Each Google type needs its own key pair. Restrict the site key to the signup domain in
the reCAPTCHA admin console so Google rejects tokens minted elsewhere.
"""

from __future__ import annotations

import re
import secrets

import frappe
import requests
from frappe.rate_limiter import rate_limit
from frappe.utils import flt

RECAPTCHA_VERIFY_URL = "https://www.google.com/recaptcha/api/siteverify"
RECAPTCHA_TIMEOUT_SECONDS = 10
RECAPTCHA_V2 = "v2 Checkbox"
RECAPTCHA_V2_INVISIBLE = "v2 Invisible"
RECAPTCHA_V3 = "v3 Invisible"
SIMPLE_SUM = "Simple Sum"
SIMPLE_SUM_SECONDS = 2 * 60 * 60
SIMPLE_SUM_TOKEN = re.compile(r"([A-Za-z0-9_-]{16,40}):\s*(\d{1,3})\s*")
RECAPTCHA_V3_ACTION = "signup"
RECAPTCHA_V3_DEFAULT_MIN_SCORE = 0.5


def get_recaptcha_site_key() -> str | None:
    settings = frappe.get_cached_doc("SaaS Platform Settings")
    if not settings.get_password("recaptcha_secret_key", raise_exception=False):
        return None
    return (settings.recaptcha_site_key or "").strip() or None


def get_recaptcha_type() -> str:
    value = frappe.get_cached_doc("SaaS Platform Settings").get("recaptcha_type")
    return value if value in (RECAPTCHA_V2_INVISIBLE, RECAPTCHA_V3, SIMPLE_SUM) else RECAPTCHA_V2


def is_simple_sum() -> bool:
    return get_recaptcha_type() == SIMPLE_SUM


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=120, seconds=60 * 60)
def new_sum() -> dict:
    """A fresh sum for the signup form. Only its id and the two numbers leave the server."""
    first, second = secrets.randbelow(9) + 1, secrets.randbelow(9) + 1
    sum_id = secrets.token_urlsafe(18)
    frappe.cache.set_value(_sum_key(sum_id), first + second, expires_in_sec=SIMPLE_SUM_SECONDS)
    return {"id": sum_id, "a": first, "b": second}


def _sum_key(sum_id: str) -> str:
    return f"reckon_signup_sum:{sum_id}"


def verify_simple_sum(token: str | None = None, ip: str | None = None) -> bool:
    """``<id>:<answer>``; each sum can be tried once, right or wrong. Bangla digits are accepted."""
    match = SIMPLE_SUM_TOKEN.fullmatch(token) if isinstance(token, str) else None
    if not match:
        return False
    key = _sum_key(match.group(1))
    expected = frappe.cache.get_value(key)
    frappe.cache.delete_value(key)
    return expected is not None and int(expected) == int(match.group(2))


def is_recaptcha_configured() -> bool:
    return bool(get_recaptcha_site_key())


def verify_recaptcha(token: str | None = None, ip: str | None = None) -> bool:
    """Return True only when Google confirms the token. Fails closed on errors."""
    if not token or not isinstance(token, str):
        return False
    settings = frappe.get_cached_doc("SaaS Platform Settings")
    secret = settings.get_password("recaptcha_secret_key", raise_exception=False)
    if not secret:
        return False

    payload = {"secret": secret, "response": token}
    if ip:
        payload["remoteip"] = ip
    try:
        response = requests.post(
            RECAPTCHA_VERIFY_URL, data=payload, timeout=RECAPTCHA_TIMEOUT_SECONDS
        )
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        frappe.log_error(title="reCAPTCHA verification failed", message=type(exc).__name__)
        return False

    if not isinstance(data, dict) or data.get("success") is not True:
        return False
    if get_recaptcha_type() == RECAPTCHA_V3:
        # A v2 token carries no score or action, so a mismatched key fails closed.
        if data.get("action") != RECAPTCHA_V3_ACTION:
            return False
        min_score = flt(settings.get("recaptcha_min_score")) or RECAPTCHA_V3_DEFAULT_MIN_SCORE
        score = data.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or score < min_score:
            return False
    return True

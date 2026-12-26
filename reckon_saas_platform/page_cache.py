"""Keeps a ready-made copy of every public marketing page, including the ones Frappe never caches.

Frappe switches its page cache off for a route with a variable part (``/features/<slug>``, ``/blog/<slug>``) and
for any address with a query string, so most public pages, and every click from an ad (``?fbclid=``, ``?utm_source=``),
were built again on each visit and sent with ``no-store``. These pages depend only on their address, so one copy per
address is enough. The copies live under Frappe's own page-cache prefix: whatever clears the website cache (a saved
plan, module, setting or article, a migrate, ``bench clear-website-cache``) clears them too.
"""

from __future__ import annotations

import re

import frappe
from frappe.website.page_renderers.template_page import TemplatePage

try:
    from frappe.website.utils import WEBSITE_PAGE_CACHE_PREFIX
except ImportError:  # Frappe 15 keeps its pages elsewhere and would not clear these, so nothing is cached there.
    WEBSITE_PAGE_CACHE_PREFIX = None

from reckon_saas_platform import marketing

# Pages with the same content for every visitor. Signup, invoices, payment and account pages must never be added.
PUBLIC_PAGES = frozenset(
    {
        "index",
        "reckon_blog",
        "reckon_bn_faq",
        "reckon_bn_features",
        "reckon_bn_home",
        "reckon_bn_industries",
        "reckon_bn_integrations",
        "reckon_bn_modules",
        "reckon_bn_pricing",
        "reckon_faq",
        "reckon_features",
        "reckon_industries",
        "reckon_integrations",
        "reckon_modules",
        "reckon_payment_policy",
        "reckon_pricing",
        "reckon_privacy_policy",
        "reckon_refund_policy",
        "reckon_security",
        "reckon_terms",
    }
)
# Added by ad and mail platforms and read only by scripts in the browser. Any other parameter skips the cache.
TRACKING_PARAMS = re.compile(
    r"utm_[a-z_]+|fbclid|gclid|gbraid|wbraid|gad_source|gad_campaignid|msclkid|ttclid|li_fat_id|srsltid|mc_[ce]id|_gl"
)
KEEP_SECONDS = 6 * 60 * 60
BROWSER_CACHE = "private,max-age=300,stale-while-revalidate=10800"


def cacheable() -> bool:
    """A plain visit by a guest: nothing about the request can change what the page says."""
    request = getattr(frappe.local, "request", None)
    if WEBSITE_PAGE_CACHE_PREFIX is None or request is None or request.method not in ("GET", "HEAD"):
        return False
    if frappe.session.user != "Guest" or frappe.conf.disable_website_cache or frappe.conf.developer_mode:
        return False
    return request.path == request.path.lower() and all(TRACKING_PARAMS.fullmatch(name) for name in request.args)


class PublicPage(TemplatePage):
    """``page_renderer`` hook: serves the public pages, everything else falls through to Frappe."""

    def set_template_path(self):
        # Runs for every web request, so the file search is skipped for pages that are not ours.
        if self.path in PUBLIC_PAGES:
            super().set_template_path()

    def can_render(self):
        return self.path in PUBLIC_PAGES and self.http_status_code == 200 and cacheable() and super().can_render()

    def render(self):
        request = frappe.local.request
        key = f"{WEBSITE_PAGE_CACHE_PREFIX}reckon:{marketing.site_base()}/{request.path.strip('/')}"
        # A hard reload asks for a fresh page, as it does with Frappe's own cache.
        html = None if request.cache_control.no_cache else frappe.cache.get_value(key)
        if html:
            frappe.local.response.from_cache = True
        else:
            html = self.get_html()  # A missing page raises here, so errors are never kept.
            frappe.cache.set_value(key, html, expires_in_sec=KEEP_SECONDS)
        return self.build_response(html, headers={"Cache-Control": BROWSER_CACHE})

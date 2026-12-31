import hashlib
from pathlib import Path


def _asset_version(*parts):
    """A short fingerprint of an asset file. nginx caches /assets for a year, so the URL changes when the file does."""
    try:
        return hashlib.md5((Path(__file__).parent / "public" / Path(*parts)).read_bytes()).hexdigest()[:10]
    except OSError:
        return "0"


app_name = "reckon_saas_platform"
app_title = "Reckon SaaS Platform"
app_publisher = "Reckon Technologies Ltd."
app_description = "Reusable SaaS tenant, plan, subscription, payment, and provisioning platform"
app_email = "support@reckon.tech"
app_license = "MIT"
app_logo_url = "/assets/reckon_saas_platform/images/reckon-saas-platform-icon.svg"
app_icon_url = app_logo_url
app_icon_title = app_title
app_icon_route = "/desk/reckon-saas-admin"

add_to_apps_screen = [
    {
        "name": app_name,
        "logo": app_logo_url,
        "title": app_title,
        "route": app_icon_route,
        "desk_route": app_icon_route,
        "has_permission": "reckon_saas_platform.api.check_app_permission",
        "sequence_id": 20,
    },
]

# ReckonERP, the suite: one subscription for Accounts, HRMS and more. It is listed like any module.
reckon_saas_modules = ["reckon_saas_platform.suite.get_module_definition"]

required_apps = ["frappe", "erpnext"]

after_install = "reckon_saas_platform.install.after_install"
after_migrate = "reckon_saas_platform.install.after_migrate"
# Register a product app's SaaS module as soon as that app is installed.
after_app_install = "reckon_saas_platform.install.after_app_install"

# Tenant users may use Desk and the API only while their company is provisioned
# and subscribed. See reckon_saas_platform.saas_gate.
before_request = [
    "reckon_saas_platform.saas_gate.enforce_operational_access",
    "reckon_saas_platform.desk_module_guard.enforce_module_desk_access",
    "reckon_saas_platform.desk_module_guard.pin_report_company",
]
after_request = [
    "reckon_saas_platform.saas_gate.redirect_blocked_response",
    "reckon_saas_platform.marketing.redirect_signed_in_home",
]

# A tenant's Apps menu lists the apps of the modules it subscribes to, not every installed app.
app_include_js = [
    f"/assets/reckon_saas_platform/js/tenant_company_default.js?v={_asset_version('js', 'tenant_company_default.js')}",
    # Vendor admins get a Company filter on every list with a Company field.
    f"/assets/reckon_saas_platform/js/admin_company_filter.js?v={_asset_version('js', 'admin_company_filter.js')}",
]
extend_bootinfo = "reckon_saas_platform.desk_apps.filter_bootinfo"

# The Reckon apps carry the navigation; the apps they replace keep only their code.
#
# `code_only_modules` is Frappe 16's own declaration for "this module ships no navigation, and
# here is what carries it now". hrms ships `{"HR": ["HR Setup"]}` for its own split, and
# `append_hook` merges the hook across apps, so an app that has taken over another's navigation
# appends to the same key from its own hooks.py. That is what this is: the platform says, once
# and centrally, that ERPNext's, HRMS's and Frappe CRM's rails are not the ones to use here.
#
# It does two things at once, which is why it is the whole fix:
#
#   - the module leaves the dock, so only the Reckon rails are offered;
#   - `build_canonical_shells` resolves the module's doctypes, pages and reports against the
#     heirs named here, so an Expense Claim opens in Reckon HRMS rather than in Expenses.
#
# It is not a permission gate. A code-only module keeps its workspaces, charts and cards
# reachable, so nothing here takes access away - it only decides where things open.
#
# The modules left out are deliberate: Manufacturing, Projects, Quality Management, Assets and
# Support have no Reckon rail to inherit them, and naming an heir that does not list them would
# move them somewhere with no way back. They keep their own rails until a Reckon app covers them.
#
# This assumes the Reckon apps are installed beside the platform, as the suite ships. On a site
# without one of them, that family's modules would lose their rail without gaining a replacement.
code_only_modules = {
    # ERPNext's accounting, selling, buying and stock rails: ReckonBooks covers this ground.
    "Accounts": ["Accounts SaaS"],
    "Selling": ["Accounts SaaS"],
    "Buying": ["Accounts SaaS"],
    "Stock": ["Accounts SaaS"],
    # HRMS split its navigation across nine semantic modules; Reckon HRMS carries all of them.
    # "HR" is already code-only in hrms's own hooks, so this appends Reckon HRMS to its heirs.
    "HR": ["Reckon HRMS"],
    "HR Setup": ["Reckon HRMS"],
    "Expenses": ["Reckon HRMS"],
    "Leaves": ["Reckon HRMS"],
    "Payroll": ["Reckon HRMS"],
    "Performance": ["Reckon HRMS"],
    "Recruitment": ["Reckon HRMS"],
    "Shift and Attendance": ["Reckon HRMS"],
    "Tax and Benefits": ["Reckon HRMS"],
    "Tenure": ["Reckon HRMS"],
    # Both CRMs: ERPNext's own module and the Frappe CRM app Reckon CRM is built on.
    "CRM": ["Reckon CRM"],
    "FCRM": ["Reckon CRM"],
    "Lead Syncing": ["Reckon CRM"],
    "Domain Enrichment": ["Reckon CRM"],
}

# A tenant's report runs for its own Company however it is started (any API address, a saved report, a background run).
extend_doctype_class = {"Report": ["reckon_saas_platform.report_scope.TenantReportMixin"]}

override_whitelisted_methods = {"frappe.apps.get_apps": "reckon_saas_platform.desk_apps.get_apps"}

# Signed-in users go to their module, not the marketing home page; /login carries
# the same name, logo and "powered by" as the landing page.
get_website_user_home_page = "reckon_saas_platform.marketing.website_user_home_page"
web_include_css = ["/assets/reckon_saas_platform/css/reckon_login.css"]
web_include_js = ["/assets/reckon_saas_platform/js/reckon_login.js"]

# Keep subscription statuses in step with trial, paid-period and grace dates.
# Access itself is decided from the dates, so the gate never waits for this job.
scheduler_events = {
    "weekly": ["reckon_saas_platform.seo_agent.run_agent_weekly"],
    "hourly": ["reckon_saas_platform.paddle.sync_all_plans", "reckon_saas_platform.paddle.retry_events"],
    "daily": [
        "reckon_saas_platform.saas.refresh_subscription_statuses",
        "reckon_saas_platform.seo.refresh_seo_daily",
        "reckon_saas_platform.invoices.create_renewal_invoices",
        "reckon_saas_platform.invoices.send_payment_reminders",
        "reckon_saas_platform.erp_billing.sync_pending",
        "reckon_saas_platform.geoip.refresh_if_needed",
        "reckon_saas_platform.signup_leads.convert_missed_signups",
    ],
}

doc_events = {
    "User": {
        "validate": "reckon_saas_platform.tenant_security.validate_user_tenant_roles",
        # The Company on the User form places the login in that company (see user_assignment).
        "on_update": "reckon_saas_platform.user_assignment.user_saved",
    },
    # Team and module access follow every assignment, for every tenant module.
    # Public pages show these records, so any change refreshes the cached pages straight away.
    "SaaS Plan": {
        "after_insert": "reckon_saas_platform.marketing.refresh_public_pages",
        "before_save": "reckon_saas_platform.paddle.ensure_ask_ai_feature",
        # A saved price change reaches Paddle by itself, so card checkout never charges a stale price.
        "on_update": [
            "reckon_saas_platform.marketing.refresh_public_pages",
            "reckon_saas_platform.paddle.queue_plan_sync",
        ],
        "on_trash": [
            "reckon_saas_platform.marketing.refresh_public_pages",
            "reckon_saas_platform.paddle.archive_deleted_plan_price",
        ],
    },
    "SaaS Coupon": {
        "on_update": "reckon_saas_platform.paddle.queue_coupon_sync",
    },
    "Company": {"validate": "reckon_saas_platform.company_edit.validate_company_edit"},
    "SaaS Registration": {
        "after_insert": "reckon_saas_platform.signup_leads.record_signup",
    },
    "SaaS Payment": {
        "on_update": "reckon_saas_platform.signup_leads.payment_saved",
    },
    "SaaS Invoice": {
        "after_insert": "reckon_saas_platform.erp_billing.queue_sales_invoice",
        "on_update": "reckon_saas_platform.erp_billing.queue_payment_entry",
    },
    "SaaS Module": {
        "after_insert": "reckon_saas_platform.marketing.refresh_public_pages",
        "on_update": "reckon_saas_platform.marketing.refresh_public_pages",
        "on_trash": "reckon_saas_platform.marketing.refresh_public_pages",
    },
    "SaaS Platform Settings": {
        "on_update": "reckon_saas_platform.marketing.refresh_public_pages",
    },
    "File": {
        "before_insert": "reckon_saas_platform.plan_limits.check_file_storage",
    },
    "Tenant User Assignment": {
        "after_insert": "reckon_saas_platform.team.sync_tenant_user_access",
        "on_update": "reckon_saas_platform.team.sync_tenant_user_access",
    },
}

# Google reCAPTCHA and BulkSMSBD are configured in SaaS Platform Settings. Other
# apps may add captcha verifiers here, e.g.:
# reckon_saas_signup_captcha_verifier = ["my_app.captcha.verify"]

# The site root is the public marketing website (www/index). Signup and login stay
# on /reckonerp-signup and /login; see reckon_saas_platform.marketing.
home_page = "index"

website_route_rules = [
    {"from_route": "/bn", "to_route": "reckon_bn_home"},
    {"from_route": "/bn/features", "to_route": "reckon_bn_features"},
    {"from_route": "/bn/features/<slug>", "to_route": "reckon_features"},
    {"from_route": "/bn/industries", "to_route": "reckon_bn_industries"},
    {"from_route": "/bn/industries/<slug>", "to_route": "reckon_industries"},
    {"from_route": "/bn/modules", "to_route": "reckon_bn_modules"},
    {"from_route": "/bn/modules/<slug>", "to_route": "reckon_modules"},
    {"from_route": "/bn/integrations", "to_route": "reckon_bn_integrations"},
    {"from_route": "/bn/pricing", "to_route": "reckon_bn_pricing"},
    {"from_route": "/bn/faq", "to_route": "reckon_bn_faq"},
    {"from_route": "/features", "to_route": "reckon_features"},
    {"from_route": "/features/<slug>", "to_route": "reckon_features"},
    {"from_route": "/industries", "to_route": "reckon_industries"},
    {"from_route": "/industries/<slug>", "to_route": "reckon_industries"},
    {"from_route": "/modules", "to_route": "reckon_modules"},
    {"from_route": "/modules/<slug>", "to_route": "reckon_modules"},
    {"from_route": "/integrations", "to_route": "reckon_integrations"},
    {"from_route": "/pricing", "to_route": "reckon_pricing"},
    {"from_route": "/sitemap.xml", "to_route": "reckon_sitemap.xml"},
    {"from_route": "/robots.txt", "to_route": "reckon_robots.txt"},
    {"from_route": "/llms.txt", "to_route": "reckon_llms.txt"},
    {"from_route": "/llms-full.txt", "to_route": "reckon_llms_full.txt"},
    {"from_route": "/faq", "to_route": "reckon_faq"},
    {"from_route": "/invoice/<key>", "to_route": "reckon_invoice"},
    {"from_route": "/blog", "to_route": "reckon_blog"},
    {"from_route": "/blog/rss.xml", "to_route": "reckon_blog_rss.xml"},
    {"from_route": "/blog/<slug>", "to_route": "reckon_blog"},
    {"from_route": "/<key>.txt", "to_route": "reckon_indexnow_key.txt"},
    {"from_route": "/reckonerp-signup", "to_route": "reckonerp_signup"},
    {"from_route": "/reckon-saas-admin", "to_route": "reckon_saas_admin"},
    {"from_route": "/reckonerp-subscription", "to_route": "reckonerp_subscription"},
    {"from_route": "/reckonerp-pay", "to_route": "reckonerp_pay"},
    {"from_route": "/reckonerp-team", "to_route": "reckonerp_team"},
    {"from_route": "/terms-and-conditions", "to_route": "reckon_terms"},
    {"from_route": "/privacy-policy", "to_route": "reckon_privacy_policy"},
    {"from_route": "/refund-policy", "to_route": "reckon_refund_policy"},
    {"from_route": "/payment-policy", "to_route": "reckon_payment_policy"},
    {"from_route": "/security", "to_route": "reckon_security"},
]

# Public pages are served from a ready-made copy, including /features/<slug> and links with ad parameters.
page_renderer = ["reckon_saas_platform.page_cache.PublicPage"]

permission_query_conditions = {
    "SaaS Payment": "reckon_saas_platform.saas_security.get_vendor_only_query",
    "SaaS Invoice": "reckon_saas_platform.saas_security.get_vendor_only_query",
    "SEO Article": "reckon_saas_platform.saas_security.get_vendor_only_query",
    "SEO Suggestion": "reckon_saas_platform.saas_security.get_vendor_only_query",
    "SaaS Plan": "reckon_saas_platform.saas_security.get_vendor_only_query",
    "SaaS Coupon": "reckon_saas_platform.saas_security.get_vendor_only_query",
    "SaaS Registration": "reckon_saas_platform.saas_security.get_vendor_only_query",
    "SaaS Subscription": "reckon_saas_platform.saas_security.get_vendor_only_query",
    "Tenant Provisioning Job": "reckon_saas_platform.saas_security.get_vendor_only_query",
    "Tenant User Assignment": "reckon_saas_platform.tenant_security.get_tenant_user_assignment_query",
}

has_permission = {
    "SaaS Payment": "reckon_saas_platform.saas_security.has_vendor_only_permission",
    "SaaS Invoice": "reckon_saas_platform.saas_security.has_vendor_only_permission",
    "SEO Article": "reckon_saas_platform.saas_security.has_vendor_only_permission",
    "SEO Suggestion": "reckon_saas_platform.saas_security.has_vendor_only_permission",
    "SaaS Plan": "reckon_saas_platform.saas_security.has_vendor_only_permission",
    "SaaS Coupon": "reckon_saas_platform.saas_security.has_vendor_only_permission",
    "SaaS Platform Settings": "reckon_saas_platform.saas_security.has_vendor_only_permission",
    "SaaS Registration": "reckon_saas_platform.saas_security.has_vendor_only_permission",
    "SaaS Subscription": "reckon_saas_platform.saas_security.has_vendor_only_permission",
    "Tenant Provisioning Job": "reckon_saas_platform.saas_security.has_vendor_only_permission",
    "Tenant User Assignment": "reckon_saas_platform.tenant_security.has_tenant_user_assignment_permission",
}

fixtures = [
    {
        "dt": "Role",
        "filters": [["name", "in", ["Reckon Vendor Superuser"]]],
    },
    {
        "dt": "Workspace",
        "filters": [["name", "=", "Reckon SaaS Admin"]],
    },
]

# The Ask AI and Aura AI assistant pages are one page now.
website_redirects = [
    {"source": "/features/ask-ai", "target": "/features/aura-ai-assistant", "redirect_http_status": 301},
    {"source": "/features/reckon-ai-assistant", "target": "/features/aura-ai-assistant", "redirect_http_status": 301},
    {"source": "/bn/features/ask-ai", "target": "/bn/features/aura-ai-assistant", "redirect_http_status": 301},
    {"source": "/bn/features/reckon-ai-assistant", "target": "/bn/features/aura-ai-assistant", "redirect_http_status": 301},
]

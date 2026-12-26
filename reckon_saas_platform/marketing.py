"""Content, SEO data and URLs for the public marketing site.

The pages under ``www/`` stay thin: they ask this module for a page description
and render it. Everything here is plain Python data except :func:`get_modules`,
which reads the real module registry (the ``reckon_saas_modules`` hooks), so a
module page exists exactly when a product app is installed and on sale.

Addresses are site-relative. Absolute URLs (canonical, Open Graph, sitemap,
JSON-LD) are built from a base URL passed in by the caller, which is the
domain the page is served from; no domain is written down here.
"""

from __future__ import annotations

import json
import re
from urllib.parse import quote
from xml.sax.saxutils import escape as xml_escape

import frappe

from reckon_saas_platform import (
    aura_content,
    card_sales,
    company_links,
    marketing_bn,
    module_assets,
    module_content,
    motion_content,
)

SITE_NAME = "ReckonERP"
BRAND_NAME = SITE_NAME
POWERED_BY = "Powered by ReckonERP"
SUPPORT_EMAIL = "hello@reckon.tech"
COMPANY_SITE = "https://www.reckon.tech/"
WHATSAPP_DISPLAY = "+8801325-009955"
WHATSAPP_NUMBER = "8801325009955"
PUBLISHER = "Reckon Technologies Ltd."
LEGAL_NAME = "ReckonERP by Reckon Technologies Ltd."
FACEBOOK_URL = "https://www.facebook.com/reckontechnologies/"
ADDRESS_TEXT = "Uttara, Dhaka, Bangladesh"
MAP_URL = "https://share.google/TPBZbPvw4CzCOQBtI"
GOOGLE_PROFILE_URL = "https://share.google/JA0itouXUgeC46uB4"  # the Google Business Profile
OPEN_HOURS_TEXT = "Sun-Thu 9 am - 7 pm (Bangladesh); Mon-Fri for global teams, overlapping US and UK hours"
# The Bangladesh team works Sunday to Thursday; the global team (US and UK overlap) works Monday to Friday,
# with hours set by the overlap, so only the Bangladesh hours are given as structured data.
OPEN_HOURS_SPEC = {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"], "opens": "09:00", "closes": "19:00"}

HOME = "/"
FEATURES = "/features"
MODULES = "/modules"
INTEGRATIONS = "/integrations"
PRICING = "/pricing"
# The one order modules are shown in everywhere (menu, footer, home, modules and pricing pages), by key; any other module follows in its usual order.
MODULE_ORDER = ("sales_agent", "reckonerp", "accounts", "crm", "hrms", "distribution")
# Features follow the modules they belong to (selling, ERP, field sales), then what every module shares.
FEATURE_ORDER = (
    "ai-assisted-selling",
    "aura-ai-assistant",
    "modular-erp",
    "field-sales-and-visits",
    "ai-agent-development",
    "integrations-and-channels",
    "roles-and-security",
    "separate-company-workspaces",
    "bangla-and-english",
    "plans-and-billing",
    "self-serve-signup",
)
CURRENCY_SYMBOLS = {"BDT": "\u09f3", "USD": "$", "EUR": "\u20ac", "INR": "\u20b9"}
CYCLE_WORDS = {"Monthly": "month", "Quarterly": "quarter", "Half Yearly": "6 months", "Yearly": "year", "Annual": "year"}
FAQ = "/faq"
INDUSTRIES_PATH = "/industries"
SIGNUP = "/reckonerp-signup"
LOGIN = "/login"
LOGO = "/assets/reckon_saas_platform/images/reckonerp-logo.webp"
LOGO_SIZE = (360, 232)
LOGO_SMALL = "/assets/reckon_saas_platform/images/reckonerp-logo-192.webp"
LOGO_SMALL_SIZE = (192, round(192 * 232 / 360))
LOGO_SOCIAL = "/assets/reckon_saas_platform/images/reckonerp-logo-512.png"
ICON = "/assets/reckon_saas_platform/images/reckonerp-icon-64.png"
HERO_IMAGE = "/assets/reckon_saas_platform/images/marketing-hero.webp?v=2"
HERO_IMAGE_DARK = "/assets/reckon_saas_platform/images/marketing-hero-dark.webp?v=2"
HERO_IMAGE_640 = "/assets/reckon_saas_platform/images/marketing-hero-640.webp?v=2"
HERO_IMAGE_DARK_640 = "/assets/reckon_saas_platform/images/marketing-hero-dark-640.webp?v=2"
IMAGE_DIR = "/assets/reckon_saas_platform/images"

# Illustrations drawn for this site: (file, alt text, width, height).
ILLUSTRATIONS = {
    "erp": ("illus-erp.svg", "ERP dashboard with a sales chart, stock value and invoices", 480, 320),
    "crm": ("illus-crm.svg", "CRM pipeline with lead cards moving from new to won", 480, 320),
    "automation": (
        "illus-automation.svg",
        "Automation flow from a new lead through an AI step to email, approval and CRM sync",
        480,
        320,
    ),
    "ai": ("illus-ai.svg", "AI assistant drafting a reply that waits for a person to approve", 480, 320),
}
# Which illustration describes a module or feature best.
MODULE_ILLUSTRATION = {"distribution": "erp", "accounts": "erp", "sales_agent": "crm", "hrms": "erp", "crm": "crm", "reckonerp": "erp"}
FEATURE_ILLUSTRATION = {
    "self-serve-signup": "automation",
    "separate-company-workspaces": "erp",
    "plans-and-billing": "erp",
    "modular-erp": "erp",
    "bangla-and-english": "ai",
    "roles-and-security": "crm",
    "integrations-and-channels": "automation",
    "ai-assisted-selling": "ai",
    "aura-ai-assistant": "ai",
    "field-sales-and-visits": "crm",
    "ai-agent-development": "automation",
}

# Crawlers that fetch pages for search and AI answers. All are welcome on the
# public pages; the app itself stays out of reach.
CRAWLERS = (
    "Googlebot",
    "Bingbot",
    "DuckDuckBot",
    "Applebot",
    "Applebot-Extended",
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "Claude-SearchBot",
    "Claude-User",
    "anthropic-ai",
    "PerplexityBot",
    "Perplexity-User",
    "Google-Extended",
    "CCBot",
    "Bytespider",
    "meta-externalagent",
    "cohere-ai",
)
PRIVATE_PATHS = (
    "/reckon_",
    "/index/",
    "/index$",
    "/app/",
    "/app$",
    "/desk",
    "/api",
    "/login",
    "/me",
    "/update-password",
    "/reckon-saas-admin",
    "/reckonerp-subscription",
    "/reckonerp-team",
)

# --- Icons -------------------------------------------------------------------
# 24x24 outline glyphs, drawn for this site (stroke only, no fills).
GLYPHS = {
    "chat": "M4 5h16v11H9l-5 4z",
    "mail": "M3 6h18v12H3zM3 7l9 7 9-7",
    "phone": "M6 3h4l1.5 5-2 1.5a11 11 0 0 0 5 5l1.5-2 5 1.5v4a2 2 0 0 1-2 2A16 16 0 0 1 4 5a2 2 0 0 1 2-2z",
    "send": "M3 11l18-8-8 18-2-8z",
    "search": "M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM16 16l5 5",
    "spark": "M12 2l2.2 6.3L21 10l-6.8 1.7L12 19l-2.2-7.3L3 10l6.8-1.7z",
    "cpu": "M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4",
    "form": "M5 3h14v18H5zM8 8h8M8 12h8M8 16h5",
    "shield": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z",
    "mic": "M12 3a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5 11a7 7 0 0 0 14 0M12 18v3",
    "sms": "M4 4h16v12H8l-4 4zM8 9h8M8 12h5",
    "wave": "M2 12h3l2-6 4 12 3-9 2 3h6",
    "building": "M4 21V5l8-2v18M12 9h8v12M7 9h2M7 13h2M7 17h2M15 13h2M15 17h2",
    "billing": "M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6",
    "grid": "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
    "globe": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
    "user-check": "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21a7 7 0 0 1 14 0M16 11l2 2 4-4",
    "plug": "M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0zM12 18v3",
    "lock": "M6 11h12v10H6zM8 11V8a4 4 0 0 1 8 0v3",
    "route": "M5 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM19 9a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM7 17h6a3 3 0 0 0 0-6h-2a3 3 0 0 1 0-6h6",
    "book": "M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11",
    "image": "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15.5 9h.01",
    "cart": "M3 4h2l2.4 11h10.2L20 7H6M9 19.5h.01M16 19.5h.01",
    "target": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 12h.01",
}


def glyph(name: str) -> str:
    return GLYPHS.get(name, GLYPHS["grid"])


# --- Integrations and channels -------------------------------------------------
# Taken from the Sales Agent "Integrations" page and the platform's own signup
# checks. Names appear only to say what connects; the marks are generic glyphs
# or letters drawn for this site, not the owners' logos.
INTEGRATION_GROUPS = (
    ("messaging", "Messaging"),
    ("social", "Social and lead forms"),
    ("voice", "Voice and SMS"),
    ("email", "Email"),
    ("ai", "AI"),
    ("research", "Search and research"),
    ("platform", "Platform"),
)

INTEGRATIONS_LIST = (
    {"name": "Website chat", "group": "messaging", "glyph": "chat", "color": "#db2777"},
    {"name": "WhatsApp", "group": "messaging", "glyph": "chat", "color": "#16a34a"},
    {"name": "WhatChimp", "group": "messaging", "glyph": "chat", "color": "#25d366"},
    {"name": "Facebook Messenger", "group": "social", "mark": "f", "color": "#1877f2"},
    {"name": "Instagram", "group": "social", "mark": "ig", "color": "#c13584"},
    {"name": "LinkedIn", "group": "social", "mark": "in", "color": "#0a66c2"},
    {"name": "Meta lead ads", "group": "social", "glyph": "form", "color": "#1877f2"},
    {"name": "LinkedIn lead forms", "group": "social", "glyph": "form", "color": "#0a66c2"},
    {"name": "Twilio", "group": "voice", "glyph": "wave", "color": "#e11d48"},
    {"name": "SMS gateways (Bangladesh)", "group": "voice", "glyph": "sms", "color": "#ea580c"},
    {"name": "BulkSMSBD", "group": "voice", "glyph": "sms", "color": "#c2410c"},
    {"name": "SSL Wireless", "group": "voice", "glyph": "sms", "color": "#0e7490"},
    {"name": "Asterisk office phone", "group": "voice", "glyph": "phone", "color": "#475569"},
    {"name": "AI voice assistant", "group": "voice", "glyph": "mic", "color": "#9333ea"},
    {"name": "Email", "group": "email", "glyph": "mail", "color": "#2563eb"},
    {"name": "Brevo", "group": "email", "glyph": "send", "color": "#0b996e"},
    {"name": "Twilio SendGrid", "group": "email", "glyph": "send", "color": "#0284c7"},
    {"name": "Anthropic Claude", "group": "ai", "glyph": "spark", "color": "#c2410c"},
    {"name": "OpenAI", "group": "ai", "glyph": "cpu", "color": "#10a37f"},
    {"name": "Local AI server", "group": "ai", "glyph": "cpu", "color": "#475569"},
    {"name": "Google Places", "group": "research", "glyph": "search", "color": "#ea4335"},
    {"name": "Google Search", "group": "research", "mark": "G", "color": "#4285f4"},
    {"name": "SerpAPI", "group": "research", "glyph": "search", "color": "#0ea5e9"},
    {"name": "Apify", "group": "research", "glyph": "search", "color": "#334155"},
    {"name": "Scrapingdog", "group": "research", "glyph": "search", "color": "#16a34a"},
    {"name": "ScrapingBee", "group": "research", "glyph": "search", "color": "#d97706"},
    {"name": "Brave Search", "group": "research", "glyph": "search", "color": "#fb542b"},
    {"name": "Google reCAPTCHA", "group": "platform", "glyph": "shield", "color": "#4285f4"},
    {"name": "Email verification", "group": "platform", "glyph": "mail", "color": "#2563eb"},
    {"name": "SMS one-time codes", "group": "platform", "glyph": "sms", "color": "#ea580c"},
)

TRADEMARK_NOTE = (
    "Product names are trademarks of their owners and are used only to describe what "
    "ReckonERP can connect to. The marks shown are simple icons drawn for this site; "
    "no affiliation or endorsement is implied."
)

# --- Product features (one page each) ------------------------------------------
FEATURE_LIST = (
    {
        "slug": "self-serve-signup",
        "title": "Self-serve signup",
        "icon": "user-check",
        "summary": "Create a verified company workspace on your own, in minutes.",
        "description": "Sign up for ReckonERP with an emailed link and an SMS code, pick a "
        "plan, and get a provisioned company workspace without waiting for a setup call.",
        "intro": "A business owner picks a module and a plan, proves the email address and "
        "phone number are real, and the platform creates the Company, the owner account and "
        "the first data for that module.",
        "points": [
            "Pick a module and a plan, then enter your company details",
            "Email link and SMS one-time code confirm who you are before anything is created",
            "Captcha and per-address rate limits keep bots out of the signup form",
            "A provisioning job builds the workspace and can be retried if it fails",
        ],
        "faqs": [
            (
                "Do I need a credit card to start?",
                "Signup collects company details and verifies your email and phone. Payment "
                "follows the plan you choose; plans that include a trial start with it.",
            ),
            (
                "How long does setup take?",
                "Verification takes a couple of minutes. Provisioning then runs in the "
                "background and the workspace opens as soon as it is ready.",
            ),
        ],
    },
    {
        "slug": "separate-company-workspaces",
        "title": "Separate company workspaces",
        "icon": "building",
        "summary": "Every customer works inside its own Company, apart from all others.",
        "description": "Each ReckonERP customer gets an isolated Company on ERPNext, with "
        "permission rules that keep one tenant's records out of another tenant's view.",
        "intro": "ReckonERP is multi-tenant by design. Records are owned by the customer's "
        "Company, and permission checks filter every list and report to that Company.",
        "points": [
            "One Company per customer, created at signup",
            "Permission rules limit accounting, stock and sales records to the owner Company",
            "Vendor-only data such as plans, payments and registrations stays out of tenant reach",
            "Team members are assigned to a Company and roles by the owner",
        ],
        "faqs": [
            (
                "Can another customer see my data?",
                "No. Lists, reports and documents are filtered to your Company, and platform "
                "records such as plans and payments are visible to the vendor only.",
            ),
        ],
    },
    {
        "slug": "plans-and-billing",
        "title": "Plans, trials and billing",
        "icon": "billing",
        "summary": "Plans per module, trial days, billing cycles and verified payments.",
        "description": "ReckonERP plans belong to a module and carry a price, a billing cycle "
        "and optional trial days. Payments are verified and access follows the subscription.",
        "intro": "Each plan is bought for one module. A subscription moves through trial, "
        "active, grace and expired states by date, and the subscription page shows where "
        "you stand.",
        "points": [
            "Plans per module with price, currency, billing cycle and trial days",
            "Payment verification before a subscription becomes active",
            "A grace period after the paid period ends before access closes",
            "Status is decided from dates, so access never waits for a background job",
        ],
        "faqs": [
            (
                "Can I run two modules?",
                "Yes. A company keeps access while any of its module subscriptions is active, "
                "and each module is billed on its own plan.",
            ),
            (
                "What happens when a subscription ends?",
                "After the grace period the workspace stops opening and sends you to the "
                "subscription page, where you can renew.",
            ),
        ],
    },
    {
        "slug": "modular-erp",
        "title": "Modular ERP",
        "icon": "grid",
        "summary": "Start with the module you need and add others on the same platform.",
        "description": "ReckonERP is built from modules on ERPNext. Each product app registers "
        "itself with the platform, and customers subscribe only to the modules they use.",
        "intro": "Product apps such as Distribution, Accounts and the Sales AI Agent plug into "
        "one platform. Each has its own plans, roles and starting data, and the desk shows "
        "only the pages that belong to the modules you subscribe to.",
        "points": [
            "Every module registers its plans, roles and starting data with the platform",
            "A vendor can switch a module off for new signups at any time",
            "Desk pages and reports are limited to the modules a company subscribed to",
            "New modules appear on this site as soon as their app is installed",
        ],
        "faqs": [
            (
                "Which modules are available?",
                "The modules page lists every module that is installed and on sale right now.",
            ),
        ],
    },
    {
        "slug": "bangla-and-english",
        "title": "Multi-language support",
        "icon": "globe",
        "summary": "Signup in your language, with multi-language workflows for field teams.",
        "description": "ReckonERP signup works in multiple languages, and the Distribution "
        "module is designed multi-language for field sales and delivery staff.",
        "intro": "Many users work faster in their own language. The signup flow offers several "
        "languages, and field-facing modules such as Distribution are written with labels "
        "in your language in mind.",
        "points": [
            "Switch the signup page between languages",
            "Multi-language mobile screens for field staff in the Distribution module",
            "Bangladeshi SMS gateways for one-time codes and notifications",
            "Currency and plans shown in BDT where the plan is priced in BDT",
        ],
        "faqs": [
            (
                "Is the whole ERP multi-language?",
                "Signup and the Distribution field workflows are multi-language ready. Other desk "
                "screens follow ERPNext's translations.",
            ),
        ],
    },
    {
        "slug": "roles-and-security",
        "title": "Roles and security",
        "icon": "lock",
        "summary": "Role-based access, verified owners and guarded sign-in.",
        "description": "ReckonERP gives each module its own roles, checks owners at signup "
        "and rate-limits public forms, so a company controls who sees and changes what.",
        "intro": "The owner assigns module roles to the team. Public forms are protected with "
        "captcha and rate limits, and passwords are checked against the site's password "
        "policy.",
        "points": [
            "Module roles such as Admin, Manager and User control what each person can open",
            "Passwords are checked against the site's password policy at signup",
            "Rate limits count failed and repeated attempts per address",
            "Vendor administration is separate from every customer workspace",
        ],
        "faqs": [
            (
                "Who can administer the platform?",
                "Only users with the vendor superuser role. Customers cannot open platform "
                "plans, payments or other tenants.",
            ),
        ],
    },
    {
        "slug": "integrations-and-channels",
        "title": "Integrations and channels",
        "icon": "plug",
        "summary": "WhatsApp, social, SMS, voice and email channels in one place.",
        "description": "ReckonERP connects messaging, social, SMS, voice and email channels, "
        "plus AI and research services, so customer conversations and campaigns share one "
        "system.",
        "intro": "The Sales AI Agent module lists each channel on a single Integrations page: "
        "connect it, see whether it is on, and keep keys per business. Platform checks such "
        "as SMS codes and captcha use their own integrations.",
        "points": [
            "Messaging: website chat and WhatsApp",
            "Social: Facebook Messenger, Instagram, LinkedIn and lead forms",
            "Voice and SMS: Twilio, Bangladeshi gateways and an Asterisk office phone",
            "Email through your mailbox, Brevo or SendGrid, with delivery events",
        ],
        "faqs": [
            (
                "Do I have to use every channel?",
                "No. Each channel is off until you connect it, and each business keeps its own "
                "keys.",
            ),
        ],
    },
    {
        "slug": "aura-ai-assistant",
        "title": "Aura AI Assistance",
        "icon": "spark",
        "summary": "Ask for figures, approve changes, read files, see forecasts and get reports by email. In every plan.",
        "description": "Aura AI answers from your own ERP records, prepares work for your approval, reads bills and "
        "files, forecasts sales and emails reports. In every plan.",
        "intro": "Aura AI is the assistant built into every ReckonERP module. Ask a question in your own words and "
        "get figures from your records, a document ready to approve, or the steps to do it yourself.",
        "points": [
            "Figures on request: sales, purchases, profit and loss, dues, cash flow, stock, attendance, leave, leads and more",
            "Answers as cards, charts and tables, written while you watch, with Stop, Listen and PDF",
            "Approval cards: it prepares invoices, orders, quotations, customers, items or leads, and saves only when you approve",
            "Files in the chat: ask about a photo, PDF, Excel, Word or CSV file, check its totals and compare it with a record",
            "Fill with AI: paste a purchase order or email, speak it, or upload a photo or PDF, and it fills the sales or purchase form for you to review",
            "Forecasts of sales and cash, unusual entries, reorder and supplier advice, each with its method and past error",
            "Reports by email every day, week or month, to you and colleagues in your company",
            "\"What can I ask?\" lists ready questions by module, and shows only the ones your login can use",
            "Your saved chats, with search, so you can carry on where you stopped",
            "Self-service implementation: it walks you through setting up your company, users, items and opening data",
            "Multi-language answers: ask in your language and it replies in the language you used",
            "Voice support: speak your question, which suits mobile and staff in the field",
        ],
        "faqs": [
            (
                "What can I ask Aura AI?",
                "Ask about sales, purchases, accounts, stock, HR, CRM and how to do a task. For example: \"What did we sell "
                "this month, by customer?\", \"Who owes us money for more than 60 days?\" or \"Which items should I reorder?\". "
                "The question mark in the panel lists ready questions for the modules and permissions you have.",
            ),
            (
                "What can Aura AI not do?",
                "It cannot delete records, make payments, post journal entries, run payroll, or change users, roles and "
                "settings. Forecasts are estimates and need at least six full months of invoices. It gives advice on what "
                "to buy, but it never places an order.",
            ),
            (
                "Where does my data go when I ask a question?",
                "Your question, the figures needed to answer it and any file you attach are sent to the AI provider set up "
                "for the service. It reads only what your login may open, and one company never sees another company's records.",
            ),
            (
                "What is Aura AI Assistance and how does it help me set up and use ReckonERP myself?",
                "Aura AI Assistance is the agentic support, included in every plan of every module. Ask it how to set up your company, import your data, create an invoice or run a report, and it answers from the product's own guides and shows the steps, so you can get live and keep going without waiting for a person. It works inside your own permissions, and nothing changes in your records until you review and approve it.",
            ),
            (
                "What is Fill with AI and which forms does it work on?",
                "Fill with AI reads a purchase order, bill, email or your own notes and fills a new Sales Invoice, Sales Order, "
                "Delivery Note, Quotation, Purchase Order, Purchase Invoice or Purchase Receipt. Paste the text, speak it in your language, "
                "or upload a photo or PDF. It finds the customer or supplier, the items, quantities and rates, matches them "
                "to your own records, and fills the form. Nothing is saved until you click Save.",
            ),
            (
                "Can Fill with AI create a new customer, supplier or item?",
                "Yes, but only after you confirm. When it finds a name that is not in your records yet, it lists them and you choose "
                "which to create and can rename them first. Each new record is made with your own permissions and the default "
                "settings, and is marked for review.",
            ),
            (
                "Is Fill with AI limited by plan?",
                "Each plan can switch Fill with AI on or off and sets how many times each person can use it per day. Ask us which "
                "applies to the plan you choose.",
            ),
            (
                "Does Aura AI Assistance answer in my language, and can I talk to it?",
                "Yes. Ask in your language and Aura AI Assistance replies in the language you used, and it also understands other languages. Voice support lets you speak your question instead of typing it, which suits staff on the move and on mobile.",
            ),
            (
                "Can Aura AI change my data on its own?",
                "No. It shows a preview of the target and values. Nothing is applied until you "
                "approve, and the server checks your permissions again at that moment.",
            ),
            (
                "Can it see other people's records?",
                "It works inside the permissions of the person asking, so it cannot read what "
                "that person cannot open.",
            ),
            (
                "Is Aura AI included in the subscription?",
                "Aura AI Assistance help is included in every plan. AI model and messaging channel usage, "
                "and custom integrations, are additional; ask us for pricing for your usage.",
            ),
        ],
    },
    {
        "slug": "field-sales-and-visits",
        "title": "Field sales visits",
        "icon": "route",
        "summary": "Schedule customer visits, check in with GPS and keep a history of every visit.",
        "description": "Plan field visits against leads, deals and customers, check in and out "
        "with GPS, see visits on a map and keep outcomes and follow-ups.",
        "intro": "Reckon CRM adds field sales to your customer records: managers schedule visits, "
        "reps check in on site, and every completed visit keeps its outcome and next step.",
        "points": [
            "Schedule visits for several team members against a lead, deal or organisation",
            "Interactive map with the customer's location and a geofence",
            "GPS check-in and check-out at the time of the visit",
            "Completed visits keep their outcome, notes, duration and follow-up date",
        ],
        "faqs": [
            (
                "Is field sales part of self-serve signup?",
                "Reckon CRM is offered on request, on a dedicated cloud or on-premises. Message "
                "us and we will set it up with you.",
            ),
        ],
    },
    {
        "slug": "ai-agent-development",
        "title": "AI agent development and automation",
        "icon": "spark",
        "summary": "Custom AI agents, assistants and workflow automation, built around your ERP and CRM data.",
        "description": "Custom AI agents for business: LLM assistants, RAG on your own "
        "documents, MCP, multi-agent workflows and integrations, with human approval.",
        "intro": "Beyond the ready-made Aura AI Assistance and Sales AI Agent, we design and "
        "build AI agents for your own processes. Each one is scoped after a requirement "
        "analysis, works inside your permissions, and shows its work before anything changes.",
        "points": [
            "Agentic AI: agents that plan a task, call your ERP and CRM, and report back",
            "LLM applications and copilots for sales, support, finance and operations",
            "RAG: answers drawn from your own documents and records, with the source shown",
            "MCP servers that let AI tools use your systems through a controlled interface",
            "Multi-agent workflows where a researcher, a drafter and a checker share one job",
            "Business integrations with WhatsApp, email, SMS, voice and your other systems",
            "AI workflow automation for sales, marketing, HR and back-office routines",
            "Human approval, permission checks and an action log on every change",
        ],
        "faqs": [
            (
                "What kinds of AI agents can you build?",
                "Sales and lead-generation agents, customer-support assistants, document and "
                "records question-answering, workflow automation across ERP and CRM, and "
                "multi-agent flows. We scope each one after a requirement analysis.",
            ),
            (
                "Do you work with LLMs, RAG and MCP?",
                "Yes. We build LLM applications, retrieval over your own documents (RAG) and MCP "
                "servers that expose your systems to AI tools in a controlled way.",
            ),
            (
                "Can an agent change my data without asking?",
                "Not unless you decide so. Our designs show a preview and wait for a person's "
                "approval, check permissions at that moment and log every action.",
            ),
            (
                "Can the models run on our own servers?",
                "Where your requirements need it, yes: an OpenAI-compatible model server on your "
                "own infrastructure can be used. Quality and cost depend on the model you choose.",
            ),
            (
                "How is custom AI development priced?",
                "It is quoted separately after requirement analysis. AI and integration usage "
                "(model calls, WhatsApp, SMS and so on) is billed in addition.",
            ),
            (
                "Do you build AI agents for companies in Bangladesh?",
                "Yes, for companies in Bangladesh and worldwide. Multi-language support is "
                "supported, and we can work on site on request.",
            ),
        ],
    },
    {
        "slug": "ai-assisted-selling",
        "title": "AI-assisted selling",
        "icon": "spark",
        "summary": "AI agents for sales, messages, content, online stores and campaigns, on Copilot or Autopilot.",
        "description": "The Sales AI Agent finds customers, answers messages, creates content, supports online "
        "orders and runs campaigns, with you in control.",
        "intro": "The Sales AI Agent module brings five agents together: Sales, Conversations, Content and "
        "Media, Commerce and Campaign. You choose what waits for your approval and what runs on Autopilot.",
        "points": [
            "Find new customers and see why each lead is a good fit",
            "Answer every channel from one inbox, with a person ready to take over",
            "Create posts, pictures and videos, and publish to your Facebook Page and LinkedIn",
            "Connect your online store and answer price, stock and order questions",
            "Run email, SMS and WhatsApp campaigns with Copilot or Autopilot",
        ],
        "faqs": [
            (
                "Will it message people without approval?",
                "Only if you allow it. Replies and messages wait for approval by default. You can switch on "
                "automatic replies, and let Autopilot send a campaign you have already approved.",
            ),
        ],
    },
)
FEATURE_LIST = tuple(sorted(FEATURE_LIST, key=lambda f: FEATURE_ORDER.index(f["slug"]) if f["slug"] in FEATURE_ORDER else len(FEATURE_ORDER)))

# --- Module copy: marketing text layered on the registry's own fields -----------
MODULE_COPY = {
    "reckonerp": {
        "seo_title": "ReckonERP: accounts, HR and payroll in one plan",
        "headline": "ReckonBooks, HR and payroll in one ReckonERP subscription",
        "tagline": "ReckonBooks: complete accounting, sales, purchase, inventory and stock software for your business, with Reckon HRMS, biometric attendance and a mobile app.",
        "audience": "Growing businesses that want their books and their people in one place",
        "benefits": [
            "ReckonBooks and Reckon HRMS in one subscription and one invoice",
            "Biometric attendance from your ZKTeco devices, and a mobile app for staff",
            "App-based geo check-in so you know where field staff clock in from",
            "The Enterprise plan in Taka adds Sales AI Agent; with dollar plans it is a separate subscription",
            "Reckon CRM is included and runs on the same company as ReckonBooks, so selling and booking stay in one place",
            "Asset and project management for ReckonBooks are available on request",
        ],
        "faqs": [
            (
                "What is in a ReckonERP plan?",
                "Every plan includes ReckonBooks and Reckon HRMS, with biometric attendance, the mobile app and geo check-in. "
                "The Enterprise plan in Taka also includes Reckon Sales AI Agent; with dollar plans it is a separate subscription. AI and channel usage is billed separately.",
            ),
            (
                "Are CRM, Sales AI Agent, assets and projects part of ReckonERP?",
                "Reckon CRM is included in every ReckonERP plan and runs on the same company as ReckonBooks, so selling and booking stay in one place. "
                "Sales AI Agent comes with the Enterprise plan in Taka; with dollar plans it is a separate subscription. Asset and project management are available on request.",
            ),
        ],
    },
    "distribution": {
        "seo_title": "Distribution management software in Bangladesh",
        "headline": "FMCG distribution software for route sales, collections and stock",
        "tagline": "Routes, deliveries, collections and stock for FMCG distributors.",
        "audience": "FMCG distributors, wholesalers and van-sales teams",
        "benefits": [
            "Plan SR and DSR routes and see what each team delivered",
            "Track retailer dues and collect against them in the field",
            "Know the cash each DSR is carrying, to the taka",
            "Handle goods supplied by principals alongside your own stock",
        ],
        "faqs": [
            (
                "Can my field team use it on a phone?",
                "Yes. The Distribution module includes a multi-language mobile app that works "
                "in the browser.",
            ),
            (
                "Does it handle accounting?",
                "It runs on ERPNext, so invoices, payments and stock post to the books of "
                "your Company.",
            ),
        ],
    },
    "accounts": {
        "seo_title": "ReckonBooks: accounting, sales and inventory software",
        "headline": "ReckonBooks: complete accounting, sales, purchase, inventory and stock software for your business",
        "tagline": "Complete Accounting, Sales, Purchase, Inventory & Stock management software for your business.",
        "audience": "Shops, traders and small companies that need clean books",
        "benefits": [
            "Raise sales invoices and quotations, and record purchase bills and orders",
            "Keep stock and warehouses in step with what you buy and sell",
            "Record cash, bank and payments in one place",
            "Read the books in a Tally-style view, in your language",
            "Reckon CRM and Sales AI Agent run on the same company as ReckonBooks, so selling and booking stay in one place",
            "Asset and project management for ReckonBooks are available on request",
        ],
        "faqs": [
            (
                "Is this a full accounting system?",
                "Yes. It is built on ERPNext's accounting with a simpler set of screens for "
                "small businesses.",
            ),
        ],
    },
    "sales_agent": {
        "seo_title": "AI agents for sales, marketing and customer support",
        "headline": "AI agents for sales, conversations, content, online stores and campaigns",
        "tagline": "AI agents that find customers, answer messages, create content, support online orders and run campaigns.",
        "audience": "Any business that sells or talks to customers online: shops, online stores, service companies, agencies and suppliers",
        "benefits": [
            "Find new customers and see why each lead is a good fit",
            "Answer every channel from one inbox, with a person ready to take over",
            "Create posts, pictures and videos, and publish to your Facebook Page and LinkedIn",
            "Connect your online store and answer price, stock and order questions",
            "Run email, SMS and WhatsApp campaigns with Copilot or Autopilot",
        ],
        "faqs": [],  # module_content has them
    },
}

MODULE_COPY.update(
    {
        "hrms": {
            "seo_title": "HR and payroll software in Bangladesh",
            "headline": "HR, attendance, leave and payroll software for small businesses",
            "tagline": "Employees, attendance, leave and payroll in one private workspace per company.",
            "audience": "Small and growing companies that run HR from spreadsheets",
            "benefits": [
                "Keep one record per employee",
                "Record attendance and organise shifts",
                "Let employees request leave and managers approve it",
                "Run payroll from the attendance and leave you recorded",
            ],
            "faqs": [],
        },
        "crm": {
            "seo_title": "CRM software in Bangladesh for leads and deals",
            "headline": "CRM software for leads, deals and sales teams",
            "tagline": "Leads, deals and organizations for sales teams, in a private workspace.",
            "audience": "Sales teams that track leads in spreadsheets or chat threads",
            "benefits": [
                "Capture and track every lead",
                "Move deals through your pipeline",
                "Keep organizations and contacts together",
                "Give owners and the team the access each needs",
            ],
            "faqs": [],
        },
    }
)

# Plain-language labels for the registry's ``subscription_features`` keys.
ASK_AI_LABEL = "Aura AI Assistance: agentic support"  # every plan of every module includes it


# Every plan of every module also includes these; shown on plans, comparisons and service pages.
EVERY_PLAN_LABELS = (ASK_AI_LABEL, "Multi currency", "Multi language", "Multi branch", "Multi warehouse")


def with_ask_ai(features: list[str]) -> list[str]:
    return [*features, *(label for label in EVERY_PLAN_LABELS if label not in features)]


FEATURE_LABELS = {
    "reckon_accounts": "ReckonBooks: accounting, sales, purchase, inventory and stock",
    "reckon_hrms": "Reckon HRMS: employees, attendance, leave and payroll",
    "biometric_attendance": "Biometric attendance from ZKTeco devices",
    "mobile_app": "Mobile app for staff attendance and leave",
    "geo_tracking": "App-based geo check-in for field staff",
    "dsr_routes": "DSR route planning and delivery tracking",
    "retailer_receivable": "Retailer dues and collections",
    "dsr_cash_custody": "DSR cash custody",
    "supplier_provided_goods": "Supplier-provided goods",
    "bangla_pwa": "Multi-language mobile app",
    "sales_invoices_and_quotations": "Sales invoices and quotations",
    "purchase_bills_and_orders": "Purchase bills and orders",
    "stock_and_warehouses": "Stock and warehouses",
    "cash_bank_and_payments": "Cash, bank and payments",
    "tally_style_books_and_reports": "Tally-style books and reports",
    "team_roles_for_sales_purchase_stock": "Team roles for sales, purchase and stock",
    "lead_discovery_campaigns": "Lead discovery campaigns",
    "website_research_with_evidence": "Website research with evidence",
    "deterministic_lead_scoring": "Rule-based lead scoring",
    "frappe_crm_sync": "CRM sync",
    "email_sequences_with_approval": "Email sequences with approval",
    "claude_ai_research_and_drafting": "AI research and drafting",
    "ask_ai": ASK_AI_LABEL,
}

ACRONYMS = frozenset({"sr", "dsr", "pwa", "erp", "crm", "hr", "pos", "sms", "vat", "gl", "ai"})

SHOWCASE = (
    ("erp", "ERP", "Sales, stock, collections and books for your company, in one place."),
    ("crm", "CRM", "Leads and customers move through a pipeline your whole team can see."),
    ("automation", "Automation", "Triggers hand work to steps that draft, route and sync for you."),
    ("ai", "AI assistance", "AI drafts, researches and answers; you choose what needs your approval."),
)

FAMILY_APPS = (
    {
        "name": "Aura AI Assistance",
        "text": "Ask for figures, charts and forecasts from your own records, approve prepared documents "
        "and get reports by email.",
        "url": "/features/aura-ai-assistant",
    },
    {
        "name": "Reckon CRM",
        "text": "Field sales on your CRM: visit scheduling, GPS check-in and check-out, customer "
        "maps and visit history.",
        "url": "/features/field-sales-and-visits",
    },
    {
        "name": "Reckon Constructions",
        "text": "Construction projects from estimate to bill: BOQ revisions, measurements, rate "
        "analysis, procurement, site execution, variations and progress certificates.",
    },
    {
        "name": "Reckon Real Estate",
        "text": "Property development and sales: projects, buildings and units, bookings, "
        "installment plans, land and joint-venture agreements, handovers, collections, "
        "contractor bills and budgets.",
    },
    {
        "name": "Reckon HRMS",
        "text": "Simple HR for small teams: employees, attendance, salary and bulk salary payment, "
        "payslip PDFs and HR reports.",
    },
    {
        "name": "Reckon HR Policy",
        "text": "Configurable attendance consequences and payroll additions that follow your own "
        "company policy.",
    },
    {
        "name": "Restaurant and central kitchen",
        "text": "Branches that share a central store and kitchen: requisition, stock movement, "
        "production, delivery and branch-wise sales.",
    },
)
FAMILY_NOTE = (
    "These products are offered on request, on a dedicated cloud or on-premises, and are not on "
    "self-serve signup yet. Customisation and implementation are quoted separately."
)

AI_NOTE = "Aura AI comes with every plan. AI usage and integration tools are billed separately."

DEPLOYMENTS = (
    {
        "title": "Shared cloud",
        "text": "Sign up online from anywhere and start in your own private company workspace. Fastest way to begin.",
    },
    {
        "title": "Dedicated cloud",
        "text": "Your own cloud server for isolation and your own release schedule. "
        "Customisation and set-up are quoted separately.",
    },
    {
        "title": "On-premises",
        "text": "Installed on your own infrastructure with customisation and support. "
        "Quoted to your requirements.",
    },
)

SERVICES = (
    ("Cloud ERP modules", "Distribution, Accounts, HRMS, CRM and Sales AI, each in a private company workspace."),
    ("Multi-currency", "Quote, invoice and keep books in more than one currency, with plans priced in BDT, USD, EUR or INR."),
    ("Multi-language", "Multi-language screens today, and more languages through translation on request."),
    ("Easy to customise", "The enterprise package shapes fields, workflows, reports, print formats and integrations to how you work."),
    ("Dedicated cloud or on-premises", "Your own server or ours, with your release schedule, backups and access rules."),
    ("Aura AI and integrations", "AI that works on your own records with approval, plus WhatsApp, SMS and email channels. Usage is billed separately."),
    ("Implementation and training", "Requirement analysis, data migration, setup and team training, quoted for your business."),
    ("Support", "Help by email and WhatsApp, with faster or dedicated support available on request."),
)
COMPANY_SUMMARY = (
    "Reckon Technologies Ltd. builds ReckonERP, a cloud ERP with built-in AI on open-source ERP technology. "
    "It covers distribution, accounting and inventory, HR and payroll, CRM and AI-assisted sales, and it serves "
    "growing businesses worldwide with deep support for Bangladesh. We design the solution around how your "
    "business works, so you get a system that fits instead of a template to bend."
)
EXPERTISE = (
    "We bring one team to the whole job: choosing the right modules, analysing your requirements, configuring or "
    "customising the system, moving your data, training your people and supporting you afterwards."
)

HOME_FAQS = (
    (
        "What does an AI-powered ERP that understands, decides and acts mean?",
        "It means the AI is part of the work, not a separate chatbot. ReckonERP understands your own records and questions, decides what to suggest next, such as a follow-up, a reorder or an overdue reminder, and acts on it once you approve. It works inside each person's permissions and your company's private workspace, and nothing changes in your books until a person reviews it.",
    ),
    (
        "What is Aura AI Assistance and how does it help me set up and use ReckonERP myself?",
        "Aura AI Assistance is the agentic support, included in every plan of every module. Ask it how to set up your company, import your data, create an invoice or run a report, and it answers from the product's own guides and shows the steps, so you can get live and keep going without waiting for a person. It works inside your own permissions, and nothing changes in your records until you review and approve it.",
    ),
    (
        "Does Aura AI Assistance answer in my language, and can I talk to it?",
        "Yes. Ask in your language and Aura AI Assistance replies in the language you used, and it also understands other languages. Voice support lets you speak your question instead of typing it, which suits staff on the move and on mobile.",
    ),
    (
        "What is ReckonERP?",
        "ReckonERP is a cloud ERP for growing businesses, built on ERPNext, with Aura AI "
        "built in. You pick the modules you need, such as Distribution, Accounts or the "
        "Sales AI Agent, and each company works in its own private workspace.",
    ),
    (
        "How do I start?",
        "Choose Sign up, pick a module and a plan, and verify your email and phone number. "
        "Your workspace is created once verification is done.",
    ),
    (
        "How is ReckonERP deployed?",
        "Three ways: the shared cloud, where you sign up and start at once; a dedicated cloud "
        "installation for your company alone; or on-premises on your own infrastructure. "
        "Dedicated and on-premises installations are customised to your needs and quoted "
        "separately.",
    ),
    (
        "How does pricing work?",
        "Each module has its own subscription plan, with its price, billing cycle and any "
        "trial days shown when you sign up. Implementation, customisation, AI and "
        "integration tools are additional.",
    ),
    (
        "What does implementation cost?",
        "Self-serve signup needs no implementation. Guided set-up, data migration, training "
        "and custom work are additional and quoted after we understand your business. Message "
        "us on WhatsApp or email for an estimate.",
    ),
    (
        "Do AI and integration tools cost extra?",
        "Yes. AI features and channel integrations such as WhatsApp, SMS, voice and email "
        "services are charged in addition to the module subscription, because they depend on "
        "usage and on third-party providers.",
    ),
    (
        "Can you customise it, or install it on our own servers?",
        "Yes. We support customisation, dedicated cloud installation and on-premises "
        "installation. Tell us about your requirements and we will quote.",
    ),
    (
        "What about licences?",
        "ReckonERP is a subscription service: your subscription lets your company use the "
        "modules you subscribed to. The platform is built on open-source ERP technology. "
        "Licence terms for dedicated and on-premises installations are agreed in the quote.",
    ),
    (
        "How do I get help?",
        "Email us, or chat on WhatsApp using the chat button on this page. Existing customers "
        "can also write to the same address from their workspace.",
    ),
    (
        "Is my data separate from other companies?",
        "Yes. Every customer has its own Company and permission rules keep each tenant's "
        "records apart.",
    ),
    (
        "Can I move my existing data in?",
        "Data migration from spreadsheets or other software is available as an additional "
        "service. Ask us for an estimate.",
    ),
    (
        "Which channels and services can I connect?",
        "WhatsApp, Facebook Messenger, Instagram, LinkedIn, Twilio, SMS gateways, email "
        "services such as Brevo and SendGrid, Google services and AI providers. The "
        "integrations page lists them all.",
    ),
    (
        "Can I use ReckonERP outside Bangladesh?",
        "Yes. Workspaces run in the cloud and open from any country in English. Plans can be "
        "priced in BDT, USD, EUR or INR. multi-language screens and Bangladeshi SMS gateways are extra "
        "strengths for Bangladesh. Dedicated cloud and on-premises installations are available "
        "for companies anywhere on request.",
    ),
    (
        "Is ReckonERP available for companies in Bangladesh?",
        "Yes. ReckonERP is made in Bangladesh by Reckon Technologies. It offers cloud ERP, "
        "CRM, HR and payroll, accounting and distribution management, with multi-language screens, "
        "plans priced in BDT and Bangladeshi SMS gateways. Implementation, training and "
        "on-site support are available as paid services.",
    ),
    (
        "Can you build custom AI agents and automation?",
        "Yes. Besides the Aura AI Assistance and the Sales AI Agent, we build custom AI "
        "agents, LLM applications, RAG and MCP integrations and workflow automation around "
        "your ERP and CRM data, quoted after requirement analysis.",
    ),
    (
        "What technology is ReckonERP built on?",
        "ReckonERP is built on open-source ERP technology written in Python. The application "
        "layer is Python with server-rendered pages and a JavaScript front end. Data is kept in "
        "a MariaDB relational database, with each customer working in its own Company "
        "workspace and permission rules that keep records apart. Redis-backed background "
        "workers run long jobs such as invoices, reminders and AI tasks outside the page "
        "request, and real-time updates reach the browser over WebSockets. A REST API and "
        "webhooks connect the ERP to your other systems and to channels such as WhatsApp, "
        "email and SMS. Everything is served over HTTPS. "
        "For AI, Aura AI can use a hosted AI provider or any model server with an "
        "OpenAI-compatible or Anthropic Claude-compatible interface, including one you run "
        "yourself on a dedicated or on-premises installation. Each business can keep its own "
        "keys, and a monthly call limit caps usage. AI works inside each person's permissions "
        "and changes data only after approval. Custom AI agents are built with LLM "
        "applications, retrieval over your own documents (RAG), MCP connections that expose "
        "your systems to AI tools in a controlled way, and multi-agent workflows, scoped after "
        "a requirement analysis.",
    ),
    (
        "Where is Reckon Technologies based?",
        "Reckon Technologies Ltd. is in Uttara, Dhaka, Bangladesh. The Bangladesh team works "
        "Sunday to Thursday, 9 am to 7 pm, and our global team works Monday to Friday, "
        "overlapping US and UK hours. Reach us by email or WhatsApp; we serve companies in "
        "Bangladesh and worldwide.",
    ),
    (
        "Can I use it in my language?",
        "Signup is available in multiple languages, and the Distribution module is "
        "designed multi-language for field teams.",
    ),
)


# --- Helpers -------------------------------------------------------------------
def refresh_public_pages(doc=None, method=None) -> None:
    """Drop the cached public pages after a plan, module or setting changes.

    Prices, plans and module cards are read from SaaS Plan and SaaS Module records, but Frappe keeps
    each rendered page until its cache is cleared, so an edit would otherwise stay hidden.
    """
    try:
        from frappe.website.utils import clear_website_cache

        clear_website_cache()
    except Exception:
        frappe.clear_cache()


def scrub_brand(text: str) -> str:
    """Public copy never names the framework: "Frappe CRM" reads "CRM", and a bare "Frappe" is dropped."""
    text = re.sub(r"\bFrappe\s+(?=[A-Z])", "", text or "")
    text = re.sub(r"\s*\bFrappe\b\s*", " ", text).strip()
    return re.sub(r"\s+([.,;:!?])", r"\1", text)


def humanise(key: str) -> str:
    """``dsr_cash_custody`` -> ``DSR cash custody`` for keys with no written label."""
    words = key.strip().replace("_", " ").split()
    if not words:
        return ""
    words = [w.upper() if w.lower() in ACRONYMS else w.lower() for w in words]
    if words[0].islower():
        words[0] = words[0].capitalize()
    return " ".join(words)


def feature_label(key: str) -> str:
    return FEATURE_LABELS.get(key) or humanise(key)


def illustration(name: str | None) -> dict | None:
    """An illustration as template data, or ``None`` when the name is unknown."""
    if name not in ILLUSTRATIONS:
        return None
    file, alt, width, height = ILLUSTRATIONS[name]
    return {"src": f"{IMAGE_DIR}/{file}", "alt": alt, "width": width, "height": height}


def feature_url(slug: str) -> str:
    return f"{FEATURES}/{quote(slug)}"


def module_url(key: str) -> str:
    return f"{MODULES}/{quote(key)}"


def signup_url(module_key: str | None = None) -> str:
    return f"{SIGNUP}?module={quote(module_key)}" if module_key else SIGNUP


def industry_url(slug: str) -> str:
    return f"{INDUSTRIES_PATH}/{slug}"


def get_industry(slug: str) -> dict | None:
    from reckon_saas_platform.industries import INDUSTRIES

    return next((i for i in INDUSTRIES if i["slug"] == slug), None)


def get_feature(slug: str) -> dict | None:
    return next((f for f in FEATURE_LIST if f["slug"] == slug), None)


def _price_text(price: float, symbol: str, cycle: str) -> str:
    amount = f"{price:,.0f}" if float(price).is_integer() else f"{price:,.2f}"
    return f"{symbol}{amount} per {CYCLE_WORDS.get(cycle, (cycle or 'period').lower())}"


def _plan_rows(plan_names: list[str]) -> dict[str, list[dict]]:
    """Comparison feature lines per plan, in the order the vendor entered them."""
    rows: dict[str, list[dict]] = {}
    try:
        found = frappe.get_all(
            "SaaS Plan Feature",
            filters={"parenttype": "SaaS Plan", "parent": ["in", plan_names]},
            fields=["parent", "feature", "included", "value"],
            parent_doctype="SaaS Plan",  # a child table can only be queried with its parent named
            order_by="idx asc",
            ignore_permissions=True,
        )
    except Exception:
        return rows
    for row in found:
        parent, text = row.get("parent"), str(row.get("feature") or "").strip()
        if parent and text:
            rows.setdefault(parent, []).append(
                {"feature": text, "included": bool(row.get("included", 1)), "value": str(row.get("value") or "").strip()}
            )
    return rows


LEARNING_ROWS = {"bangla and english user manuals", "multi-language user manuals", "training videos"}


def _storage_text(mb) -> str:
    mb = int(mb or 0)
    return f"{mb / 1024:g} GB" if mb >= 1024 else (f"{mb} MB" if mb else "")


def _with_aura_rows(lines: list[dict], rows: list[dict]) -> list[dict]:
    """``rows`` placed right after the Aura AI line, leaving out any the vendor already entered on the plan."""
    listed = {line["feature"].casefold() for line in lines}
    at = next((i for i, line in enumerate(lines, 1) if line["feature"] == ASK_AI_LABEL), len(lines))
    return [*lines[:at], *(row for row in rows if row["feature"].casefold() not in listed), *lines[at:]]


def comparison_matrix(plans: list[dict], module_key: str = "") -> dict:
    """Plans side by side: one row per feature, one cell per plan.

    Features line up by wording (ignoring case). A plan that does not list a feature shows it as not included.
    Plans with no comparison lines of their own fall back to their feature list, so the table is never empty
    while the plans have features. With ``module_key``, what Aura AI does in that module follows its own line.
    """
    lines = [p.get("comparison") or [{"feature": f, "included": True, "value": ""} for f in p.get("features") or []] for p in plans]
    lines = lines if not any(lines) else [
        [
            *plan_lines,
            *(
                {"feature": label, "included": True, "value": ""}
                for label in EVERY_PLAN_LABELS
                if not any(x["feature"].casefold() == label.casefold() for x in plan_lines)
            ),
        ]
        for plan_lines in lines
    ]
    if module_key and any(lines):
        lines = [_with_aura_rows(plan_lines, aura_content.plan_rows(module_key, plan)) for plan_lines, plan in zip(lines, plans, strict=True)]
    order: list[str] = []
    labels: dict[str, str] = {}
    for plan_lines in lines:
        for line in plan_lines:
            key = line["feature"].casefold()
            if key not in labels:
                labels[key] = line["feature"]
                order.append(key)
    rows = []
    for key in order:
        cells = []
        for plan_lines in lines:
            hit = next((x for x in plan_lines if x["feature"].casefold() == key), None)
            cells.append({"included": bool(hit and (hit["included"] or hit["value"])), "value": hit["value"] if hit and hit["included"] else ""})
        rows.append({"feature": labels[key], "cells": cells})
    if rows and "users" not in order:  # how many people can use the workspace comes from the plan's Maximum Users, first in the table
        rows.insert(0, {"feature": "Users", "users": True, "cells": [{"included": True, "value": "", "users": int(p.get("max_users") or 0)} for p in plans]})
    if rows and "file storage" not in order:
        rows.insert(1, {"feature": "File storage", "storage": True, "cells": [{"included": True, "value": "", "text": _storage_text(p.get("max_storage_mb"))} for p in plans]})
    for row in rows:
        row["learning"] = row["feature"].casefold() in LEARNING_ROWS
    return {"plans": plans, "rows": rows}


CYCLE_ORDER = ("Monthly", "Quarterly", "Yearly")


def paddle_public() -> dict | None:
    """What a public page may know about Paddle: the environment and the client-side token.

    ``None`` unless card payment is switched on with a client-side token and an explicit environment,
    so a page never talks to the wrong Paddle account. The API key never leaves the server.
    """
    try:
        settings = frappe.get_cached_doc("SaaS Platform Settings")
    except Exception:
        return None
    environment = str(settings.get("paddle_environment") or "").strip().lower()
    token = str(settings.get("paddle_live_client_token" if environment == "production" else "paddle_client_token") or "").strip()
    if not settings.get("paddle_enabled") or environment not in ("sandbox", "production"):
        return None
    if not re.fullmatch(r"(test|live)_[A-Za-z0-9]{20,60}", token) or token.startswith("test_") != (environment == "sandbox"):
        return None
    return {"environment": environment, "client_token": token}


def plan_sets(plans: list[dict]) -> list[dict]:
    """Plans grouped the way a visitor chooses them: by currency, then by billing cycle."""
    groups: dict[tuple[str, str], list[dict]] = {}
    for plan in plans:
        groups.setdefault((plan["currency"], plan.get("cycle") or "Monthly"), []).append(plan)

    def order(key):
        currency, cycle = key
        return (currency != "BDT", currency, CYCLE_ORDER.index(cycle) if cycle in CYCLE_ORDER else len(CYCLE_ORDER))

    return [{"cur": c, "cycle": cycle, "plans": groups[(c, cycle)]} for c, cycle in sorted(groups, key=order)]


def get_plans() -> dict[str, list[dict]]:
    """Enabled SaaS Plans grouped by module key, cheapest first, as the site shows them."""
    plans: dict[str, list[dict]] = {}
    try:
        if not frappe.db.exists("DocType", "SaaS Plan"):
            return plans
        fields = ["name", "plan_name", "saas_module", "currency", "price", "billing_cycle", "trial_days", "max_users", "max_storage_mb", "features", "modified", "covered_modules"]
        try:
            rows = frappe.get_all(
                "SaaS Plan", filters={"enabled": 1}, fields=[*fields, "paddle_price_id", "paddle_environment", "allow_yearly_payment", "yearly_months_charged", "yearly_price", "paddle_yearly_price_id", "ai_fill_enabled", "ai_fill_daily_limit"], order_by="price asc", ignore_permissions=True
            )
        except Exception:  # a site not yet migrated to the Paddle fields
            rows = frappe.get_all("SaaS Plan", filters={"enabled": 1}, fields=fields, order_by="price asc", ignore_permissions=True)
    except Exception:
        return plans
    paddle = paddle_public()
    comparison = _plan_rows([r.get("name") for r in rows if r.get("name")])
    # A Monthly plan that allows paying a year at once also lists its yearly option: the same plan, priced for the year.
    for row in list(rows):
        if (row.get("billing_cycle") or "Monthly") == "Monthly" and row.get("allow_yearly_payment") and int(row.get("yearly_months_charged") or 0) > 0:
            rows.append({**row, "billing_cycle": "Yearly", "price": row.get("yearly_price"), "paddle_price_id": row.get("paddle_yearly_price_id"), "yearly_deal_months": int(row.get("yearly_months_charged") or 0)})
    for row in rows:
        key = row.get("saas_module")
        try:
            price = float(row.get("price") or 0)
        except (TypeError, ValueError):
            continue
        if not key or "plan_name" not in row and not row.get("name"):
            continue
        currency = str(row.get("currency") or "")
        symbol = CURRENCY_SYMBOLS.get(currency, currency)
        cycle = row.get("billing_cycle") or "Monthly"
        plans.setdefault(key, []).append(
            {
                "name": row.get("plan_name") or row.get("name"),
                "id": row.get("name") or row.get("plan_name"),
                "amount_text": _price_text(price, symbol, cycle).split(" per ")[0],
                # Paddle shows this price in the visitor's own currency; only for the configured environment
                "by_transfer": card_sales.not_by_card(row),  # paid by Payoneer or wire transfer, never by card
                "paddle_price": (row.get("paddle_price_id") or "")
                if not card_sales.not_by_card(row) and paddle and row.get("paddle_price_id") and (row.get("paddle_environment") or "") == paddle["environment"]
                else "",
                "price": price,
                "currency": currency,
                "symbol": symbol,
                "cycle": cycle,
                "price_text": _price_text(price, symbol, cycle),
                "trial_days": int(row.get("trial_days") or 0),
                "yearly_months": row.get("yearly_deal_months") if 0 < int(row.get("yearly_deal_months") or 0) < 12 else 0,
                "covered": sorted(set(str(row.get("covered_modules") or "").split()) - {key}),
                "max_users": int(row.get("max_users") or 0),
                "max_storage_mb": int(row.get("max_storage_mb") or 0),
                "modified": str(row.get("modified") or "")[:10],
                "comparison": comparison.get(row.get("name"), []),
                "ai_fill": row.get("ai_fill_enabled"),  # None on a site whose plans have no such switch yet
                "ai_fill_limit": row.get("ai_fill_daily_limit"),
                "features": with_ask_ai([feature_label(line.strip()) for line in str(row.get("features") or "").splitlines() if line.strip()]),
            }
        )
    return plans


def in_module_order(modules: list[dict]) -> list[dict]:
    """``modules`` in ``MODULE_ORDER``, with the rest after them in the order they came."""
    rank = {key: i for i, key in enumerate(MODULE_ORDER)}
    return sorted(modules, key=lambda m: rank.get(m["key"], len(rank)))


def get_modules() -> list[dict]:
    """Modules installed on this site and on sale.

    The registry (``reckon_saas_modules`` hooks) says which apps are installed.
    Each module's **SaaS Module** record, which the vendor can edit, supplies the
    name, description and feature list when it has them, and switches the module
    off for sale.
    """
    from reckon_saas_platform.module_registry import MODULE_DOCTYPE, get_saas_modules

    records: dict[str, dict] = {}
    if frappe.db.exists("DocType", MODULE_DOCTYPE):
        for row in frappe.get_all(
            MODULE_DOCTYPE,
            fields=["name", "module_name", "description", "features", "enabled", "modified"],
            ignore_permissions=True,
        ):
            records[row.get("name")] = row

    modules = []
    seen = set()
    all_plans = get_plans()
    for definition in get_saas_modules():
        key = definition.get("key")
        record = records.get(key)
        if definition.get("addon_of"):
            continue  # an add-on is ticked on its parent's plan, not sold as a module
        if not key or key in seen or (record is not None and not record.get("enabled")):
            continue
        seen.add(key)
        record = record or {}
        copy = MODULE_COPY.get(key, {})
        label = record.get("module_name") or definition.get("label") or humanise(key)
        description = scrub_brand(module_content.current_description(key, record.get("description") or definition.get("description")))
        feature_keys = [
            line.strip() for line in (record.get("features") or "").splitlines() if line.strip()
        ] or list(definition.get("subscription_features") or [])
        details = module_content.MODULE_DETAILS.get(key, {})
        # A module made of agents lists them; its feature keys name only the oldest part of it.
        features = with_ask_ai([a["name"] for a in details.get("agents") or []] or [feature_label(k) for k in feature_keys])
        ready = learning_ready()
        inclusions = with_ask_ai(list(details.get("inclusions") or features) + list(module_content.COMMON_INCLUSIONS))
        inclusions.append(module_content.LEARNING_INCLUSION if ready else module_content.LEARNING_SOON)
        exclusions = list(details.get("exclusions") or []) + list(module_content.COMMON_EXCLUSIONS)
        by_currency: dict[str, list[dict]] = {}
        for plan in all_plans.get(key, []):
            by_currency.setdefault(plan["currency"], []).append(plan)
        currencies = sorted(by_currency, key=lambda c: (c != "BDT", c))
        sets = plan_sets(all_plans.get(key, []))
        plans = by_currency[currencies[0]] if currencies else []  # every plan of the default currency, for the price answers
        compare = any(p.get("comparison") for s in sets for p in s["plans"])
        own_faqs = list(details.get("faqs") or copy.get("faqs") or [])
        modules.append(
            {
                "key": key,
                "name": label,
                "description": description,
                "overview": list(details.get("overview") or [description]) if (details or description) else [],
                "agents": list(details.get("agents") or []),
                "highlights": list(details.get("highlights") or [(f, "") for f in features]),
                "use_cases": list(details.get("use_cases") or []),
                "inclusions": inclusions,
                "exclusions": exclusions,
                "plans": plans,
                "plans_by_currency": {c: by_currency[c] for c in currencies},
                "plan_sets": sets,
                "cycles": sorted({s["cycle"] for s in sets}, key=lambda c: CYCLE_ORDER.index(c) if c in CYCLE_ORDER else 9),
                "comparison_sets": [
                    {"cur": s["cur"], "cycle": s["cycle"], "matrix": matrix}
                    for s in sets
                    if compare and (matrix := comparison_matrix(s["plans"], key))["rows"]
                ],
                # the side-by-side table is used once the vendor has entered comparison lines for any plan of the module
                "comparison_by_currency": {
                    c: matrix for c in currencies if (matrix := comparison_matrix(by_currency[c], key))["rows"]
                }
                if any(p.get("comparison") for group in by_currency.values() for p in group)
                else {},
                "currencies": currencies,
                "banner": module_assets.banner(key, label),
                "tagline": copy.get("tagline") or description,
                "seo_title": copy.get("seo_title") or "",
                "headline": copy.get("headline") or "",
                "audience": copy.get("audience") or "",
                "benefits": list(copy.get("benefits") or []),
                "features": features,
                "faqs": own_faqs + module_content.service_faqs(label, plans, inclusions[: len(details.get("inclusions") or features)], exclusions, ready),
                "url": module_url(key),
                "modified": str(record.get("modified") or "")[:10],
                "image": illustration(MODULE_ILLUSTRATION.get(key, "erp")),
            }
        )
    return in_module_order(modules)


def get_integrations() -> list[dict]:
    """The built-in channel list plus anything product apps publish.

    An app may add a ``reckon_saas_integrations`` hook returning dicts with
    ``name`` and optionally ``group``, ``glyph`` or ``mark``, and ``color``.
    """
    items = [dict(item) for item in INTEGRATIONS_LIST]
    names = {item["name"].lower() for item in items}
    groups = {key for key, _label in INTEGRATION_GROUPS}
    for app in frappe.get_installed_apps():
        for entry in frappe.get_hooks("reckon_saas_integrations", app_name=app) or []:
            if isinstance(entry, str):
                entry = frappe.get_attr(entry)()
            for raw in entry if isinstance(entry, (list, tuple)) else [entry]:
                name = str((raw or {}).get("name") or "").strip()
                if not name or name.lower() in names:
                    continue
                color = str(raw.get("color") or "")
                item = {
                    "name": name,
                    "group": raw.get("group") if raw.get("group") in groups else "platform",
                    "color": color if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else "#475569",
                }
                mark = str(raw.get("mark") or "")[:2]
                if mark:
                    item["mark"] = mark
                else:
                    item["glyph"] = raw.get("glyph") if raw.get("glyph") in GLYPHS else "plug"
                names.add(name.lower())
                items.append(item)
    return items


def get_module(modules: list[dict], key: str | None) -> dict | None:
    return next((m for m in modules if m["key"] == key), None)


# --- JSON-LD -------------------------------------------------------------------
def dumps_ld(data: dict) -> str:
    """JSON for a ``<script type="application/ld+json">`` block (safe against ``</script>``)."""
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def organization_ld(base: str, same_as=None) -> dict:
    data = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "@id": f"{base}/#organization",
        "parentOrganization": company_links.company_org(),
        "name": SITE_NAME,
        "legalName": PUBLISHER,
        "url": f"{base}/",
        "logo": f"{base}{LOGO_SOCIAL}",
        "email": SUPPORT_EMAIL,
        "description": COMPANY_SUMMARY,
        "areaServed": ["Bangladesh", "Worldwide"],
        "address": {"@type": "PostalAddress", "addressCountry": "BD"},
        "knowsLanguage": ["en", "bn"],
        "knowsAbout": ["Cloud ERP", "CRM", "HR and payroll software", "Distribution management", "Accounting software", "AI agents", "Business automation"],
        "contactPoint": {
            "@type": "ContactPoint",
            "contactType": "customer support",
            "email": SUPPORT_EMAIL,
            "telephone": WHATSAPP_DISPLAY,
            "availableLanguage": ["English", "Bengali"],
            "areaServed": ["BD", "Worldwide"],
        },
    }
    if same_as:
        data["sameAs"] = list(same_as)
    return data


def website_ld(base: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "@id": f"{base}/#website",
        "name": SITE_NAME,
        "url": f"{base}/",
        "inLanguage": ["en", "bn"],
        "publisher": {"@id": f"{base}/#organization"},
    }


def local_business_ld(base: str, same_as=None) -> dict:
    """The office in Uttara, Dhaka, with phone, hours and a map link, for local search."""
    data = {
        "@context": "https://schema.org",
        "@type": "ProfessionalService",
        "@id": f"{base}/#office",
        "parentOrganization": {"@id": f"{base}/#organization"},
        "name": LEGAL_NAME,
        "legalName": PUBLISHER,
        "url": f"{base}/",
        "image": f"{base}{LOGO_SOCIAL}",
        "logo": f"{base}{LOGO_SOCIAL}",
        "email": SUPPORT_EMAIL,
        "telephone": WHATSAPP_DISPLAY,
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "Uttara",
            "addressLocality": "Dhaka",
            "addressCountry": "BD",
        },
        "areaServed": [{"@type": "City", "name": "Dhaka"}, {"@type": "Country", "name": "Bangladesh"}, "Worldwide"],
        "knowsLanguage": ["en", "bn"],
        "openingHoursSpecification": OPEN_HOURS_SPEC,
        "hasMap": MAP_URL,
    }
    if same_as:
        data["sameAs"] = list(same_as)
    return data


def software_ld(base: str, name: str, description: str, path: str, offers=None) -> dict:
    data = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": name,
        "description": description,
        "url": f"{base}{path}",
        "applicationCategory": "BusinessApplication",
        "operatingSystem": "Web",
        "inLanguage": ["en", "bn"],
        "publisher": company_links.company_org(),
        "manufacturer": company_links.company_org(),
        "areaServed": ["Bangladesh", "Worldwide"],
    }
    if offers:
        data["offers"] = list(offers)
    return data


def faq_ld(faqs, lang: str = "en") -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "inLanguage": lang,
        "mainEntity": [
            {
                "@type": "Question",
                "name": question,
                "acceptedAnswer": {"@type": "Answer", "text": answer},
            }
            for question, answer in faqs
        ],
    }


def breadcrumb_ld(base: str, trail: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": f"{base}{path}"}
            for i, (name, path) in enumerate(trail, start=1)
        ],
    }


# --- Page descriptions -----------------------------------------------------------
OVERRIDES_CACHE_KEY = "reckon_saas_seo_overrides"
FORBIDDEN_WORDS = re.compile(r"\b(best|number one|no\.? ?1|#1|guaranteed?|cheapest|frappe)\b", re.I)


def seo_overrides() -> dict:
    """Approved SEO Suggestions: ``{"pages": {path: {title, description}}, "faqs": [(q, a)]}``.

    Read again with the same length and wording checks the agent uses, cached for
    ten minutes and cleared whenever a suggestion is saved.
    """
    cached = frappe.cache.get_value(OVERRIDES_CACHE_KEY)
    if cached is not None:
        return cached
    result: dict = {"pages": {}, "faqs": []}
    try:
        if frappe.db.exists("DocType", "SEO Suggestion"):
            rows = frappe.get_all(
                "SEO Suggestion",
                filters={"status": "Approved"},
                fields=["kind", "page_path", "proposed_title", "proposed_description", "question", "answer"],
                order_by="modified asc",
                ignore_permissions=True,
            )
            for row in rows:
                if row.get("kind") == "Title and Description":
                    title, desc = (row.get("proposed_title") or "").strip(), (row.get("proposed_description") or "").strip()
                    if 20 <= len(title) <= 70 and 70 <= len(desc) <= 160 and not FORBIDDEN_WORDS.search(title + " " + desc):
                        result["pages"][row.get("page_path")] = {"title": title, "description": desc}
                elif row.get("kind") == "FAQ":
                    q, a = (row.get("question") or "").strip(), (row.get("answer") or "").strip()
                    if q.endswith("?") and 40 <= len(a) <= 600 and not FORBIDDEN_WORDS.search(q + " " + a):
                        result["faqs"].append((q, a))
    except Exception:
        result = {"pages": {}, "faqs": []}
    frappe.cache.set_value(OVERRIDES_CACHE_KEY, result, expires_in_sec=600)
    return result


def current_lang() -> str:
    """``bn`` for pages served under ``/bn``, otherwise ``en``."""
    if getattr(frappe.local, "reckon_forced_lang", None) == marketing_bn.LANG:
        return marketing_bn.LANG  # set by the Bangla route files, whatever address was used
    request = getattr(frappe.local, "request", None)
    path = getattr(request, "path", "")
    if isinstance(path, str) and (path == marketing_bn.PREFIX or path.startswith(marketing_bn.PREFIX + "/")):
        return marketing_bn.LANG
    return "en"


def make_page(
    base: str,
    *,
    path: str,
    title: str,
    description: str,
    h1: str,
    trail: list[tuple[str, str]] | None = None,
    faqs=None,
    software: tuple | None = None,
    same_as=None,
    extra_ld=None,
    noindex: bool = False,
    og_image: str | None = None,
    **extra,
) -> dict:
    """Everything a template needs: head tags, JSON-LD and breadcrumbs."""
    trail = trail or [("Home", HOME)]
    approved = seo_overrides()["pages"].get(path)
    if approved:
        title, description = approved["title"], approved["description"]
    translatable = marketing_bn.is_translatable(path)
    lang = current_lang() if translatable else "en"
    canonical = f"{base}{path}"
    twins = {}
    if translatable:
        twins = {"alt_en": f"{base}{path}", "alt_bn": f"{base}{marketing_bn.bn_path(path)}", "alt_en_path": path, "alt_bn_path": marketing_bn.bn_path(path)}
    if lang == "bn":
        link = marketing_bn.make_url_filter("bn")
        title, description, h1 = (marketing_bn.translate(x) for x in (title, description, h1))
        faqs = marketing_bn.deep(list(faqs or []))
        trail = [(marketing_bn.translate(name), link(where)) for name, where in trail]
        extra = marketing_bn.deep(extra)
        canonical = f"{base}{marketing_bn.bn_path(path)}"
    ld = []
    if path == HOME:
        ld.append(organization_ld(base, same_as))
        ld.append(local_business_ld(base, same_as))
        ld.append(website_ld(base))
    if software:
        entry = software_ld(base, software[0], software[1], path, software[2] if len(software) > 2 else None)
        entry.update(software[3] if len(software) > 3 else {})  # dateModified, featureList
        ld.append(entry)
    if faqs:
        ld.append(faq_ld(faqs, lang))
    ld += list(extra_ld or [])
    if len(trail) > 1:
        ld.append(breadcrumb_ld(base, trail))
    return {
        "path": path,
        "title": title,
        "description": description,
        "h1": h1,
        "canonical": canonical,
        "lang": lang,
        **twins,
        "og_image": og_image or f"{base}{LOGO_SOCIAL}",
        "site_name": SITE_NAME,
        "trail": trail,
        "noindex": noindex,
        "faqs": list(faqs or []),
        "jsonld": [dumps_ld(item) for item in ld],
        **extra,
    }


def home_page(base: str, modules: list[dict], integrations=None, profiles=None, articles=None) -> dict:
    from reckon_saas_platform import blog

    latest = (blog.get_articles() if articles is None else articles)[:4]
    description = (
        "AI-powered cloud ERP, CRM, HR and payroll for Bangladesh and worldwide. Your ERP "
        "understands your business, decides what is next and acts. Start online today."
    )
    return make_page(
        base,
        path=HOME,
        title="ReckonERP: AI-Powered ERP and CRM in Bangladesh",
        description=description,
        h1="Your AI-Powered ERP: Understands, Decides & Acts.",
        faqs=HOME_FAQS,
        software=(SITE_NAME, description, [offer for module in modules for offer in plan_offers(base, module)]),
        same_as=profiles,
        latest_articles=latest,
        motions={key: motion_content.MOTIONS[key] for key in motion_content.HOME},
        features=FEATURE_LIST,
        modules=modules,
        integrations=list(integrations or INTEGRATIONS_LIST),
    )


def features_page(base: str) -> dict:
    return make_page(
        base,
        path=FEATURES,
        title="ERP, CRM and AI features for Bangladesh | ReckonERP",
        description="Every ReckonERP feature: cloud ERP signup, separate company workspaces, "
        "plans and billing, multi-language support, AI assistant, CRM and integrations.",
        h1="Everything the ReckonERP platform does",
        trail=[("Home", HOME), ("Features", FEATURES)],
        motion=motion_content.MOTIONS["aura"],
        features=FEATURE_LIST,
    )


def feature_page(base: str, feature: dict) -> dict:
    return make_page(
        base,
        path=feature_url(feature["slug"]),
        title=f"{feature['title']} | ReckonERP features",
        description=feature["description"],
        h1=feature["title"],
        trail=[("Home", HOME), ("Features", FEATURES), (feature["title"], feature_url(feature["slug"]))],
        faqs=feature["faqs"],
        feature=feature,
        motion=motion_content.for_feature(feature["slug"]),
        image=illustration(FEATURE_ILLUSTRATION.get(feature["slug"])),
        features=[f for f in FEATURE_LIST if f["slug"] != feature["slug"]],
    )


def industries_page(base: str) -> dict:
    from reckon_saas_platform.industries import INDUSTRIES

    return make_page(
        base,
        path=INDUSTRIES_PATH,
        title="ERP software by industry in Bangladesh | ReckonERP",
        description="Cloud ERP for garments, textile, pharmaceutical, healthcare, manufacturing, "
        "trading and FMCG distribution businesses in Bangladesh.",
        h1="ERP software for your industry",
        trail=[("Home", HOME), ("Industries", INDUSTRIES_PATH)],
        motion=motion_content.MOTIONS["erp"],
        industries=INDUSTRIES,
    )


def industry_page(base: str, industry: dict, modules: list[dict]) -> dict:
    from reckon_saas_platform.industries import INDUSTRIES, STANDARD

    by_key = {m["key"]: m for m in modules}
    fits = [by_key[k] for k in industry["modules"] if k in by_key]
    return make_page(
        base,
        path=industry_url(industry["slug"]),
        title=f"{industry['title']} | ReckonERP",
        description=industry["description"],
        h1=industry["title"],
        trail=[("Home", HOME), ("Industries", INDUSTRIES_PATH), (industry["name"], industry_url(industry["slug"]))],
        faqs=industry["faqs"],
        industry=industry,
        motion=motion_content.for_industry(industry["slug"]),
        standard_note=STANDARD,
        fit_modules=fits,
        industries=[i for i in INDUSTRIES if i["slug"] != industry["slug"]],
    )


def modules_page(base: str, modules: list[dict]) -> dict:
    return make_page(
        base,
        path=MODULES,
        title="ERP modules in Bangladesh: Accounts, CRM, HRMS, AI",
        description="Cloud ERP modules you can subscribe to: distribution, accounting, CRM, HR "
        "and payroll and a sales AI agent, each with its own plans and private workspace.",
        h1="Choose the modules your business needs",
        trail=[("Home", HOME), ("Modules", MODULES)],
        motion=motion_content.MOTIONS["modules"],
        modules=modules,
        family=FAMILY_APPS,
        family_note=FAMILY_NOTE,
    )


def _articles_for(module_key: str) -> list[dict]:
    from reckon_saas_platform import blog

    return [a for a in blog.get_articles() if a["module"] == module_key]


def plan_offers(base: str, module: dict) -> list[dict]:
    """schema.org Offers for the module's real, enabled plans."""
    return [
        {
            "@type": "Offer",
            "name": plan["name"],
            "price": f"{plan['price']:.2f}",
            "priceCurrency": plan["currency"],
            "url": f"{base}{signup_url(module['key'])}",
            "availability": "https://schema.org/InStock",
        }
        for plan in (p for group in (module.get("plans_by_currency") or {"": module["plans"]}).values() for p in group)
        if len(plan["currency"]) == 3 and plan["price"] > 0
    ]


def pricing_page(base: str, modules: list[dict]) -> dict:
    return make_page(
        base,
        path=PRICING,
        title="Cloud ERP pricing in Bangladesh: plans per module",
        description="ERP, CRM, HR and payroll and accounting subscription plans in BDT, USD, EUR "
        "or INR, with trial days and what each includes. Sign up online in minutes.",
        h1="ReckonERP plans and pricing",
        trail=[("Home", HOME), ("Pricing", PRICING)],
        motion=motion_content.MOTIONS["suite"],
        faqs=[row for row in HOME_FAQS if any(w in row[0].lower() for w in ("pricing", "implementation", "ai and integration", "licences", "aura ai assistance", "my language"))],
        modules=modules,
        priced=[m for m in modules if m["plans"]],
        currencies=sorted({c for m in modules for c in m.get("currencies", [])}, key=lambda c: (c != "BDT", c)),
        cycles=[c for c in CYCLE_ORDER if any(c in m.get("cycles", []) for m in modules)],
    )


def _tokens(sentence: str) -> set[str]:
    return set(re.findall(r"[^\s,.;:!?()/\-–—।]+", sentence.lower()))


def join_description(*parts: str, limit: int = 158) -> str:
    """Several short texts as one meta description, without saying the same thing twice.

    A sentence that mostly repeats one already kept is dropped, or replaces it when it is longer
    (so the more informative wording survives). The result is cut at a word boundary under ``limit``.
    """
    kept: list[str] = []
    for part in parts:
        for sentence in re.split(r"(?<=[.!?।])\s+", str(part or "").strip()):
            sentence = sentence.strip()
            if not sentence:
                continue
            words = _tokens(sentence)
            for index, earlier in enumerate(kept):
                shared = words & _tokens(earlier)
                if shared and len(shared) / max(1, min(len(words), len(_tokens(earlier)))) >= 0.6:
                    if len(sentence) > len(earlier):
                        kept[index] = sentence
                    break
            else:
                kept.append(sentence)
    text = " ".join(kept)
    if len(text) > limit:
        text = text[: limit - 3].rsplit(" ", 1)[0].rstrip(",;:।-–—") + "..."
    return text


def module_page(base: str, module: dict, modules: list[dict]) -> dict:
    parts = (module["tagline"], module["description"])
    if current_lang() == "bn":
        parts = tuple(marketing_bn.translate(part) for part in parts)
    description = join_description(*parts)
    return make_page(
        base,
        path=module["url"],
        title=f"{module['seo_title'] or module['name'] + ' module'} | ReckonERP",
        description=description,
        h1=module["headline"] or module["name"],
        trail=[("Home", HOME), ("Modules", MODULES), (module["name"], module["url"])],
        faqs=module["faqs"],
        software=(
            f"{SITE_NAME} {module['name']}",
            description,
            plan_offers(base, module),
            {k: v for k, v in (("dateModified", module.get("modified") or None), ("featureList", module["features"][:12] or None)) if v},
        ),
        og_image=f"{base}{module['banner']['og']}" if module["banner"]["og"] else None,
        module=module,
        motion=motion_content.for_module(module["key"]),
        module_articles=[a for a in _articles_for(module["key"])][:3],
        modules=[m for m in modules if m["key"] != module["key"]],
        signup_url=signup_url(module["key"]),
        help_box=company_links.module_help(module["key"]),
    )


def faq_groups(modules: list[dict]) -> list[dict]:
    """Every question the site answers, grouped, with repeated questions shown once."""
    seen: set[str] = set()
    groups = []

    def add(title, faqs):
        rows = []
        for question, answer in faqs:
            if question not in seen:
                seen.add(question)
                rows.append((question, answer))
        if rows:
            groups.append({"title": title, "faqs": rows})

    add("About ReckonERP", HOME_FAQS)
    add("More answers", seo_overrides()["faqs"])
    for module in modules:
        add(module["name"], module["faqs"])
    for feature in FEATURE_LIST:
        add(feature["title"], feature["faqs"])
    return groups


def faq_page(base: str, modules: list[dict]) -> dict:
    groups = faq_groups(modules)
    everything = [row for group in groups for row in group["faqs"]]
    return make_page(
        base,
        path=FAQ,
        title="ERP FAQ: pricing, deployment, AI and support | ReckonERP",
        description="Answers about ReckonERP pricing, implementation cost, dedicated cloud and "
        "on-premises deployment, licences, AI and integration charges, and support.",
        h1="Frequently asked questions about ReckonERP",
        trail=[("Home", HOME), ("FAQ", FAQ)],
        motion=motion_content.MOTIONS["setup"],
        faqs=everything,
        groups=groups,
    )


def legal_page(base: str, slug: str) -> dict:
    """A policy page (terms, privacy, refunds, payments, security): English only, linked from checkout and the footers."""
    from reckon_saas_platform import legal_pages

    entry = legal_pages.PAGES[slug]
    return make_page(
        base,
        path=f"/{slug}",
        title=f"{entry['title']} | ReckonERP",
        description=entry["description"],
        h1=entry["title"],
        trail=[("Home", HOME), (entry["title"], f"/{slug}")],
        legal={
            "lead": entry["lead"],
            "sections": entry["sections"],
            "updated": entry.get("updated") or legal_pages.UPDATED,
            "company": legal_pages.COMPANY,
            "email": legal_pages.CONTACT_EMAIL,
            "links": list(legal_pages.LINKS),
            "glance": legal_pages.GLANCE[slug],
            "icon": legal_pages.ICONS[slug],
            "others": [(label, link) for label, link in legal_pages.LINKS if link != f"/{slug}"],
        },
    )


def integrations_page(base: str, integrations=None) -> dict:
    integrations = list(integrations or INTEGRATIONS_LIST)
    return make_page(
        base,
        path=INTEGRATIONS,
        title="Business automation and AI integration | ReckonERP",
        description="Connect WhatsApp, Messenger, Instagram, LinkedIn, SMS gateways, email "
        "services, Google and AI providers to your ERP and CRM for business automation.",
        h1="Channels and services you can connect",
        trail=[("Home", HOME), ("Integrations", INTEGRATIONS)],
        motion=motion_content.MOTIONS["channels"],
        integrations=integrations,
        groups=[
            {"key": key, "label": label, "items": [i for i in integrations if i["group"] == key]}
            for key, label in INTEGRATION_GROUPS
        ],
        trademark_note=TRADEMARK_NOTE,
    )


# --- Machine-readable files --------------------------------------------------------
def public_paths(modules: list[dict], articles=None) -> list[str]:
    """Every indexable page, in sitemap order."""
    from reckon_saas_platform import blog

    articles = blog.get_articles() if articles is None else articles
    paths = [HOME, FEATURES]
    paths += [feature_url(f["slug"]) for f in FEATURE_LIST]
    paths += [MODULES] + [m["url"] for m in modules]
    paths += [PRICING, INTEGRATIONS, FAQ, INDUSTRIES_PATH]
    from reckon_saas_platform.industries import INDUSTRIES

    paths += [industry_url(i["slug"]) for i in INDUSTRIES]
    paths += [blog.BLOG] + [a["url"] for a in articles]
    paths += [SIGNUP]
    return paths


def sitemap_xml(base: str, modules: list[dict]) -> str:
    """Built on every request from the live module registry, so new modules appear by themselves."""
    from reckon_saas_platform import blog

    articles = blog.get_articles()
    modified = {m["url"]: m.get("modified") for m in modules}
    modified.update({a["url"]: a["modified"] for a in articles})
    if articles:
        modified[blog.BLOG] = max(a["modified"] for a in articles)
    plan_days = [p.get("modified", "") for group in get_plans().values() for p in group]
    modified[PRICING] = max([d for d in plan_days if d] or [""])
    # The home page lists modules, plans and the latest posts, so it changes when any of them does.
    # Pages written in code (features, industries, FAQ, integrations) have no date of their own, so none is claimed.
    modified[HOME] = max([d for d in [*modified.values(), *plan_days] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d or "")] or [""])
    rows = []
    for path in public_paths(modules, articles):
        lastmod = modified.get(path)
        stamp = f"<lastmod>{xml_escape(lastmod)}</lastmod>" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", lastmod or "") else ""
        if marketing_bn.is_translatable(path):
            en_url, bn_url = xml_escape(base + path), xml_escape(base + marketing_bn.bn_path(path))
            alternates = (
                f'<xhtml:link rel="alternate" hreflang="en" href="{en_url}"/>'
                f'<xhtml:link rel="alternate" hreflang="bn" href="{bn_url}"/>'
                f'<xhtml:link rel="alternate" hreflang="x-default" href="{en_url}"/>'
            )
            rows.append(f"<url><loc>{en_url}</loc>{stamp}{alternates}</url>")
            rows.append(f"<url><loc>{bn_url}</loc>{stamp}{alternates}</url>")
        else:
            rows.append(f"<url><loc>{xml_escape(base + path)}</loc>{stamp}</url>")
    urls = "".join(rows)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">{urls}</urlset>\n'
    )


def robots_txt(base: str) -> str:
    agents = "\n".join(f"User-agent: {agent}" for agent in ("*", *CRAWLERS))
    disallow = "\n".join(f"Disallow: {path}" for path in PRIVATE_PATHS)
    return f"{agents}\nAllow: /\n{disallow}\n\nSitemap: {base}/sitemap.xml\n"


def _blog_lines(base: str) -> list[str]:
    from reckon_saas_platform import blog

    posts = blog.get_articles(30)
    if not posts:
        return []
    return ["## Blog", "", *[f"- [{p['title']}]({base}{p['url']}): {p['summary']}" for p in posts], ""]


def llms_txt(base: str, modules: list[dict], integrations=None) -> str:
    integrations = list(integrations or INTEGRATIONS_LIST)
    lines = [
        f"# {SITE_NAME}",
        "",
        "> ReckonERP is an AI-powered, multi-tenant cloud ERP for growing businesses worldwide, with deep support for Bangladesh, built on "
        "ERPNext. The AI understands a company's own records, decides what to suggest next and acts once a person approves. Companies sign up online, "
        "subscribe to the modules they need and work in their own private workspace, with multi-language support.",
        "",
        "## Modules",
        "",
    ]
    for module in modules:
        lines.append(f"- [{module['name']}]({base}{module['url']}): {module['tagline']}")
    lines += ["", "## More from Reckon (on request)", ""]
    for app in FAMILY_APPS:
        lines.append(f"- {app['name']}: {app['text']}")
    lines += ["", "## Company", "", f"- [{company_links.COMPANY_NAME}]({company_links.COMPANY_URL}): Salesforce Partner in Bangladesh; consulting, ERPNext implementation, AI agent development, IT and custom software"]
    lines += [f"- [{label}]({url})" for label, url in company_links.SERVICES]
    lines += ["", "## Languages", "", f"- English: {base}/", f"- Bangla (বাংলা): {base}{marketing_bn.PREFIX}", ""]
    lines += ["## Features", ""]
    for feature in FEATURE_LIST:
        lines.append(f"- [{feature['title']}]({base}{feature_url(feature['slug'])}): {feature['summary']}")
    from reckon_saas_platform.industries import INDUSTRIES

    lines += ["", "## Industries", ""]
    for item in INDUSTRIES:
        lines.append(f"- [{item['title']}]({base}{industry_url(item['slug'])}): {item['description']}")
    lines += [
        "",
        "## Integrations",
        "",
        f"- [Integrations]({base}{INTEGRATIONS}): "
        + ", ".join(item["name"] for item in integrations)
        + ".",
        "",
        *_blog_lines(base),
        "## Pricing",
        "",
        f"- [Plans and pricing]({base}{PRICING}): subscription plans for every module",
        "",
        "## Answers",
        "",
        f"- [FAQ]({base}{FAQ}): pricing, deployment, implementation cost, licences, AI and "
        "integration charges, support",
        f"- [Full text for AI assistants]({base}/llms-full.txt)",
        "",
        "## Start",
        "",
        f"- [Sign up]({base}{SIGNUP}): create a company workspace",
        f"- [Log in]({base}{LOGIN}): existing customers",
        f"- Support: {SUPPORT_EMAIL}",
        "",
    ]
    return "\n".join(lines)


def llms_full_txt(base: str, modules: list[dict], integrations=None) -> str:
    """The whole public site as one Markdown document, for AI assistants and crawlers."""
    integrations = list(integrations or INTEGRATIONS_LIST)
    out = [
        f"# {SITE_NAME}: full site text",
        "",
        "> ReckonERP is a multi-tenant cloud ERP with built-in AI for growing businesses worldwide, with deep support for Bangladesh, "
        "built on ERPNext. Companies sign up online, subscribe to the modules they need and work "
        "in their own private workspace, with multi-language support.",
        "",
        f"Website: {base}/",
        f"Contact: {SUPPORT_EMAIL}, WhatsApp {WHATSAPP_DISPLAY}, {COMPANY_SITE}",
        "",
        "## Modules",
        "",
    ]
    for module in modules:
        out += [f"### {module['name']}", f"URL: {base}{module['url']}", "", module["tagline"], ""]
        if module["description"] and module["description"] != module["tagline"]:
            out += [module["description"], ""]
        if module["audience"]:
            out += [f"Built for: {module['audience']}", ""]
        out += [f"- {item}" for item in module["benefits"] + module["features"]] + [""]
        for currency, plans in (module.get("plans_by_currency") or {}).items():
            trial = max((p["trial_days"] for p in plans), default=0)
            for plan in plans:
                lines = plan.get("comparison") or []
                if lines:
                    out += [f"{plan['name']} ({currency}) includes: " + "; ".join(x["feature"] + (f" ({x['value']})" if x["value"] else "") for x in lines if x["included"]) + ".", ""]
            out += [f"Plans in {currency}: " + "; ".join(f"{p['name']} {p['price_text']}" for p in plans) + (f". Free trial up to {trial} days." if trial else "."), ""]
    out += ["## More from Reckon (on request)", ""]
    out += [f"- {app['name']}: {app['text']}" for app in FAMILY_APPS] + ["", FAMILY_NOTE, "", "## Features", ""]
    for feature in FEATURE_LIST:
        out += [f"### {feature['title']}", f"URL: {base}{feature_url(feature['slug'])}", "", feature["intro"], ""]
        out += [f"- {point}" for point in feature["points"]] + [""]
    from reckon_saas_platform.industries import INDUSTRIES

    out += ["## Industries", ""]
    for item in INDUSTRIES:
        out += [f"### {item['title']}", f"URL: {base}{industry_url(item['slug'])}", "", item["intro"], ""]
        out += [f"- {point}" for point in item["standard"]] + [""]
    out += ["## Company", "", f"ReckonERP is a product of {company_links.COMPANY_NAME} ({company_links.COMPANY_URL}), a Salesforce Partner in Bangladesh that also offers consulting, ERPNext implementation, AI agent development, IT and custom software.", ""]
    out += [f"- [{label}]({url})" for label, url in company_links.SERVICES] + [""]
    out += ["## Languages", "", f"The whole public site is available in English ({base}/) and in Bangla ({base}{marketing_bn.PREFIX}).", ""]
    out += ["## Deployment options", ""]
    out += [f"- {item['title']}: {item['text']}" for item in DEPLOYMENTS] + ["", AI_NOTE, ""]
    out += ["## Integrations and channels", "", ", ".join(item["name"] for item in integrations) + ".", ""]
    out += _blog_lines(base)
    out += ["## Frequently asked questions", ""]
    for group in faq_groups(modules):
        out += [f"### {group['title']}", ""]
        for question, answer in group["faqs"]:
            out += [f"**{question}**", answer, ""]
    out += [TRADEMARK_NOTE, ""]
    return "\n".join(out)


def _registered_domain(host: str) -> str:
    """``app.example.com`` -> ``example.com`` (last two labels; enough to tell sibling hosts apart)."""
    return ".".join(host.split(":")[0].split(".")[-2:])


def _public_host_ok(host: str) -> bool:
    """A host may build absolute URLs when it is, or sits beside, one of this site's own hosts.

    Sibling hosts count (the site may have been renamed from distribution.example.com
    to app.example.com), but an unrelated domain never does.
    """
    known = {str(frappe.local.site or "").lower()} if getattr(frappe.local, "site", None) else set()
    configured = str(frappe.conf.get("host_name") or "")
    if configured:
        known.add(re.sub(r"^https?://", "", configured).split("/")[0].lower())
    known.update(str(h).lower() for h in (frappe.conf.get("reckon_saas_public_hosts") or []))
    return _registered_domain(host) in {_registered_domain(h) for h in known if h}


def site_base() -> str:
    """The domain this page is served from, with no trailing slash and none written in code.

    ``Public Website URL`` in SaaS Platform Settings wins. Otherwise the request's
    own host is used when it is one of this site's known hosts; the site's
    configured address is the last resort.
    """
    try:
        configured = str(frappe.get_cached_doc("SaaS Platform Settings").get("public_website_url") or "").strip()
    except Exception:
        configured = ""
    if re.fullmatch(r"https?://[A-Za-z0-9.-]+(:[0-9]{1,5})?/?", configured):
        return configured.rstrip("/")

    request = getattr(frappe.local, "request", None)
    host = str(getattr(request, "host", "") or "").strip().lower()
    if request is not None and re.fullmatch(r"[a-z0-9.-]+(:[0-9]{1,5})?", host) and _public_host_ok(host):
        headers = getattr(request, "headers", None) or {}
        scheme = headers.get("X-Forwarded-Proto") or getattr(request, "scheme", "") or "https"
        return f"{'http' if scheme == 'http' else 'https'}://{host}"
    return frappe.utils.get_url().rstrip("/")


TRACKING_PATTERNS = {
    "gtm": ("google_tag_manager_id", r"GTM-[A-Z0-9]{4,12}"),
    "ga4": ("google_analytics_id", r"G-[A-Z0-9]{6,14}"),
    "pixel": ("meta_pixel_id", r"[0-9]{8,20}"),
    "verify_google": ("google_site_verification", r"[A-Za-z0-9_-]{10,100}"),
    "verify_bing": ("bing_site_verification", r"[A-Za-z0-9_-]{10,100}"),
    "verify_meta": ("meta_domain_verification", r"[A-Za-z0-9_-]{10,100}"),
}


def learning_ready() -> bool:
    """Whether the user manuals and training videos are published (SaaS Platform Settings)."""
    try:
        return bool(frappe.get_cached_doc("SaaS Platform Settings").get("learning_guides_ready"))
    except Exception:
        return False


def get_tracking() -> dict:
    """Analytics, pixel and site-verification IDs from SaaS Platform Settings.

    Each value must look like the real thing before it reaches a page, so a stray
    character in Settings can never inject markup. Empty means "not configured".
    """
    try:
        settings = frappe.get_cached_doc("SaaS Platform Settings")
    except Exception:
        settings = None
    result = {key: "" for key in TRACKING_PATTERNS}
    if settings is not None:
        for key, (field, pattern) in TRACKING_PATTERNS.items():
            value = str(settings.get(field) or "").strip()
            if re.fullmatch(pattern, value):
                result[key] = value
    # An unsaved Single reads blank, which must still mean "ask first".
    result["pixel_in_gtm"] = bool(settings.get("meta_pixel_in_tag_manager")) if settings is not None else False
    result["consent"] = (settings.get("tracking_consent") if settings is not None else None) != "Load immediately"
    result["enabled"] = bool(result["gtm"] or result["ga4"] or result["pixel"])
    return result


def get_profiles() -> list[str]:
    """Official profile links (LinkedIn, Facebook, ...) from SaaS Platform Settings, https only."""
    try:
        text = frappe.get_cached_doc("SaaS Platform Settings").get("social_profiles") or ""
    except Exception:
        return []
    links = [line.strip() for line in str(text).splitlines()]
    found = [link for link in links if re.fullmatch(r"https://[^\s\"'<>]{4,200}", link)]
    return list(dict.fromkeys([FACEBOOK_URL, GOOGLE_PROFILE_URL, *found]))[:12]


def shared_context(context, modules: list[dict], lang: str = "en") -> None:
    """Header, footer and chat data used by every public page, signup included."""
    context.tracking = get_tracking()
    context.learning_ready = learning_ready()
    context.paddle_public = paddle_public()
    context.card_note = card_sales.NOTE
    context.services_note = card_sales.SERVICES_NOTE
    # Not called ``company``: the signup page already uses that name for the vendor's own details.
    context.company_links = {
        "name": company_links.COMPANY_NAME,
        "url": company_links.COMPANY_URL,
        "services": company_links.SERVICES,
        "industries_url": company_links.INDUSTRIES_URL,
        "contact_url": company_links.CONTACT_URL,
    }
    context.tr = marketing_bn.make_translator(lang)
    context.u = marketing_bn.make_url_filter(lang)
    context.show_theme = False
    context.nav_features = FEATURE_LIST
    context.nav_modules = modules
    context.support_email = SUPPORT_EMAIL
    context.publisher = PUBLISHER
    context.powered_by = POWERED_BY
    context.year = frappe.utils.nowdate()[:4]
    context.logo = LOGO_SMALL
    context.logo_width, context.logo_height = LOGO_SMALL_SIZE
    context.company_site = COMPANY_SITE
    context.address_text = ADDRESS_TEXT
    context.map_url = MAP_URL
    context.open_hours = OPEN_HOURS_TEXT
    context.social_profiles = get_profiles()
    context.whatsapp_number = WHATSAPP_NUMBER
    context.whatsapp_display = WHATSAPP_DISPLAY


def apply_context(context, page: dict, modules: list[dict]) -> None:
    """Put a page description and the shared header/footer data on a web context."""
    lang = page.get("lang") or "en"
    shared_context(context, modules, lang)
    context.lang = lang
    context.show_theme = True
    if page.get("alt_en"):
        context.lang_links = {"en": page["alt_en_path"], "bn": page["alt_bn_path"]}
    context.page = page
    context.glyphs = GLYPHS
    context.icon = ICON
    context.hero_image = HERO_IMAGE
    context.hero_image_dark = HERO_IMAGE_DARK
    context.hero_image_640 = HERO_IMAGE_640
    context.hero_image_dark_640 = HERO_IMAGE_DARK_640
    context.showcase = [
        {"title": title, "text": text, "image": illustration(name)} for name, title, text in SHOWCASE
    ]
    context.trademark_note = TRADEMARK_NOTE
    context.aura_cards = aura_content.AURA_CARDS
    context.aura_points = aura_content.AURA_POINTS
    context.ai_note = AI_NOTE
    context.deployments = DEPLOYMENTS
    context.services = SERVICES
    context.company_summary = COMPANY_SUMMARY
    context.expertise = EXPERTISE
    if lang == "bn":
        for name in ("address_text", "open_hours"):
            setattr(context, name, marketing_bn.translate(getattr(context, name)))
        for name in ("services", "aura_cards", "aura_points", "ai_note", "showcase", "deployments", "company_summary", "expertise",
                     "trademark_note", "nav_features", "nav_modules"):
            setattr(context, name, marketing_bn.deep(getattr(context, name)))
    context.title = page["title"]
    context.no_breadcrumbs = 1
    context.no_sidebar = 1


def requested_path_stem() -> str:
    """``/abc123.txt`` -> ``abc123`` (the single path segment of the current request)."""
    request = getattr(frappe.local, "request", None)
    path = (getattr(request, "path", "") or "").strip("/")
    return path.rsplit("/", 1)[-1].rsplit(".", 1)[0] if path else ""


def requested(name: str) -> str:
    """A route parameter such as ``/features/<slug>``, from the rule match or the URL itself."""
    value = frappe.form_dict.get(name)
    if not value:
        request = getattr(frappe.local, "request", None)
        path = (getattr(request, "path", "") or "").strip("/")
        parts = path.split("/")
        if parts and parts[0] == marketing_bn.PREFIX.strip("/"):
            parts = parts[1:]
        value = parts[1] if len(parts) > 1 else ""
    return str(value or "").strip().lower()


HOME_HOOK = "reckon_saas_platform.marketing.website_user_home_page"


def website_user_home_page(user: str):
    """``get_website_user_home_page`` hook: where Frappe sends a signed-in user after login.

    Without it Frappe falls back to the site's ``home_page`` (the marketing page).
    Module apps chain to every other registered hook, so this one may be called
    from inside theirs; the flag stops the loop.
    """
    if getattr(frappe.flags, "reckon_saas_home_chain", False):
        return None
    frappe.flags.reckon_saas_home_chain = True
    try:
        return landing_for_user(user)
    finally:
        frappe.flags.reckon_saas_home_chain = False


def redirect_signed_in_home(response, request) -> None:
    """``after_request`` hook: signed-in people never stay on ``/`` or ``/index``.

    Sends a 302 that browsers do not cache, so signing out shows the marketing
    page again.
    """
    try:
        path = (getattr(request, "path", "") or "").rstrip("/") or "/"
        if response is None or path not in ("/", "/index") or getattr(request, "method", "GET") != "GET":
            return
        destination = landing_for_user(frappe.session.user)
        if not destination or destination.strip("/") in ("", "index"):
            return
        response.status_code = 302
        response.headers["Location"] = destination
        response.headers["Cache-Control"] = "no-store"
        response.set_data(b"")
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Signed-in home redirect")


def _as_route(route: str) -> str:
    route = str(route).strip()
    return route if route.startswith(("/", "http://", "https://")) else f"/{route}"


def landing_for_user(user: str | None) -> str | None:
    """Where a signed-in person belongs instead of the marketing home page.

    ``None`` for guests, who see the marketing site. Administrator goes to Desk.
    Module apps decide their own users' landing page through the
    ``get_website_user_home_page`` hook. Other vendor users go to the module's
    workspace, and tenant users to the page the platform has always chosen for
    them (``saas.get_user_home_page``: their module, or the subscription page
    when access is not active). Anyone else goes to Desk.
    """
    if not user or user == "Guest":
        return None
    if user == "Administrator":
        return "/desk"
    for hook in frappe.get_hooks("get_website_user_home_page") or []:
        if hook == HOME_HOOK:
            continue
        route = frappe.get_attr(hook)(user)
        if route:
            return _as_route(route)

    from reckon_saas_platform.module_registry import get_landing_workspace
    from reckon_saas_platform.saas import get_user_home_page
    from reckon_saas_platform.saas_security import is_vendor_user
    from reckon_saas_platform.tenant_security import get_user_companies

    if get_user_companies(user):
        return _as_route(get_user_home_page(user))
    if is_vendor_user(user):
        # Vendor superusers (not Administrator) work in the module's workspace too.
        return _as_route(get_landing_workspace())
    return "/desk"

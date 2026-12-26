"""The animated "Ask AI" demos on the public site: who asks what, which agent takes it, and what comes back.

A demo is a list of turns drawn by templates/marketing/motion.html as one chat. In a turn a person asks (``ask``), the
request passes to an ``agent``, the agent works through ``work`` and answers with ``reply`` and a small card. ``kind``
picks the card: ``rows`` (a row may have a ``bar`` in percent), ``kpi`` figures over bars, ``approve`` a document with an
Approve button, ``post`` a picture post, ``none``.

Only show what the products do today. The five Sales AI Agent names are its real agents; everywhere else one assistant,
Aura AI, works in each module, so it is named "Aura AI for ...". Names and figures are examples, and the page says so.
"""

from __future__ import annotations


def _turn(label: str, agent: str, ask: str, work: list[str], reply: str, kind: str = "rows", **card) -> dict:
    return {"label": label, "agent": agent, "ask": ask, "work": work, "reply": reply, "kind": kind, **card}


def _row(a: str, b: str = "", bar: int = 0, ok: bool = False) -> dict:
    return {"a": a, "b": b, "bar": bar, "ok": ok}


SALES, STOCK, BOOKS, BUYING, HR, CRM = (f"Aura AI for {x}" for x in ("Sales", "Stock", "Accounts", "Purchasing", "HR", "CRM"))
GUIDE = "Aura AI Guide"

_MONTH = _turn(
    "Sales", SALES, "How much have we sold this month?", ["Reading sales invoices", "Comparing with last month"],
    "You sold ৳4.2 lakh this month from 38 invoices. That is 12% more than last month.", "kpi",
    title="Sales this month", kpis=[("Sales", "৳4.2 lakh"), ("Invoices", "38"), ("Dues", "৳0.7 lakh")], bars=[40, 52, 47, 66, 58, 74, 88], ahead=0)
_REORDER = _turn(
    "Stock", STOCK, "What should I order now, and how much?", ["Checking stock in each warehouse", "Working out daily sales"],
    "Three items are running low. Blue Pen will run out first, in about 6 days.",
    title="Order soon", rows=[_row("Blue Pen", "500", 18), _row("Notebook", "200", 30), _row("Marker", "120", 36)])
_DUES = _turn(
    "Accounts", BOOKS, "Which customers owe us money for more than 60 days?", ["Reading unpaid invoices", "Sorting by age"],
    "Two customers owe ৳43,000 for more than 60 days. Rahim Traders has waited the longest.",
    title="Dues over 60 days", rows=[_row("Rahim Traders, 84 days", "৳28,000", 84), _row("City Bazar, 66 days", "৳15,000", 66)])
_INVOICE = _turn(
    "Invoice", SALES, "Make a sales invoice for Rahim Traders, 200 Blue Pens", ["Finding the customer and item", "Filling in the price"],
    "The invoice is ready. Please check it. Nothing is saved until you approve.", "approve",
    title="Sales Invoice", rows=[_row("Customer", "Rahim Traders"), _row("Blue Pen × 200", "৳12,000")], done="Saved as draft")
_BILL = _turn(
    "Bill", BUYING, "Make a purchase invoice from this bill", ["Reading the bill", "Matching the supplier and items", "Checking the total"],
    "I read the bill and the total is correct. Approve it and I will save the draft.", "approve", file="bill.pdf",
    title="Purchase Invoice", rows=[_row("Supplier", "Karim Paper"), _row("Paper × 40", "৳18,000")], done="Saved as draft")
_FORECAST = _turn(
    "Forecast", SALES, "What will our sales be in the next 2 months?", ["Reading past months", "Testing the forecast on old data"],
    "I expect about ৳4.6 lakh next month. My past forecasts were off by about 8%, so treat it as an estimate.", "kpi",
    title="Sales forecast", kpis=[("Next month", "৳4.6 lakh"), ("Past error", "8%")], bars=[45, 50, 58, 62, 70, 76, 82], ahead=2)
_ATTENDANCE = _turn(
    "Attendance", HR, "Show this month's attendance", ["Reading attendance", "Checking approved leave"],
    "Attendance is 93% this month. Seven people came late more than three times.",
    title="Attendance this month", rows=[_row("Present", "93%", 93), _row("On leave", "4%", 4), _row("Absent", "3%", 3)])
_PAYROLL = _turn(
    "Payroll", HR, "What is this month's payroll?", ["Reading salary slips", "Adding up each department"],
    "Net pay this month is ৳8.4 lakh for 42 people, after ৳0.6 lakh of deductions.", "kpi",
    title="Payroll this month", kpis=[("Gross pay", "৳9.0 lakh"), ("Deductions", "৳0.6 lakh"), ("Net pay", "৳8.4 lakh")], bars=[70, 72, 74, 73, 78, 80, 84], ahead=0)
_LEAVE = _turn(
    "Leave", HR, "How many leaves do I have left?", ["Finding your leave records"],
    "You have 9 days left: 5 casual and 4 sick.",
    title="My leave", rows=[_row("Casual leave", "5 / 10", 50), _row("Sick leave", "4 / 14", 29)])
_PIPELINE = _turn(
    "Pipeline", CRM, "Show the deal pipeline by stage", ["Reading open deals", "Adding up each stage"],
    "You have 21 open deals worth ৳9.6 lakh. Most are waiting for a quotation.",
    title="Open deals", rows=[_row("Contacted", "11", 100), _row("Quoted", "6", 55), _row("Negotiation", "4", 36)])
_FOLLOWUPS = _turn(
    "Follow-ups", CRM, "Which follow-ups are overdue?", ["Checking tasks and dates"],
    "Three follow-ups are overdue. Call Star Shop first, because they asked for a price.",
    title="Overdue follow-ups", rows=[_row("Star Shop: send price", "3 days"), _row("Dhaka Mart: call back", "2 days"), _row("City Bazar: visit", "1 day")])
_LEAD = _turn(
    "New lead", CRM, "Add Star Shop in Sylhet as a new lead", ["Checking it is not already there", "Filling in the lead"],
    "Star Shop is new. Approve it and I will add the lead.", "approve",
    title="New lead", rows=[_row("Business", "Star Shop"), _row("City", "Sylhet")], done="Lead added")
_FIND = _turn(
    "Find", "Sales Agent", "Find grocery shops in Sylhet that could buy from us", ["Searching for businesses", "Reading their websites", "Scoring each one"],
    "I found 24 shops. These three fit best, and I noted the reasons for each score.",
    title="Best matches", rows=[_row("Dhaka Mart", "92", 92), _row("City Bazar", "84", 84), _row("Star Shop", "78", 78)])
_REPLIES = _turn(
    "Answer", "Conversations Agent", "A customer asks if we deliver to Sylhet. Can you answer?", ["Reading the message", "Checking your help articles"],
    "I replied: \"Yes, in 2 to 3 days.\" The customer now wants to order, so I told your team.",
    title="WhatsApp", rows=[_row("Do you deliver to Sylhet?"), _row("Yes, in 2 to 3 days.", "Sent", ok=True)])
_POST = _turn(
    "Post", "Content and Media Agent", "Make a Facebook post about our new arrivals", ["Writing the text", "Making the picture", "Adding your logo"],
    "Your post is ready, with a picture and your logo. It goes out when you approve.", "post",
    title="Facebook post", head="New arrivals this week", stamp="Approved")
_ORDER = _turn(
    "Order", "Commerce Agent", "Where is order 1042? The customer is asking", ["Finding the order", "Checking the courier"],
    "The parcel is on the way and should arrive tomorrow. I sent the customer this update.",
    title="Order 1042", rows=[_row("Order packed", ok=True), _row("Given to courier", ok=True), _row("On the way", "Arrives tomorrow", ok=True)])
_CAMPAIGN = _turn(
    "Campaign", "Campaign Agent", "Send our Eid offer to last year's customers", ["Choosing the customers", "Leaving out people who opted out", "Writing the message"],
    "The campaign is ready for 1,200 customers. I will send it after you approve, within your daily limit.", "approve",
    title="Eid offer", rows=[_row("Customers", "1,200"), _row("Channel", "Email")], done="Sending started")
_SETUP = _turn(
    "Set up", GUIDE, "How do I set up my company?", ["Opening the setup guide"],
    "Four steps, and I will help with each one. Start with your company details.",
    title="Getting started", rows=[_row("Company details", ok=True), _row("Add your team"), _row("Import items and customers"), _row("Enter opening balances")])
_HOWTO = _turn(
    "How to", GUIDE, "How do I record a customer payment?", ["Opening the payments guide"],
    "Open the invoice, choose Payment, check the amount and save. The customer's dues update at once.",
    title="Steps", rows=[_row("1. Open the invoice"), _row("2. Choose Payment"), _row("3. Check the amount and save")])
_REFUSED = _turn(
    "No access", HR, "Show the salary of each department", ["Checking what your login can open"],
    "Your login cannot open salary records, so I cannot show them. Your manager can give you access.",
    title="Your access", rows=[_row("Sales", "Allowed", ok=True), _row("Salary", "Not allowed")])
_BANGLA = _turn(
    "বাংলা", SALES, "এই মাসে আমাদের মোট বিক্রি কত?", ["Reading sales invoices"],
    "এই মাসে ৳4.2 লাখ বিক্রি হয়েছে, 38টি ইনভয়েসে।", "kpi",
    title="এই মাসের বিক্রি", kpis=[("বিক্রি", "৳4.2 লাখ"), ("ইনভয়েস", "38"), ("বাকি", "৳0.7 লাখ")], bars=[40, 52, 47, 66, 58, 74, 88], ahead=0)
_SHOP = _turn(
    "At the shop", STOCK, "Do we have Blue Pen in the Sylhet warehouse?", ["Checking the Sylhet warehouse"],
    "Yes, there are 600 Blue Pens in Sylhet, so you can take the order now.",
    title="Blue Pen", rows=[_row("Sylhet", "600", 75), _row("Dhaka", "200", 25)])
_TOP = _turn(
    "Customers", SALES, "Who are my top customers this year?", ["Reading this year's sales", "Ranking the customers"],
    "Rahim Traders is first with ৳6.1 lakh. Your top three bring in 48% of sales.",
    title="Top customers", rows=[_row("Rahim Traders", "৳6.1 lakh", 100), _row("City Bazar", "৳4.8 lakh", 79), _row("Dhaka Mart", "৳3.5 lakh", 57)])


def _material(ask: str, reply: str, title: str, *rows: tuple[str, str, int]) -> dict:
    return _turn("Stock", STOCK, ask, ["Checking stock in each warehouse", "Comparing with your reorder levels"], reply,
                 title=title, rows=[_row(*r) for r in rows])


MOTIONS = {
    "erp": {"title": "Ask AI about sales, stock and accounts", "turns": [_MONTH, _REORDER, _DUES, _INVOICE]},
    "suite": {"title": "Ask AI across your whole business", "turns": [_MONTH, _DUES, _ATTENDANCE, _PIPELINE]},
    "books": {"title": "Ask AI about your accounts", "turns": [_DUES, _BILL, _INVOICE]},
    "distribution": {"title": "Ask AI about your distribution", "turns": [_REORDER, _TOP, _DUES]},
    "crm": {"title": "Ask AI about your leads and deals", "turns": [_PIPELINE, _FOLLOWUPS, _LEAD]},
    "hrms": {"title": "Ask AI about attendance, leave and payroll", "turns": [_ATTENDANCE, _PAYROLL, _LEAVE]},
    "sales": {"title": "Five sales agents, one team", "turns": [_FIND, _REPLIES, _POST, _ORDER, _CAMPAIGN]},
    "aura": {"title": "Ask Aura AI, check, approve", "turns": [_MONTH, _BILL, _FORECAST]},
    "modules": {"title": "One question box in every module", "turns": [_REORDER, _PIPELINE, _ATTENDANCE]},
    "setup": {"title": "Ask AI how to do anything", "turns": [_SETUP, _HOWTO, _MONTH]},
    "private": {"title": "AI shows only what your login may open", "turns": [_REFUSED, _MONTH]},
    "language": {"title": "Ask in Bangla or English", "turns": [_BANGLA, _DUES]},
    "field": {"title": "Ask AI while you visit customers", "turns": [_FOLLOWUPS, _SHOP, _LEAD]},
    "channels": {"title": "Agents that work on your channels", "turns": [_REPLIES, _CAMPAIGN, _POST]},
    "agent": {
        "title": "An AI agent built for your work",
        "turns": [
            _turn("Bills", "Your Bills Agent", "Enter the supplier bills that came by email today", ["Opening 3 emails", "Reading the bills", "Matching your purchase orders"],
                  "Two bills match your orders. One is ৳500 higher, so I left it for you to check.", "approve",
                  title="Bills to approve", rows=[_row("Karim Paper", "৳18,000", ok=True), _row("Star Ink", "৳6,200", ok=True), _row("City Packaging: check", "৳9,500")], done="Two bills approved"),
            _turn("Policy", "Your Policy Agent", "How many days can a customer take to return goods?", ["Searching your documents"],
                  "Seven days, with the invoice. This is from your return policy, page 2.",
                  title="Source", rows=[_row("Return policy.pdf", "Page 2", ok=True)]),
        ],
    },
    "garments": {"title": "Ask AI in a garment factory", "turns": [
        _material("Which fabric and trims are running low?", "Two materials are below your reorder level. Buy the navy fabric first.", "Below reorder level",
                  ("Navy fabric", "320 m", 22), ("Zipper 20 cm", "900", 35)), _ATTENDANCE, _PAYROLL]},
    "textile": {"title": "Ask AI in a textile mill", "turns": [
        _material("Which yarn is running low?", "Two yarns are below your reorder level. The 30s cotton is the lowest.", "Below reorder level",
                  ("Cotton yarn 30s", "180 kg", 18), ("Polyester yarn", "260 kg", 34)), _DUES, _ATTENDANCE]},
    "pharmaceutical": {"title": "Ask AI in a pharmaceutical business", "turns": [
        _material("Which medicines should I order now?", "Two medicines are below your reorder level. Order the paracetamol first.", "Below reorder level",
                  ("Paracetamol 500 mg", "40 boxes", 16), ("Oral saline", "75 boxes", 30)), _TOP, _DUES]},
    "healthcare": {"title": "Ask AI in a clinic or hospital", "turns": [
        _material("Which supplies are running low?", "Two supplies are below your reorder level. Order gloves first.", "Below reorder level",
                  ("Gloves", "12 boxes", 15), ("Syringe 5 ml", "300", 32)), _BILL, _ATTENDANCE]},
    "manufacturing": {"title": "Ask AI in a factory", "turns": [
        _material("Which raw materials are running low?", "Two materials are below your reorder level. Order the steel sheet first.", "Below reorder level",
                  ("Steel sheet", "45", 20), ("Paint, white", "60 litres", 33)), _BILL, _PAYROLL]},
    "trading": {"title": "Ask AI in a trading business", "turns": [_TOP, _REORDER, _DUES]},
    "fmcg-distribution": {"title": "Ask AI in FMCG distribution", "turns": [_SHOP, _REORDER, _DUES]},
}

# Which demo each page shows. A page that is not listed gets the general one.
MODULE_MOTION = {"reckonerp": "suite", "accounts": "books", "distribution": "distribution", "crm": "crm", "hrms": "hrms", "sales_agent": "sales"}
FEATURE_MOTION = {
    "self-serve-signup": "setup",
    "separate-company-workspaces": "private",
    "plans-and-billing": "setup",
    "modular-erp": "suite",
    "bangla-and-english": "language",
    "roles-and-security": "private",
    "integrations-and-channels": "channels",
    "aura-ai-assistant": "aura",
    "field-sales-and-visits": "field",
    "ai-agent-development": "agent",
    "ai-assisted-selling": "sales",
}
HOME = ("erp", "crm", "sales", "aura")


def for_module(key: str | None) -> dict:
    return MOTIONS[MODULE_MOTION.get(key or "", "aura")]


def for_feature(slug: str) -> dict:
    return MOTIONS[FEATURE_MOTION.get(slug, "aura")]


def for_industry(slug: str) -> dict:
    return MOTIONS.get(slug) or MOTIONS["erp"]

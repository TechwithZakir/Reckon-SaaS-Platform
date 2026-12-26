"""The animated feature explainers on module and feature pages: one small moving picture for each thing the product does.

A tour is a list of steps drawn by templates/marketing/tour.html. The words of a step come from the page's own copy (a
module's highlights or benefits, a feature's points), so the picture never promises more than the page does. ``kind`` picks
the picture: ``rows`` a list that fills in, ``flow`` stages passed one after another, ``bars`` a chart, ``board`` a card that
moves to the next column, ``cal`` a calendar, ``route`` stops on a road, ``chat`` messages, ``doc`` a document with a stamp,
``switch`` settings that turn on, ``ask`` the Ask Aura AI window. Names and figures are examples, and the page says so.
"""

from __future__ import annotations

from reckon_saas_platform import module_content


def _rows(head: str, *rows, chip: str = "") -> dict:
    """``rows`` are (text, value, tone): tone "ok" is green, "warn" amber."""
    return {"kind": "rows", "head": head, "chip": chip, "rows": [{"a": r[0], "b": r[1] if len(r) > 1 else "", "tone": r[2] if len(r) > 2 else ""} for r in rows]}


def _flow(head: str, *stages: str, chip: str = "") -> dict:
    return {"kind": "flow", "head": head, "chip": chip, "stages": list(stages)}


def _bars(head: str, bars: list[int], *figures) -> dict:
    return {"kind": "bars", "head": head, "chip": "", "bars": bars, "figures": [{"a": a, "b": b} for a, b in figures]}


def _board(head: str, columns: list[str], cards: list[str], move: str) -> dict:
    """One card per column, and ``move`` slides from the first column to the second."""
    return {"kind": "board", "head": head, "chip": "", "columns": columns, "cards": cards, "move": move}


def _cal(head: str, days: str, *legend) -> dict:
    """``days`` is one letter per day: a, b or c for the three legend colours, "." for an empty day."""
    return {"kind": "cal", "head": head, "chip": "", "days": days, "legend": list(legend)}


def _route(head: str, *stops, chip: str = "") -> dict:
    return {"kind": "route", "head": head, "chip": chip, "rows": [{"a": a, "b": b} for a, b in stops]}


def _chat(head: str, *lines, chip: str = "") -> dict:
    """``lines`` start with ">" when the business answers."""
    return {"kind": "chat", "head": head, "chip": chip, "lines": [{"text": x.lstrip(">"), "out": x.startswith(">")} for x in lines]}


def _doc(head: str, stamp: str, total: tuple[str, str], *rows) -> dict:
    return {"kind": "doc", "head": head, "chip": "", "stamp": stamp, "total": {"a": total[0], "b": total[1]}, "rows": [{"a": a, "b": b} for a, b in rows]}


def _switch(head: str, *names: str) -> dict:
    return {"kind": "switch", "head": head, "chip": "", "names": list(names)}


def _ask(question: str, answer: str) -> dict:
    """The product's own Ask Aura AI window, small (motion.html draws the full one)."""
    return {"kind": "ask", "head": "Ask Aura AI", "chip": "", "question": question, "answer": answer}


_INVOICE = _doc("Sales Invoice", "Paid", ("Total", "৳12,400"), ("Rice 25 kg × 4", "৳9,600"), ("Oil 5 L × 4", "৳2,800"))
_ATTENDANCE = _cal("This month", "aaaaa..aabaa..aaaca..", "Present", "Late", "Leave")
_PAYROLL = _flow("Monthly payroll", "Attendance", "Leave", "Salary", "Payslip")
_INBOX = _chat("Shared inbox", "Do you have this in blue?", ">Yes, blue is in stock. Shall I keep one for you?", "Yes please", chip="WhatsApp")
_LEADS = _rows("New leads", ("Rahim Traders", "92", "ok"), ("City Mart", "84", "ok"), ("Star Shop", "61", "warn"), chip="Scored")
_CAMPAIGN = _bars("Campaign results", [30, 48, 62, 55, 74, 86], ("Sent", "500"), ("Opened", "240"), ("Replies", "38"))
_WEEK = _cal("Content calendar", "a.b.a..b.a.b..a.b.a..", "Picture post", "Video")
_VISITS = _route("Today's visits", ("Rahim Store", "Visited"), ("City Mart", "Visited"), ("Star Shop", "Next"))
_STORE = _chat("Order question", "Where is my order 1042?", ">It is with the courier and arrives tomorrow.", chip="Messenger")

# Module key -> (highlight or benefit it explains, short title, picture). The text is looked up, so it stays the page's own.
_MODULES = {
    "sales_agent": [
        ("Customer discovery", "Customer discovery", _LEADS),
        ("Omnichannel inbox", "Omnichannel inbox", _INBOX),
        ("Content calendar", "Content calendar", _WEEK),
        ("Store and courier connections", "Store and courier", _STORE),
        ("Campaign Studio", "Campaign Studio", _CAMPAIGN),
        ("Safety controls", "Safety controls", _switch("Safety controls", "Respect opt-outs", "Sending hours", "Daily limits")),
    ],
    "accounts": [
        ("Sales invoices and quotations", "Sales invoices", _INVOICE),
        ("Purchase bills and orders", "Purchase bills", _flow("Purchase", "Order", "Goods received", "Bill", "Payment")),
        ("Stock and warehouses", "Stock", _rows("Stock balance", ("Rice 25 kg", "140", "ok"), ("Oil 5 L", "62", "ok"), ("Sugar 50 kg", "8", "warn"))),
        ("Cash, bank and payments", "Cash and bank", _rows("Today", ("Received from City Mart", "৳8,000", "ok"), ("Paid to Karim Paper", "৳5,500"), ("Bank balance", "৳1.8 lakh", "ok"))),
        ("Tally-style books and reports", "Books and reports", _bars("Profit this year", [35, 42, 40, 56, 63, 78], ("Income", "৳18 lakh"), ("Expense", "৳13 lakh"), ("Profit", "৳5 lakh"))),
    ],
    "distribution": [
        ("DSR and SR routes", "SR and DSR routes", _VISITS),
        ("Retailer dues", "Retailer dues", _rows("Dues to collect", ("Rahim Store", "৳4,200", "warn"), ("City Mart", "৳2,500", "warn"), ("Star Shop", "Paid", "ok"))),
        ("DSR cash custody", "DSR cash", _flow("Cash of the day", "Collected", "Counted", "Handed in", "Posted")),
        ("Supplier-provided goods", "Supplier goods", _rows("Goods in the store", ("Your own stock", "820", "ok"), ("Goods from suppliers", "340"), ("Low stock", "6", "warn"))),
        ("Accounting underneath", "Accounting", _INVOICE),
    ],
    "hrms": [
        ("Attendance and shifts", "Attendance", _ATTENDANCE),
        ("Leave", "Leave", _board("Leave requests", ["Requested", "Approved"], ["Salma: 1 day", "Karim: 2 days"], "Rahim: 3 days")),
        ("Payroll", "Payroll", _PAYROLL),
        ("Employees", "Employees", _rows("Employees", ("Salma Akter", "Accounts"), ("Rahim Uddin", "Sales"), ("Karim Hossain", "Delivery"))),
        ("Roles for HR work", "Roles", _switch("Who can open what", "HR manager", "Payroll manager", "Employee self-service")),
    ],
    "crm": [
        ("Leads", "Leads", _rows("New leads", ("Rahim Traders", "Website", "ok"), ("City Mart", "Phone", "ok"), ("Star Shop", "Facebook", "ok"))),
        ("Deals", "Deals", _board("Pipeline", ["Quotation", "Won"], ["City Mart ৳80,000", "Star Shop ৳45,000"], "Rahim Traders ৳1.2 lakh")),
        ("Organizations", "Organizations", _rows("Rahim Traders", ("Contacts", "3"), ("Open deals", "2"), ("Last call", "Today", "ok"))),
        ("Works with the Sales AI Agent", "Sales AI Agent", _flow("From lead to deal", "Found", "Scored", "Approved", "In your CRM")),
    ],
    "reckonerp": [
        (0, "Books and people together", _flow("One subscription", "Sales", "Stock", "Accounts", "Payroll")),
        (1, "Attendance", _ATTENDANCE),
        (2, "Geo check-in", _route("Field staff today", ("Head office", "9:02"), ("Rahim Store", "11:15"), ("City Mart", "14:40"))),
        (4, "CRM included", _board("Pipeline", ["Quotation", "Won"], ["City Mart ৳80,000", "Star Shop ৳45,000"], "Rahim Traders ৳1.2 lakh")),
    ],
}
_COMMERCE = [
    {"title": "Answers customers", "text": "Customers write on WhatsApp or Messenger and get an answer.", "scene": _INBOX},
    {"title": "Order questions", "text": "Answers questions about orders and tracks the parcel.", "scene": _STORE},
    {"title": "You stay in control", "text": "The owner decides what the agent may do.", "scene": _switch("Owner's choice", "Answer messages", "Answer order questions", "Ask me first")},
]

# Feature slug -> (number of the point it explains, short title, picture).
_FEATURES = {
    "self-serve-signup": [
        (0, "Pick a plan", _rows("Choose a module", ("ReckonBooks", "Chosen", "ok"), ("Reckon CRM", ""), ("Reckon HRMS", ""))),
        (1, "Confirm it is you", _rows("Verification", ("Email link", "Confirmed", "ok"), ("SMS code", "Confirmed", "ok"))),
        (3, "Workspace ready", _flow("Your workspace", "Details", "Verified", "Building", "Ready")),
    ],
    "separate-company-workspaces": [
        (0, "One company each", _rows("Workspaces", ("Your company", "Open", "ok"), ("Other company", "Closed to you", "warn"))),
        (1, "Your records only", _rows("Your invoices", ("INV-0412", "Your company", "ok"), ("INV-0413", "Your company", "ok"), ("INV-0414", "Your company", "ok"))),
        (3, "Your team", _switch("Team access", "Salma: Accounts", "Rahim: Sales", "Karim: Stock")),
    ],
    "plans-and-billing": [
        (0, "Clear plans", _rows("Your plan", ("Module", "ReckonBooks"), ("Billing", "Monthly"), ("Trial", "Included", "ok"))),
        (1, "Verified payment", _doc("Subscription invoice", "Paid", ("Total", "৳1,500"), ("ReckonBooks, 1 month", "৳1,500"))),
        (2, "Time to renew", _flow("Subscription", "Trial", "Active", "Grace period", "Renewed")),
    ],
    "modular-erp": [
        (0, "Pick your modules", _switch("Your modules", "ReckonBooks", "Reckon CRM", "Reckon HRMS")),
        (2, "Only what you use", _rows("Your desk", ("Sales", "Open", "ok"), ("Stock", "Open", "ok"), ("Payroll", "Not in your plan"))),
        (3, "Add more later", _flow("Growing with you", "Accounts", "CRM", "HR", "Sales AI Agent")),
    ],
    "bangla-and-english": [
        (0, "Switch language", _switch("Language", "English", "বাংলা")),
        (1, "Screens for the field", _route("আজকের ভিজিট", ("রহিম স্টোর", "সম্পন্ন"), ("সিটি মার্ট", "সম্পন্ন"), ("স্টার শপ", "এরপর"))),
        (3, "Prices in Taka", _doc("Invoice", "৳", ("Total", "৳12,400"), ("Rice 25 kg × 4", "৳9,600"), ("Oil 5 L × 4", "৳2,800"))),
    ],
    "roles-and-security": [
        (0, "Roles", _switch("Module roles", "Admin", "Manager", "User")),
        (1, "Strong passwords", _rows("Password check", ("Long enough", "", "ok"), ("Hard to guess", "", "ok"), ("Accepted", "", "ok"))),
        (2, "Attempts limited", _rows("Sign-in attempts", ("Attempt 1", "Wrong code", "warn"), ("Attempt 2", "Wrong code", "warn"), ("More attempts", "Blocked for now", "warn"))),
    ],
    "integrations-and-channels": [
        (0, "Messages", _INBOX),
        (1, "Social channels", _switch("Social channels", "Facebook Messenger", "Instagram", "LinkedIn")),
        (3, "Email", _rows("Email delivery", ("Sent", "500"), ("Delivered", "492", "ok"), ("Opened", "240", "ok"))),
    ],
    "aura-ai-assistant": [
        (0, "Figures on request", _bars("Sales this month", [40, 52, 47, 66, 58, 74, 88], ("Sales", "৳4.2 lakh"), ("Invoices", "38"), ("Dues", "৳0.7 lakh"))),
        (2, "You approve", _doc("Quotation", "Approved", ("Total", "৳12,400"), ("Rice 25 kg × 4", "৳9,600"), ("Oil 5 L × 4", "৳2,800"))),
        (4, "Fill with AI", _flow("From paper to form", "Photo", "Read", "Matched", "Form filled")),
        (6, "Reports by email", _rows("Every Sunday", ("Sales report", "Sent", "ok"), ("Dues report", "Sent", "ok"), ("Stock report", "Sent", "ok"))),
        (10, "Your language", _chat("Ask Aura AI", "আজ কত বিক্রি হয়েছে?", ">আজ ৳18,500 বিক্রি হয়েছে।")),
    ],
    "field-sales-and-visits": [
        (0, "Plan visits", _cal("Visit plan", "a.a.b..ab..a..a.a.b..", "Rahim", "Salma")),
        (2, "GPS check-in", _VISITS),
        (3, "Visit history", _rows("Visit to City Mart", ("Outcome", "Wants a quotation", "ok"), ("Duration", "25 min"), ("Follow up", "Sunday", "warn"))),
    ],
    "ai-agent-development": [
        (0, "Plans and works", _flow("One task", "Plan", "Check your ERP", "Do the work", "Report back")),
        (2, "Answers with sources", _chat("Your documents", "How many days for a return?", ">Seven days. Source: return policy, page 2.")),
        (7, "You approve", _board("Changes", ["Waiting for you", "Approved"], ["New price list", "City Mart order"], "Rahim Traders order")),
    ],
    "ai-assisted-selling": [
        (0, "Find customers", _LEADS),
        (1, "Answer every channel", _INBOX),
        (2, "Create posts", _WEEK),
        (4, "Run campaigns", _CAMPAIGN),
    ],
}

# Two ends of the header colour, dark enough for white text.
_COLOURS = {
    "hrms": ("#7c2d12", "#c2410c"), "accounts": ("#064e3b", "#047857"), "crm": ("#4c1d95", "#7c3aed"), "distribution": ("#0c4a6e", "#0369a1"),
    "sales_agent": ("#312e81", "#6d28d9"), "reckonerp": ("#0b1f3a", "#1d4ed8"), "commerce_agent": ("#831843", "#be185d"),
}
_DEFAULT = ("#0b1f3a", "#1e40af")


def _tour(name: str, key: str, steps: list[dict], heading: str = "What {name} does") -> dict:
    dark, light = _COLOURS.get(key, _DEFAULT)
    return {"name": name, "heading": heading, "dark": dark, "light": light, "steps": steps}


def for_module(module: dict) -> dict | None:
    """The tour for a module page. None for a module this file does not know: its page keeps the generated banner."""
    key = module["key"]
    if key == "commerce_agent":
        return _tour(module["name"], key, _COMMERCE)
    texts = dict((module_content.MODULE_DETAILS.get(key) or {}).get("highlights") or [])
    texts.update(enumerate(module.get("benefits") or []))
    steps = [{"title": title, "text": texts[source], "scene": scene} for source, title, scene in _MODULES.get(key, []) if source in texts]
    return _tour(module["name"], key, steps) if len(steps) > 1 else None


def for_signup(module: dict | None, modules: list[dict], verify: bool) -> dict:
    """The signup page: how signing up works, then what the chosen module does, or one picture per module on sale."""
    stages = ["Your details", *(["Verify"] if verify else []), "Trial or payment", "Ready"]
    steps = [{
        "title": "How to sign up", "text": "Choose a plan, enter your company details, and your workspace is created.", "scene": _flow("Sign up", *stages),
    }]
    if module:
        tour = for_module(module)
        return _tour(module["name"], module["key"], steps + (tour["steps"] if tour else []), "Sign up and see what {name} does")
    for item in modules:
        mini = module_mini(item)
        if mini and item.get("tagline"):
            steps.append({"title": item["name"], "text": item["tagline"], "scene": mini["scene"]})
    return _tour("ReckonERP", "", steps, "Sign up and see what {name} does")


def _mini(tour: dict, step: int = 0) -> dict:
    return {"dark": tour["dark"], "light": tour["light"], "scene": tour["steps"][step]["scene"]}


def module_mini(module: dict) -> dict | None:
    """One picture for the module's card in a list. None for a module this file does not know."""
    tour = for_module(module)
    return _mini(tour, 1 if module["key"] == "crm" else 0) if tour else None  # the CRM pipeline, as the Sales AI Agent shows leads


def feature_mini(feature: dict) -> dict:
    return _mini(for_feature(feature))


# The four pictures under "ERP, CRM, automation and AI working together" on the home page.
SHOWCASE = {
    "erp": {"dark": _COLOURS["accounts"][0], "light": _COLOURS["accounts"][1], "scene": _INVOICE},
    "crm": {"dark": _COLOURS["crm"][0], "light": _COLOURS["crm"][1], "scene": _MODULES["crm"][1][2]},
    "automation": {"dark": _COLOURS["hrms"][0], "light": _COLOURS["hrms"][1], "scene": _flow("New lead", "Arrives", "Draft", "Approve", "Sent")},
    "ai": {"dark": _DEFAULT[0], "light": _DEFAULT[1], "scene": _FEATURES["aura-ai-assistant"][0][2]},
}

# The assistant's own card, third among the modules on the home page and the modules page: it is part of every module, not one to buy.
AURA_CARD = {
    "name": "Reckon Ask Aura AI",
    "tagline": "Ask about sales, dues, stock or staff in your own words. The answer comes from your own records. Included with every module.",
    "url": "/features/aura-ai-assistant",
    "mini": {"dark": "#3a2690", "light": "#6d4cff", "scene": _ask("How much have we sold this month?", "You sold ৳4.2 lakh from 38 invoices.")},
}


def for_feature(feature: dict) -> dict:
    return _tour(feature["title"], "", [{"title": title, "text": feature["points"][n], "scene": scene} for n, title, scene in _FEATURES[feature["slug"]]])

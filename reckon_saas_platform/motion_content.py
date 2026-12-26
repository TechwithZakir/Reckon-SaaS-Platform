"""The animated "how it works" stories on the public site: what each step shows and says.

A story is a list of steps. ``kind`` picks the small screen drawn by templates/marketing/motion.html:
``doc`` a document with a stamp, ``rows`` a list (a row may have a ``bar`` going from one percent to another),
``chat``, ``kpi`` figures over bars, ``board`` a pipeline card moving one column, ``approve`` and ``post``.
All names and figures are examples, and the page says so.
"""

from __future__ import annotations


def _step(label: str, text: str, kind: str, **data) -> dict:
    return {"label": label, "text": text, "kind": kind, **data}


def _row(a: str, b: str = "", bar: tuple[int, int] | None = None, ok: bool = False) -> dict:
    return {"a": a, "b": b, "bar": bar, "ok": ok}


STAGES = ["New", "Contacted", "Quoted", "Won"]


def _deal(at: int, note: str) -> dict:
    return {"cols": STAGES, "start": max(at - 1, 0), "at": at, "card": "Rahim Traders", "value": "৳12,000", "note": note}


MOTIONS = {
    "erp": {
        "title": "How the ERP works: one sale, from order to books",
        "steps": [
            _step("Order", "Your team enters the order once. Everything after it uses the same record.", "doc",
                  title="Sales Order", stamp="Confirmed", rows=[_row("Customer", "Rahim Traders"), _row("Blue Pen × 200", "৳12,000")]),
            _step("Stock", "When the goods go out, stock comes down and you see what to buy again.", "rows",
                  title="Stock", rows=[_row("Blue Pen", "800 → 600", (80, 60)), _row("Notebook", "150", (30, 30)), _row("Marker: reorder soon", "20", (8, 8))]),
            _step("Invoice", "The order becomes an invoice. Nobody types it again.", "doc",
                  title="Sales Invoice", stamp="Sent", rows=[_row("Customer", "Rahim Traders"), _row("Total", "৳12,000"), _row("Due in", "15 days")]),
            _step("Payment", "Record the payment and the customer's dues are updated.", "rows",
                  title="Payment", rows=[_row("Payment received", "৳12,000", ok=True), _row("Dues: Rahim Traders", "৳0", (100, 0))]),
            _step("Books", "Sales, cash and profit are up to date in your reports.", "kpi",
                  title="This month", kpis=[("Sales", "৳4.2 lakh"), ("Cash", "৳1.6 lakh"), ("Profit", "৳0.9 lakh")], bars=[35, 48, 42, 60, 55, 72, 90], ahead=0),
        ],
    },
    "crm": {
        "title": "How the CRM works: one lead, from first contact to won",
        "steps": [
            _step("New lead", "A lead arrives from a form, a list or the Sales AI Agent, with an owner.", "board", **_deal(0, "Owner: Nadia")),
            _step("Contact", "Calls, messages, tasks and notes stay on the lead, so anyone can continue.", "board", **_deal(1, "Call done, sample requested")),
            _step("Quote", "Send a quotation and follow the deal through your pipeline.", "board", **_deal(2, "Quotation sent")),
            _step("Won", "Mark it won. The customer is ready for orders and invoices in the ERP.", "board", **_deal(3, "Customer ready in the ERP")),
        ],
    },
    "sales": {
        "title": "How the Sales AI Agent works: five agents, one team",
        "steps": [
            _step("Find", "The Sales Agent finds businesses that fit and scores each one with its reasons.", "rows",
                  title="Sales Agent", rows=[_row("Dhaka Mart", "92", (0, 92)), _row("City Bazar", "84", (0, 84)), _row("Star Shop", "61", (0, 61))]),
            _step("Answer", "The Conversations Agent answers customers from your own information.", "chat",
                  title="Conversations Agent", ask="Do you deliver to Sylhet?", reply="Yes, in 2 to 3 days. Shall I take your order?"),
            _step("Post", "The Content and Media Agent makes the picture and the text, with your logo.", "post",
                  title="Content and Media Agent", head="New arrivals this week", stamp="Approved"),
            _step("Support", "The Commerce Agent tells customers where their order is.", "rows",
                  title="Commerce Agent", rows=[_row("Order packed", ok=True), _row("Given to courier", ok=True), _row("On the way", "Arrives tomorrow", ok=True)]),
            _step("Campaign", "The Campaign Agent sends the offer you approved and tracks the replies.", "kpi",
                  title="Campaign Agent", kpis=[("Sent", "1,200"), ("Opened", "540"), ("Replied", "48")], bars=[20, 45, 70, 90, 65, 50, 38], ahead=0),
        ],
    },
    "aura": {
        "title": "How Aura AI works: ask, check, approve",
        "steps": [
            _step("Ask", "Ask in your own words, by typing or by voice.", "chat",
                  title="Ask Aura AI", ask="What did we sell this month?", reply="৳4.2 lakh from 38 invoices. Shall I show it by customer?"),
            _step("See", "The answer comes from your own records, as figures and charts.", "kpi",
                  title="Sales this month", kpis=[("Sales", "৳4.2 lakh"), ("Invoices", "38"), ("Dues", "৳0.7 lakh")], bars=[40, 52, 47, 66, 58, 74, 88], ahead=0),
            _step("Approve", "It prepares the document. Nothing is saved until you press Approve.", "approve",
                  title="Sales Invoice", rows=[_row("Customer", "Rahim Traders"), _row("Blue Pen × 5", "৳300")], done="Saved as draft"),
            _step("Forecast", "See what is likely next, with how far off past forecasts were.", "kpi",
                  title="Sales forecast", kpis=[("Next month", "৳4.6 lakh"), ("Past error", "8%")], bars=[45, 50, 58, 62, 70, 76, 82], ahead=2),
            _step("Email", "Get the same answer by email every day, week or month.", "rows",
                  title="Reports by email", rows=[_row("Sales by customer", "Every Monday", ok=True), _row("Dues over 60 days", "Every month", ok=True)]),
        ],
    },
    "agent": {
        "title": "How a custom AI agent works in your business",
        "steps": [
            _step("Trigger", "Something happens: an email, a message, a form or a set time.", "rows",
                  title="New email", rows=[_row("Supplier bill, PDF attached", "10:02", ok=True)]),
            _step("Read", "The agent reads it and matches it to your records.", "doc",
                  title="Supplier bill", stamp="Matched", rows=[_row("Supplier", "Karim Paper"), _row("Paper × 40", "৳18,000")]),
            _step("Approve", "A person on your team checks the result and approves it.", "approve",
                  title="Purchase Invoice", rows=[_row("Supplier", "Karim Paper"), _row("Total", "৳18,000")], done="Approved"),
            _step("Update", "Your ERP and CRM are updated and the right people are told.", "rows",
                  title="Done", rows=[_row("Purchase Invoice saved", ok=True), _row("Supplier dues updated", ok=True), _row("Accounts team told", ok=True)]),
        ],
    },
}

# Which story each page tells.
MODULE_MOTION = {"reckonerp": "erp", "accounts": "erp", "distribution": "erp", "crm": "crm", "sales_agent": "sales"}
FEATURE_MOTION = {"aura-ai-assistant": "aura", "ai-assisted-selling": "sales", "ai-agent-development": "agent", "modular-erp": "erp"}


def for_module(key: str) -> dict | None:
    return MOTIONS.get(MODULE_MOTION.get(key, ""))


def for_feature(slug: str) -> dict | None:
    return MOTIONS.get(FEATURE_MOTION.get(slug, ""))

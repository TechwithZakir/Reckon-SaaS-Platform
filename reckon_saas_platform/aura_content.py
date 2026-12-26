"""What the website says about Aura AI, in one place: the landing page, pricing, plan tables and its feature page."""

from __future__ import annotations

# One card per job. Every line is something the released app does; its limits are in the questions of the feature page.
AURA_CARDS = (
    {
        "icon": "search",
        "title": "Ask and get the figures",
        "text": "Ask about sales, dues, profit, stock, staff or leads. The answer comes from your own records as figures, charts and tables.",
    },
    {
        "icon": "user-check",
        "title": "Prepares the work, you approve",
        "text": "Say \"make a sales invoice for Rahim Traders\". Aura AI fills in the values and nothing is saved until you press Approve.",
    },
    {
        "icon": "form",
        "title": "Reads your files",
        "text": "Attach a photo, PDF, Excel or Word file. It reads the rows, checks the totals and warns you if a bill may already be entered.",
    },
    {
        "icon": "wave",
        "title": "Forecasts and advice",
        "text": "See coming sales and cash, unusual entries and what to reorder. Each forecast shows how far off it was in past months.",
    },
    {
        "icon": "mail",
        "title": "Reports by email",
        "text": "Save a question once. The answer goes to you and your colleagues every day, week or month.",
    },
    {
        "icon": "lock",
        "title": "Stays inside your permissions",
        "text": "It shows only what your own login may open, in your own company. It cannot delete records or make payments.",
    },
)

AURA_POINTS = (
    "Ask in English or Bangla, by typing or by voice",
    "Watch the answer as it is written, stop it, listen to it or save it as a PDF",
    "Your chats are saved, so you can search them and carry on later",
    "Guides you through setup and daily work, one step at a time",
)

BOOKS = ("accounts", "distribution", "reckonerp")  # modules that keep sales, purchases and stock
FILL_ROW = "Fill with AI on sales and purchase forms"


def plan_rows(module_key: str, plan: dict) -> list[dict]:
    """Aura AI lines of a plan table, only those that are true for the module and the plan."""

    def row(feature: str, value: str = "") -> dict:
        return {"feature": feature, "included": True, "value": value}

    rows = [row("Aura AI: figures, charts and tables from your own records")]
    if module_key != "hrms":  # nothing in HR can be created from an approval card
        rows.append(row("Aura AI: prepares records, saved only when you approve"))
    rows.append(row("Aura AI: ask about a photo, PDF, Excel or Word file"))
    if module_key in BOOKS:
        rows.append(row("Aura AI: sales and cash forecasts, reorder advice"))
    rows.append(row("Aura AI: reports by email, daily, weekly or monthly"))
    if module_key in BOOKS and plan.get("ai_fill") is not None:
        limit = int(plan.get("ai_fill_limit") or 0)
        rows.append({**row(FILL_ROW, f"{limit} a day per person" if limit else ""), "included": bool(plan["ai_fill"])})
    return rows

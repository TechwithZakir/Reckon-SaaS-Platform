"""What is sold by card, as the pricing pages, terms and payment policy state it.

Every dollar plan is a software subscription paid by card through Paddle. Paddle does not sell human services, so
training packages go with Taka plans only (services.amount_in) and custom work is quoted and invoiced separately.
"""

from __future__ import annotations

NOTE = (
    "Plans priced in US dollars are software subscriptions, paid by card through Paddle. "
    "Implementation, training and custom development are optional: we quote and invoice them separately, and they are not sold by card."
)
SERVICES_NOTE = "These services are optional: your plan works without them. We quote and invoice them separately, and they are not sold by card."

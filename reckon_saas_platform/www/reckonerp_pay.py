from reckon_saas_platform import marketing


def get_context(context):
    """Where Paddle's payment links open. Paddle.js reads ``?_ptxn=`` itself, so no login and no lookup here."""
    context.no_cache = 1
    page = marketing.make_page(
        marketing.site_base(),
        path="/reckonerp-pay",
        title="Pay by card | ReckonERP",
        description="Pay a ReckonERP subscription by card or wallet through Paddle.",
        h1="Pay by card",
        trail=[("Home", marketing.HOME), ("Pay by card", "/reckonerp-pay")],
        noindex=True,
    )
    marketing.apply_context(context, page, marketing.get_modules())

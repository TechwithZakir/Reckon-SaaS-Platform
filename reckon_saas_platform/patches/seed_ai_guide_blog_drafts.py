from __future__ import annotations


def execute() -> None:
    """Load the five AI copilot and automation posts as drafts, once, for review in SEO Agent Studio.

    Nothing goes live here. A vendor user reads each draft and publishes it. A draft that is deleted
    stays deleted: a patch runs only once per site.
    """
    from reckon_saas_platform.blog_ai_guides import seed_ai_guides

    seed_ai_guides()

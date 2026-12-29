from __future__ import annotations


def execute() -> None:
    """Load the Sales AI Agent posts and the Aura AI module posts as drafts, once, for review in SEO Agent Studio.

    Nothing goes live here. A vendor user reads each draft and publishes it. A draft that is deleted
    stays deleted: a patch runs only once per site.
    """
    from reckon_saas_platform.blog_aura_module_guides import seed_aura_module_guides
    from reckon_saas_platform.blog_sales_agent_guides import seed_sales_agent_guides

    seed_sales_agent_guides()
    seed_aura_module_guides()

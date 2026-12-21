"""The catalog's categories: what a vendor's product is for. The site groups integrations by them."""

CATEGORIES = ("accounting", "analytics", "ats", "banking", "cms", "communication", "crm", "design", "dev-tools",
              "e-commerce", "erp", "gaming", "healthcare", "hr", "iam", "invoicing", "knowledge-base", "legal",
              "marketing", "payment", "productivity", "search", "social", "sports", "storage", "support", "surveys",
              "ticketing", "video")


def catalog_categories(raw: list) -> list[str]:
    """Nango's category slugs kept in the catalog, first-seen order, without duplicates or tags like 'popular'."""
    return [c for c in dict.fromkeys(str(x) for x in raw) if c in CATEGORIES]


def with_categories(version: dict, categories: list[str]) -> dict:
    """The version mapping with x-categories set just before x-maturity (or at the end), other keys in order."""
    out = {k: v for k, v in version.items() if k != "x-categories"}
    if not categories:
        return out
    keys = list(out)
    at = keys.index("x-maturity") if "x-maturity" in keys else len(keys)
    items = list(out.items())
    return dict(items[:at] + [("x-categories", list(categories))] + items[at:])

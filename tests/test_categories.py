from importers.nango.categories import catalog_categories, with_categories


def test_categories_drop_tags_and_duplicates():
    assert catalog_categories(["popular", "crm", "marketing", "crm", "mcp", "unknown"]) == ["crm", "marketing"]


def test_categories_sit_before_maturity():
    version = {"config-schema": {}, "docs": "https://x", "x-maturity": "alpha"}
    assert list(with_categories(version, ["crm"])) == ["config-schema", "docs", "x-categories", "x-maturity"]


def test_no_categories_removes_the_key():
    assert "x-categories" not in with_categories({"x-categories": ["crm"], "docs": "d"}, [])

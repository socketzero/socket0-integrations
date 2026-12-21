"""The prefix rule between a provider and its vendor (socket0-api adr/0022), which the catalog sync refuses to break."""


def vendor_problems(manifest: dict) -> list[str]:
    """A problem when provider.name neither equals vendor.name nor starts with vendor.name and a hyphen."""
    vendor = (manifest.get("vendor") or {}).get("name")
    name = (manifest.get("provider") or {}).get("name")
    if not isinstance(vendor, str) or not isinstance(name, str):
        return []
    if name == vendor or name.startswith(f"{vendor}-"):
        return []
    return [f"provider.name '{name}' does not start with vendor.name '{vendor}'; the catalog sync refuses it (adr/0022)"]

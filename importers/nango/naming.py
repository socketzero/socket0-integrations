"""Slugs for providers, vendors and config fields, in the forms the manifest schema accepts."""

import re

from publicsuffixlist import PublicSuffixList

SUFFIXES = PublicSuffixList()
# Provider names whose words a shared prefix would split wrongly: "one-drive" and "one-note" are not vendor "one".
WHOLE_NAME_VENDORS = {"one-drive", "one-note"}
VENDOR_OVERRIDES = {"googleapis": "google", "googleusercontent": "google", "amazonaws": "amazon", "office": "microsoft",
                    "office365": "microsoft", "live": "microsoft", "azure": "microsoft", "windows": "microsoft"}


def slug(text: str) -> str:
    """Lower-case words joined by single hyphens, at most 64 characters."""
    words = re.sub(r"[^a-z0-9]+", "-", re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", text).lower()).strip("-")
    return words[:64].rstrip("-")


def field_name(name: str) -> str:
    """A config-schema property name from a Nango field such as 'api_domain' or 'apiKey'."""
    return slug(name) or "value"


def vendor_name(host: str, provider: str) -> str:
    """The vendor slug: the owner label of the registrable domain, or the provider's first word."""
    for label in reversed(host.split(".")):
        if label in VENDOR_OVERRIDES:
            return VENDOR_OVERRIDES[label]
    registrable = SUFFIXES.privatesuffix(host) if host else None
    if registrable:
        owner = registrable.split(".")[0]
        return VENDOR_OVERRIDES.get(owner, slug(owner))
    return provider.split("-")[0]


def prefixed_vendors(vendor: str, names: list[str]) -> dict[str, str]:
    """Each provider name's vendor under the catalog's prefix rule (socket0-api adr/0022).

    A provider name must equal its vendor name or start with it and a hyphen. A name that already does keeps the
    domain vendor. The others are grouped by their first word, and each group takes its longest common
    hyphen-separated prefix as the vendor: "brex" and "brex-api-key" become vendor "brex", "ashby" alone becomes
    "ashby". Names in WHOLE_NAME_VENDORS are their own vendor.
    """
    out: dict[str, str] = {}
    groups: dict[str, list[str]] = {}
    for name in names:
        if name == vendor or name.startswith(f"{vendor}-"):
            out[name] = vendor
        elif name in WHOLE_NAME_VENDORS:
            out[name] = name
        else:
            groups.setdefault(name.split("-")[0], []).append(name)
    for members in groups.values():
        words = [member.split("-") for member in members]
        common: list[str] = []
        for column in zip(*words):
            if len(set(column)) != 1:
                break
            common.append(column[0])
        for member in members:
            out[member] = "-".join(common)
    return out

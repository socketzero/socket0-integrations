"""Slugs for providers, vendors and config fields, in the forms the manifest schema accepts."""

import re

from publicsuffixlist import PublicSuffixList

SUFFIXES = PublicSuffixList()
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

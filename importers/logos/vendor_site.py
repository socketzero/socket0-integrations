"""The vendor's website for a manifest: the registrable domain of its fixed API address."""

import re
from urllib.parse import urlsplit

from publicsuffixlist import PublicSuffixList

PSL = PublicSuffixList(only_icann=False)


def registrable_host(host: str) -> str | None:
    """'api.abuseipdb.com' -> 'abuseipdb.com'; None for a host with no registrable part."""
    return PSL.privatesuffix(host.lower().strip("."))


def fixed_part(pattern: str) -> str:
    """The fixed labels after the tenant's label in a base-url pattern: '^https://[a-z0-9-]+\\.bird\\.com$' -> 'bird.com'."""
    m = re.search(r"\]\+\\\.(.+?)(?:/.*)?\$?$", pattern)
    return m.group(1).replace("\\.", ".").rstrip("$") if m else ""


def vendor_site(manifest: dict) -> str | None:
    """https://<registrable domain>/ of the base-url (its const, else the fixed part of its pattern)."""
    base = (((manifest.get("version") or {}).get("config-schema") or {}).get("properties") or {}).get("base-url") or {}
    address = base.get("const") or fixed_part(base.get("pattern") or "")
    if not address and isinstance(base.get("enum"), list) and base["enum"]:
        address = base["enum"][0]
    host = urlsplit(address).hostname if "://" in address else address
    domain = registrable_host(host) if host else None
    return f"https://{domain}/" if domain else None

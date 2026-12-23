"""Checks where a manifest lets a sealed secret go: the base address is fixed, https, and has no credentials in it."""

from urllib.parse import urlsplit

from manifest_tools.customer_host import customer_host_problems
from manifest_tools.host_pattern import pattern_problems


def host_problems(manifest: dict) -> list[str]:
    """Returns the problems of version.config-schema.properties.base-url."""
    properties = ((manifest.get("version") or {}).get("config-schema") or {}).get("properties") or {}
    base = properties.get("base-url")
    if not isinstance(base, dict):
        return ["version.config-schema.properties.base-url: missing; every provider fixes its base address"]
    if "x-host" in base:
        return customer_host_problems(manifest, base)
    kinds = [kind for kind in ("const", "enum", "pattern") if kind in base]
    if len(kinds) > 1:
        return [f"version.config-schema.properties.base-url: use one of 'const', 'enum' or 'pattern', not {kinds}"]
    if kinds == ["pattern"]:
        return pattern_problems(str(base["pattern"]))
    addresses = [base["const"]] if "const" in base else list(base.get("enum") or [])
    if not addresses:
        return ["version.config-schema.properties.base-url: needs 'const' (one address), 'enum' (a closed set) "
                "or 'pattern' (a fixed domain with a tenant subdomain)"]
    problems = []
    for address in addresses:
        parts = urlsplit(str(address))
        if parts.scheme != "https" or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
            problems.append(f"version.config-schema.properties.base-url: '{address}' must be a plain https address")
    return problems

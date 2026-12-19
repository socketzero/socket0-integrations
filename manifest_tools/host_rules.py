"""Checks where a manifest lets a sealed secret go: the base address is fixed, https, and has no credentials in it."""

from urllib.parse import urlsplit


def host_problems(manifest: dict) -> list[str]:
    """Returns the problems of version.config-schema.properties.base-url."""
    properties = ((manifest.get("version") or {}).get("config-schema") or {}).get("properties") or {}
    base = properties.get("base-url")
    if not isinstance(base, dict):
        return ["version.config-schema.properties.base-url: missing; every provider fixes its base address"]
    addresses = [base["const"]] if "const" in base else list(base.get("enum") or [])
    if not addresses:
        return ["version.config-schema.properties.base-url: needs 'const' (one address) or 'enum' (a closed set)"]
    problems = []
    for address in addresses:
        parts = urlsplit(str(address))
        if parts.scheme != "https" or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
            problems.append(f"version.config-schema.properties.base-url: '{address}' must be a plain https address")
    return problems

"""Turns Nango's proxy headers and query parameters into Socket0 'set' filters that carry the credential."""

from importers.nango.templates import translate
from importers.nango.unsupported import Unsupported


def auth_filters(proxy: dict, auth_mode: str) -> tuple[list[dict], set[str], set[str]]:
    """Returns the filters, the tenant fields and the secret fields they read.

    Static headers (accept, content-type) are left to the caller. An OAuth provider with no header of its
    own gets the standard bearer header.
    """
    filters: list[dict] = []
    tenant: set[str] = set()
    secret: set[str] = set()
    for place, entries in (("header", proxy.get("headers") or {}), ("query", proxy.get("query") or {})):
        for name, value in entries.items():
            if "${" not in str(value):
                continue
            text, used_tenant, used_secret = translate(str(value))
            tenant |= used_tenant
            secret |= used_secret
            filters.append({"type": "set", "in": place, "name": name.lower() if place == "header" else name, "value": text})
    if auth_mode in ("OAUTH2", "OAUTH2_CC", "MCP_OAUTH2") and "access-token" not in secret:
        filters.insert(0, {"type": "set", "in": "header", "name": "authorization", "value": "Bearer ${ref.access-token}"})
        secret.add("access-token")
    if auth_mode == "API_KEY" and not secret:
        raise Unsupported("key-placement-unknown")
    return filters, tenant, secret

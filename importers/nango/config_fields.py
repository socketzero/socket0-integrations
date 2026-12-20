"""Builds the config-schema properties of a manifest: base-url, the sealed secrets and the tenant fields."""

from importers.nango.base_address import BaseAddress
from importers.nango.prose import wrapped


def base_url_field(base: BaseAddress, name: str) -> dict:
    """The base-url property: fixed by the catalog (const) or typed by the tenant within a pattern."""
    if base.const:
        return {"type": "string", "title": "API base URL",
                "description": "The single address the relay may call for this provider. Fixed by the catalog, not by the tenant.",
                "const": base.const, "x-scope": "edge", "x-sealed": False, "x-source": "derived"}
    return {"type": "string", "title": "API base URL",
            "description": wrapped(f"The address of your own {name} account, for example `{base.example}`. Only that domain is accepted."),
            "pattern": base.pattern, "x-scope": "edge", "x-sealed": False, "x-source": "user", "x-order": 0}


def secret_field(title: str, description: str, order: int) -> dict:
    """A credential the tenant types once; sealed and sent only by the edge."""
    return {"type": "string", "title": title[:60], "description": description, "x-sealed": True, "x-scope": "edge",
            "x-source": "user", "x-order": order}


HOST_LABEL = "^[a-z0-9-]{1,63}$"
SAFE_VALUE = "^[A-Za-z0-9._~-]+$"


def tenant_field(title: str, description: str, order: int, in_host: bool) -> dict:
    """A plain account setting, such as a subdomain or region, that the edge puts into an address or header.

    Its pattern pins it: one DNS label in a host, URL-safe characters elsewhere, so it cannot move an address.
    """
    return {"type": "string", "title": title[:60], "description": description, "pattern": HOST_LABEL if in_host else SAFE_VALUE,
            "x-sealed": False, "x-scope": "edge", "x-source": "user", "x-order": order}


def oauth_fields(refresh: bool) -> dict:
    """The fields the authorization flow writes: access token, optional refresh token and the expiry."""
    fields = {"access-token": {"type": "string", "title": "Access token",
                               "description": "Written by the authorization flow, never typed. The relay presents it on every call.",
                               "x-sealed": True, "x-scope": "edge", "x-source": "oauth"}}
    if refresh:
        fields["refresh-token"] = {"type": "string", "title": "Refresh token",
                                   "description": "Broker scope: never compiled into a bundle. Used only to renew the access token.",
                                   "x-sealed": True, "x-scope": "broker", "x-source": "oauth"}
    fields["expires-at"] = {"type": "integer", "title": "Access token expiry",
                            "description": "UNIX seconds. Not secret: the relay reads it to decide when to renew.",
                            "x-sealed": False, "x-scope": "edge", "x-source": "oauth"}
    return fields

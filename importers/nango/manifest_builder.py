"""Assembles one Socket0 manifest from one resolved Nango provider entry."""

import re
from pathlib import Path

from publicsuffixlist import PublicSuffixList

from importers.nango.auth_filters import auth_filters
from importers.nango.base_address import base_address
from importers.nango.config_fields import base_url_field, oauth_fields, secret_field, tenant_field
from importers.nango.docs_link import docs_link
from importers.nango.naming import field_name
from importers.nango.oauth_settings import authorize_params, oauth_address, scope_list
from importers.nango.prose import plain_name, provider_description
from importers.nango.unsupported import Unsupported

SUFFIXES = PublicSuffixList()
SECRET_WORDS = re.compile(r"key|secret|token|password", re.IGNORECASE)
AUTH_TYPES = {"API_KEY": "api-key", "BASIC": "basic", "OAUTH2": "oauth2", "MCP_OAUTH2": "oauth2",
              "OAUTH2_CC": "oauth2-client-credentials"}


def humanized(name: str) -> str:
    return name.replace("-", " ").capitalize()


def build_manifest(key: str, provider_name: str, entry: dict, vendor: dict, docs_dir: Path, categories: tuple = ()) -> dict:
    """Returns the manifest as a dict in the key order of the hand-written manifests.

    vendor is {'name': slug, 'description': text}, worked out once for all providers of that vendor.
    Raises Unsupported when the entry cannot be expressed safely.
    """
    mode = entry.get("auth_mode")
    if mode not in AUTH_TYPES:
        raise Unsupported(f"auth-mode-{str(mode).lower()}")
    is_mcp = mode == "MCP_OAUTH2"
    proxy = entry.get("proxy") or {}
    base = base_address(str(proxy.get("base_url") or ""), str(entry.get("mcp_endpoint") or "") if is_mcp else "")
    name = plain_name(str(entry.get("display_name") or key))
    filters, tenant, secret = auth_filters(proxy, mode)
    version: dict = {}
    if mode in ("OAUTH2", "MCP_OAUTH2", "OAUTH2_CC"):
        domain = SUFFIXES.privatesuffix(base.host) or base.host
        for nango_key, our_key in (("authorization_url", "authorization-url"), ("token_url", "token-url")):
            if entry.get(nango_key) and not (mode == "OAUTH2_CC" and our_key == "authorization-url"):
                version[our_key], used = oauth_address(str(entry[nango_key]), domain)
                if any(SECRET_WORDS.search(field) for field in used):
                    raise Unsupported("secret-in-oauth-address")
                tenant |= used
        if mode == "OAUTH2_CC" and "token-url" not in version:
            raise Unsupported("no-token-url")
        if mode == "OAUTH2" and "authorization-url" not in version:
            raise Unsupported("no-authorization-url")
        if "token-url" in version:
            basic = entry.get("token_request_auth_method") == "basic"
            version["token-auth-method"] = "client_secret_basic" if basic else "client_secret_post"
        if scope_list(entry):
            version["default-scopes"] = scope_list(entry)
        if authorize_params(entry):
            version["authorize-params"] = authorize_params(entry)

    properties = {"base-url": base_url_field(base, name)}
    credentials = entry.get("credentials") or {}
    order = 1
    if mode == "BASIC":
        secret |= {"username", "password"}
    for field in sorted(secret - {"access-token"}, key=lambda f: ["api-key", "username", "password"].index(f)
                        if f in ("api-key", "username", "password") else 9):
        nango = credentials.get({"api-key": "apiKey"}.get(field, field)) or {}
        title = str(nango.get("title") or "").strip() or {"api-key": "API key", "username": "User name"}.get(field, humanized(field))
        description = f"{title} for your {name} account. Sealed and sent only by the edge."
        properties[field] = secret_field(title, description, order)
        if nango.get("hidden") and nango.get("default_value") is not None:
            properties[field].update({"default": str(nango["default_value"]), "x-source": "derived",
                                      "description": f"Not used by {name}; the edge sends the fixed value."})
            properties[field].pop("x-order")
        order += 1
    connection = entry.get("connection_config") or {}
    by_field = {field_name(k): v for k, v in connection.items() if isinstance(v, dict)}
    oauth_addresses = " ".join(str(version.get(k, "")) for k in ("authorization-url", "token-url") if k in version)
    for field in sorted(tenant):
        if field in properties:
            continue
        title = str(by_field.get(field, {}).get("title") or "").strip() or humanized(field)
        if SECRET_WORDS.search(f"{field} {title}"):
            properties[field] = secret_field(title, f"{title} for your {name} account. Sealed and sent only by the edge.", order)
        else:
            in_host = "${ref." + field + "}" in oauth_addresses
            properties[field] = tenant_field(title, f"{title} of your {name} account.", order, in_host)
        order += 1
    if mode in ("OAUTH2", "MCP_OAUTH2", "OAUTH2_CC"):
        properties.update(oauth_fields(refresh=mode != "OAUTH2_CC"))

    required = [f for f, p in properties.items() if p.get("x-source") in ("derived", "user") and "default" not in p]
    config = {"type": "object", "additionalProperties": False, "required": required, "properties": properties}
    manifest_version: dict = {"config-schema": config}
    if is_mcp:
        manifest_version["api-type"] = "mcp"
    if filters:
        manifest_version["filters"] = filters
    manifest_version.update(version)
    manifest_version["docs"] = docs_link(docs_dir, key, str(entry.get("docs") or ""), base.host)
    if categories:
        manifest_version["x-categories"] = list(categories)
    manifest_version["x-maturity"] = "alpha"
    return {
        "vendor": vendor,
        "provider": {"name": provider_name, "auth-type": AUTH_TYPES[mode],
                     "description": provider_description(str(entry.get("display_name") or key), mode, is_mcp, bool(base.pattern))},
        "version": manifest_version,
    }

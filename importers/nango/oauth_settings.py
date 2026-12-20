"""Converts Nango's OAuth addresses, scopes and parameters, refusing any address a tenant could redirect."""

import re

from publicsuffixlist import PublicSuffixList

from importers.nango.templates import translate
from importers.nango.unsupported import Unsupported

SUFFIXES = PublicSuffixList()
FIXED_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?")


def oauth_address(url: str, base_domain: str) -> tuple[str, set[str]]:
    """Returns the address with ${ref.*} fields, and the tenant fields it reads.

    A tenant field may only sit in a subdomain of the provider's own fixed domain, because the token
    address receives the OAuth client secret.
    """
    text, tenant, secret = translate(url)
    if secret or not text.startswith("https://"):
        raise Unsupported("oauth-address-not-fixed")
    host = text[len("https://"):].split("/")[0]
    if "${" in host:
        labels = re.sub(r"\$\{ref\.[a-z0-9-]+\}", "\x00", host).lower().split(".")
        with_ref = [i for i, label in enumerate(labels) if "\x00" in label]
        fixed = labels[max(with_ref) + 1:] if with_ref else []
        if (not with_ref or not fixed
                or not all(FIXED_LABEL.fullmatch(label) for label in fixed)
                or SUFFIXES.privatesuffix(".".join(fixed)) != base_domain):
            raise Unsupported("oauth-host-chosen-at-runtime")
    return text, tenant


def scope_list(provider: dict) -> list[str]:
    """Nango's default_scopes as a list of distinct strings."""
    scopes = provider.get("default_scopes") or []
    if isinstance(scopes, str):
        scopes = re.split(r"[,\s]+", scopes)
    return list(dict.fromkeys(str(s) for s in scopes if str(s).strip()))


def authorize_params(provider: dict) -> dict:
    """Extra authorization parameters with plain values; 'response_type' is standard and left out."""
    params = {}
    for name, value in (provider.get("authorization_params") or {}).items():
        if name == "response_type" or isinstance(value, (dict, list)) or "${" in str(value):
            continue
        params[str(name)] = str(value)
    return params

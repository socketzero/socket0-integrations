"""Checks the ${...} references in OAuth addresses, authorize-params and filters: tenant-typed fields are pinned.

A tenant field without an approved pattern could carry '/', '#' or '@' and move an address that receives
the OAuth client secret, or a header that carries a credential, to another place. Fails closed: any field
not written by the catalog ('derived') or by the authorization flow ('oauth') is treated as tenant-typed.
"""

import re
from urllib.parse import urlsplit

from publicsuffixlist import PublicSuffixList

from manifest_tools.directory_rules import DIRECTORY_UUID, directory_slot

PLACEHOLDER = re.compile(r"\$\{([^}]*)\}")
FIELD_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
HOST_LABEL = "^[a-z0-9-]{1,63}$"
SAFE_VALUE = "^[A-Za-z0-9._~-]+$"
APPROVED = {HOST_LABEL, SAFE_VALUE}
NOT_TENANT = {"derived", "oauth"}
SUFFIXES = PublicSuffixList()


def base_domain(properties: dict) -> str:
    """The registrable domain of base-url: from 'const', or from the fixed labels at the end of 'pattern'."""
    base = properties.get("base-url") or {}
    if "const" in base:
        return SUFFIXES.privatesuffix(urlsplit(str(base["const"])).hostname or "") or ""
    host = str(base.get("pattern") or "").removeprefix("^https://").split("/")[0].rstrip("$")
    return SUFFIXES.privatesuffix(host.replace("\\.", ".").split("]+.")[-1]) or ""


def host_problem(where: str, host: str, domain: str) -> str:
    """The fixed labels after the last reference in a host must form exactly base-url's registrable domain.

    With the field pinned to one dot-free label, a value can only change labels left of that domain:
    https://ca-${ref.env}.example.com is accepted, https://${ref.sub}example.com is not.
    """
    masked = re.sub(r"\$\{ref\.[a-z0-9-]+\}", "\x00", host)
    if "${" in masked:
        return f"version.{where}: a host may only hold references of the form ${{ref.<field>}}"
    labels = masked.lower().split(".")
    with_ref = [i for i, label in enumerate(labels) if "\x00" in label]
    if not with_ref:
        return ""
    if not domain or SUFFIXES.privatesuffix(".".join(labels[max(with_ref) + 1:])) != domain:
        return f"version.{where}: the fixed labels after the reference must be base-url's domain '{domain}'"
    return ""


def places(version: dict) -> list[tuple[str, str, bool]]:
    """(where, text, is_oauth_address) for every string the edge or broker fills in."""
    found = [(key, str(version[key]), True) for key in ("authorization-url", "token-url") if key in version]
    for name, value in (version.get("authorize-params") or {}).items():
        found.append((f"authorize-params.{name}", str(value), True))
    for i, item in enumerate(version.get("filters") or []):
        for key, value in (item.items() if isinstance(item, dict) else []):
            found.append((f"filters[{i}].{key}", str(value), False))
    return found


def reference_problems(manifest: dict) -> list[str]:
    """Returns one problem per malformed or unknown reference, secret in an OAuth address or unpinned tenant field."""
    version = manifest.get("version") or {}
    properties = (version.get("config-schema") or {}).get("properties") or {}
    problems = []
    domain = base_domain(properties)
    for where, text, oauth in places(version):
        host = text[len("https://"):].split("/")[0] if text.startswith("https://") else ""
        if oauth and host_problem(where, host, domain):
            problems.append(host_problem(where, host, domain))
            continue
        for inner in PLACEHOLDER.findall(text) + (["unclosed"] if text.count("${") != len(PLACEHOLDER.findall(text)) else []):
            field = inner[len("ref."):] if inner.startswith("ref.") else ""
            spec = properties.get(field) if FIELD_NAME.fullmatch(field) else None
            if not isinstance(spec, dict):
                problems.append(f"version.{where}: '${{{inner}}}' is not a reference to a config-schema property")
                continue
            if spec.get("x-source") in NOT_TENANT:
                continue
            if oauth and spec.get("x-sealed") is True:
                problems.append(f"version.{where}: a sealed field such as '{field}' never goes into an OAuth address")
                continue
            if spec.get("x-sealed") is True:
                continue
            pattern = str(spec.get("pattern") or "")
            if where == "token-url" and field == directory_slot(version) and pattern == DIRECTORY_UUID:
                continue
            if "${ref." + field + "}" in host and pattern != HOST_LABEL:
                problems.append(f"version.{where}: '{field}' sits in a host, so it needs pattern: {HOST_LABEL}")
            elif oauth and pattern != HOST_LABEL:
                problems.append(f"version.{where}: '{field}' is in an OAuth address, so it needs pattern: {HOST_LABEL}")
            elif pattern not in APPROVED:
                problems.append(f"version.{where}: '{field}' is typed by the tenant and needs pattern {SAFE_VALUE} or {HOST_LABEL}")
    return problems

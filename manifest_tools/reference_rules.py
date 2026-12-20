"""Checks the ${...} references in OAuth addresses, authorize-params and filters: tenant-typed fields are pinned.

A tenant field without an approved pattern could carry '/', '#' or '@' and move an address that receives
the OAuth client secret, or a header that carries a credential, to another place. Fails closed: any field
not written by the catalog ('derived') or by the authorization flow ('oauth') is treated as tenant-typed.
"""

import re

PLACEHOLDER = re.compile(r"\$\{([^}]*)\}")
FIELD_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
HOST_LABEL = "^[a-z0-9-]{1,63}$"
SAFE_VALUE = "^[A-Za-z0-9._~-]+$"
APPROVED = {HOST_LABEL, SAFE_VALUE}
NOT_TENANT = {"derived", "oauth"}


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
    for where, text, oauth in places(version):
        host = text[len("https://"):].split("/")[0] if text.startswith("https://") else ""
        for inner in PLACEHOLDER.findall(text) + (["unclosed"] if text.count("${") != len(PLACEHOLDER.findall(text)) else []):
            field = inner[len("ref."):] if inner.startswith("ref.") else ""
            spec = properties.get(field) if FIELD_NAME.fullmatch(field) else None
            if not isinstance(spec, dict):
                problems.append(f"version.{where}: '${{{inner}}}' is not a reference to a config-schema property")
                continue
            if spec.get("x-source") in NOT_TENANT:
                continue
            if oauth and spec.get("x-sealed"):
                problems.append(f"version.{where}: a sealed field such as '{field}' never goes into an OAuth address")
                continue
            if spec.get("x-sealed"):
                continue
            pattern = str(spec.get("pattern") or "")
            if "${ref." + field + "}" in host and pattern != HOST_LABEL:
                problems.append(f"version.{where}: '{field}' sits in a host, so it needs pattern: {HOST_LABEL}")
            elif oauth and pattern != HOST_LABEL:
                problems.append(f"version.{where}: '{field}' is in an OAuth address, so it needs pattern: {HOST_LABEL}")
            elif pattern not in APPROVED:
                problems.append(f"version.{where}: '{field}' is typed by the tenant and needs pattern {SAFE_VALUE} or {HOST_LABEL}")
    return problems

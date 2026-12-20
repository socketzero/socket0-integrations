"""Checks the ${ref.<field>} references in OAuth addresses and filters: a tenant-typed field must be pinned.

A tenant field without a pattern could carry '/', '#' or '@' and move an address that receives the OAuth
client secret, or a header that carries a credential, to another place.
"""

import re

REFERENCE = re.compile(r"\$\{ref\.([a-z0-9-]+)\}")
HOST_LABEL = "^[a-z0-9-]{1,63}$"
SAFE_VALUE = re.compile(r"\^(\[[A-Za-z0-9._~\\-]+\]|\(\?!\.\*\\\.\\\.\))*\[[A-Za-z0-9._~\\-]+\][+*]\$")


def reference_problems(manifest: dict) -> list[str]:
    """Returns one problem per reference to a missing field, or to a tenant field without a safe pattern."""
    version = manifest.get("version") or {}
    properties = (version.get("config-schema") or {}).get("properties") or {}
    places = [(key, str(version[key])) for key in ("authorization-url", "token-url") if key in version]
    places += [(f"filters[{i}]", str(f.get("value", ""))) for i, f in enumerate(version.get("filters") or []) if isinstance(f, dict)]
    problems = []
    for where, text in places:
        host = text[len("https://"):].split("/")[0] if text.startswith("https://") else ""
        for field in REFERENCE.findall(text):
            spec = properties.get(field)
            if not isinstance(spec, dict):
                problems.append(f"version.{where}: refers to '{field}', which is not in config-schema.properties")
            elif spec.get("x-source") == "user" and not spec.get("x-sealed"):
                pattern = str(spec.get("pattern") or "")
                in_host = "${ref." + field + "}" in host
                if in_host and pattern != HOST_LABEL:
                    problems.append(f"version.{where}: '{field}' sits in a host, so it needs pattern: {HOST_LABEL}")
                elif not in_host and pattern != HOST_LABEL and not SAFE_VALUE.fullmatch(pattern):
                    problems.append(f"version.{where}: '{field}' is typed by the tenant and needs a pattern such as "
                                    "^[A-Za-z0-9._~-]+$")
    return problems

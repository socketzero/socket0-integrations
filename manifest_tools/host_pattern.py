"""Checks a base-url pattern: the tenant may choose host labels, but the registrable domain and path are fixed."""

import re

TENANT_LABEL = "[a-z0-9-]+"
FIXED_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?")
FIXED_SEGMENT = re.compile(r"/(?:[A-Za-z0-9_~-]|\\\.)+")
EXAMPLE = r"^https://[a-z0-9-]+\.example\.com/api$"


def pattern_problems(pattern: str) -> list[str]:
    """Returns why the pattern is not '^https://' + host + optional fixed path + '$'.

    The host is labels joined by an escaped dot. A label is a fixed name or the tenant part '[a-z0-9-]+'.
    The last two labels are always fixed, so a tenant can only pick a subdomain of one known domain.
    """
    where = "version.config-schema.properties.base-url.pattern"
    if not pattern.startswith("^https://") or not pattern.endswith("$"):
        return [f"{where}: must start with '^https://' and end with '$', for example {EXAMPLE}"]
    body = pattern[len("^https://"):-1]
    host, _, path = body.partition("/")
    labels = host.split(r"\.")
    if len(labels) < 2 or any(label != TENANT_LABEL and not FIXED_LABEL.fullmatch(label) for label in labels):
        return [f"{where}: host labels must be fixed names or '{TENANT_LABEL}', joined by '\\.'"]
    if TENANT_LABEL in labels[-2:]:
        return [f"{where}: the last two host labels must be fixed, so the domain cannot be chosen by a tenant"]
    if TENANT_LABEL not in labels:
        return [f"{where}: has no tenant part; use 'const' for a fixed address"]
    if path and not re.fullmatch(f"(?:{FIXED_SEGMENT.pattern})+", "/" + path):
        return [f"{where}: the path must be fixed text; escape each dot as '\\.'"]
    return []

"""Translates Nango's ${...} placeholders into Socket0 ${ref.<field>} references."""

import re

from importers.nango.naming import field_name
from importers.nango.unsupported import Unsupported

PLACEHOLDER = re.compile(r"\$\{([^}]*)\}")
SECRET_NAMES = {"apiKey": "api-key", "accessToken": "access-token", "username": "username", "password": "password"}


def translate(text: str) -> tuple[str, set[str], set[str]]:
    """Returns the text with Socket0 references, the tenant fields it reads and the secret fields it reads.

    Raises Unsupported for conditional text and for placeholders that have no Socket0 equivalent.
    """
    if "||" in text:
        raise Unsupported("conditional-template")
    tenant: set[str] = set()
    secret: set[str] = set()

    def replace(match: re.Match) -> str:
        name = match.group(1).strip()
        if name in SECRET_NAMES:
            secret.add(SECRET_NAMES[name])
            return "${ref." + SECRET_NAMES[name] + "}"
        for prefix in ("connectionConfig.", "credentials."):
            if name.startswith(prefix) and re.fullmatch(r"[A-Za-z0-9_]+", name[len(prefix):]):
                field = field_name(name[len(prefix):])
                (tenant if prefix == "connectionConfig." else secret).add(field)
                return "${ref." + field + "}"
        raise Unsupported("unknown-placeholder")

    return PLACEHOLDER.sub(replace, text), tenant, secret

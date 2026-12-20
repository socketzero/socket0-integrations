"""Tells what an HTTP operation path does beyond its method: GETs that change state, and paths that return credentials.

Shared by the check (a read scope must not hold them) and by the importers (which classify them on the way in).
"""

import re

ACTION_WORDS = {"run", "save", "callback", "connect", "disconnect", "execute", "trigger", "start", "stop", "cancel",
                "send", "revoke", "rotate", "reset", "approve", "reject", "publish", "unpublish", "archive", "restore",
                "delete", "remove", "create", "update", "refresh", "login", "logout", "authorize", "subscribe",
                "unsubscribe", "enable", "disable", "activate", "deactivate", "purge", "invite", "import"}
CREDENTIAL_SEGMENT = re.compile(r"(api[-_]?)?(keys?|tokens?|secrets?|credentials?|passwords?)", re.IGNORECASE)


def fixed_segments(operation_id: str) -> list[str]:
    """The literal path segments of 'GET /a/{id}/b', without the {parameters}."""
    path = operation_id.partition(" ")[2]
    return [s for s in path.split("/") if s and not s.startswith("{")]


def changes_state(operation_id: str) -> bool:
    """True for a GET or HEAD whose path names an action, such as GET /actors/{id}/run-sync or GET /stripe/save."""
    if not operation_id.startswith(("GET ", "HEAD ")):
        return False
    words = {w.lower() for s in fixed_segments(operation_id) for w in re.split(r"[-_.]", s)}
    words |= {w.lower() for s in fixed_segments(operation_id) for w in re.findall(r"[A-Z]?[a-z]+", s)}
    return bool(words & ACTION_WORDS)


def returns_credentials(operation_id: str) -> bool:
    """True when a path segment names keys, tokens, secrets, credentials or passwords."""
    return any(CREDENTIAL_SEGMENT.fullmatch(s) for s in fixed_segments(operation_id))

"""Tells what an HTTP operation path does beyond its method: GETs that change state, and paths that return credentials.

Shared by the check (a read scope must not hold them) and by the importers (which classify them on the way in).
"""

import re

ACTION_WORDS = {"run", "save", "callback", "connect", "disconnect", "execute", "trigger", "start", "stop", "cancel",
                "send", "revoke", "rotate", "reset", "approve", "reject", "publish", "unpublish", "archive", "restore",
                "delete", "remove", "create", "update", "refresh", "login", "logout", "authorize", "subscribe",
                "unsubscribe", "enable", "disable", "activate", "deactivate", "purge", "invite", "import", "resend", "retry",
                "kill", "terminate", "submit", "generate"}
NOUN_ENDINGS = {"ion", "ions", "er", "ers", "or", "ors", "ment", "ments", "ing", "ings", "al", "als", "ance", "ances",
                "ure", "ures", "able", "ables", "ive", "ives", "ity", "ities", "ary", "aries", "ery", "eries", "ed"}
PUSH_INPUT = re.compile(r"(destination|callback|webhook|redirect|notify|notification|target|post)[-_]?(url|uri)", re.IGNORECASE)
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
    return any(names_action(word) for word in words)


def names_action(word: str) -> bool:
    """An action word, or one glued to more text (stopall, resendwebhook); a plain plural (runs, updates) is a list."""
    for action in ACTION_WORDS:
        if word == action:
            return True
        rest = word[len(action):]
        if word.startswith(action) and len(rest) >= 3 and rest not in NOUN_ENDINGS and rest[1:] not in NOUN_ENDINGS:
            return True
    return False


def pushes_data(operation: dict) -> bool:
    """True when the call takes an address the vendor will send data to, such as destination_url or callback_url."""
    properties = ((operation.get("input-schema") or {}).get("properties") or {})
    return any(PUSH_INPUT.fullmatch(str(name)) for name in properties)


def returns_credentials(operation_id: str) -> bool:
    """True when a path segment names keys, tokens, secrets, credentials or passwords."""
    return any(CREDENTIAL_SEGMENT.fullmatch(s) for s in fixed_segments(operation_id))

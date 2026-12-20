"""Tells what an HTTP operation path does beyond its method: GETs that change state, and paths that return credentials.

Shared by the check (a read scope must not hold them) and by the importers (which classify them on the way in).
"""

import re

ACTION_WORDS = {"run", "save", "callback", "connect", "disconnect", "execute", "trigger", "start", "stop", "cancel",
                "send", "revoke", "rotate", "reset", "approve", "reject", "publish", "unpublish", "archive", "restore",
                "delete", "remove", "create", "update", "refresh", "login", "logout", "authorize", "subscribe",
                "unsubscribe", "enable", "disable", "activate", "deactivate", "purge", "invite", "import", "resend", "retry",
                "kill", "terminate", "submit", "generate", "invalidate", "authenticate", "deauthenticate", "expire"}
NOUN_ENDINGS = {"s", "es", "d", "ed", "ing", "ings", "er", "ers", "or", "ors", "ion", "ions", "ment", "ments"}
PUSH_INPUT = re.compile(r"(destination|callback|webhook|redirect|notify|notification|target|post)[-_]?(url|uri)", re.IGNORECASE)
CREDENTIAL_SEGMENT = re.compile(r"(.*[-_.])?(api[-_]?)?(keys?|tokens?|secrets?|credentials?|passwords?)|"
                                r".*(apikeys?|apitokens?|accesstokens?|clientsecrets?)", re.IGNORECASE)
ACCESS_WORDS = {"iam", "acl", "acls", "permission", "permissions", "rolebinding", "rolebindings", "iampolicy",
                "setiampolicy", "getiampolicy", "testiampermissions"}


def fixed_segments(operation_id: str) -> list[str]:
    """The literal path segments of 'GET /a/{id}/b', without the {parameters}."""
    path = operation_id.partition(" ")[2]
    parts = [re.sub(r"\{[^}]*\}", "", s).strip(":-_.") for s in path.split("/")]
    return [s for s in parts if s]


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
        if word.startswith(action) and len(rest) >= 3 and rest not in NOUN_ENDINGS:
            return True
    return False


def pushes_data(operation: dict) -> bool:
    """True when the call takes an address the vendor will send data to, such as destination_url or callback_url."""
    properties = ((operation.get("input-schema") or {}).get("properties") or {})
    return any(PUSH_INPUT.fullmatch(str(name)) for name in properties)


SECRET_BEARING = {"integrations", "integration", "idps", "idp", "identity-providers", "identityproviders",
                  "webhooks", "webhook", "oauth-clients", "oauth-apps", "oauthclients", "oauthapps",
                  "env", "envs", "env-vars", "envvars", "environment-variables", "variables", "pgsodium", "vault", "vaults",
                  "zak", "magic-auth", "magic_auth", "magicauth", "magic-links", "magic_links", "magic-link", "otp", "otps",
                  "email-verification", "email_verification", "email-verifications", "email_verifications",
                  "invitations", "invitation", "invites", "invite", "start-url", "start_url"}


def returns_credentials(operation_id: str) -> bool:
    """True when a path segment names keys, tokens, secrets or passwords, or a resource whose body usually carries
    one (integration keys, identity-provider client secrets, webhook signing secrets, OAuth client secrets)."""
    segments = fixed_segments(operation_id)
    lowered = [s.lower() for s in segments]
    auth_config = any(a == "config" and b in ("auth", "sso", "saml", "oauth") for a, b in zip(lowered, lowered[1:]))
    return auth_config or any(CREDENTIAL_SEGMENT.fullmatch(s) or s.lower() in SECRET_BEARING for s in segments)


def controls_access(operation_id: str) -> bool:
    """True for calls that read or change who may do what: IAM policies, ACLs, permissions, role bindings."""
    words = set()
    for segment in fixed_segments(operation_id):
        for part in re.split(r"[-_.:]", segment):
            words.add(part.lower())
            words |= {w.lower() for w in re.findall(r"[A-Z]?[a-z]+", part)}
        words.add(re.sub(r"[-_.:]", "", segment).lower().split(":")[-1])
    return bool(words & ACCESS_WORDS) or any(w.endswith(("iampolicy", "iampermissions")) for w in words)

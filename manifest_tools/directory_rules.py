"""Checks a templated token-url (adr/0056) as the provider sync of socket0-api does, and the Entra rules.

The sync refuses a token-url that holds '${' unless the grant is oauth2-client-credentials and the URL has
the one shape https://<literal host>/<literal segments>/${ref.<slot>}/<literal segments> (token_url_template).
Such a URL names its token-auth-method, and its slot is a required, unsealed, edge-scoped, user-typed string
with exactly the lowercase UUID pattern. So a value cannot add a segment, make a dot segment or move the host
that receives the client secret. A slot that names a platform key (tenant-id, provider, tunnel-id) is refused:
the platform writes that value, not the tenant.

A repo-only manifest (version.x-connectable: false) is never imported, so the sync never sees its token-url,
and none of these rules apply to it.
"""

from manifest_tools.entra_rules import entra_problems
from manifest_tools.token_url_template import (
    TOKEN_URL_SLOT_PATTERN,
    WHY,
    is_templated,
    parse_token_url_template,
)

DIRECTORY_UUID = TOKEN_URL_SLOT_PATTERN
CLIENT_CREDENTIALS = "oauth2-client-credentials"
WHERE = "version.token-url"
CONFIG = "version.config-schema"
SLOT_CONTRACT = {"type": "string", "x-source": "user", "x-sealed": False, "x-scope": "edge",
                 "pattern": TOKEN_URL_SLOT_PATTERN}


def directory_slot(version: dict) -> str:
    """The name of the slot of a templated token-url that the sync accepts, or '' if there is none."""
    url = version.get("token-url")
    if not isinstance(url, str) or not is_templated(url):
        return ""
    template, _ = parse_token_url_template(url)
    return template.slot if template else ""


def same(value: object, wanted: object) -> bool:
    """Equal and of the same type: 0 is not False and 1 is not True, as in a JavaScript '===' compare."""
    return type(value) is type(wanted) and value == wanted


def slot_problems(schema: dict, slot: str) -> list[str]:
    """The D2 contract of the slot property: required, unsealed, edge-scoped, user-typed, the exact UUID pattern."""
    properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
    spec = properties.get(slot)
    if not isinstance(spec, dict):
        return [f"{WHERE}: '${{ref.{slot}}}' is not a reference to a config-schema property"]
    problems = []
    for key, value in SLOT_CONTRACT.items():
        if not same(spec.get(key), value):
            problems.append(f"{CONFIG}.properties.{slot}.{key}: a directory segment needs {key}: {value}")
    for key in ("default", "const", "enum"):
        if key in spec:
            problems.append(f"{CONFIG}.properties.{slot}.{key}: a directory segment must not have {key}")
    required = schema.get("required") if isinstance(schema.get("required"), list) else []
    if slot not in required:
        problems.append(f"{CONFIG}.required: a directory segment '{slot}' must be required")
    return problems


def template_problems(version: dict, url: str) -> list[str]:
    """The sync's refusals of a client-credentials token-url that holds '${'."""
    template, fault = parse_token_url_template(url)
    problems = []
    if template is None:
        problems.append(f"{WHERE}: not the one templated shape of adr/0056 D1 ({fault}: {WHY[fault]}); "
                        f"the sync refuses it")
    if "token-auth-method" not in version or version.get("token-auth-method") is None:
        problems.append("version.token-auth-method: a templated token-url declares its token-auth-method "
                        "(adr/0056 D5)")
    if template is not None:
        schema = version.get("config-schema")
        problems += slot_problems(schema if isinstance(schema, dict) else {}, template.slot)
    return problems


def directory_problems(manifest: dict) -> list[str]:
    """Returns the adr/0056 problems of token-url, its directory slot and the Entra scope."""
    version = manifest.get("version") or {}
    url = version.get("token-url")
    if not isinstance(url, str) or version.get("x-connectable") is False:
        return []
    auth_type = (manifest.get("provider") or {}).get("auth-type")
    templated = is_templated(url)
    problems = []
    if templated:
        if auth_type != CLIENT_CREDENTIALS:
            problems.append(f"{WHERE}: only {CLIENT_CREDENTIALS} may template its token url (adr/0056 D1); "
                            f"the sync refuses '${{' in the token-url of auth-type {auth_type}")
        else:
            problems += template_problems(version, url)
    if auth_type == CLIENT_CREDENTIALS:
        problems += entra_problems(url, templated, version.get("default-scopes"))
    return problems

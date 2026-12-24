"""Checks a token-url with one directory segment (adr/0056): the Microsoft Entra client-credentials shape.

The one shape is https://<literal host>/<literal segments>/${ref.<slot>}/<literal segments>, and only
oauth2-client-credentials may use it. The slot is a required, unsealed, edge-scoped, user-typed string that
holds a lowercase UUID. So a value cannot add a segment, make a dot segment or move the host that receives
the client secret. A manifest takes this shape when a path reference has the UUID pattern, or when it is
a client-credentials grant on the Entra host. Other path references keep the older one-label rule of
reference_rules. The old form with the platform key ${ref.tenant-id} in the path is not checked here:
the provider sync refuses it, so those manifests are not connectable until they move to this shape.
"""

import re

DIRECTORY_UUID = "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
PLATFORM_KEYS = {"tenant-id", "provider", "tunnel-id"}
OLD_SLOT = "tenant-id"
ENTRA_HOST = "login.microsoftonline.com"
ENTRA_NAMES = {"common", "organizations", "consumers"}
SEGMENT = r"(?!\.{1,2}(?:/|$))[A-Za-z0-9._~-]+"
SHAPE = re.compile(rf"https://[a-z0-9.-]+/(?:{SEGMENT}/)*\$\{{ref\.([a-z0-9]+(?:-[a-z0-9]+)*)\}}(?:/{SEGMENT})*")
WHERE = "version.token-url"
CONFIG = "version.config-schema"


def path_of(url: str) -> tuple[str, str]:
    """(host, path) of an https address; the path starts after the first '/' that follows the host."""
    rest = url[len("https://"):] if url.startswith("https://") else url
    host, _, path = rest.partition("/")
    return host, path


def directory_slot(version: dict) -> str:
    """The name of the slot that fills one path segment of token-url, or '' if the address has none."""
    url = str(version.get("token-url") or "")
    match = SHAPE.fullmatch(url)
    return match.group(1) if match and url.count("${") == 1 else ""


def slot_problems(schema: dict, slot: str) -> list[str]:
    """The D2 contract of the slot property: required, unsealed, edge-scoped, user-typed, the exact UUID pattern."""
    spec = (schema.get("properties") or {}).get(slot)
    if not isinstance(spec, dict):
        return [f"{WHERE}: '${{ref.{slot}}}' is not a reference to a config-schema property"]
    problems = []
    wanted = {"type": "string", "x-source": "user", "x-sealed": False, "x-scope": "edge", "pattern": DIRECTORY_UUID}
    for key, value in wanted.items():
        if spec.get(key) != value:
            problems.append(f"{CONFIG}.properties.{slot}.{key}: a directory segment needs {key}: {value}")
    for key in ("default", "const", "enum"):
        if key in spec:
            problems.append(f"{CONFIG}.properties.{slot}.{key}: a directory segment must not have {key}")
    if slot not in (schema.get("required") or []):
        problems.append(f"{CONFIG}.required: a directory segment '{slot}' must be required")
    return problems


def entra_problems(version: dict, path: str) -> list[str]:
    """An Entra client-credentials grant: exactly one '/.default' scope, and never a shared directory name."""
    problems = []
    scopes = version.get("default-scopes") or []
    if len(scopes) != 1 or not str(scopes[0]).endswith("/.default"):
        problems.append(f"version.default-scopes: an Entra client-credentials grant needs exactly one scope "
                        f"that ends in /.default")
    if path.split("/")[0] in ENTRA_NAMES:
        problems.append(f"{WHERE}: an Entra client-credentials grant needs the customer's directory, "
                        f"not '{path.split('/')[0]}'")
    return problems


def directory_problems(manifest: dict) -> list[str]:
    """Returns the adr/0056 problems of token-url, its directory slot and the Entra scope."""
    version = manifest.get("version") or {}
    url = str(version.get("token-url") or "")
    host, path = path_of(url)
    client_credentials = (manifest.get("provider") or {}).get("auth-type") == "oauth2-client-credentials"
    in_path = re.findall(r"\$\{ref\.([^}]*)\}", path)
    properties = (version.get("config-schema") or {}).get("properties") or {}
    uuid_slot = any(isinstance(properties.get(name), dict) and properties[name].get("pattern") == DIRECTORY_UUID
                    for name in in_path)
    if in_path == [OLD_SLOT] or not (uuid_slot or (client_credentials and host == ENTRA_HOST)):
        return []
    problems = []
    if client_credentials and host == ENTRA_HOST:
        problems += entra_problems(version, path)
    if "${" not in path:
        return problems
    slot = directory_slot(version)
    if not client_credentials:
        problems.append(f"{WHERE}: only oauth2-client-credentials may have a reference in the token path")
    if not slot or "${" in host:
        return problems + [f"{WHERE}: a token path may hold exactly one ${{ref.<field>}} that fills a whole "
                           f"segment, with a literal host and no query (adr/0056)"]
    if slot in PLATFORM_KEYS:
        return problems + [f"{WHERE}: '{slot}' is a platform key; name the directory slot, e.g. directory-id"]
    if "token-auth-method" not in version:
        problems.append("version.token-auth-method: a token-url with a directory segment needs it written out")
    return problems + slot_problems(version.get("config-schema") or {}, slot)

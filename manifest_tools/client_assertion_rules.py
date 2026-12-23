"""Checks a SMART Backend Services manifest: token-auth-method private_key_jwt, a client assertion the tenant signs.

The tenant holds the private key, sealed. The relay cannot sign assertions yet (socket0-api#209), so such a
manifest is repo-only until it can.
"""

METHOD = "private_key_jwt"
CONFIG = "version.config-schema.properties"


def client_assertion_problems(manifest: dict) -> list[str]:
    """Returns the problems of token-auth-method private_key_jwt and of the keys that belong to it."""
    version = manifest.get("version") or {}
    if version.get("token-auth-method") != METHOD:
        if "x-client-assertion-algorithms" in version:
            return [f"version.x-client-assertion-algorithms: only with token-auth-method: {METHOD}"]
        return []
    problems = []
    if version.get("x-connectable") is not False:
        problems.append(f"version.token-auth-method: the relay cannot sign a client assertion yet (socket0-api#209); "
                        f"{METHOD} needs version.x-connectable: false")
    if (manifest.get("provider") or {}).get("auth-type") != "oauth2-client-credentials":
        problems.append(f"provider.auth-type: {METHOD} needs oauth2-client-credentials")
    if "x-client-assertion-algorithms" not in version:
        problems.append(f"version.x-client-assertion-algorithms: {METHOD} names the algorithms the upstream accepts")
    if ("token-url" in version) == ("x-token-url-discovery" in version):
        problems.append(f"version: {METHOD} needs exactly one of token-url or x-token-url-discovery")
    properties = (version.get("config-schema") or {}).get("properties") or {}
    wanted = {"client-id": False, "private-key": True}
    for name, sealed in wanted.items():
        spec = properties.get(name)
        if not isinstance(spec, dict) or spec.get("x-source") != "user" or spec.get("x-sealed") is not sealed:
            problems.append(f"{CONFIG}.{name}: {METHOD} needs it with x-source: user and x-sealed: {str(sealed).lower()}")
    return problems

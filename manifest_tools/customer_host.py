"""Checks a base-url that the customer chooses in full: allowed only on a repo-only manifest (x-connectable: false).

Some upstreams have no shared domain: each hospital runs its own FHIR server on its own host. Such a base-url
carries 'x-host: customer' and the one fixed pattern below. The relay never connects a repo-only manifest, so
no sealed secret can be sent to that host until the relay gets its own rules for it (socket0-api#209).
"""

CUSTOMER_HOST = "customer"
CUSTOMER_HOST_PATTERN = r"^https://[a-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$"
WHERE = "version.config-schema.properties.base-url"


def customer_host_problems(manifest: dict, base: dict) -> list[str]:
    """Returns the problems of a base-url marked 'x-host: customer'."""
    if base.get("x-host") != CUSTOMER_HOST:
        return [f"{WHERE}.x-host: the only value is '{CUSTOMER_HOST}'"]
    problems = []
    if (manifest.get("version") or {}).get("x-connectable") is not False:
        problems.append(f"{WHERE}: a host the customer chooses is allowed only on a repo-only manifest "
                        "(version.x-connectable: false)")
    if "const" in base or "enum" in base:
        problems.append(f"{WHERE}: 'x-host: customer' takes no 'const' or 'enum'")
    if base.get("pattern") != CUSTOMER_HOST_PATTERN:
        problems.append(f"{WHERE}.pattern: with 'x-host: customer' it must be {CUSTOMER_HOST_PATTERN}")
    if base.get("x-source") != "user" or base.get("x-sealed") is not False:
        problems.append(f"{WHERE}: with 'x-host: customer' it must be x-source: user and x-sealed: false")
    return problems

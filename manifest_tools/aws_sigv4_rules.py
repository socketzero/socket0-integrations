"""Checks an aws-sigv4 manifest: the rules the socket0-api sync refuses (socketzero/solution adr/0055 D3, D7, D9).

The edge signs each call with the tenant's static IAM keys. These rules keep the signature for the host and the
region the manifest describes, and keep the secret key out of every place except the signer:

- The base address is a 'const' (a global service, literal region) or an 'enum' of regional hosts the tenant picks,
  with 'region: ${ref.region}'. Never a 'pattern': a tenant label under amazonaws.com can aim a signed call at any
  bucket or API Gateway stage. Each host ends in .amazonaws.com or .api.aws, in the 'aws' partition only.
- Each base address is a strict lowercase https address with no escapes, and its host is exactly
  <endpoint prefix>[.<region>].<suffix>, where the endpoint prefix belongs to the signer's service
  (aws_endpoint_prefixes.py). A label of a namespace that customers own (a bucket, a stage, a load balancer) is refused.
- 'access-key-id' and 'secret-key' each reference their own sealed, edge-scoped, tenant-typed, required field.
- The names the signer owns (core's AWS_SIGV4_OWNED_*) are not written by a 'set' filter or forwarded from the
  caller, and no 'set' filter sends the secret key.
"""

import re
from urllib.parse import urlsplit

from manifest_tools.aws_endpoint_prefixes import endpoint_prefixes, is_customer_namespace

AUTH_TYPE = "aws-sigv4"
WHERE = "version.config-schema.properties"
SERVICE = re.compile(r"[a-z0-9-]+")
MAX_SERVICE_BYTES = 255
REF = re.compile(r"\$\{ref\.([a-z0-9]+(?:-[a-z0-9]+)*)\}")
REGION_REF = "${ref.region}"
REGION_CODE = re.compile(r"[a-z]{2}-[a-z]+-[0-9]{1,2}")
OTHER_PARTITION = re.compile(r"(?:cn|us-gov|us-iso[a-z]*)-")
AWS_HOST_SUFFIXES = (".amazonaws.com", ".api.aws")
# The whole raw address, before any parser sees it: lowercase host labels, an optional plain path, nothing else.
# A backslash, whitespace, a control character, percent-encoding or an uppercase host letter does not match.
STRICT_ADDRESS = re.compile(r"https://(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:amazonaws\.com|api\.aws)"
                            r"(?:/[A-Za-z0-9._~/-]*)?")
KEY_FIELDS = ("access-key-id", "secret-key")
# socket0-core src/aws-sigv4-owned.ts: the names the signer owns. Compared without case.
OWNED_HEADERS = frozenset({"authorization", "x-amz-date", "x-amz-security-token", "x-amz-content-sha256"})
OWNED_QUERY = frozenset(name.lower() for name in (
    "X-Amz-Algorithm", "X-Amz-Credential", "X-Amz-Date", "X-Amz-Expires",
    "X-Amz-SignedHeaders", "X-Amz-Signature", "X-Amz-Security-Token",
))


def is_region_code(value) -> bool:
    """True for a region code of the 'aws' partition, such as eu-west-1; false for cn-, us-gov- and us-iso codes."""
    return isinstance(value, str) and bool(REGION_CODE.fullmatch(value)) and not OTHER_PARTITION.match(value)


def host_problem(where: str, address, service) -> str:
    """Why one base address is not an AWS address the edge may sign for the service; empty when it is."""
    if not isinstance(address, str) or "${" in address:
        return f"{where}: '{address}' must be a literal address, not a template"
    if not STRICT_ADDRESS.fullmatch(address):
        return (f"{where}: '{address}' is not under .amazonaws.com or .api.aws as a plain lowercase https address: "
                "no port, credentials, query, fragment, percent-encoding, backslash or whitespace")
    parts = urlsplit(address)
    host = parts.hostname or ""
    if parts.scheme != "https" or parts.username or parts.password or parts.port or parts.query or parts.fragment:
        return f"{where}: '{address}' must be https, with no port, credentials, query or fragment"
    if not host.endswith(AWS_HOST_SUFFIXES) or host != parts.netloc:
        return f"{where}: '{address}' is not under .amazonaws.com or .api.aws"
    labels = host.split(".")
    if any(OTHER_PARTITION.match(label) for label in labels):
        return f"{where}: '{address}' names a region outside the aws partition (China, GovCloud, ISO)"
    owned = [label for label in labels if is_customer_namespace(label)]
    if owned:
        return (f"{where}: '{address}' is in the '{owned[0]}' namespace, where customers own the names; "
                "the edge does not sign for it")
    prefix, rest = labels[0], labels[1:-2]
    prefixes = endpoint_prefixes(service)
    if prefix not in prefixes:
        return (f"{where}: '{address}' starts with '{prefix}', which is not an endpoint of the signer's service "
                f"'{service}' (expected {', '.join(sorted(prefixes))})")
    if rest and (len(rest) > 1 or not is_region_code(rest[0])):
        return (f"{where}: '{address}' must be <endpoint>.<suffix> or <endpoint>.<region>.<suffix>; "
                "a bucket or other label before the endpoint is refused, so S3 is path-style only")
    return ""


def key_problems(signer: dict, properties: dict, required: list) -> list[str]:
    """The two keys: each exactly one reference, to its own sealed, edge-scoped, tenant-typed, required field."""
    problems = []
    names = []
    for field in KEY_FIELDS:
        match = REF.fullmatch(str(signer.get(field, "")))
        if not match:
            problems.append(f"version.filters: aws-sigv4 {field} must be exactly one ${{ref.<field>}}; "
                            "a literal key in a manifest is a shared credential")
            continue
        name = match.group(1)
        names.append(name)
        spec = properties.get(name)
        if (not isinstance(spec, dict) or spec.get("x-sealed") is not True or spec.get("x-scope") != "edge"
                or spec.get("x-source") != "user" or name not in required):
            problems.append(f"{WHERE}.{name}: aws-sigv4 {field} needs it declared with x-sealed: true, x-scope: edge, "
                            "x-source: user and listed in required")
    if len(names) == 2 and names[0] == names[1]:
        problems.append(f"version.filters: aws-sigv4 access-key-id and secret-key reference one field '{names[0]}'; "
                        "they are two fields")
    return problems


def region_problems(signer: dict, properties: dict, required: list) -> list[str]:
    """The region: a literal code with no region field, or ${ref.region} to a visible, required enum of codes."""
    region = signer.get("region")
    if region != REGION_REF:
        if not is_region_code(region):
            return [f"version.filters: aws-sigv4 region must be a region code of the aws partition or exactly {REGION_REF}"]
        return [f"{WHERE}.region: a literal aws-sigv4 region signs a global service, which has no region field"] \
            if "region" in properties else []
    spec = properties.get("region")
    members = spec.get("enum") if isinstance(spec, dict) else None
    if (not isinstance(spec, dict) or spec.get("type") != "string" or spec.get("x-sealed") is not False
            or spec.get("x-scope", "edge") != "edge" or spec.get("x-source") != "user" or "region" not in required
            or not isinstance(members, list) or not members or not all(map(is_region_code, members))):
        return [f"{WHERE}.region: {REGION_REF} needs a string field with x-sealed: false, x-source: user, listed in "
                "required, with an enum of aws-partition region codes"]
    return []


def base_url_problems(signer: dict, properties: dict, required: list) -> list[str]:
    """The base address: a const of one AWS host for a literal region, or a tenant-picked enum for ${ref.region}."""
    base = properties.get("base-url")
    service = signer.get("service")
    if not isinstance(base, dict):
        return []  # host_rules reports a missing base-url.
    where = f"{WHERE}.base-url"
    problems = []
    if "pattern" in base or "x-host" in base:
        problems.append(f"{where}: an aws-sigv4 base address is a const or an enum, never a pattern or a customer host")
    if "const" in base:
        problems += [p for p in [host_problem(where, base["const"], service)] if p]
        if base.get("x-source") != "derived":
            problems.append(f"{where}: an aws-sigv4 const base address must be x-source: derived")
        if signer.get("region") == REGION_REF:
            problems.append(f"{where}: {REGION_REF} needs an enum of regional hosts, so the tenant picks both")
    if "enum" in base:
        members = base["enum"] if isinstance(base["enum"], list) else []
        problems += [p for p in (host_problem(where, member, service) for member in members) if p]
        if signer.get("region") != REGION_REF:
            problems.append(f"{where}: a literal aws-sigv4 region signs for one address, so the base address is a const")
        if base.get("x-source") != "user" or "base-url" not in required:
            problems.append(f"{where}: an aws-sigv4 enum base address needs x-source: user and must be required, "
                            "so the tenant picks the regional host")
        regions = (properties.get("region") or {}).get("enum") or []
        for member in members:
            labels = (urlsplit(str(member)).hostname or "").split(".")
            if not any(region in labels for region in regions):
                problems.append(f"{where}: '{member}' names none of the region enum's codes as a host label, "
                                "so no region can match it at connection create")
    return problems


def owned_name_problems(version: dict, signer_index: int, secret_field: str) -> list[str]:
    """No 'set' filter writes a name the signer owns or sends the secret key; caller-forward declares none of them."""
    problems = []
    for index, item in enumerate(version.get("filters") or []):
        if index == signer_index or not isinstance(item, dict):
            continue
        if secret_field and any(m == secret_field for m in REF.findall(" ".join(map(str, item.values())))):
            problems.append(f"version.filters[{index}]: references the aws-sigv4 secret key '{secret_field}'; "
                            "only the signer reads it")
        if item.get("type") != "set":
            continue
        name = str(item.get("name", "")).lower()
        owned = OWNED_HEADERS if item.get("in") == "header" else OWNED_QUERY if item.get("in") == "query" else set()
        if name in owned:
            problems.append(f"version.filters[{index}]: writes the {item['in']} '{item['name']}', "
                            "which the aws-sigv4 signer owns (adr/0055 D7)")
    forward = version.get("caller-forward") or {}
    for part, owned in (("headers", OWNED_HEADERS), ("query", OWNED_QUERY)):
        for name in forward.get(part) or []:
            if str(name).lower() in owned:
                problems.append(f"version.caller-forward.{part}: '{name}' is a name the aws-sigv4 signer owns "
                                "(adr/0055 D7)")
    return problems


def aws_sigv4_problems(manifest: dict) -> list[str]:
    """Returns the problems of an aws-sigv4 provider, and of an aws-sigv4 filter on a provider of another auth type."""
    version = manifest.get("version") or {}
    signers = [i for i, item in enumerate(version.get("filters") or []) if isinstance(item, dict)
               and item.get("type") == AUTH_TYPE]
    auth_type = (manifest.get("provider") or {}).get("auth-type")
    if auth_type != AUTH_TYPE:
        return [f"version.filters[{signers[0]}]: an aws-sigv4 filter needs provider.auth-type: aws-sigv4"] if signers else []
    if len(signers) != 1:
        return ["version.filters: an aws-sigv4 provider declares exactly one aws-sigv4 filter"]
    signer = version["filters"][signers[0]]
    schema = version.get("config-schema") or {}
    properties = schema.get("properties") or {}
    required = schema.get("required") or []
    problems = []
    service = signer.get("service")
    if not isinstance(service, str) or not SERVICE.fullmatch(service) or len(service.encode()) > MAX_SERVICE_BYTES:
        problems.append("version.filters: aws-sigv4 service must be a literal that matches ^[a-z0-9-]+$")
    problems += key_problems(signer, properties, required)
    problems += region_problems(signer, properties, required)
    problems += base_url_problems(signer, properties, required)
    secret = REF.fullmatch(str(signer.get("secret-key", "")))
    problems += owned_name_problems(version, signers[0], secret.group(1) if secret else "")
    return problems

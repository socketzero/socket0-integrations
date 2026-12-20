"""Turns Nango's proxy.base_url into a fixed Socket0 base-url: a 'const' address or a tenant 'pattern'."""

import re
from dataclasses import dataclass

from publicsuffixlist import PublicSuffixList

from importers.nango.unsupported import Unsupported

SUFFIXES = PublicSuffixList()
PLACEHOLDER = re.compile(r"\$\{[^}]*\}")
FIXED_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?")
TENANT_LABEL = "[a-z0-9-]+"
TENANT_MARK = "\x00"


@dataclass(frozen=True)
class BaseAddress:
    """Either const (one address) or pattern (tenant subdomain); host is the fixed part, for naming."""

    host: str
    const: str = ""
    pattern: str = ""
    example: str = ""


def base_address(url: str, mcp_path: str = "") -> BaseAddress:
    """Converts the Nango base URL. A placeholder in the path cuts the path there: the host stays fixed."""
    url = (url or "").strip()
    if not url:
        raise Unsupported("no-base-url")
    if "||" in url:
        raise Unsupported("conditional-template")
    if not url.startswith("https://"):
        raise Unsupported("host-chosen-at-runtime" if url.startswith("${") else "not-https")
    host, _, path = url[len("https://"):].partition("/")
    if ":" in PLACEHOLDER.sub("", host) or "@" in host:
        raise Unsupported("port-or-credentials-in-host")
    segments = []
    for segment in (path + ("/" + mcp_path.strip("/") if mcp_path else "")).split("/"):
        if not segment:
            continue
        if "${" in segment or not re.fullmatch(r"[A-Za-z0-9._~-]+", segment):
            break
        segments.append(segment)
    fixed_path = "".join("/" + s for s in segments)
    labels = PLACEHOLDER.sub(TENANT_MARK, host).lower().split(".")
    if not any(TENANT_MARK in label for label in labels):
        if not all(FIXED_LABEL.fullmatch(label) for label in labels) or len(labels) < 2:
            raise Unsupported("odd-host")
        return BaseAddress(host=host.lower(), const=f"https://{host.lower()}{fixed_path}")
    last_tenant = max(i for i, label in enumerate(labels) if TENANT_MARK in label)
    fixed = labels[last_tenant + 1:]
    if not fixed or not all(FIXED_LABEL.fullmatch(label) for label in fixed):
        raise Unsupported("host-chosen-at-runtime")
    if SUFFIXES.privatesuffix(".".join(fixed)) is None:
        raise Unsupported("tenant-picks-domain")
    parts = [TENANT_LABEL if TENANT_MARK in label else label for label in labels]
    if not all(p == TENANT_LABEL or FIXED_LABEL.fullmatch(p) for p in parts):
        raise Unsupported("odd-host")
    pattern = "^https://" + r"\.".join(parts) + fixed_path.replace(".", r"\.") + "$"
    example = "https://" + ".".join("your-account" if p == TENANT_LABEL else p for p in parts) + fixed_path
    return BaseAddress(host=".".join(fixed), pattern=pattern, example=example)

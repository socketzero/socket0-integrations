"""The Microsoft Entra rules of a client-credentials token-url: a port of entraTokenUrlProblems in socket0-api.

On login.microsoftonline.com the grant declares exactly one scope that ends in '/.default', the host is written
with no port and no trailing dot, and a literal URL never names the shared directories common, organizations
or consumers. The host is read as the WHATWG URL parser reads it: lowercase, with no userinfo and with '\\' as
'/', so case, userinfo, a port or a trailing dot cannot hide the Entra host from these rules.
"""

from typing import NamedTuple, Optional
from urllib.parse import unquote, urlsplit

ENTRA_HOST = "login.microsoftonline.com"
RESERVED_DIRECTORY_NAMES = ("common", "organizations", "consumers")
WHERE = "version.token-url"


class TokenUrlHost(NamedTuple):
    """The host of an https token-url: lowercase with no trailing dot, and the forms the parser does not report."""

    hostname: str
    explicit_port: bool
    trailing_dot: bool
    path: str


def token_url_host(text: str) -> Optional[TokenUrlHost]:
    """The host of an https token-url, or None when the text is not an https URL with a host."""
    if not text.lower().startswith("https://"):
        return None
    try:
        parts = urlsplit(text.replace("\\", "/"))
        hostname = unquote(parts.hostname or "").lower()
    except ValueError:
        return None
    if not hostname:
        return None
    host_port = parts.netloc.rpartition("@")[2]
    explicit_port = ":" in host_port.rpartition("]")[2]
    trailing_dot = hostname.endswith(".")
    return TokenUrlHost(hostname.rstrip("."), explicit_port, trailing_dot, parts.path)


def first_segment(path: str) -> Optional[str]:
    """The first path segment, percent-decoded and lowercased; None when it is not valid percent-encoding."""
    segment = path.split("/")[1] if path.count("/") >= 1 else ""
    try:
        return unquote(segment, errors="strict").lower()
    except UnicodeDecodeError:
        return None


def entra_problems(url: str, templated: bool, scopes: object) -> list[str]:
    """The Entra problems of a client-credentials token-url; empty when the URL is not on the Entra host."""
    host = token_url_host(url)
    if host is None or host.hostname != ENTRA_HOST:
        return []
    problems = []
    if host.explicit_port or host.trailing_dot:
        problems.append(f"{WHERE}: write the host as {ENTRA_HOST}, with no port and no trailing dot (adr/0056)")
    declared = scopes if isinstance(scopes, list) else []
    if len(declared) != 1 or not str(declared[0]).endswith("/.default"):
        problems.append("version.default-scopes: an Entra client-credentials grant needs exactly one scope "
                        "that ends in /.default (adr/0056 D4)")
    if not templated:
        directory = first_segment(host.path)
        if directory is None:
            problems.append(f"{WHERE}: the directory segment on {ENTRA_HOST} is not valid percent-encoding (adr/0056 D2)")
        elif directory in RESERVED_DIRECTORY_NAMES:
            problems.append(f"{WHERE}: an Entra client-credentials grant needs the customer's directory, "
                            f"not '{directory}' (adr/0056 D2)")
    return problems

"""Downloads with a size cap and a timeout: https only, public addresses only, checked again on every redirect.

A vendor page chooses the icon URLs it links, so a hostile page could point at an address on the machine running
the import (loopback, the cloud metadata address, a private network). Every host is resolved and refused unless all
its addresses are global, before the first request and before each redirect is followed.
"""

import ipaddress
import socket
import urllib.request
from urllib.parse import urlsplit

USER_AGENT = "Mozilla/5.0 (compatible; socket0-catalog-logos/1.0)"
MAX_BYTES = 2_000_000
TIMEOUT = 10


def public_https(url: str) -> bool:
    """True when the URL is https and every address its host resolves to is a global (public) one."""
    try:
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname:
            return False
        infos = socket.getaddrinfo(parts.hostname, parts.port or 443, proto=socket.IPPROTO_TCP)
        addresses = {ipaddress.ip_address(info[4][0].split("%")[0]) for info in infos}
    except (OSError, ValueError, UnicodeError):  # fail closed on any address it cannot read
        return False
    return bool(addresses) and all(a.is_global for a in addresses)


class PublicRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to a public https address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not public_https(newurl):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(PublicRedirects)


def fetch(url: str) -> tuple[str, bytes] | None:
    """(final URL, body) of an https GET to a public address that answered 200, or None."""
    if not public_https(url):
        return None
    try:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
        with OPENER.open(request, timeout=TIMEOUT) as response:
            if response.status != 200 or not response.geturl().startswith("https://"):
                return None
            return response.geturl(), response.read(MAX_BYTES + 1)[:MAX_BYTES]
    except Exception:
        return None

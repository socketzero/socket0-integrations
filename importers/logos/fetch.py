"""Downloads with a size cap and a timeout; https only, redirects followed by urllib."""

import urllib.request

USER_AGENT = "Mozilla/5.0 (compatible; socket0-catalog-logos/1.0)"
MAX_BYTES = 2_000_000
TIMEOUT = 10


def fetch(url: str) -> tuple[str, bytes] | None:
    """(final URL, body) of an https GET that answered 200, or None."""
    if not url.startswith("https://"):
        return None
    try:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            if response.status != 200 or not response.geturl().startswith("https://"):
                return None
            return response.geturl(), response.read(MAX_BYTES + 1)[:MAX_BYTES]
    except Exception:
        return None

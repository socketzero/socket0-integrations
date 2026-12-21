"""Finds the icon links of a web page: <link rel="apple-touch-icon"> and <link rel="icon">, best first."""

from html.parser import HTMLParser
from urllib.parse import urljoin

RELS = {"apple-touch-icon": 3, "apple-touch-icon-precomposed": 3, "icon": 2, "shortcut icon": 1}


class LinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: list[tuple[int, int, str]] = []

    def handle_starttag(self, tag, attrs):
        if tag != "link":
            return
        a = {k.lower(): (v or "") for k, v in attrs}
        rank = RELS.get(" ".join(a.get("rel", "").lower().split()))
        href = a.get("href", "").strip()
        if rank is None or not href or href.startswith("data:") or href.lower().split("?")[0].endswith(".svg"):
            return
        size = max((int(s.split("x")[0]) for s in a.get("sizes", "").lower().split() if s.split("x")[0].isdigit()), default=0)
        self.found.append((rank, size, href))


def icon_links(page_url: str, html: str) -> list[str]:
    """Absolute icon URLs of the page (SVG left out: it can carry script), best first, then /favicon.ico."""
    collector = LinkCollector()
    try:
        collector.feed(html)
    except Exception:  # a broken page still has /favicon.ico
        pass
    ordered = [urljoin(page_url, href) for _, _, href in sorted(collector.found, key=lambda f: (-f[0], -f[1]))]
    return list(dict.fromkeys([*ordered, urljoin(page_url, "/apple-touch-icon.png"), urljoin(page_url, "/favicon.ico")]))

"""Finds an integration's brand in simple-icons (https://simpleicons.org): an unpacked npm package, matched by name.

A name alone is not enough ("Dart" is a language and a project tool), so a brand is taken only when its domain also
fits the vendor: the icon's source or guidelines address is on the vendor's domain, or the icon's slug is the first
label of that domain (slug "airbrake" for airbrake.io). NOT_THE_SAME_BRAND lists the pairs a review found to
be other products with the same name; those vendors fall back to their own site's icon.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from importers.logos.vendor_site import registrable_host

NOT_THE_SAME_BRAND = {
    ("chatbot", "chatbot.com"),
    ("cobalt", "cobalt.io"),
    ("files", "files.com"),
    ("flat", "flat.io"),
    ("rumble", "rumble.run"),
}


@dataclass(frozen=True)
class Brand:
    slug: str
    hex: str
    path: str


def key(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def brand_domains(entry: dict) -> set[str]:
    hosts = {urlsplit(entry.get(f) or "").hostname for f in ("source", "guidelines")}
    return {d for d in (registrable_host(h) for h in hosts if h) if d}


def svg_path(svg: str) -> str | None:
    """The d of the one <path> of a simple-icons SVG, or None when it holds anything but path data."""
    m = re.search(r'<path d="([^"]+)"', svg)
    return m.group(1) if m and re.fullmatch(r"[0-9A-Za-z .,\-+]+", m.group(1)) else None


def well_formed(entry: dict) -> bool:
    """True when the slug can name a file in icons/ and the colour is six hex digits: both go into a path or an SVG."""
    return bool(re.fullmatch(r"[a-z0-9_]+", str(entry.get("slug")))) and bool(
        re.fullmatch(r"[0-9A-Fa-f]{6}", str(entry.get("hex")))
    )


class SimpleIcons:
    def __init__(self, package: Path) -> None:
        self.icons = package / "icons"
        self.by_name: dict[str, list[dict]] = {}
        for entry in json.loads((package / "data" / "simple-icons.json").read_text(encoding="utf-8")):
            for name in [entry["title"], *(entry.get("aliases") or {}).get("aka", [])]:
                self.by_name.setdefault(key(name), []).append(entry)

    def brand(self, names: list[str], site: str | None) -> Brand | None:
        """The brand of the first name whose entry fits the vendor's site (https://<domain>/), or None."""
        domain = urlsplit(site).hostname if site else None
        if not domain:
            return None
        label = domain.split(".")[0]
        for name in names:
            for entry in self.by_name.get(key(name), []):
                if (entry["slug"], domain) in NOT_THE_SAME_BRAND or not well_formed(entry):
                    continue
                if domain in brand_domains(entry) or entry["slug"] == label:
                    path = svg_path((self.icons / f"{entry['slug']}.svg").read_text(encoding="utf-8"))
                    if path:
                        return Brand(entry["slug"], entry["hex"], path)
        return None

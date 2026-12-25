"""Command line: python -m importers.logos [--force] [--simple-icons DIR] [names...].

For each integration (all, or the names given) that has no logo.png yet, tries three sources in order and writes
integrations/<name>/logo.png as a 64x64 PNG:

1. simple-icons, when --simple-icons names an unpacked npm package (`npm pack simple-icons`): the brand glyph on a
   tile in the brand colour, taken only when the name and the domain both fit (see importers.logos.simple_icons);
2. the vendor's website (the registrable domain of its API address, then the domain that owns it, so amazonaws.com
   for an AWS regional host): the best icon it links, SVG left out;
3. public favicon services for that domain.

An integration with no usable icon gets no file; the site then draws a monogram.
"""

import argparse
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from importers.logos.favicon_services import favicon_service_urls
from importers.logos.fetch import fetch
from importers.logos.glyph_tile import glyph_tile
from importers.logos.icon_image import logo_png
from importers.logos.icon_links import icon_links
from importers.logos.simple_icons import SimpleIcons
from importers.logos.vendor_site import owner_site, vendor_site
from manifest_tools.manifest_files import manifest_files


def first_png(urls: list[str]) -> bytes | None:
    for url in urls:
        got = fetch(url)
        png = logo_png(got[1]) if got else None
        if png:
            return png
    return None


def site_logo(site: str) -> tuple[bytes, str] | None:
    """(logo, source) from the vendor's site, then its owner domain's site, else from the favicon services."""
    sites = [s for s in (site, owner_site(site)) if s]
    for each in sites:
        page = fetch(each)
        png = first_png(icon_links(page[0], page[1].decode("utf-8", "replace")) if page else icon_links(each, ""))
        if png:
            return png, "vendor site"
    for each in sites:
        png = first_png(favicon_service_urls(urlsplit(each).hostname))
        if png:
            return png, "favicon service"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="fetch again even when logo.png exists")
    parser.add_argument("--simple-icons", type=Path, help="an unpacked simple-icons npm package")
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    icons = SimpleIcons(args.simple_icons) if args.simple_icons else None
    written: Counter[str] = Counter()
    todo = []
    for path in manifest_files():
        folder = path.parent
        if args.names and folder.name not in args.names:
            continue
        if (folder / "logo.png").exists() and not args.force:
            continue
        manifest = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        site = vendor_site(manifest)
        names = [(manifest.get("vendor") or {}).get("name") or "", (manifest.get("provider") or {}).get("name") or ""]
        brand = icons.brand(names, site) if icons else None
        if brand:
            (folder / "logo.png").write_bytes(glyph_tile(brand.path, brand.hex))
            written["simple-icons"] += 1
        elif site:
            todo.append((folder, site))
    sites = sorted({site for _, site in todo})
    with ThreadPoolExecutor(max_workers=16) as pool:
        logos = dict(zip(sites, pool.map(site_logo, sites)))
    for folder, site in todo:
        if logos.get(site):
            (folder / "logo.png").write_bytes(logos[site][0])
            written[logos[site][1]] += 1
    missing = len(todo) - written["vendor site"] - written["favicon service"]
    print(f"logos written: {dict(written)}; {missing} without a usable icon; {len(sites)} sites asked")
    return 0


if __name__ == "__main__":
    sys.exit(main())

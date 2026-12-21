"""Command line: python -m importers.logos [--force] [names...].

For each integration (all, or the names given) that has no logo.png yet, opens the vendor's website (the
registrable domain of its API address), takes the best icon it links (SVG left out), and writes
integrations/<name>/logo.png as a 64x64 PNG. An integration with no usable icon gets no file; the site then
draws a monogram.
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor

import yaml

from importers.logos.fetch import fetch
from importers.logos.icon_image import logo_png
from importers.logos.icon_links import icon_links
from importers.logos.vendor_site import vendor_site
from manifest_tools.manifest_files import manifest_files


def find_logo(site: str) -> bytes | None:
    page = fetch(site)
    candidates = icon_links(page[0], page[1].decode("utf-8", "replace")) if page else icon_links(site, "")
    for url in candidates:
        got = fetch(url)
        png = logo_png(got[1]) if got else None
        if png:
            return png
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="fetch again even when logo.png exists")
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    todo = []
    for path in manifest_files():
        name = path.parent.name
        if args.names and name not in args.names:
            continue
        if (path.parent / "logo.png").exists() and not args.force:
            continue
        site = vendor_site(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
        if site:
            todo.append((path.parent, site))
    sites = sorted({site for _, site in todo})
    with ThreadPoolExecutor(max_workers=16) as pool:
        logos = dict(zip(sites, pool.map(find_logo, sites)))
    written = 0
    for folder, site in todo:
        if logos.get(site):
            (folder / "logo.png").write_bytes(logos[site])
            written += 1
    print(f"{written} logos written, {len(todo) - written} without a usable icon, {len(sites)} sites asked")
    return 0


if __name__ == "__main__":
    sys.exit(main())

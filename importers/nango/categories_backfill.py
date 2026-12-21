"""Command line: python -m importers.nango.categories_backfill --nango <clone of NangoHQ/nango>.

Sets x-categories on every generated (alpha) manifest from its vendor's Nango categories, without rebuilding
anything else, so operations added later are kept. Hand-written manifests are not touched.
"""

import argparse
import collections
import sys
from pathlib import Path

import yaml

from importers.nango.__main__ import hand_written, vendors_by_key
from importers.nango.catalog import load_providers
from importers.nango.categories import catalog_categories, with_categories
from importers.nango.naming import slug
from manifest_tools.canonical_yaml import canonical
from manifest_tools.manifest_files import INTEGRATIONS


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nango", type=Path, required=True)
    args = parser.parse_args()
    providers = load_providers(args.nango / "packages" / "providers" / "providers.yaml")
    vendor_by_key = vendors_by_key(providers)
    raw: dict[str, list] = collections.defaultdict(list)
    for key in sorted(providers):
        raw[vendor_by_key[key]] += providers[key].get("categories") or []
    changed = 0
    for key in sorted(providers):
        path = INTEGRATIONS / slug(key) / "manifest.yaml"
        if not path.is_file() or hand_written(path.parent):
            continue
        manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
        manifest["version"] = with_categories(manifest["version"], catalog_categories(raw[vendor_by_key[key]]))
        text = canonical(manifest)
        if text != path.read_text(encoding="utf-8"):
            path.write_text(text, encoding="utf-8")
            changed += 1
    print(f"{changed} manifests changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

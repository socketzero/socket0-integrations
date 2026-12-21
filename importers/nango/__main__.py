"""Command line: python -m importers.nango --nango <clone of NangoHQ/nango> [--report skipped.csv] [--only k1,k2].

Writes integrations/<provider>/manifest.yaml for every convertible provider. A folder that holds a
hand-written manifest (no 'x-maturity: alpha') is never touched.
"""

import argparse
import collections
import csv
import sys
from pathlib import Path

import yaml

from importers.nango.base_address import base_address
from importers.nango.catalog import load_providers
from importers.nango.categories import catalog_categories
from importers.nango.manifest_builder import build_manifest
from importers.nango.naming import prefixed_vendors, slug, vendor_name
from importers.nango.prose import plain_name, vendor_description
from importers.nango.unsupported import Unsupported
from manifest_tools.canonical_yaml import canonical
from manifest_tools.manifest_files import INTEGRATIONS


def hand_written(folder: Path) -> bool:
    path = folder / "manifest.yaml"
    if not path.is_file():
        return False
    version = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("version") or {}
    return version.get("x-maturity") != "alpha"


def vendor_of(key: str, entry: dict) -> str:
    try:
        host = base_address(str((entry.get("proxy") or {}).get("base_url") or "")).host
    except Unsupported:
        host = ""
    return vendor_name(host, slug(key))


def vendors_by_key(providers: dict) -> dict[str, str]:
    """Each Nango key's vendor: the domain vendor, then the prefix rule over the providers that share it."""
    by_domain: dict[str, list[str]] = collections.defaultdict(list)
    for key, entry in providers.items():
        by_domain[vendor_of(key, entry)].append(key)
    out = {}
    for vendor, keys in by_domain.items():
        names = prefixed_vendors(vendor, [slug(key) for key in keys])
        for key in keys:
            out[key] = names[slug(key)]
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nango", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--only", default="")
    args = parser.parse_args()
    providers = load_providers(args.nango / "packages" / "providers" / "providers.yaml")
    docs_dir = args.nango / "docs" / "api-integrations"
    only = {k for k in args.only.split(",") if k}

    vendor_by_key = vendors_by_key(providers)
    members: dict[str, list[str]] = collections.defaultdict(list)
    for key in providers:
        members[vendor_by_key[key]].append(key)
    vendors = {}
    vendor_categories: dict[str, tuple] = {}
    for vendor, keys in members.items():
        lead = min(keys, key=lambda k: (len(k), k))
        categories = [c for k in sorted(keys) for c in (providers[k].get("categories") or [])]
        vendor_categories[vendor] = tuple(catalog_categories(categories))
        vendors[vendor] = {"name": vendor,
                           "description": vendor_description(plain_name(str(providers[lead].get("display_name") or lead)), categories)}

    written, skipped = 0, []
    names_seen: set[str] = set()
    for key, entry in sorted(providers.items()):
        if only and key not in only:
            continue
        name = slug(key)
        folder = INTEGRATIONS / name
        try:
            if name in names_seen:
                raise Unsupported("duplicate-name")
            names_seen.add(name)
            if hand_written(folder):
                raise Unsupported("hand-written-manifest-exists")
            vendor = vendor_by_key[key]
            manifest = build_manifest(key, name, entry, vendors[vendor], docs_dir, vendor_categories[vendor])
        except Unsupported as reason:
            skipped.append((key, str(reason), entry.get("auth_mode")))
            continue
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "manifest.yaml").write_text(canonical(manifest), encoding="utf-8")
        written += 1
    if args.report:
        with args.report.open("w", newline="", encoding="utf-8") as handle:
            csv.writer(handle).writerows([("nango_key", "reason", "auth_mode"), *skipped])
    reasons = collections.Counter(reason for _, reason, _ in skipped)
    print(f"{written} manifests written, {len(skipped)} skipped: {dict(reasons.most_common())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

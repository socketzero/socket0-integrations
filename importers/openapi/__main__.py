"""Command line: python -m importers.openapi <provider> <spec https address or file> [--limit 500].

Replaces the operations and scopes of integrations/<provider>/manifest.yaml with those of the spec and
records the spec address in version.x-operations-source.
"""

import argparse
import sys

import yaml

from importers.openapi.classify import reclassify
from importers.openapi.operations import build_operations
from importers.openapi.spec_loader import load_spec
from manifest_tools.canonical_yaml import canonical
from manifest_tools.manifest_files import INTEGRATIONS
from manifest_tools.manifest_problems import manifest_problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider")
    parser.add_argument("spec")
    parser.add_argument("--limit", type=int, default=500)
    args = parser.parse_args()
    path = INTEGRATIONS / args.provider / "manifest.yaml"
    manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
    version = manifest["version"]
    base = version["config-schema"]["properties"]["base-url"]
    if base.get("const"):
        base_url = str(base["const"])
    else:
        after_host = str(base.get("pattern", "")).rstrip("$").split("://", 1)[-1].partition("/")[2]
        base_url = "https://tenant.invalid/" + after_host.replace("\\.", ".")
    operations, scopes, left_out = build_operations(load_spec(args.spec), base_url, args.limit)
    if not operations:
        print(f"{args.provider}: the spec has no usable operations")
        return 1
    for key in ("scopes", "operations", "x-operations-source"):
        version.pop(key, None)
    version["scopes"], version["operations"], version["x-operations-source"] = scopes, operations, args.spec
    reclassify(version)
    path.write_text(canonical(manifest), encoding="utf-8")
    problems = manifest_problems(path)
    print(f"{args.provider}: {len(operations)} operations, {len(scopes)} scopes, {left_out} left out, {len(problems)} problems")
    for problem in problems[:10]:
        print("  " + problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

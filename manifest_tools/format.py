"""Entry point of the formatter: python -m manifest_tools.format. Rewrites each manifest in the canonical format."""

import sys

import yaml

from manifest_tools.canonical_yaml import canonical
from manifest_tools.manifest_files import ROOT, manifest_files


def main() -> int:
    for path in manifest_files():
        text = path.read_text(encoding="utf-8")
        try:
            wanted = canonical(yaml.safe_load(text))
        except yaml.YAMLError as error:
            print(f"cannot format {path.relative_to(ROOT)}: {str(error).splitlines()[0]}")
            return 1
        if wanted != text:
            path.write_text(wanted, encoding="utf-8")
            print(f"formatted {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

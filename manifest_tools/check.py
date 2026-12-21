"""Entry point of the hard check: python -m manifest_tools.check. Exit code 1 when any manifest has a problem."""

import sys

from manifest_tools.manifest_files import ROOT, manifest_files, stray_files
from manifest_tools.logo_problems import logo_problems
from manifest_tools.manifest_problems import manifest_problems


def main() -> int:
    failed = 0
    for path in stray_files():
        print(f"FAIL {path.relative_to(ROOT)}: only integrations/<name>/manifest.yaml and logo.png may live here")
        failed += 1
    files = manifest_files()
    for path in files:
        problems = manifest_problems(path)
        for problem in problems:
            print(f"FAIL {path.relative_to(ROOT)}: {problem}")
        failed += bool(problems)
    for path in sorted(p.parent / "logo.png" for p in files if (p.parent / "logo.png").is_file()):
        problems = logo_problems(path)
        for problem in problems:
            print(f"FAIL {path.relative_to(ROOT)}: {problem}")
        failed += bool(problems)
    print(f"{len(files)} manifests checked, {failed} with problems")
    return 1 if failed or not files else 0


if __name__ == "__main__":
    sys.exit(main())

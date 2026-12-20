"""Command line: python -m importers.openapi.classify <provider>... re-sorts operations after an import or a hand edit.

A GET that changes state becomes read-only: false and moves to the matching '.write' scope; an operation that
returns credentials moves to '<name>-credentials.read' (or stays in '.write' when it is not read-only).
"""

import sys

import yaml

from manifest_tools.canonical_yaml import canonical
from manifest_tools.manifest_files import INTEGRATIONS
from manifest_tools.operation_kinds import changes_state, pushes_data, returns_credentials


def reclassify(version: dict) -> int:
    """Changes version in place; returns how many operations moved."""
    operations = version.get("operations") or []
    flipped = {o["id"] for o in operations if o.get("read-only") and (changes_state(o["id"]) or pushes_data(o))}
    for operation in operations:
        if operation["id"] in flipped:
            operation["read-only"] = False
    moved = 0
    scopes = version.get("scopes") or []
    by_id = {s["id"]: s for s in scopes}
    for scope in list(scopes):
        if not scope["id"].endswith(".read") or "credentials" in scope["id"]:
            continue
        name = scope["id"][: -len(".read")]
        for op_id in list(scope["operations"]):
            target = None
            if op_id in flipped:
                target = f"{name}.write"
            elif returns_credentials(op_id):
                target = f"{name[:50]}-credentials.read"
            if not target:
                continue
            scope["operations"].remove(op_id)
            if target not in by_id:
                words = name.replace("-", " ")
                by_id[target] = {"id": target,
                                 "title": (f"Change {words}" if target.endswith(".write") else f"Read {words} credentials")[:60],
                                 "description": (f"Create, change and delete operations on {words}." if target.endswith(".write")
                                                 else f"Read keys, tokens or secrets of {words}. Grant with care."),
                                 "operations": []}
                scopes.append(by_id[target])
            if op_id not in by_id[target]["operations"]:
                by_id[target]["operations"].append(op_id)
            moved += 1
    version["scopes"] = [s for s in scopes if s["operations"]]
    return moved


def main() -> int:
    for provider in sys.argv[1:]:
        path = INTEGRATIONS / provider / "manifest.yaml"
        manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
        if reclassify(manifest["version"]):
            path.write_text(canonical(manifest), encoding="utf-8")
            print(f"{provider}: reclassified")
    return 0


if __name__ == "__main__":
    sys.exit(main())

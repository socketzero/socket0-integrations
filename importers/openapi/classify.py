"""Command line: python -m importers.openapi.classify <provider>... re-sorts operations after an import or a hand edit.

A GET that changes state becomes read-only: false and moves to the matching '.write' scope; an operation that
returns credentials moves to '<name>-credentials.read' (or stays in '.write' when it is not read-only).
"""

import sys

import yaml

from manifest_tools.canonical_yaml import canonical
from manifest_tools.manifest_files import INTEGRATIONS
from manifest_tools.operation_kinds import changes_state, controls_access, pushes_data, returns_credentials


def reclassify(version: dict) -> int:
    """Changes version in place; returns how many operations moved."""
    operations = version.get("operations") or []
    if not operations:
        return 0
    flipped = {o["id"] for o in operations if o.get("read-only") and (changes_state(o["id"]) or pushes_data(o))}
    in_read_scope = {op for s in version.get("scopes") or [] if s["id"].endswith(".read") for op in s["operations"]}
    for operation in operations:
        if operation["id"] in flipped:
            operation["read-only"] = False
        elif (not operation.get("read-only") and operation["id"].startswith(("GET ", "HEAD "))
              and operation["id"] in in_read_scope):
            operation["read-only"] = True
    moved = 0
    scopes = version.get("scopes") or []
    by_id = {s["id"]: s for s in scopes}
    read_only = {o["id"]: o.get("read-only") for o in operations}
    for scope in list(scopes):
        if scope["id"].startswith("access-control"):
            if scope["id"] == "access-control.read":
                for op_id in [o for o in scope["operations"] if returns_credentials(o)]:
                    scope["operations"].remove(op_id)
                    by_id.setdefault("access-control-credentials.read", {
                        "id": "access-control-credentials.read", "title": "Read access credentials",
                        "description": "IAM policies, ACLs, permissions and role bindings. Grant with care.",
                        "operations": []})
                    if by_id["access-control-credentials.read"] not in scopes:
                        scopes.append(by_id["access-control-credentials.read"])
                    by_id["access-control-credentials.read"]["operations"].append(op_id)
                    moved += 1
            continue
        for op_id in [o for o in scope["operations"] if " " in o and controls_access(o)]:
            target = "access-control.write"
            if read_only.get(op_id):
                target = "access-control-credentials.read" if returns_credentials(op_id) else "access-control.read"
            scope["operations"].remove(op_id)
            if target not in by_id:
                by_id[target] = {"id": target,
                                 "title": {"access-control.read": "Read access control",
                                           "access-control.write": "Change access control"}.get(target, "Read access credentials"),
                                 "description": "IAM policies, ACLs, permissions and role bindings. Grant with care.",
                                 "operations": []}
                scopes.append(by_id[target])
            if op_id not in by_id[target]["operations"]:
                by_id[target]["operations"].append(op_id)
            moved += 1
    for scope in list(scopes):
        if not scope["id"].endswith(".read") or scope["id"].startswith("access-control"):
            continue
        name = scope["id"][: -len(".read")]
        for op_id in list(scope["operations"]):
            target = None
            if op_id in flipped:
                target = f"{name.removesuffix('-credentials')}.write"
            elif returns_credentials(op_id) and "credentials" not in scope["id"]:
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
    kept = [s for s in scopes if s["operations"]]
    if kept:
        version["scopes"] = kept
    else:
        version.pop("scopes", None)
    return moved


def main() -> int:
    for provider in sys.argv[1:]:
        path = INTEGRATIONS / provider / "manifest.yaml"
        text = path.read_text(encoding="utf-8")
        manifest = yaml.safe_load(text)
        reclassify(manifest["version"])
        if canonical(manifest) != text:
            path.write_text(canonical(manifest), encoding="utf-8")
            print(f"{provider}: reclassified")
    return 0


if __name__ == "__main__":
    sys.exit(main())

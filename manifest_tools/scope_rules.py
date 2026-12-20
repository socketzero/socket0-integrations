"""Checks the scopes of a manifest: every operation is in a scope, and a read scope holds only read-only operations."""


def scope_problems(manifest: dict) -> list[str]:
    """Returns the problems of version.scopes against version.operations."""
    version = manifest.get("version") or {}
    operations = version.get("operations") or []
    scopes = version.get("scopes") or []
    if not operations:
        return ["version.scopes: scopes need operations to point at"] if scopes else []
    if not scopes:
        return ["version.scopes: a manifest with operations must group them into scopes"]
    read_only = {op.get("id"): bool(op.get("read-only")) for op in operations if isinstance(op, dict)}
    ids = [op.get("id") for op in operations if isinstance(op, dict)]
    problems: list[str] = [f"version.operations: '{op_id}' is defined twice" for op_id in sorted({i for i in ids if ids.count(i) > 1})]
    covered: set[str] = set()
    seen_ids: set[str] = set()
    for scope in scopes:
        if not isinstance(scope, dict):
            continue
        scope_id = scope.get("id")
        if scope_id in seen_ids:
            problems.append(f"version.scopes: scope '{scope_id}' is defined twice")
        seen_ids.add(scope_id)
        for op_id in scope.get("operations") or []:
            if op_id not in read_only:
                problems.append(f"version.scopes: scope '{scope_id}' names '{op_id}', which is not an operation")
                continue
            covered.add(op_id)
            if str(scope_id).endswith(".read") and not read_only[op_id]:
                problems.append(f"version.scopes: read scope '{scope_id}' holds '{op_id}', which is not read-only")
    for op_id in read_only:
        if op_id not in covered:
            problems.append(f"version.operations: '{op_id}' is in no scope")
    return problems

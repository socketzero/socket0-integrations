"""Checks that read scopes hold only plain reads: no GET that changes state, and credentials only in a credentials scope."""

from manifest_tools.operation_kinds import changes_state, pushes_data, returns_credentials


def operation_kind_problems(manifest: dict) -> list[str]:
    version = manifest.get("version") or {}
    problems = []
    for operation in version.get("operations") or []:
        if not isinstance(operation, dict) or not operation.get("read-only"):
            continue
        if changes_state(str(operation.get("id", ""))):
            problems.append(f"version.operations: '{operation['id']}' changes state, so read-only must be false")
        elif pushes_data(operation):
            problems.append(f"version.operations: '{operation['id']}' sends data to an address the caller gives, "
                            "so read-only must be false")
    for scope in version.get("scopes") or []:
        if not isinstance(scope, dict) or not str(scope.get("id", "")).endswith(".read"):
            continue
        if "credentials" in str(scope["id"]):
            continue
        for op_id in scope.get("operations") or []:
            if returns_credentials(str(op_id)):
                problems.append(f"version.scopes: read scope '{scope['id']}' holds '{op_id}', which returns credentials; "
                                "put it in a '<name>-credentials.read' scope")
    return problems

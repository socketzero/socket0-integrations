"""Checks that read scopes hold only plain reads: no GET that changes state, and credentials only in a credentials scope."""

from manifest_tools.operation_kinds import changes_state, controls_access, pushes_data, returns_credentials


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
        if not isinstance(scope, dict):
            continue
        if not str(scope.get("id", "")).startswith(("access-control.", "access-control-credentials.")):
            for op_id in scope.get("operations") or []:
                if str(op_id).startswith(("GET ", "HEAD ", "POST ", "PUT ", "PATCH ", "DELETE ")) and controls_access(str(op_id)):
                    problems.append(f"version.scopes: '{scope['id']}' holds '{op_id}', which reads or changes access; "
                                    "put it in an access-control scope")
        if not str(scope.get("id", "")).endswith(".read"):
            continue
        if "credentials" in str(scope["id"]):
            continue
        for op_id in scope.get("operations") or []:
            if returns_credentials(str(op_id)):
                problems.append(f"version.scopes: read scope '{scope['id']}' holds '{op_id}', which returns credentials; "
                                "put it in a '<name>-credentials.read' scope")
    return problems

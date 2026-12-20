"""Builds manifest operations and scopes from an OpenAPI or Swagger document.

An operation id is '<METHOD> <path>', the path relative to the manifest's base-url. GET and HEAD are
read-only. Each tag (or, without tags, the first path segment) becomes a '<tag>.read' and a '<tag>.write'
scope.
"""

import re
from urllib.parse import urlsplit

from importers.nango.naming import slug
from importers.openapi.plain_text import plain_text

METHODS = ("get", "head", "post", "put", "patch", "delete")
SAFE_PATH = re.compile(r"(?!.*//)(?!.*/\.\.?(/|$))/[A-Za-z0-9._~{}/:@$,;=+!*-]*")
SAFE_NAME = re.compile(r"[A-Za-z0-9_.\-\[\]]{1,64}")
JSON_TYPES = {"string", "integer", "number", "boolean", "array", "object"}


def server_paths(spec: dict) -> list[str]:
    """The path part of every server address (OpenAPI 3 'servers', Swagger 'basePath')."""
    if "swagger" in spec:
        return [str(spec.get("basePath") or "").rstrip("/")]
    paths = []
    for server in spec.get("servers") or [{"url": ""}]:
        url = re.sub(r"\{[^}]*\}", "x", str(server.get("url") or ""))
        paths.append((urlsplit(url).path if "://" in url else url).rstrip("/"))
    return paths or [""]


def relative_path(full: str, base_path: str) -> str:
    return full[len(base_path):] or "/" if base_path and full.startswith(base_path + "/") else full


def resolved(spec: dict, node: dict) -> dict:
    """Follows one local '$ref' such as '#/components/parameters/limit'."""
    ref = node.get("$ref") if isinstance(node, dict) else None
    if not isinstance(ref, str) or not ref.startswith("#/"):
        return node if isinstance(node, dict) else {}
    target = spec
    for part in ref[2:].split("/"):
        target = target.get(part.replace("~1", "/").replace("~0", "~"), {}) if isinstance(target, dict) else {}
    return target if isinstance(target, dict) else {}


def input_schema(spec: dict, parameters: list, has_body: bool) -> dict:
    """Path and query parameters as plain JSON Schema properties, plus 'body' when the call takes one."""
    properties, required = {}, []
    for raw in parameters:
        parameter = resolved(spec, raw)
        if parameter.get("in") not in ("path", "query") or not SAFE_NAME.fullmatch(str(parameter.get("name") or "")):
            continue
        name = str(parameter["name"])
        schema = resolved(spec, parameter.get("schema") or parameter)
        kind = schema.get("type") if schema.get("type") in JSON_TYPES else "string"
        entry = {"type": kind}
        if kind == "array":
            entry["items"] = {"type": "string"}
        text = plain_text(parameter.get("description"), 300)
        if text:
            entry["description"] = text
        properties[name] = entry
        if parameter.get("required") or parameter.get("in") == "path":
            required.append(name)
    if has_body:
        properties["body"] = {"type": "object", "description": "The JSON request body."}
    if not properties:
        return {}
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = list(dict.fromkeys(required))
    return schema


def build_operations(spec: dict, base_url: str, limit: int) -> tuple[list[dict], list[dict], int]:
    """Returns (operations, scopes, operations left out because of the limit)."""
    base_path = urlsplit(base_url).path.rstrip("/")
    prefix = next((p for p in server_paths(spec)), "")
    operations, groups, seen = [], {}, set()
    for path, item in (spec.get("paths") or {}).items():
        if not isinstance(item, dict):
            continue
        shared = item.get("parameters") or []
        for method in METHODS:
            call = item.get(method)
            if not isinstance(call, dict) or call.get("deprecated"):
                continue
            full = relative_path(prefix + str(path), base_path)
            op_id = f"{method.upper()} {full}"
            if op_id in seen or len(op_id) > 120 or not SAFE_PATH.fullmatch(full):
                continue
            seen.add(op_id)
            title = plain_text(call.get("summary") or call.get("operationId") or op_id, 80).split("\n")[0][:80] or op_id[:80]
            description = plain_text(call.get("description") or call.get("summary"), 2000) or title
            operation = {"id": op_id, "title": title, "read-only": method in ("get", "head"), "description": description}
            body = "requestBody" in call or any(resolved(spec, p).get("in") in ("body", "formData") for p in call.get("parameters") or [])
            schema = input_schema(spec, list(shared) + list(call.get("parameters") or []), body)
            if schema:
                operation["input-schema"] = schema
            operations.append(operation)
            tag = slug(str((call.get("tags") or [""])[0])) or slug(full.strip("/").split("/")[0]) or "api"
            groups.setdefault((tag, operation["read-only"]), []).append(op_id)
    left_out = max(0, len(operations) - limit)
    operations = operations[:limit]
    kept = {o["id"] for o in operations}
    scopes = []
    for (tag, read_only), ids in sorted(groups.items()):
        ids = [i for i in ids if i in kept]
        if not ids:
            continue
        words = tag.replace("-", " ")
        scopes.append({
            "id": f"{tag[:50].rstrip('-')}.{'read' if read_only else 'write'}",
            "title": (f"Read {words}" if read_only else f"Change {words}")[:60],
            "description": f"{'Read-only' if read_only else 'Create, change and delete'} operations on {words}.",
            "operations": ids,
        })
    return operations, scopes, left_out

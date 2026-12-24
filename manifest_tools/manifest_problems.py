"""All checks for one manifest file, in the order a contributor should fix them."""

from pathlib import Path

import yaml

from manifest_tools.aws_sigv4_rules import aws_sigv4_problems
from manifest_tools.canonical_yaml import canonical
from manifest_tools.client_assertion_rules import client_assertion_problems
from manifest_tools.directory_rules import directory_problems
from manifest_tools.host_rules import host_problems
from manifest_tools.markdown_text import all_text_problems
from manifest_tools.operation_kind_rules import operation_kind_problems
from manifest_tools.reference_rules import reference_problems
from manifest_tools.repo_only_rules import repo_only_problems
from manifest_tools.schema_check import schema_problems
from manifest_tools.scope_rules import scope_problems
from manifest_tools.tree_style import tree_style_problems
from manifest_tools.vendor_rules import vendor_problems


def manifest_problems(path: Path) -> list[str]:
    """Returns every problem of the manifest at integrations/<name>/manifest.yaml; an empty list means it may merge."""
    text = path.read_text(encoding="utf-8")
    problems = tree_style_problems(text)
    if problems:
        return problems
    manifest = yaml.safe_load(text)
    if not isinstance(manifest, dict):
        return ["the document must be a map"]
    problems = schema_problems(manifest)
    if problems:
        return problems
    name = (manifest.get("provider") or {}).get("name")
    if name != path.parent.name:
        problems.append(f"provider.name is '{name}' but the folder is '{path.parent.name}'; they must match")
    problems += vendor_problems(manifest)
    problems += host_problems(manifest) + reference_problems(manifest) + scope_problems(manifest)
    problems += operation_kind_problems(manifest) + all_text_problems(manifest)
    problems += repo_only_problems(manifest) + client_assertion_problems(manifest)
    problems += aws_sigv4_problems(manifest) + directory_problems(manifest)
    if canonical(manifest) != text:
        problems.append("not in the canonical format; run: python -m manifest_tools.format")
    return problems

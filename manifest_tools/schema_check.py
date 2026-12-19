"""Checks a manifest against schema/manifest.schema.yaml."""

from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema" / "manifest.schema.yaml"


def schema_problems(manifest) -> list[str]:
    """Returns one message per schema violation, with the path of the value."""
    schema = yaml.safe_load(SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(manifest), key=lambda e: list(map(str, e.absolute_path)))
    return [f"{'.'.join(map(str, e.absolute_path)) or 'the document'}: {e.message[:200]}" for e in errors]

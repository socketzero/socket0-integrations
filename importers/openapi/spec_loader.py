"""Loads an OpenAPI or Swagger document from an https address or a local file, as JSON or YAML."""

import json
import urllib.request
from pathlib import Path

import yaml


def load_spec(source: str) -> dict:
    """Returns the parsed document. Only https addresses are fetched; YAML is read with the safe loader."""
    if source.startswith("https://"):
        request = urllib.request.Request(source, headers={"User-Agent": "socket0-integrations-importer"})
        with urllib.request.urlopen(request, timeout=60) as response:
            text = response.read().decode("utf-8", errors="replace")
    elif source.startswith("http://"):
        raise ValueError("only https sources are fetched")
    else:
        text = Path(source).read_text(encoding="utf-8")
    try:
        document = json.loads(text)
    except json.JSONDecodeError:
        document = yaml.safe_load(text)
    if not isinstance(document, dict) or not ("openapi" in document or "swagger" in document):
        raise ValueError("not an OpenAPI or Swagger document")
    return document

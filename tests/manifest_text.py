"""A small valid manifest as text, and a helper that writes a variant of it where the checks expect manifests."""

from pathlib import Path

from manifest_tools.manifest_problems import manifest_problems

VALID = """vendor:
  name: example
  description: An example vendor.

provider:
  name: example
  auth-type: api-key
  description: The example API with a key.

version:
  config-schema:
    type: object
    properties:
      base-url:
        type: string
        const: https://api.example.com
  docs: https://example.com/docs
  api-type: mcp
  scopes:
    - id: things.read
      title: Read things
      description: |
        Lists things.

        Does **not** change them.
      operations:
        - tools/call:list_things
  operations:
    - id: tools/call:list_things
      title: List things
      read-only: true
      description: Lists the things of the account.
"""


def problems_of(tmp_path: Path, text: str, folder: str = "example") -> list[str]:
    path = tmp_path / folder / "manifest.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")
    return manifest_problems(path)

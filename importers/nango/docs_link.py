"""Finds the vendor's own API documentation link on Nango's page for a provider."""

import re
from pathlib import Path

OFFICIAL = re.compile(r"Official docs:\s*\[[^\]]*\]\((https://[^)\s]+)\)")
NANGO_HOSTS = ("nango.dev", "app.nango.dev")


def docs_link(docs_dir: Path, key: str, nango_docs_url: str, fallback_host: str) -> str:
    """The 'Official docs' link of docs/api-integrations/<page>.mdx, else https://<fallback_host>."""
    page = (nango_docs_url or "").rstrip("/").rsplit("/", 1)[-1] or key
    for name in (page, key):
        path = docs_dir / f"{name}.mdx"
        if path.is_file():
            found = OFFICIAL.search(path.read_text(encoding="utf-8"))
            if found and len(found.group(1)) <= 110 and not any(h in found.group(1) for h in NANGO_HOSTS):
                return found.group(1)
    return f"https://{fallback_host}"

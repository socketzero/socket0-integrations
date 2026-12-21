"""Finds the manifests of this repository and the files that do not belong next to them."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTEGRATIONS = ROOT / "integrations"


def manifest_files() -> list[Path]:
    return sorted(INTEGRATIONS.glob("*/manifest.yaml"))


ALLOWED_FILES = ("manifest.yaml", "logo.png")


def stray_files() -> list[Path]:
    """Anything under integrations/ that is not integrations/<name>/manifest.yaml or integrations/<name>/logo.png."""
    return sorted(p for p in INTEGRATIONS.rglob("*") if p.is_file() and not (p.name in ALLOWED_FILES and p.parent.parent == INTEGRATIONS))

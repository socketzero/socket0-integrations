"""Finds the manifests of this repository and the files that do not belong next to them."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTEGRATIONS = ROOT / "integrations"


def manifest_files() -> list[Path]:
    return sorted(INTEGRATIONS.glob("*/manifest.yaml"))


def stray_files() -> list[Path]:
    """Anything under integrations/ that is not integrations/<name>/manifest.yaml."""
    return sorted(p for p in INTEGRATIONS.rglob("*") if p.is_file() and not (p.name == "manifest.yaml" and p.parent.parent == INTEGRATIONS))

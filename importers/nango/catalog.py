"""Reads Nango's providers.yaml and resolves 'alias' entries the way Nango itself does (shallow merge)."""

from pathlib import Path

import yaml


def load_providers(path: Path) -> dict[str, dict]:
    """Returns every provider by key, with an alias entry merged over the entry it points at."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))

    def resolved(key: str, seen: tuple[str, ...] = ()) -> dict:
        entry = raw[key]
        if "alias" not in entry or entry["alias"] in seen or entry["alias"] not in raw:
            return dict(entry)
        overrides = {name: value for name, value in entry.items() if name != "alias"}
        return {**resolved(entry["alias"], seen + (key,)), **overrides}

    return {key: resolved(key) for key in raw}

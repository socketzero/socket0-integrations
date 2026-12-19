"""The manifests in this repository pass the hard check, and none of them is formatted differently on a second pass."""

import yaml

from manifest_tools.canonical_yaml import canonical
from manifest_tools.manifest_files import manifest_files, stray_files
from manifest_tools.manifest_problems import manifest_problems


def test_there_are_manifests_and_nothing_else():
    assert manifest_files()
    assert stray_files() == []


def test_every_manifest_passes():
    assert {str(path): manifest_problems(path) for path in manifest_files() if manifest_problems(path)} == {}


def test_formatting_is_stable():
    for path in manifest_files():
        text = path.read_text(encoding="utf-8")
        assert canonical(yaml.safe_load(canonical(yaml.safe_load(text)))) == text

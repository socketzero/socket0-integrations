"""The one canonical way a manifest is written: block style only, literal blocks for text with line breaks."""

import yaml


class TreeDumper(yaml.SafeDumper):
    """Writes every map and list as an indented tree, with list items indented under their key."""

    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow=False, indentless=False)

    def ignore_aliases(self, data):
        return True


def represent_text(dumper: yaml.SafeDumper, value: str) -> yaml.ScalarNode:
    """Text with a line break is Markdown and goes into a literal block, so its lines survive as written."""
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


TreeDumper.add_representer(str, represent_text)


def tidy_text(value):
    """Removes trailing spaces and ends multi-line text with exactly one line break, so it fits a literal block."""
    if isinstance(value, str) and "\n" in value:
        lines = [line.rstrip() for line in value.strip("\n").split("\n")]
        return "\n".join(lines) + "\n"
    if isinstance(value, dict):
        return {key: tidy_text(item) for key, item in value.items()}
    if isinstance(value, list):
        return [tidy_text(item) for item in value]
    return value


def canonical(document) -> str:
    """Returns the canonical text of a manifest: key order kept, a blank line between top-level sections."""
    text = yaml.dump(tidy_text(document), Dumper=TreeDumper, default_flow_style=False, sort_keys=False,
                     allow_unicode=True, width=4096, indent=2)
    out = []
    for line in text.split("\n"):
        if out and line and not line[0].isspace() and not line.startswith("#"):
            out.append("")
        out.append(line)
    return "\n".join(out)

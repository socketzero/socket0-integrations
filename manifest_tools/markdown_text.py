"""Checks the Markdown in a manifest's text: it is shown on the site, in the console and to AI clients."""

import re

MAX_LINE = 120
CODE_SPAN = re.compile(r"`[^`\n]*`")
HTML_TAG = re.compile(r"<[A-Za-z/!]")
LINK_TARGET = re.compile(r"\]\(\s*([^)\s]*)")
LINK_DEFINITION = re.compile(r"^\s*\[[^\]]*\]:\s*(\S*)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")


def markdown_problems(path: str, value: str) -> list[str]:
    """Returns the problems of one text value.

    The rules are stricter than Markdown itself on purpose: a code span is one pair of single backticks on one line,
    so this check and any renderer agree on what is code and what is prose. A renderer must still escape HTML.
    """
    problems: list[str] = []
    in_fence = False
    for number, line in enumerate(value.split("\n"), start=1):
        at = f"{path} line {number}"
        if len(line) > MAX_LINE:
            problems.append(f"{at}: longer than {MAX_LINE} characters; put the text in a literal block (|) and wrap it")
        if EMAIL.search(line):
            problems.append(f"{at}: holds an email address; link a page or a contact form instead")
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if "\\`" in line or "``" in line or line.count("`") % 2:
            problems.append(f"{at}: backticks must come in single, unescaped pairs on one line")
            continue
        prose = CODE_SPAN.sub("", line)
        targets = LINK_TARGET.findall(prose) + LINK_DEFINITION.findall(prose)
        if any(not target.startswith("https://") for target in targets):
            problems.append(f"{at}: links must start with https://")
        if HTML_TAG.search(prose):
            problems.append(f"{at}: raw HTML or an unquoted <placeholder>; put placeholders in `backticks`")
        if "![" in prose:
            problems.append(f"{at}: images are not allowed in manifest text")
        if re.match(r"#(\s|$)", prose):
            problems.append(f"{at}: headings start at level 2 (##)")
    if in_fence:
        problems.append(f"{path}: a code fence (```) is not closed")
    return problems


def all_text_problems(node, path: str = "") -> list[str]:
    """Walks the manifest and checks every text value."""
    if isinstance(node, str):
        return markdown_problems(path, node)
    if isinstance(node, dict):
        return [p for key, item in node.items() for p in all_text_problems(item, f"{path}.{key}" if path else str(key))]
    if isinstance(node, list):
        return [p for index, item in enumerate(node) for p in all_text_problems(item, f"{path}[{index}]")]
    return []

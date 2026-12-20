"""Checks the Markdown in a manifest's text: it is shown on the site, in the console and to AI clients."""

import re

from markdown_it import MarkdownIt

MAX_LINE = 120
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")
PARSER = MarkdownIt("commonmark")
# The parser would silently turn a link with a script address into plain text; keep it a link so the check sees it.
PARSER.validateLink = lambda address: True


def flat(tokens):
    """Yields every token, block and inline, in document order."""
    for token in tokens:
        yield token
        if token.children:
            yield from flat(token.children)


def fence_is_closed(token, lines: list[str]) -> bool:
    """A fence the author never closed swallows the rest of the text as code in one renderer and not in another."""
    start, end = token.map
    return end - 1 > start and lines[end - 1].strip().startswith(token.markup[:3])


def markdown_problems(path: str, value: str) -> list[str]:
    """Returns the problems of one text value.

    The text is read by a CommonMark parser, not by patterns, so what counts as code, a link or HTML here is what a
    CommonMark renderer will see. Forms that renderers disagree on (indented code, unclosed fences, multi-backtick
    spans) are refused outright. A renderer must still escape HTML and allow only https links itself.
    """
    problems: list[str] = []
    for number, line in enumerate(value.split("\n"), start=1):
        if len(line) > MAX_LINE:
            problems.append(f"{path} line {number}: longer than {MAX_LINE} characters; put the text in a literal block (|) and wrap it")
        if EMAIL.search(line):
            problems.append(f"{path} line {number}: holds an email address; link a page or a contact form instead")
    found = set()
    lines = value.split("\n")
    env: dict = {}
    tokens = PARSER.parse(value, env)
    if any(not str(ref.get("href") or "").startswith("https://") for ref in (env.get("references") or {}).values()):
        found.add("links must start with https://")
    for token in flat(tokens):
        if token.type in ("html_inline", "html_block"):
            found.add("raw HTML or an unquoted <placeholder>; put placeholders in `backticks`")
        elif token.type == "image":
            found.add("images are not allowed in manifest text")
        elif token.type == "link_open" and not str(token.attrGet("href") or "").startswith("https://"):
            found.add("links must start with https://")
        elif token.type == "code_block":
            found.add("indented code is not allowed; use a fenced block (```)")
        elif token.type == "code_inline" and token.markup != "`":
            found.add("code spans use single backticks")
        elif token.type == "fence" and not fence_is_closed(token, lines):
            found.add("a code fence (```) is not closed")
        elif token.type == "heading_open" and token.tag == "h1":
            found.add("headings start at level 2 (##)")
    return problems + [f"{path}: {message}" for message in sorted(found)]


def all_text_problems(node, path: str = "") -> list[str]:
    """Walks the manifest and checks every text value."""
    if isinstance(node, str):
        return markdown_problems(path, node)
    if isinstance(node, dict):
        return [p for key, item in node.items() for p in all_text_problems(item, f"{path}.{key}" if path else str(key))]
    if isinstance(node, list):
        return [p for index, item in enumerate(node) for p in all_text_problems(item, f"{path}[{index}]")]
    return []

"""Turns a vendor's description (HTML, Markdown, anything) into short Markdown the manifest check accepts."""

import html
import re
import textwrap

from manifest_tools.markdown_text import markdown_problems

TAG = re.compile(r"<[^>]*>")
LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")
URL = re.compile(r"\b[a-z][a-z0-9+.-]*://\S+")


def plain_text(value: object, limit: int) -> str:
    """Plain prose: tags, links, code marks, headings and indentation removed, wrapped at 110, cut at limit.

    Returns '' when nothing readable is left; the caller then falls back to the title.
    """
    text = html.unescape(TAG.sub(" ", str(value or "")))
    text = LINK.sub(r"\1", text)
    text = URL.sub("", EMAIL.sub("(address removed)", text))
    text = re.sub(r"[`<>\[\]{}|\\]", "", text).replace("#", "")
    paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", text)]
    paragraphs = [p.lstrip("*-+=>0123456789.) ") for p in paragraphs if p.strip()]
    body = "\n\n".join("\n".join(textwrap.wrap(p, 110)) for p in paragraphs if p)
    if len(body) > limit:
        body = body[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
    body = body.strip()
    if markdown_problems("text", body):
        body = re.sub(r"[^A-Za-z0-9 ,.;:'()/-]", " ", body)
        body = "\n".join(textwrap.wrap(" ".join(body.split()), 110))[:limit]
    return body

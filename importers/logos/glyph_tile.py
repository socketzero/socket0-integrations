"""Draws a simple-icons glyph as the catalog's logo: a 64x64 PNG tile in the brand colour.

simple-icons glyphs have one colour and no background, so a dark brand (GitHub is #181717) would vanish on a dark
page. The tile carries the brand colour and the glyph is white, or near black when the brand colour is light. Only
the path data of the icon is used; the SVG is written here, so nothing else from the file is drawn.
"""

import re

import resvg_py

SIZE = 64


def luminance(hex_colour: str) -> float:
    r, g, b = (int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def glyph_tile(path: str, hex_colour: str) -> bytes:
    if not re.fullmatch(r"[0-9A-Fa-f]{6}", hex_colour) or not re.fullmatch(r"[0-9A-Za-z .,\-+]+", path):
        raise ValueError("glyph_tile takes six hex digits and plain path data")
    glyph = "#111827" if luminance(hex_colour) > 0.6 else "#ffffff"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 64 64">'
        f'<rect width="64" height="64" rx="14" fill="#{hex_colour}"/>'
        f'<path transform="translate(14 14) scale(1.5)" fill="{glyph}" d="{path}"/></svg>'
    )
    return resvg_py.svg_to_bytes(svg_string=svg)

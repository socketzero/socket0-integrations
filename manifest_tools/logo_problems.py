"""Checks an integration's logo.png: a real 64x64 PNG of modest size, as importers.logos writes it."""

import struct
from pathlib import Path

from manifest_tools.logo_visibility import MIN_SHARE, shows_on_white

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
SIZE = 64
MAX_BYTES = 32_000


def logo_problems(path: Path) -> list[str]:
    data = path.read_bytes()
    if len(data) > MAX_BYTES:
        return [f"logo.png is {len(data)} bytes, at most {MAX_BYTES}"]
    if not data.startswith(PNG_SIGNATURE) or data[12:16] != b"IHDR":
        return ["logo.png is not a PNG file"]
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (SIZE, SIZE):
        return [f"logo.png is {width}x{height}, expected {SIZE}x{SIZE}"]
    if not shows_on_white(data):
        return [f"logo.png shows on less than {MIN_SHARE:.0%} of a white tile: the site draws logos on white"]
    return []

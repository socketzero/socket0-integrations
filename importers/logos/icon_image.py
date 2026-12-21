"""Turns downloaded icon bytes into the catalog's logo: a 64x64 PNG, decoded and re-encoded so nothing else survives."""

import io

from PIL import Image

SIZE = 64
MIN_SOURCE = 16
FORMATS = ("PNG", "ICO", "JPEG", "GIF", "WEBP", "BMP")


def logo_png(data: bytes) -> bytes | None:
    """The logo as PNG bytes, or None when the data is not a raster image of at least 16x16."""
    try:
        image = Image.open(io.BytesIO(data), formats=FORMATS)
        if image.format == "ICO":
            image.size = max(image.ico.sizes())
        image.load()
    except Exception:
        return None
    if min(image.size) < MIN_SOURCE:
        return None
    image = image.convert("RGBA")
    image.thumbnail((SIZE, SIZE), Image.LANCZOS)
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    canvas.paste(image, ((SIZE - image.width) // 2, (SIZE - image.height) // 2))
    out = io.BytesIO()
    canvas.save(out, format="PNG", optimize=True)
    return out.getvalue()

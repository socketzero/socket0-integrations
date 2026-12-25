"""How much of a logo shows on the white chip the website draws it on."""

import io

from PIL import Image

INK = 235  # a pixel darker than this, on white, shows
MIN_SHARE = 0.02  # at least this share of the tile must show


def visible_share(png: bytes) -> float:
    """The share of the logo's pixels that show when it is drawn on white."""
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    white = Image.new("RGBA", image.size, (255, 255, 255, 255))
    white.alpha_composite(image)
    grey = white.convert("L").getdata()
    return sum(1 for v in grey if v < INK) / len(grey)


def shows_on_white(png: bytes) -> bool:
    return visible_share(png) >= MIN_SHARE

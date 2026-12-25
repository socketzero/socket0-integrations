import io
import json

from PIL import Image

from importers.logos.favicon_services import favicon_service_urls
from importers.logos.glyph_tile import glyph_tile
from importers.logos.simple_icons import SimpleIcons, svg_path
from manifest_tools.logo_problems import logo_problems

SQUARE = "M2 2h20v20H2z"


def package(tmp_path, entries):
    (tmp_path / "data").mkdir()
    (tmp_path / "icons").mkdir()
    (tmp_path / "data" / "simple-icons.json").write_text(json.dumps(entries))
    for e in entries:
        (tmp_path / "icons" / f"{e['slug']}.svg").write_text(f'<svg viewBox="0 0 24 24"><path d="{SQUARE}"/></svg>')
    return SimpleIcons(tmp_path)


def test_brand_needs_the_name_and_the_domain(tmp_path):
    icons = package(tmp_path, [
        {"title": "Dart", "slug": "dart", "hex": "0175C2", "source": "https://github.com/dart-lang/x"},
        {"title": "Algolia", "slug": "algolia", "hex": "003DFF", "source": "https://www.algolia.com/press"},
        {"title": "Airbrake", "slug": "airbrake", "hex": "FFA500", "source": "https://github.com/airbrake/x"},
    ])
    assert icons.brand(["dart"], "https://dartai.com/") is None
    assert icons.brand(["Algolia"], "https://algolia.com/").slug == "algolia"
    assert icons.brand(["airbrake"], "https://airbrake.io/").slug == "airbrake"
    assert icons.brand(["algolia"], None) is None


def test_a_reviewed_name_clash_is_not_taken(tmp_path):
    icons = package(tmp_path, [{"title": "cobalt", "slug": "cobalt", "hex": "000000", "source": "https://cobalt.tools"}])
    assert icons.brand(["cobalt"], "https://cobalt.io/") is None


def test_svg_path_takes_only_path_data():
    assert svg_path(f'<svg><path d="{SQUARE}"/></svg>') == SQUARE
    assert svg_path('<svg><path d="M0 0" onload="x"/><script>x</script></svg>') == "M0 0"
    assert svg_path('<svg><path d="url(#x)"/></svg>') is None


def test_glyph_tile_is_a_valid_logo_with_contrast(tmp_path):
    for hex_colour, glyph in (("181717", (255, 255, 255)), ("F7DF1E", (17, 24, 39))):
        path = tmp_path / "logo.png"
        path.write_bytes(glyph_tile(SQUARE, hex_colour))
        assert logo_problems(path) == []
        image = Image.open(io.BytesIO(path.read_bytes())).convert("RGBA")
        assert image.getpixel((32, 32))[:3] == glyph
        assert image.getpixel((6, 32))[:3] == tuple(int(hex_colour[i:i + 2], 16) for i in (0, 2, 4))


def test_favicon_services_are_https_for_the_domain():
    urls = favicon_service_urls("airbrake.io")
    assert all(u.startswith("https://") and "airbrake.io" in u for u in urls)


def test_a_malformed_entry_or_colour_is_refused(tmp_path):
    import pytest
    icons = package(tmp_path, [{"title": "Evil", "slug": "evil", "hex": '0"/><script/>', "source": "https://evil.com"}])
    assert icons.brand(["evil"], "https://evil.com/") is None
    with pytest.raises(ValueError):
        glyph_tile(SQUARE, 'fff"/><x')

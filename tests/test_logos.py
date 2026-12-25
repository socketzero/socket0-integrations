import io

from PIL import Image

from importers.logos.icon_image import logo_png
from importers.logos.icon_links import icon_links
from importers.logos.vendor_site import fixed_part, owner_site, vendor_site
from manifest_tools.logo_problems import logo_problems


def png(size, fmt="PNG", colour=(200, 0, 0, 255)):
    out = io.BytesIO()
    Image.new("RGBA", size, colour).save(out, format=fmt)
    return out.getvalue()


def test_vendor_site_is_the_registrable_domain_of_the_const():
    manifest = {"version": {"config-schema": {"properties": {"base-url": {"const": "https://api.abuseipdb.com/api"}}}}}
    assert vendor_site(manifest) == "https://abuseipdb.com/"


def test_vendor_site_of_a_pattern_is_its_fixed_part():
    assert fixed_part(r"^https://[a-z0-9-]+\.bird\.com$") == "bird.com"


def test_icon_links_prefer_apple_touch_icon_and_skip_svg():
    html = ('<link rel="icon" href="/a.svg"><link rel="icon" sizes="32x32" href="/i32.png">'
            '<link rel="apple-touch-icon" href="/touch.png">')
    links = icon_links("https://x.com/", html)
    assert links[:2] == ["https://x.com/touch.png", "https://x.com/i32.png"]
    assert all(not link.endswith(".svg") for link in links)
    assert links[-1] == "https://x.com/favicon.ico"


def test_logo_png_is_64_square_and_passes_the_check(tmp_path):
    data = logo_png(png((180, 90)))
    path = tmp_path / "logo.png"
    path.write_bytes(data)
    assert Image.open(path).size == (64, 64)
    assert logo_problems(path) == []


def test_tiny_or_non_image_data_is_refused():
    assert logo_png(png((8, 8))) is None
    assert logo_png(b"<svg onload=alert(1)>") is None


def test_check_refuses_a_wrong_size_or_non_png(tmp_path):
    path = tmp_path / "logo.png"
    path.write_bytes(png((32, 32)))
    assert logo_problems(path) == ["logo.png is 32x32, expected 64x64"]
    path.write_bytes(b"GIF89a....")
    assert logo_problems(path) == ["logo.png is not a PNG file"]


def test_fetch_refuses_non_public_or_plain_http_addresses():
    from importers.logos.fetch import fetch, public_https
    for url in ("https://127.0.0.1/x.png", "https://169.254.169.254/latest", "https://10.0.0.1/", "https://[::1]/",
                "http://example.com/", "https://localhost/favicon.ico", "https://example.com:99999/", "https://[bad/"):
        assert not public_https(url), url
        assert fetch(url) is None


def test_owner_site_of_a_hosting_suffix_is_the_bought_domain():
    assert owner_site("https://amplify.us-east-1.amazonaws.com/") == "https://amazonaws.com/"
    assert owner_site("https://abuseipdb.com/") is None
    assert owner_site("https://www.googleapis.com/") == "https://google.com/"


def test_vendor_site_of_a_host_that_is_a_hosting_suffix_is_its_owner():
    manifest = {"version": {"config-schema": {"properties": {"base-url": {"enum": ["https://s3.us-east-1.amazonaws.com"]}}}}}
    assert vendor_site(manifest) == "https://amazonaws.com/"


def test_a_white_or_transparent_icon_is_refused_and_the_check_flags_it(tmp_path):
    assert logo_png(png((64, 64), colour=(255, 255, 255, 255))) is None
    assert logo_png(png((64, 64), colour=(0, 0, 0, 0))) is None
    path = tmp_path / "logo.png"
    path.write_bytes(png((64, 64), colour=(255, 255, 255, 0)))
    assert logo_problems(path)[0].startswith("logo.png shows on less than 2%")

"""The parser of a templated token-url (adr/0056 D1): a port of parseTokenUrlTemplate in @socket0/core.

The one shape is https://<literal host>/<literal segments>/${ref.<slot>}/<literal segments>. The provider sync
refuses every other token-url that holds '${'. The fault kinds and the order of the tests are those of core
(src/token-url-template.ts at the commit that socket0-api pins), so the lint and the sync refuse the same URLs.
"""

import re
from typing import NamedTuple, Optional

TOKEN_URL_SLOT_PATTERN = "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
PLATFORM_VISIBLE_KEYS = ("tenant-id", "provider", "tunnel-id")
SCHEME = "https://"
# A lowercase DNS name with two labels or more. Its last label starts with a letter, so no IPv4 form matches.
HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z](?:[a-z0-9-]*[a-z0-9])?")
LITERAL_SEGMENT = re.compile(r"[A-Za-z0-9._~-]+")
SLOT_SEGMENT = re.compile(r"\$\{ref\.([a-z0-9]+(?:-[a-z0-9]+)*)\}")
WHY = {
    "not-https": "a templated token url starts with https://",
    "host-invalid": "the host is a literal lowercase DNS name with no port, no userinfo and no slot",
    "no-path": "a templated token url has a path that holds the slot",
    "query-or-fragment": "a templated token url has no query and no fragment",
    "segment-invalid": "each literal path segment uses only unreserved characters",
    "dot-segment": "no literal path segment is '.' or '..'",
    "slot-partial": "the slot is a whole path segment, not part of one",
    "slot-expression": "the slot is ${ref.<slot>}, with no function, ${now.…} or ${random.…}",
    "slot-reserved": "the slot names a key the platform writes itself (tenant-id, provider, tunnel-id)",
    "no-slot": "a templated token url holds exactly one ${ref.<slot>}",
    "two-slots": "a templated token url holds exactly one ${ref.<slot>}",
}


class TokenUrlTemplate(NamedTuple):
    """A parsed template: the URL is prefix + value + suffix."""

    prefix: str
    slot: str
    suffix: str


def is_templated(url: str) -> bool:
    """True when a token-url is written as a template: it holds '${', so the sync never reads it as a literal."""
    return "${" in url


def canonical_host(host: str) -> bool:
    """True when the WHATWG URL parser reads the host back unchanged; an 'xn--' label must be valid punycode."""
    for label in host.split("."):
        if label.startswith("xn--"):
            try:
                label[4:].encode("ascii").decode("punycode")
            except UnicodeError:
                return False
    return True


def parse_token_url_template(text: str) -> tuple[Optional[TokenUrlTemplate], str]:
    """(template, '') for the one D1 shape, else (None, fault kind). Never raises."""
    if not isinstance(text, str) or not text.startswith(SCHEME):
        return None, "not-https"
    if re.search(r"[?#]", text):
        return None, "query-or-fragment"
    path_at = text.find("/", len(SCHEME))
    host = text[len(SCHEME):] if path_at == -1 else text[len(SCHEME):path_at]
    if not HOST.fullmatch(host) or not canonical_host(host):
        return None, "host-invalid"
    if path_at == -1 or path_at == len(text) - 1:
        return None, "no-path"
    segments = text[path_at + 1:].split("/")
    slot_index, slot = -1, ""
    for index, segment in enumerate(segments):
        ref = SLOT_SEGMENT.fullmatch(segment)
        if ref:
            if slot_index != -1:
                return None, "two-slots"
            slot_index, slot = index, ref.group(1)
            if slot in PLATFORM_VISIBLE_KEYS:
                return None, "slot-reserved"
            continue
        if segment.startswith("${") and segment.endswith("}"):
            return None, "slot-expression"
        if "${" in segment:
            return None, "slot-partial"
        if segment in (".", ".."):
            return None, "dot-segment"
        if not LITERAL_SEGMENT.fullmatch(segment):
            return None, "segment-invalid"
    if slot_index == -1:
        return None, "no-slot"
    prefix = SCHEME + host + "/" + "".join(f"{segment}/" for segment in segments[:slot_index])
    suffix = "".join(f"/{segment}" for segment in segments[slot_index + 1:])
    return TokenUrlTemplate(prefix, slot, suffix), ""

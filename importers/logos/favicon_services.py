"""Icon addresses at public favicon services, the last source when a vendor's own site gives no usable icon.

Both answer 404 for a domain they do not know, and fetch() takes only a 200, so their stand-in globe is never used.
"""


def favicon_service_urls(domain: str) -> list[str]:
    return [
        f"https://www.google.com/s2/favicons?domain={domain}&sz=128",
        f"https://icons.duckduckgo.com/ip3/{domain}.ico",
    ]

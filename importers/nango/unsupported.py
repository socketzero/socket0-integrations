"""The reason a Nango provider cannot become a manifest yet."""


class Unsupported(Exception):
    """Raised with a short, stable reason code such as 'host-chosen-at-runtime'."""

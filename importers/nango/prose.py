"""Writes the vendor and provider descriptions of a generated manifest. Nothing here is copied from Nango."""

import re
import textwrap

CATEGORY_WORDS = {"crm": "CRM", "hr": "HR", "ats": "applicant tracking", "erp": "ERP", "iam": "identity and access",
                  "dev-tools": "developer tools", "knowledge-base": "knowledge base", "e-commerce": "e-commerce",
                  "cms": "content management"}
SKIPPED_CATEGORIES = {"popular", "other", "mcp"}
AUTH_PHRASES = {
    "API_KEY": "an API key",
    "BASIC": "a user name and password sent as HTTP basic authentication",
    "OAUTH2": "an OAuth 2.0 access token from the authorization-code flow",
    "OAUTH2_CC": "an OAuth 2.0 access token from the client-credentials grant",
    "MCP_OAUTH2": "an OAuth 2.0 access token",
}
ALPHA_NOTE = "Alpha: generated from public catalog data and not yet checked against the live API."


def plain_name(display_name: str) -> str:
    """The display name without a parenthesized variant, such as 'Amplitude (MCP EU)' -> 'Amplitude'."""
    return re.sub(r"\s*\([^)]*\)", "", display_name).strip() or display_name


def wrapped(text: str) -> str:
    """One line when it fits in 110 characters, else a Markdown paragraph wrapped at 110."""
    return text if len(text) <= 110 else "\n".join(textwrap.wrap(text, 110)) + "\n"


def vendor_description(name: str, categories: list[str]) -> str:
    words = [CATEGORY_WORDS.get(c, c.replace("-", " ")) for c in categories if c not in SKIPPED_CATEGORIES]
    if not words:
        return f"{name}, an online service with a public API."
    return wrapped(f"{name}. Category: {', '.join(dict.fromkeys(words))}.")


def provider_description(display_name: str, auth_mode: str, is_mcp: bool, tenant_host: bool) -> str:
    kind = "MCP server" if is_mcp else "API"
    text = f"The {plain_name(display_name)} {kind}, authenticated with {AUTH_PHRASES[auth_mode]}."
    if tenant_host:
        text += " Each account has its own host."
    return wrapped(f"{text} {ALPHA_NOTE}")

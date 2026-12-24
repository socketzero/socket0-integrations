"""A small valid Microsoft Entra client-credentials manifest (adr/0056) as text: one directory segment in token-url."""

from tests.manifest_text import VALID

DIRECTORY = """      directory-id:
        type: string
        title: Directory (tenant) ID
        description: The Microsoft Entra directory ID of your tenant, a lowercase UUID.
        pattern: ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$
        x-sealed: false
        x-scope: edge
        x-source: user
"""
TOKEN = """  token-url: https://login.microsoftonline.com/${ref.directory-id}/oauth2/v2.0/token
  token-auth-method: client_secret_post
  default-scopes:
    - https://api.example.com/.default
"""

ENTRA = (VALID.replace("auth-type: api-key", "auth-type: oauth2-client-credentials")
         .replace("    type: object\n    properties:\n", "    type: object\n    required:\n      - directory-id\n    properties:\n")
         .replace("        const: https://api.example.com\n", "        const: https://api.example.com\n" + DIRECTORY)
         .replace("  docs: https://example.com/docs\n", "  docs: https://example.com/docs\n" + TOKEN))

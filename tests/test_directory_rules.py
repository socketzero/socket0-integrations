"""The adr/0056 token-url shape as the provider sync refuses it: one directory segment, a lowercase UUID, client credentials."""

from tests.entra_manifest_text import ENTRA
from tests.manifest_text import problems_of

URL = "https://login.microsoftonline.com/${ref.directory-id}/oauth2/v2.0/token"
UUID = "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"


def refused(tmp_path, text, words):
    problems = problems_of(tmp_path, text)
    assert any(words in problem for problem in problems), problems


def test_valid_entra_manifest_passes(tmp_path):
    assert problems_of(tmp_path, ENTRA) == []


def test_other_pattern_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(UUID, "^[a-z0-9-]{1,63}$"), "needs pattern")


def test_slot_not_required_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("    required:\n      - directory-id\n", ""), "must be required")


def test_sealed_slot_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("        x-sealed: false\n        x-scope: edge\n        x-source: user\n",
                                    "        x-sealed: true\n        x-scope: edge\n        x-source: user\n"), "x-sealed")


def test_slot_with_default_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("        x-source: user\n", "        x-source: user\n        default: 00000000-0000-0000-0000-000000000000\n", 1),
            "must not have default")


def test_part_of_a_segment_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, URL.replace("/${ref.directory-id}/", "/t-${ref.directory-id}/")), "slot-partial")


def test_two_slots_are_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, URL.replace("/oauth2/", "/${ref.directory-id}/")), "two-slots")


def test_query_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, URL + "?x=1"), "query-or-fragment")


def test_dot_segment_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, URL.replace("/oauth2/", "/../")), "dot-segment")


def test_platform_key_name_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("directory-id", "provider"), "slot-reserved")


def test_missing_auth_method_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("  token-auth-method: client_secret_post\n", ""), "declares its token-auth-method")


def test_code_grant_is_refused(tmp_path):
    text = ENTRA.replace("auth-type: oauth2-client-credentials", "auth-type: oauth2")
    assert any("only oauth2-client-credentials" in p for p in problems_of(tmp_path, text))


def test_entra_without_default_scope_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("  default-scopes:\n    - https://api.example.com/.default\n", ""), "/.default")


def test_entra_with_two_scopes_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("    - https://api.example.com/.default\n", "    - https://a.example.com/.default\n    - https://b.example.com/.default\n"),
            "/.default")


def test_entra_shared_directory_name_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, "https://login.microsoftonline.com/common/oauth2/v2.0/token"), "not 'common'")


# Finding 1: every client-credentials token-url with '${' is held to the one shape, on any host.
def test_host_slot_is_refused(tmp_path):
    text = ENTRA.replace(URL, "https://${ref.directory-id}.example.com/oauth2/token")
    refused(tmp_path, text, "host-invalid")


def test_other_host_path_slot_needs_the_uuid_pattern(tmp_path):
    text = ENTRA.replace(URL, "https://auth.example.com/${ref.directory-id}/token").replace(UUID, "^[a-z0-9-]{1,63}$")
    refused(tmp_path, text, "needs pattern")


def test_other_host_path_slot_needs_the_auth_method(tmp_path):
    text = (ENTRA.replace(URL, "https://auth.example.com/${ref.directory-id}/token")
            .replace("  token-auth-method: client_secret_post\n", ""))
    refused(tmp_path, text, "declares its token-auth-method")


def test_slot_expression_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, URL.replace("${ref.directory-id}", "${now.unix}")), "slot-expression")


def test_valid_other_host_passes(tmp_path):
    assert problems_of(tmp_path, ENTRA.replace(URL, "https://auth.example.com/${ref.directory-id}/token")) == []


# Finding 2: a platform key is never the slot, and the code grant never templates its token-url.
def test_tenant_id_slot_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("directory-id", "tenant-id"), "slot-reserved")


def test_tunnel_id_slot_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("directory-id", "tunnel-id"), "slot-reserved")


def test_code_grant_with_host_slot_is_refused(tmp_path):
    text = (ENTRA.replace("auth-type: oauth2-client-credentials", "auth-type: oauth2")
            .replace(URL, "https://${ref.directory-id}.example.com/oauth/token"))
    refused(tmp_path, text, "only oauth2-client-credentials")


# Finding 3: the host rule of core, not a looser one.
def test_ip_literal_host_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, "https://127.0.0.1/${ref.directory-id}/token"), "host-invalid")


def test_single_label_host_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, "https://localhost/${ref.directory-id}/token"), "host-invalid")


def test_empty_label_host_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, "https://auth..example.com/${ref.directory-id}/token"), "host-invalid")


def test_host_with_port_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, URL.replace(".com/", ".com:443/")), "host-invalid")


def test_uppercase_host_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, URL.replace("login.", "LOGIN.")), "host-invalid")


# Finding 4: the Entra host is read as the URL parser reads it.
LITERAL = "https://login.microsoftonline.com/contoso.onmicrosoft.com/oauth2/v2.0/token"


def test_entra_uppercase_host_still_needs_a_default_scope(tmp_path):
    text = (ENTRA.replace(URL, LITERAL.replace("login.", "LOGIN."))
            .replace("  default-scopes:\n    - https://api.example.com/.default\n", ""))
    refused(tmp_path, text, "/.default")


def test_entra_default_port_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, LITERAL.replace(".com/", ".com:443/")), "no port")


def test_entra_percent_encoded_shared_directory_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, LITERAL.replace("contoso.onmicrosoft.com", "%63ommon")), "not 'common'")


def test_entra_uppercase_shared_directory_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, LITERAL.replace("contoso.onmicrosoft.com", "Organizations")),
            "not 'organizations'")


# Finding 5: booleans are compared by type, so 0 is not false.
def test_sealed_zero_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("        x-sealed: false\n        x-scope: edge\n        x-source: user\n",
                                    "        x-sealed: 0\n        x-scope: edge\n        x-source: user\n"), "x-sealed")


# A repo-only manifest is never imported, so the sync's token-url rules do not apply to it.
def test_repo_only_manifest_with_host_slot_passes(tmp_path):
    text = (ENTRA.replace(URL, "https://${ref.directory-id}.example.com/oauth2/token")
            .replace("  docs: https://example.com/docs\n",
                     "  docs: https://example.com/docs\n  x-connectable: false\n  x-connectable-reason: The sync refuses it.\n"))
    problems = problems_of(tmp_path, text)
    assert not any("adr/0056" in problem or "directory segment" in problem for problem in problems), problems

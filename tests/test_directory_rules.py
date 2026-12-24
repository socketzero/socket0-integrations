"""The adr/0056 token-url shape: one directory segment, a lowercase UUID, only for Entra-style client credentials."""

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
    refused(tmp_path, ENTRA.replace(URL, URL.replace("/${ref.directory-id}/", "/t-${ref.directory-id}/")), "whole")


def test_two_slots_are_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, URL.replace("/oauth2/", "/${ref.directory-id}/")), "whole")


def test_query_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, URL + "?x=1"), "whole")


def test_dot_segment_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace(URL, URL.replace("/oauth2/", "/../")), "whole")


def test_platform_key_name_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("directory-id", "provider"), "platform key")


def test_missing_auth_method_is_refused(tmp_path):
    refused(tmp_path, ENTRA.replace("  token-auth-method: client_secret_post\n", ""), "written out")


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

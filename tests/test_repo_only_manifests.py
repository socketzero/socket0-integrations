"""The repo-only marker and SMART Backend Services keys: a customer-chosen host or a signed JWT needs x-connectable: false."""

from tests.manifest_text import VALID, problems_of
from tests.smart_manifest_text import SMART

FREE_PATTERN = "^https://[a-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$"


def refused(tmp_path, text, words):
    problems = problems_of(tmp_path, text)
    assert any(words in problem for problem in problems), problems


def connectable(text):
    return text.replace("  x-connectable: false\n  x-connectable-reason: The relay cannot sign client assertions yet.\n", "")


def test_valid_smart_manifest_passes(tmp_path):
    assert problems_of(tmp_path, SMART) == []


def test_customer_host_without_marker_is_refused(tmp_path):
    text = connectable(SMART).replace("  token-auth-method: private_key_jwt\n", "  token-auth-method: client_secret_post\n")
    text = text.replace("  x-token-url-discovery: smart-configuration\n  x-client-assertion-algorithms:\n    - RS384\n",
                        "  token-url: https://auth.example.com/token\n")
    refused(tmp_path, text, "only on a repo-only manifest")


def test_free_pattern_without_customer_mark_is_refused(tmp_path):
    text = VALID.replace("        const: https://api.example.com\n", f"        pattern: {FREE_PATTERN}\n")
    refused(tmp_path, text, "host labels must be fixed names")


def test_customer_host_with_other_pattern_is_refused(tmp_path):
    refused(tmp_path, SMART.replace(f"pattern: {FREE_PATTERN}", "pattern: ^https://.*$"), "it must be")


def test_customer_host_with_const_is_refused(tmp_path):
    refused(tmp_path, SMART.replace("        x-host: customer\n", "        x-host: customer\n        const: https://a.example.com\n"),
            "takes no 'const'")


def test_unknown_host_mark_is_refused(tmp_path):
    refused(tmp_path, SMART.replace("x-host: customer", "x-host: anywhere"), "the only value is 'customer'")


def test_sealed_customer_host_is_refused(tmp_path):
    refused(tmp_path, SMART.replace("        x-host: customer\n        x-source: user\n        x-sealed: false\n",
                                    "        x-host: customer\n        x-source: user\n        x-sealed: true\n"), "x-sealed: false")


def test_private_key_jwt_without_marker_is_refused(tmp_path):
    refused(tmp_path, connectable(SMART), "cannot sign a client assertion yet")


def test_marker_without_reason_is_refused(tmp_path):
    refused(tmp_path, SMART.replace("  x-connectable-reason: The relay cannot sign client assertions yet.\n", ""),
            "'x-connectable-reason' is a dependency")


def test_marker_true_is_refused(tmp_path):
    refused(tmp_path, SMART.replace("x-connectable: false", "x-connectable: true"), "x-connectable")


def test_repo_only_alpha_is_refused(tmp_path):
    refused(tmp_path, SMART.replace("  x-connectable: false\n", "  x-connectable: false\n  x-maturity: alpha\n"),
            "must not be 'alpha'")


def test_discovery_on_connectable_manifest_is_refused(tmp_path):
    text = VALID.replace("  docs: https://example.com/docs\n", "  docs: https://example.com/docs\n  x-token-url-discovery: smart-configuration\n")
    refused(tmp_path, text, "only a repo-only manifest")


def test_unknown_token_auth_method_is_refused(tmp_path):
    refused(tmp_path, SMART.replace("token-auth-method: private_key_jwt", "token-auth-method: tls_client_auth"), "token-auth-method")


def test_private_key_jwt_needs_algorithms(tmp_path):
    refused(tmp_path, SMART.replace("  x-client-assertion-algorithms:\n    - RS384\n", ""), "names the algorithms")


def test_unknown_algorithm_is_refused(tmp_path):
    refused(tmp_path, SMART.replace("    - RS384\n", "    - HS256\n"), "x-client-assertion-algorithms")


def test_algorithms_without_private_key_jwt_are_refused(tmp_path):
    text = SMART.replace("  token-auth-method: private_key_jwt\n", "  token-auth-method: client_secret_post\n")
    text = text.replace("  x-token-url-discovery: smart-configuration\n", "  token-url: https://auth.example.com/token\n")
    refused(tmp_path, text, "only with token-auth-method")


def test_private_key_jwt_needs_a_token_address(tmp_path):
    refused(tmp_path, SMART.replace("  x-token-url-discovery: smart-configuration\n", ""), "exactly one of token-url")


def test_private_key_jwt_takes_only_one_token_address(tmp_path):
    both = SMART.replace("  x-token-url-discovery: smart-configuration\n",
                         "  x-token-url-discovery: smart-configuration\n  token-url: https://auth.example.com/token\n")
    refused(tmp_path, both, "exactly one of token-url")


def test_private_key_must_be_sealed(tmp_path):
    text = SMART.replace("      private-key:\n        type: string\n        x-source: user\n        x-sealed: true\n",
                         "      private-key:\n        type: string\n        x-source: user\n        x-sealed: false\n")
    refused(tmp_path, text, "private-key")


def test_client_credentials_still_need_token_url(tmp_path):
    text = VALID.replace("  auth-type: api-key\n", "  auth-type: oauth2-client-credentials\n")
    refused(tmp_path, text, "'token-url' is a required property")

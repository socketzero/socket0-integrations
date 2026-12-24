"""Each rule of the hard check, proven on a small manifest: the valid one passes, every broken variant is refused."""

from tests.manifest_text import VALID, problems_of


def refused(tmp_path, text, words):
    problems = problems_of(tmp_path, text)
    assert any(words in problem for problem in problems), problems


def test_valid_manifest_passes(tmp_path):
    assert problems_of(tmp_path, VALID) == []


def test_flow_list_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("      operations:\n        - tools/call:list_things\n", "      operations: [tools/call:list_things]\n"), "written with []")


def test_flow_map_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("  name: example\n  description: An example vendor.", "  {name: example, description: An example vendor.}"), "written with {}")


def test_empty_list_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("  api-type: mcp\n", "  api-type: mcp\n  filters: []\n"), "leave the key out when empty")


def test_folded_text_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("      description: |\n", "      description: >-\n"), "folded text")


def test_quoted_text_with_line_breaks_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("description: An example vendor.", 'description: "An example\\nvendor."'), "not a literal block")


def test_anchor_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("  name: example\n  description: An example vendor.", "  name: &n example\n  description: An example vendor."), "anchors and aliases")


def test_repeated_key_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("  docs: https://example.com/docs\n", "  docs: https://example.com/docs\n  docs: https://example.com/other\n"), "appears twice")


def test_unknown_key_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("      read-only: true\n", "      read-only: true\n      danger: true\n"), "Additional properties")


def test_operation_without_description_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("      description: Lists the things of the account.\n", ""), "'description' is a required property")


def test_folder_must_match_provider_name(tmp_path):
    assert any("must match" in p for p in problems_of(tmp_path, VALID, folder="other"))


def test_free_base_address_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("        const: https://api.example.com\n", ""), "needs 'const'")


def test_plain_http_base_address_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("https://api.example.com", "http://api.example.com"), "plain https address")


def test_base_address_with_credentials_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("https://api.example.com", "https://user:pw@api.example.com"), "plain https address")


def test_operation_outside_every_scope_is_refused(tmp_path):
    extra = "    - id: tools/call:delete_thing\n      title: Delete a thing\n      read-only: false\n      description: Deletes one thing.\n"
    refused(tmp_path, VALID + extra, "is in no scope")


def test_scope_naming_a_missing_operation_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("        - tools/call:list_things\n", "        - tools/call:list_things\n        - tools/call:nothing\n"), "is not an operation")


def test_write_operation_in_a_read_scope_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("read-only: true", "read-only: false"), "which is not read-only")


def test_operations_without_scopes_are_refused(tmp_path):
    start, end = VALID.index("  scopes:"), VALID.index("\n  operations:") + 1
    refused(tmp_path, VALID[:start] + VALID[end:], "must group them into scopes")


def test_raw_html_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("Lists the things of the account.", "Lists <b>things</b>."), "raw HTML")


def test_placeholder_in_backticks_passes(tmp_path):
    assert problems_of(tmp_path, VALID.replace("Lists the things of the account.", "Lists things at `/things/<id>`.")) == []


def test_image_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("Lists the things of the account.", "'Lists ![x](https://example.com/x.png).'"), "images are not allowed")


def test_email_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("Lists the things of the account.", "Ask someone@example.com."), "email address")


def test_level_one_heading_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("        Lists things.\n", "        # Things\n"), "headings start at level 2")


def test_long_line_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("Lists the things of the account.", "word " * 30), "longer than 120")


def test_unformatted_file_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("  name: example\n  description: An example vendor.", "  name:   example\n  description: An example vendor."), "canonical format")


def test_duplicate_operation_id_is_refused(tmp_path):
    twin = "    - id: tools/call:list_things\n      title: Delete things\n      read-only: false\n      description: Deletes things.\n"
    refused(tmp_path, VALID + twin, "is defined twice")


def test_escaped_backtick_does_not_hide_html(tmp_path):
    refused(tmp_path, VALID.replace("Lists the things of the account.", r"Lists \` <img src=x> ` things."), "raw HTML")


def test_html_inside_a_code_span_passes(tmp_path):
    assert problems_of(tmp_path, VALID.replace("Lists the things of the account.", "Lists `<id>` things.")) == []


def test_double_backtick_span_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("Lists the things of the account.", "Lists `` <b> `` things."), "single backticks")


def test_indented_code_block_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("        Lists things.\n", "        Lists things.\n\n            <script>x</script>\n"), "indented code")


def test_unclosed_fence_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("        Does **not** change them.\n", "        ```\n        <script>x</script>\n"), "not closed")


def test_closed_fence_passes(tmp_path):
    assert problems_of(tmp_path, VALID.replace("        Does **not** change them.\n", "        ```json\n        {\"a\": \"<b>\"}\n        ```\n")) == []


def test_script_link_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("Lists the things of the account.", "'Lists [things](javascript:alert(1)).'"), "links must start with https://")


def test_reference_link_definition_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("        Lists things.\n", "        [x]: javascript:alert(1)\n"), "links must start with https://")


def test_https_link_passes(tmp_path):
    assert problems_of(tmp_path, VALID.replace("Lists the things of the account.", "Lists [things](https://example.com/things).")) == []


def test_reference_link_with_escaped_label_is_refused(tmp_path):
    text = VALID.replace("        Lists things.\n", "        Lists [things][a\\]b].\n\n          [a\\]b]: javascript:alert(1)\n")
    refused(tmp_path, text, "links must start with https://")


def test_autolink_with_other_scheme_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("        Lists things.\n", "        Lists <data:text/html,x>.\n"), "links must start with https://")


def test_html_block_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("        Lists things.\n", "        <div>\n        things\n        </div>\n"), "raw HTML")


def with_base(text, line):
    """Returns the valid manifest with its base-url 'const' line replaced by the given lines."""
    return VALID.replace("        const: https://api.example.com\n", line) if text is None else text


def test_tenant_host_pattern_passes(tmp_path):
    line = "        pattern: ^https://[a-z0-9-]+\\.example\\.com/api$\n"
    assert problems_of(tmp_path, with_base(None, line)) == []


def test_pattern_with_tenant_domain_is_refused(tmp_path):
    refused(tmp_path, with_base(None, "        pattern: ^https://api\\.[a-z0-9-]+\\.com$\n"), "last two host labels must be fixed")


def test_pattern_with_free_regex_is_refused(tmp_path):
    refused(tmp_path, with_base(None, "        pattern: ^https://.*\\.example\\.com$\n"), "host labels must be fixed")


def test_pattern_with_unescaped_dot_is_refused(tmp_path):
    refused(tmp_path, with_base(None, "        pattern: ^https://[a-z0-9-]+.example.com$\n"), "host labels must be fixed")


def test_pattern_without_anchors_is_refused(tmp_path):
    refused(tmp_path, with_base(None, "        pattern: https://[a-z0-9-]+\\.example\\.com\n"), "must start with")


def test_pattern_without_tenant_part_is_refused(tmp_path):
    refused(tmp_path, with_base(None, "        pattern: ^https://api\\.example\\.com$\n"), "use 'const'")


def test_pattern_with_free_path_is_refused(tmp_path):
    refused(tmp_path, with_base(None, "        pattern: ^https://[a-z0-9-]+\\.example\\.com/.*$\n"), "path must be fixed")


def test_const_and_pattern_together_are_refused(tmp_path):
    line = "        const: https://api.example.com\n        pattern: ^https://[a-z0-9-]+\\.example\\.com$\n"
    refused(tmp_path, with_base(None, line), "not ['const', 'pattern']")


CLIENT_CREDENTIALS = VALID.replace("auth-type: api-key", "auth-type: oauth2-client-credentials")


def test_client_credentials_with_token_url_passes(tmp_path):
    text = CLIENT_CREDENTIALS.replace("  docs: https://example.com/docs\n", "  docs: https://example.com/docs\n  token-url: https://example.com/token\n")
    assert problems_of(tmp_path, text) == []


def test_client_credentials_without_token_url_is_refused(tmp_path):
    refused(tmp_path, CLIENT_CREDENTIALS, "'token-url' is a required property")


def test_client_credentials_with_authorization_url_is_refused(tmp_path):
    extra = "  docs: https://example.com/docs\n  token-url: https://example.com/token\n  authorization-url: https://example.com/authorize\n"
    refused(tmp_path, CLIENT_CREDENTIALS.replace("  docs: https://example.com/docs\n", extra), "False schema does not allow")


def test_pattern_with_public_suffix_domain_is_refused(tmp_path):
    refused(tmp_path, with_base(None, "        pattern: ^https://[a-z0-9-]+\\.co\\.uk$\n"), "not a public suffix")


def test_pattern_under_private_suffix_is_refused(tmp_path):
    refused(tmp_path, with_base(None, "        pattern: ^https://[a-z0-9-]+\\.herokuapp\\.com$\n"), "not a public suffix")


def test_pattern_with_two_tenant_parts_under_fixed_domain_passes(tmp_path):
    line = "        pattern: ^https://[a-z0-9-]+\\.[a-z0-9-]+\\.example\\.co\\.uk$\n"
    assert problems_of(tmp_path, with_base(None, line)) == []


TENANT_TOKEN_URL = CLIENT_CREDENTIALS.replace(
    "        const: https://api.example.com\n",
    "        const: https://api.example.com\n      subdomain:\n        type: string\n        x-source: user\n        x-sealed: false\n"
    "PATTERN",
).replace("  docs: https://example.com/docs\n", "  docs: https://example.com/docs\n  token-url: https://${ref.subdomain}.example.com/token\n")


def test_unpinned_tenant_field_in_token_host_is_refused(tmp_path):
    refused(tmp_path, TENANT_TOKEN_URL.replace("PATTERN", ""), "sits in a host")


REPO_ONLY = "  x-connectable: false\n  x-connectable-reason: The provider sync refuses a token URL host per tenant.\n"


def repo_only(text):
    """The manifest marked repo-only: the reference rules still apply, the sync's token-url rules do not."""
    return text.replace("  docs: https://example.com/docs\n", "  docs: https://example.com/docs\n" + REPO_ONLY)


def test_tenant_field_pinned_to_one_label_passes_on_a_repo_only_manifest(tmp_path):
    line = "        pattern: ^[a-z0-9-]{1,63}$\n"
    assert problems_of(tmp_path, repo_only(TENANT_TOKEN_URL.replace("PATTERN", line))) == []


def test_tenant_field_in_token_host_is_refused_as_the_sync_does(tmp_path):
    line = "        pattern: ^[a-z0-9-]{1,63}$\n"
    refused(tmp_path, TENANT_TOKEN_URL.replace("PATTERN", line), "host-invalid")


def test_reference_to_missing_field_is_refused(tmp_path):
    refused(tmp_path, TENANT_TOKEN_URL.replace("PATTERN", "").replace("      subdomain:\n        type: string\n        x-source: user\n        x-sealed: false\n", ""), "is not a reference")


def test_unpinned_tenant_field_in_filter_is_refused(tmp_path):
    text = VALID.replace("        const: https://api.example.com\n",
                         "        const: https://api.example.com\n      team:\n        type: string\n        x-source: user\n        x-sealed: false\n")
    text = text.replace("  docs: https://example.com/docs\n",
                        "  filters:\n    - type: set\n      in: header\n      name: x-team\n      value: ${ref.team}\n  docs: https://example.com/docs\n")
    refused(tmp_path, text, "needs pattern")
    pinned = text.replace("        x-sealed: false\n", "        x-sealed: false\n        pattern: ^[A-Za-z0-9._~-]+$\n", 1)
    assert problems_of(tmp_path / "b", pinned) == []


def test_tenant_field_with_wide_range_pattern_is_refused(tmp_path):
    text = TENANT_TOKEN_URL.replace("PATTERN", "        pattern: ^[.-~]+$\n").replace("${ref.subdomain}.example.com/token", "auth.example.com/${ref.subdomain}")
    refused(tmp_path, text, "OAuth address")


def test_dotted_tenant_field_in_oauth_path_is_refused(tmp_path):
    text = TENANT_TOKEN_URL.replace("PATTERN", "        pattern: ^[A-Za-z0-9._~-]+$\n").replace("${ref.subdomain}.example.com/token", "auth.example.com/${ref.subdomain}/token")
    refused(tmp_path, text, "is in an OAuth address")


def test_tenant_field_without_source_fails_closed(tmp_path):
    refused(tmp_path, TENANT_TOKEN_URL.replace("PATTERN", "").replace("        x-source: user\n        x-sealed: false\n", "", 1), "sits in a host")


def test_sealed_field_in_token_address_is_refused(tmp_path):
    refused(tmp_path, TENANT_TOKEN_URL.replace("PATTERN", "").replace("        x-sealed: false\n", "        x-sealed: true\n", 1), "never goes into an OAuth address")


def test_malformed_reference_is_refused(tmp_path):
    refused(tmp_path, TENANT_TOKEN_URL.replace("PATTERN", "").replace("${ref.subdomain}", "${ref.Sub_domain}"), "reference")


def test_reference_glued_to_domain_in_token_host_is_refused(tmp_path):
    text = TENANT_TOKEN_URL.replace("PATTERN", "        pattern: ^[a-z0-9-]{1,63}$\n").replace("${ref.subdomain}.example.com", "${ref.subdomain}example.com")
    refused(tmp_path, text, "must be base-url's domain")


def test_reference_inside_a_label_left_of_the_domain_passes_on_a_repo_only_manifest(tmp_path):
    text = TENANT_TOKEN_URL.replace("PATTERN", "        pattern: ^[a-z0-9-]{1,63}$\n").replace("${ref.subdomain}.example.com", "ca-${ref.subdomain}.example.com")
    assert problems_of(tmp_path, repo_only(text)) == []


def test_token_host_on_another_domain_is_refused(tmp_path):
    text = TENANT_TOKEN_URL.replace("PATTERN", "        pattern: ^[a-z0-9-]{1,63}$\n").replace("${ref.subdomain}.example.com", "${ref.subdomain}.evil.com")
    refused(tmp_path, text, "must be base-url's domain")


def test_operation_id_with_dot_segment_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("tools/call:list_things", "GET /a/../admin"), "does not match")


def test_http_operation_id_passes(tmp_path):
    assert problems_of(tmp_path, VALID.replace("tools/call:list_things", "GET /things/{id}")) == []


def test_operation_id_with_path_parameter_dot_segment_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("tools/call:list_things", "GET /a/..;x/admin"), "does not match")


def test_operation_id_with_trailing_newline_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("  operations:\n    - id: tools/call:list_things\n", '  operations:\n    - id: "tools/call:list_things\\n"\n'), "line breaks")


def http(text, op_id):
    return text.replace("tools/call:list_things", op_id)


def test_get_that_changes_state_marked_read_only_is_refused(tmp_path):
    refused(tmp_path, http(VALID, "GET /actors/{id}/run-sync"), "changes state")


def test_credentials_in_a_plain_read_scope_are_refused(tmp_path):
    refused(tmp_path, http(VALID, "GET /workspaces/{id}/tokens"), "returns credentials")


def test_credentials_in_a_credentials_read_scope_pass(tmp_path):
    text = http(VALID, "GET /workspaces/{id}/tokens").replace("id: things.read", "id: things-credentials.read")
    assert problems_of(tmp_path, text) == []


def test_action_glued_to_a_word_is_refused_but_a_plural_list_passes(tmp_path):
    refused(tmp_path, http(VALID, "GET /collections/stopall"), "changes state")
    assert problems_of(tmp_path / "b", http(VALID, "GET /runs")) == []


def test_read_with_destination_url_input_is_refused(tmp_path):
    text = http(VALID, "GET /recordings/{id}/summary").replace(
        "      description: Lists the things of the account.\n",
        "      description: Lists the things of the account.\n      input-schema:\n        type: object\n"
        "        properties:\n          destination_url:\n            type: string\n")
    refused(tmp_path, text, "sends data")


def test_suffixed_credential_segment_in_read_scope_is_refused(tmp_path):
    refused(tmp_path, http(VALID, "GET /api/push-tokens"), "returns credentials")


def test_iam_change_outside_access_control_scope_is_refused(tmp_path):
    text = http(VALID, "POST /v2/{resource}:setIamPolicy").replace("read-only: true", "read-only: false").replace("things.read", "things.write")
    refused(tmp_path, text, "reads or changes access")
    assert problems_of(tmp_path / "b", text.replace("things.write", "access-control.write")) == []


def test_secret_bearing_resource_in_plain_read_scope_is_refused(tmp_path):
    refused(tmp_path, http(VALID, "GET /api/v1/idps/{idpId}"), "returns credentials")


def test_env_values_and_auth_config_need_a_credentials_scope(tmp_path):
    refused(tmp_path, http(VALID, "GET /v1/projects/{id}/env/{envId}"), "returns credentials")
    refused(tmp_path / "b", http(VALID, "GET /v1/projects/{ref}/config/auth"), "returns credentials")


def test_invalidate_as_get_changes_state(tmp_path):
    refused(tmp_path, http(VALID, "GET /2.0/access-tokens/{t}/invalidate"), "changes state")


def test_one_time_codes_need_a_credentials_scope(tmp_path):
    refused(tmp_path, http(VALID, "GET /users/me/zak"), "returns credentials")
    refused(tmp_path / "b", http(VALID, "GET /user_management/magic_auth/{id}"), "returns credentials")


def test_provider_name_outside_its_vendor_is_refused(tmp_path):
    refused(tmp_path, VALID.replace("vendor:\n  name: example\n", "vendor:\n  name: examplehq\n"), "does not start with vendor.name")


def test_sealed_one_is_not_sealed_in_a_filter(tmp_path):
    text = VALID.replace("        const: https://api.example.com\n",
                         "        const: https://api.example.com\n      team:\n        type: string\n        x-source: user\n        x-sealed: 1\n")
    text = text.replace("  docs: https://example.com/docs\n",
                        "  filters:\n    - type: set\n      in: header\n      name: x-team\n      value: ${ref.team}\n  docs: https://example.com/docs\n")
    problems = problems_of(tmp_path, text)
    assert problems, "x-sealed: 1 must not skip the pattern rule of a tenant-typed field"

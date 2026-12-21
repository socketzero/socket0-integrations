"""The Nango converter: addresses stay fixed, credentials map to sealed fields, and unsafe entries are refused."""

from pathlib import Path

import pytest

from importers.nango.auth_filters import auth_filters
from importers.nango.base_address import base_address
from importers.nango.manifest_builder import build_manifest
from importers.nango.naming import prefixed_vendors, vendor_name
from importers.nango.oauth_settings import oauth_address
from importers.nango.unsupported import Unsupported
from manifest_tools.host_pattern import pattern_problems

VENDOR = {"name": "example", "description": "Example."}


def test_fixed_host_becomes_const():
    assert base_address("https://api.example.com/v2").const == "https://api.example.com/v2"


def test_placeholder_in_path_cuts_the_path_and_keeps_the_host():
    assert base_address("https://api.example.com/v1/${connectionConfig.account}/x").const == "https://api.example.com/v1"


def test_tenant_subdomain_becomes_a_pattern_the_check_accepts():
    base = base_address("https://${connectionConfig.subdomain}.example.com/api")
    assert base.pattern == r"^https://[a-z0-9-]+\.example\.com/api$"
    assert pattern_problems(base.pattern) == []


@pytest.mark.parametrize("url, reason", [
    ("${connectionConfig.api_domain}/api", "host-chosen-at-runtime"),
    ("https://${connectionConfig.domain}/scim", "host-chosen-at-runtime"),
    ("https://${connectionConfig.app}.herokuapp.com", "tenant-picks-domain"),
    ("https://${connectionConfig.a || 'x'}.example.com", "conditional-template"),
    ("http://api.example.com", "not-https"),
])
def test_unsafe_base_urls_are_refused(url, reason):
    with pytest.raises(Unsupported, match=reason):
        base_address(url)


def test_api_key_header_becomes_a_sealed_reference():
    filters, tenant, secret = auth_filters({"headers": {"X-Api-Key": "${apiKey}", "accept": "application/json"}}, "API_KEY")
    assert filters == [{"type": "set", "in": "header", "name": "x-api-key", "value": "${ref.api-key}"}]
    assert secret == {"api-key"} and tenant == set()


def test_api_key_without_placement_is_refused():
    with pytest.raises(Unsupported, match="key-placement-unknown"):
        auth_filters({}, "API_KEY")


def test_oauth_token_address_on_another_domain_is_refused():
    with pytest.raises(Unsupported, match="oauth-host-chosen-at-runtime"):
        oauth_address("https://${connectionConfig.host}.evil.com/token", "example.com")


def test_google_apis_belong_to_google():
    assert vendor_name("www.googleapis.com", "google-drive") == "google"


def test_vendor_follows_the_provider_name_prefix_rule():
    assert prefixed_vendors("brexapis", ["brex", "brex-api-key"]) == {"brex": "brex", "brex-api-key": "brex"}
    assert prefixed_vendors("ashbyhq", ["ashby"]) == {"ashby": "ashby"}
    assert prefixed_vendors("atlassian", ["confluence", "jira-basic", "atlassian-admin"]) == {
        "confluence": "confluence", "jira-basic": "jira-basic", "atlassian-admin": "atlassian"}
    assert prefixed_vendors("microsoft", ["one-drive", "one-note"]) == {"one-drive": "one-drive", "one-note": "one-note"}


def test_client_credentials_manifest_has_token_url_and_no_authorization_url(tmp_path: Path):
    entry = {"display_name": "Example", "auth_mode": "OAUTH2_CC", "proxy": {"base_url": "https://api.example.com"},
             "token_url": "https://auth.example.com/token", "authorization_url": "https://auth.example.com/authorize"}
    version = build_manifest("example", "example", entry, VENDOR, tmp_path)["version"]
    assert version["token-url"] == "https://auth.example.com/token" and "authorization-url" not in version
    assert "refresh-token" not in version["config-schema"]["properties"]


def test_unsupported_auth_mode_is_refused(tmp_path: Path):
    with pytest.raises(Unsupported, match="auth-mode-two_step"):
        build_manifest("x", "x", {"auth_mode": "TWO_STEP", "proxy": {"base_url": "https://api.example.com"}}, VENDOR, tmp_path)


def test_tenant_field_in_token_host_is_pinned_to_one_label(tmp_path: Path):
    entry = {"display_name": "Example", "auth_mode": "OAUTH2", "proxy": {"base_url": "https://${connectionConfig.subdomain}.example.com"},
             "authorization_url": "https://${connectionConfig.subdomain}.example.com/authorize",
             "token_url": "https://${connectionConfig.subdomain}.example.com/token"}
    properties = build_manifest("example", "example", entry, VENDOR, tmp_path)["version"]["config-schema"]["properties"]
    assert properties["subdomain"]["pattern"] == "^[a-z0-9-]{1,63}$"


def test_tenant_field_named_like_a_key_is_sealed(tmp_path: Path):
    entry = {"display_name": "Example", "auth_mode": "API_KEY", "proxy": {"base_url": "https://api.example.com",
             "headers": {"authorization": "${apiKey}", "x-app": "${connectionConfig.app_secret}"}}}
    properties = build_manifest("example", "example", entry, VENDOR, tmp_path)["version"]["config-schema"]["properties"]
    assert properties["app-secret"]["x-sealed"] is True


def test_oauth_reference_glued_to_the_domain_is_refused():
    with pytest.raises(Unsupported, match="oauth-host-chosen-at-runtime"):
        oauth_address("https://${connectionConfig.sub}example.com/token", "example.com")


def test_oauth_reference_as_whole_label_passes():
    assert oauth_address("https://${connectionConfig.sub}.example.com/token", "example.com")[0] == "https://${ref.sub}.example.com/token"

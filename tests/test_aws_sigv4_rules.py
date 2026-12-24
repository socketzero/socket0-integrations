"""The aws-sigv4 rules (adr/0055 D3, D7, D9), proven on two small manifests: each passes, each broken variant fails."""

from tests.aws_manifest_text import GLOBAL, REGIONAL
from tests.manifest_text import VALID, problems_of

SIGNER = "      access-key-id: ${ref.access-key-id}\n"
SET_HEADER = "    - type: set\n      in: header\n      name: {name}\n      value: {value}\n"


def refused(tmp_path, text, words):
    problems = problems_of(tmp_path, text)
    assert any(words in problem for problem in problems), problems


def with_filter(text, name, value="fixed"):
    return text.replace("  docs:", SET_HEADER.format(name=name, value=value) + "  docs:", 1)


def test_global_manifest_passes(tmp_path):
    assert problems_of(tmp_path, GLOBAL) == []


def test_regional_manifest_passes(tmp_path):
    assert problems_of(tmp_path, REGIONAL) == []


def test_provider_without_signing_filter_is_refused(tmp_path):
    signer = GLOBAL.split("  filters:\n")[1].split("  docs:")[0]
    refused(tmp_path, GLOBAL.replace("  filters:\n" + signer, ""), "'filters' is a required property")


def test_two_signing_filters_are_refused(tmp_path):
    signer = GLOBAL.split("  filters:\n")[1].split("  docs:")[0]
    refused(tmp_path, GLOBAL.replace(signer, signer + signer), "expected at most 1")


def test_signing_filter_on_another_auth_type_is_refused(tmp_path):
    text = VALID.replace("  api-type: mcp\n", "  api-type: mcp\n  filters:\n    - type: aws-sigv4\n      service: sts\n"
                         "      region: us-east-1\n      access-key-id: ${ref.a}\n      secret-key: ${ref.b}\n")
    refused(tmp_path, text, "needs provider.auth-type: aws-sigv4")


def test_oauth_address_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("  docs:", "  token-url: https://sts.amazonaws.com/token\n  docs:"), "does not allow")


def test_unknown_signer_key_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace(SIGNER, SIGNER + "      session-token: ${ref.secret-key}\n"), "Additional properties")


def test_templated_service_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("service: sts", "service: ${ref.service}"), "does not match")


def test_literal_key_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace(SIGNER, "      access-key-id: AKIDEXAMPLE\n"), "does not match")


def test_unsealed_key_is_refused(tmp_path):
    text = GLOBAL.replace("      secret-key:\n        type: string\n        x-sealed: true", "      secret-key:\n        type: string\n        x-sealed: false")
    refused(tmp_path, text, "aws-sigv4 secret-key needs it declared with x-sealed: true")


def test_broker_scoped_key_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("        x-scope: edge\n", "        x-scope: broker\n", 1), "x-scope: edge")


def test_catalog_sourced_key_is_refused(tmp_path):
    text = GLOBAL.replace("        x-scope: edge\n        x-source: user\n", "        x-scope: edge\n        x-source: derived\n", 1)
    refused(tmp_path, text, "x-source: user")


def test_optional_key_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("      - secret-key\n", ""), "listed in required")


def test_both_keys_in_one_field_are_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("secret-key: ${ref.secret-key}", "secret-key: ${ref.access-key-id}"), "they are two fields")


def test_region_of_another_partition_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("region: us-east-1", "region: cn-north-1"), "region code of the aws partition")


def test_region_reference_to_another_field_is_refused(tmp_path):
    refused(tmp_path, REGIONAL.replace("region: ${ref.region}", "region: ${ref.zone}"), "does not match")


def test_region_field_without_enum_is_refused(tmp_path):
    text = REGIONAL.replace("        enum:\n          - eu-west-1\n          - us-east-1\n", "")
    refused(tmp_path, text, "with an enum of aws-partition region codes")


def test_sealed_region_field_is_refused(tmp_path):
    refused(tmp_path, REGIONAL.replace("          - us-east-1\n        x-source: user\n        x-sealed: false\n",
                                       "          - us-east-1\n        x-source: user\n        x-sealed: true\n"), "x-sealed: false")


def test_govcloud_region_in_enum_is_refused(tmp_path):
    refused(tmp_path, REGIONAL.replace("          - us-east-1\n        x-source", "          - us-gov-west-1\n        x-source"),
            "aws-partition region codes")


def test_literal_region_with_region_field_is_refused(tmp_path):
    text = REGIONAL.replace("region: ${ref.region}", "region: us-east-1")
    refused(tmp_path, text, "a literal aws-sigv4 region signs a global service")


def test_pattern_base_address_is_refused(tmp_path):
    text = GLOBAL.replace("        const: https://sts.amazonaws.com\n", "        pattern: ^https://[a-z0-9-]+\\.s3\\.amazonaws\\.com$\n")
    refused(tmp_path, text, "never a pattern")


def test_host_outside_aws_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("https://sts.amazonaws.com", "https://sts.example.com"), "not under .amazonaws.com or .api.aws")


def test_lookalike_aws_host_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("https://sts.amazonaws.com", "https://sts.amazonaws.com.evil.io"), "not under .amazonaws.com")


def test_china_host_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("https://sts.amazonaws.com", "https://sts.cn-north-1.amazonaws.com.cn"), "not under")


def test_govcloud_host_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("https://sts.amazonaws.com", "https://sts.us-gov-west-1.amazonaws.com"), "outside the aws partition")


def test_base_address_with_port_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("https://sts.amazonaws.com", "https://sts.amazonaws.com:8443"), "no port")


def test_tenant_typed_const_is_refused(tmp_path):
    refused(tmp_path, GLOBAL.replace("        x-source: derived\n", "        x-source: user\n"), "must be x-source: derived")


def test_enum_base_address_with_literal_region_is_refused(tmp_path):
    text = REGIONAL.replace("region: ${ref.region}", "region: us-east-1")
    refused(tmp_path, text, "so the base address is a const")


def test_const_base_address_with_region_reference_is_refused(tmp_path):
    text = REGIONAL.replace("        enum:\n          - https://dynamodb.eu-west-1.amazonaws.com\n"
                            "          - https://dynamodb.us-east-1.amazonaws.com\n",
                            "        const: https://dynamodb.eu-west-1.amazonaws.com\n")
    refused(tmp_path, text, "needs an enum of regional hosts")


def test_catalog_sourced_enum_is_refused(tmp_path):
    refused(tmp_path, REGIONAL.replace("amazonaws.com\n        x-source: user\n", "amazonaws.com\n        x-source: derived\n"),
            "x-source: user and must be required")


def test_enum_host_without_a_listed_region_is_refused(tmp_path):
    text = REGIONAL.replace("https://dynamodb.us-east-1.amazonaws.com", "https://dynamodb.ap-south-1.amazonaws.com")
    refused(tmp_path, text, "names none of the region enum's codes")


def test_set_filter_on_an_owned_header_is_refused(tmp_path):
    refused(tmp_path, with_filter(GLOBAL, "X-Amz-Date"), "which the aws-sigv4 signer owns")


def test_set_filter_on_another_amz_header_passes(tmp_path):
    assert problems_of(tmp_path, with_filter(GLOBAL, "x-amz-target", "DynamoDB_20120810.ListTables")) == []


def test_set_filter_on_an_owned_query_name_is_refused(tmp_path):
    text = GLOBAL.replace("  docs:", "    - type: set\n      in: query\n      name: x-amz-signature\n      value: fixed\n  docs:", 1)
    refused(tmp_path, text, "which the aws-sigv4 signer owns")


def test_set_filter_that_sends_the_secret_key_is_refused(tmp_path):
    refused(tmp_path, with_filter(GLOBAL, "x-leak", "${ref.secret-key}"), "only the signer reads it")


def test_caller_forward_of_an_owned_header_is_refused(tmp_path):
    text = GLOBAL.replace("  docs:", "  caller-forward:\n    headers:\n      - x-amz-security-token\n  docs:", 1)
    refused(tmp_path, text, "version.caller-forward.headers: 'x-amz-security-token'")


def test_caller_forward_of_an_owned_query_name_is_refused(tmp_path):
    text = GLOBAL.replace("  docs:", "  caller-forward:\n    query:\n      - X-Amz-Credential\n  docs:", 1)
    refused(tmp_path, text, "version.caller-forward.query: 'X-Amz-Credential'")


def test_caller_forward_of_the_target_header_passes(tmp_path):
    text = GLOBAL.replace("  docs:", "  caller-forward:\n    headers:\n      - x-amz-target\n  docs:", 1)
    assert problems_of(tmp_path, text) == []


def with_host(text, host, service=None):
    """GLOBAL with another const host, and the signer's service changed when one is given."""
    text = text.replace("https://sts.amazonaws.com", host)
    return text.replace("service: sts", f"service: {service}") if service else text


def test_backslash_in_the_address_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://evil.example\\\\@sts.amazonaws.com"), "plain lowercase https address")


def test_backslash_path_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://sts.amazonaws.com\\\\evil"), "plain lowercase https address")


def test_percent_encoding_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://sts.amazonaws.com/%2e%2e"), "plain lowercase https address")


def test_uppercase_host_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://STS.amazonaws.com"), "plain lowercase https address")


def test_whitespace_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "'https://sts.amazonaws.com /x'"), "plain lowercase https address")


def test_credentials_in_the_address_are_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://a@sts.amazonaws.com"), "plain lowercase https address")


def test_execute_api_host_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://abc123.execute-api.us-east-1.amazonaws.com", "execute-api"),
            "'execute-api' namespace")


def test_elb_host_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://my-lb-1.us-east-1.elb.amazonaws.com"), "'elb' namespace")


def test_ec2_compute_host_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://ec2-1-2-3-4.compute-1.amazonaws.com", "ec2"), "'compute-1' namespace")


def test_ec2_regional_compute_host_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://ec2-1-2-3-4.eu-west-1.compute.amazonaws.com", "ec2"),
            "'compute' namespace")


def test_s3_website_host_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://bucket.s3-website.us-east-1.amazonaws.com", "s3"),
            "'s3-website' namespace")


def test_old_s3_website_host_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://bucket.s3-website-us-east-1.amazonaws.com", "s3"),
            "'s3-website-us-east-1' namespace")


def test_lambda_url_host_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://abc.lambda-url.us-east-1.on.aws", "lambda"), "not under")


def test_cloudfront_host_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://d111111abcdef8.cloudfront.net"), "not under")


def test_virtual_hosted_bucket_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://mybucket.s3.amazonaws.com", "s3"), "not an endpoint of the signer")


def test_regional_virtual_hosted_bucket_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://mybucket.s3.us-east-1.amazonaws.com", "s3"),
            "not an endpoint of the signer")


def test_host_of_another_service_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://iam.amazonaws.com"), "not an endpoint of the signer's service 'sts'")


def test_extra_label_after_the_endpoint_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://sts.bucket.us-east-1.amazonaws.com"), "S3 is path-style only")


def test_path_style_s3_passes(tmp_path):
    assert problems_of(tmp_path, with_host(GLOBAL, "https://s3.amazonaws.com", "s3")) == []


def test_regional_path_style_s3_passes(tmp_path):
    assert problems_of(tmp_path, with_host(GLOBAL, "https://s3.eu-west-1.amazonaws.com", "s3")) == []


def test_regional_dynamodb_host_passes(tmp_path):
    assert problems_of(tmp_path, with_host(GLOBAL, "https://dynamodb.us-east-1.amazonaws.com", "dynamodb")) == []


def test_dual_stack_host_passes(tmp_path):
    assert problems_of(tmp_path, with_host(GLOBAL, "https://dynamodb.us-east-1.api.aws", "dynamodb")) == []


def test_mapped_endpoint_prefix_passes(tmp_path):
    assert problems_of(tmp_path, with_host(GLOBAL, "https://email.us-east-1.amazonaws.com", "ses")) == []


def test_signing_name_of_a_mapped_service_is_refused(tmp_path):
    refused(tmp_path, with_host(GLOBAL, "https://ses.us-east-1.amazonaws.com", "ses"), "expected email")

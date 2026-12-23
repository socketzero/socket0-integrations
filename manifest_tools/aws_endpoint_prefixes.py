"""The AWS endpoint prefixes the edge may sign for each SigV4 service, and the labels of namespaces customers own.

A base address host is <endpoint prefix>[.<region>].amazonaws.com (or .api.aws). Most services use their signing
name as the endpoint prefix. ENDPOINT_PREFIXES lists the reviewed services where the two differ. socket0-api
src/catalog/aws-endpoint-prefixes.ts holds the same map; change both together.
"""

ENDPOINT_PREFIXES = {
    # Amazon SES signs as 'ses' at email.<region>.amazonaws.com.
    "ses": frozenset({"email"}),
    # Amazon Pinpoint signs as 'mobiletargeting' at pinpoint.<region>.amazonaws.com.
    "mobiletargeting": frozenset({"pinpoint"}),
    # Amazon Bedrock signs every plane as 'bedrock'.
    "bedrock": frozenset({"bedrock", "bedrock-runtime", "bedrock-agent", "bedrock-agent-runtime"}),
}

# Labels under which customers name the hosts: API Gateway stages, Lambda function URLs, load balancers, EC2
# instances, S3 website buckets (s3-website.<region> and the older s3-website-<region>). The edge never signs for a
# host with one of these labels.
CUSTOMER_NAMESPACE_LABELS = frozenset({"execute-api", "lambda-url", "elb", "compute", "compute-1", "s3-website"})


def endpoint_prefixes(service) -> frozenset:
    """The endpoint prefixes the signer's service may use as the first host label."""
    return ENDPOINT_PREFIXES.get(service, frozenset({service}) if isinstance(service, str) else frozenset())


def is_customer_namespace(label: str) -> bool:
    """True for a host label of a namespace where customers own the names."""
    return label in CUSTOMER_NAMESPACE_LABELS or label.startswith("s3-website-")

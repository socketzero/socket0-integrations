"""Two small valid aws-sigv4 manifests as text: a global service (const host, literal region) and a regional one."""

KEYS = """      access-key-id:
        type: string
        x-sealed: true
        x-scope: edge
        x-source: user
      secret-key:
        type: string
        x-sealed: true
        x-scope: edge
        x-source: user
"""

TAIL = """  docs: https://example.com/docs
  scopes:
    - id: calls.write
      title: Make calls
      description: Every call of the service.
      operations:
        - POST /
  operations:
    - id: POST /
      title: Call the service
      read-only: false
      description: Calls one action of the service.
"""

GLOBAL = """vendor:
  name: example
  description: An example vendor.

provider:
  name: example
  auth-type: aws-sigv4
  description: An example AWS service at its global endpoint.

version:
  config-schema:
    type: object
    required:
      - base-url
      - access-key-id
      - secret-key
    properties:
      base-url:
        type: string
        const: https://sts.amazonaws.com
        x-source: derived
""" + KEYS + """  filters:
    - type: aws-sigv4
      service: sts
      region: us-east-1
      access-key-id: ${ref.access-key-id}
      secret-key: ${ref.secret-key}
""" + TAIL

REGIONAL = """vendor:
  name: example
  description: An example vendor.

provider:
  name: example
  auth-type: aws-sigv4
  description: An example AWS service at its regional endpoints.

version:
  config-schema:
    type: object
    required:
      - base-url
      - region
      - access-key-id
      - secret-key
    properties:
      base-url:
        type: string
        enum:
          - https://dynamodb.eu-west-1.amazonaws.com
          - https://dynamodb.us-east-1.amazonaws.com
        x-source: user
        x-sealed: false
      region:
        type: string
        pattern: ^[A-Za-z0-9._~-]+$
        enum:
          - eu-west-1
          - us-east-1
        x-source: user
        x-sealed: false
""" + KEYS + """  filters:
    - type: aws-sigv4
      service: dynamodb
      region: ${ref.region}
      access-key-id: ${ref.access-key-id}
      secret-key: ${ref.secret-key}
""" + TAIL

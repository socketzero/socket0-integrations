"""A small valid repo-only SMART Backend Services manifest as text: a customer-chosen FHIR host and a signed JWT."""

SMART = """vendor:
  name: example
  description: An example EHR vendor.

provider:
  name: example
  auth-type: oauth2-client-credentials
  description: The example FHIR API for backend apps.

version:
  config-schema:
    type: object
    required:
      - base-url
      - client-id
      - private-key
    properties:
      base-url:
        type: string
        pattern: ^https://[a-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$
        x-host: customer
        x-source: user
        x-sealed: false
      client-id:
        type: string
        x-source: user
        x-sealed: false
      private-key:
        type: string
        x-source: user
        x-sealed: true
  token-auth-method: private_key_jwt
  docs: https://example.com/docs
  x-connectable: false
  x-connectable-reason: The relay cannot sign client assertions yet.
  x-token-url-discovery: smart-configuration
  x-client-assertion-algorithms:
    - RS384
  scopes:
    - id: patients.read
      title: Read patients
      description: Reads patients.
      operations:
        - GET /Patient/{id}
  operations:
    - id: GET /Patient/{id}
      title: Read a patient
      read-only: true
      description: Reads one patient.
"""

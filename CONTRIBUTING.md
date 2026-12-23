# Contributing

Thank you for proposing an integration or a fix.

## What can be contributed

- A provider whose manifest alone is enough: a public HTTPS API with a key or OAuth credential.
- Better titles, descriptions, documentation and scopes for an existing provider.

A provider that needs a service of its own between Socket0 and the upstream cannot be added by a manifest
alone. Open an issue first.

## Repo-only manifests

A repo-only manifest is in the catalog, but no tenant can connect it yet. Use it when the relay lacks a feature
the upstream needs. Set both keys under `version`:

- `x-connectable: false`
- `x-connectable-reason`: why, with the issue that tracks the missing support.

The importer skips a repo-only manifest, and it must not carry `x-maturity: alpha`. Only a repo-only manifest
may use these keys:

- `token-auth-method: private_key_jwt`: SMART Backend Services. The client signs a JWT client assertion with a
  key that the tenant holds. Declare `client-id` (`x-sealed: false`) and `private-key` (`x-sealed: true`), both
  `x-source: user`. List the accepted algorithms in `x-client-assertion-algorithms` (`RS384`, `ES384`).
- `x-token-url-discovery: smart-configuration`: the token address is the `token_endpoint` of
  `<base-url>/.well-known/smart-configuration`. Use it instead of `token-url`.
- `x-host: customer` on `base-url`: each customer, for example each hospital, has its own host. The pattern
  must be exactly `^https://[a-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$`, with `x-source: user` and
  `x-sealed: false`.

## Before you open a pull request

1. Put the manifest at `integrations/<provider-name>/manifest.yaml`; the folder name equals `provider.name`.
2. Run `python -m manifest_tools.format`, then `python -m manifest_tools.check`. Both must be clean.
3. Link the upstream API's own documentation for every address, header and scope you add.

## What a reviewer looks at

- **Where secrets go.** Any change to `base-url`, `filters`, `authorization-url` or `token-url` decides where
  a sealed credential is sent. It needs the upstream's documentation as proof.
- **Scopes.** Moving an operation between scopes changes what an existing key may do.
- **Descriptions.** AI clients read them. They describe what the operation does and nothing else: no
  instructions to the reader, no links to other sites.

A manifest never holds a real key, token, password or personal data.

# Contributing

Thank you for proposing an integration or a fix.

## What can be contributed

- A provider whose manifest alone is enough: a public HTTPS API with a key or OAuth credential.
- Better titles, descriptions, documentation and scopes for an existing provider.

A provider that needs a service of its own between Socket0 and the upstream cannot be added by a manifest
alone. Open an issue first.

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

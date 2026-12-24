# Socket0 integrations

The public catalog of [Socket0](https://socket0.com) integrations. One YAML manifest describes one provider:
the upstream API, the credential it accepts, the operations a caller may use and the scopes they group into.

```
integrations/<provider-name>/manifest.yaml
schema/manifest.schema.yaml
```

## What a manifest holds

| Part | Answers |
|------|---------|
| `vendor` | Whose API is this? Several providers may share one vendor. |
| `provider` | Which door into that API: its name, `auth-type` (`api-key`, `basic`, `oauth2`, `oauth2-client-credentials`, `aws-sigv4`) and what the credential is. |
| `version.config-schema` | What a connection stores. `base-url` is fixed here (`const` or `enum`): it is the only place a sealed secret may be sent. |
| `version.scopes` | Named groups of operations that a key or a connection can be limited to. |
| `version.operations` | Every operation, with a `title`, a `description` for AI clients, optional `documentation` for people and its `input-schema`. |
| `version.filters`, `caller-forward` | How the edge shapes the outbound call. |

## Format rules

These are checked on every pull request, and a pull request that fails cannot merge.

- **YAML only, written as a tree.** No `{}` and no `[]` anywhere. An empty list or map is left out.
- **One canonical format.** `python -m manifest_tools.format` writes it; the check fails on any other spelling.
- **Text with line breaks is Markdown in a literal block (`|`).** Folded text (`>`) is refused. No raw HTML,
  no images, no email addresses, headings from `##`, lines up to 120 characters. Put placeholders such as
  `<id>` in backticks.
- **Every operation is documented and scoped.** It has a title and a description, belongs to at least one
  scope, and a scope whose id ends in `.read` holds only read-only operations.
- **The base address is fixed.** A plain `https` address under `const` or `enum`. A provider with one host per
  tenant uses `pattern` instead: the tenant may pick a subdomain label (`[a-z0-9-]+`), but the domain and the
  path stay fixed, for example `^https://[a-z0-9-]+\.example\.com/api$`.
- **An `aws-sigv4` provider signs at the edge.** It has one `aws-sigv4` filter, and its `service` is fixed text.
  Its `access-key-id` and its `secret-key` each point to a different sealed field (`x-scope: edge`,
  `x-source: user`, required). A global service has a `const` base address and a fixed region, for example
  `us-east-1`. A regional service has an `enum` of regional hosts and a `region` field with an `enum` of region
  codes, and the tenant selects the two. Each host is in `.amazonaws.com` or `.api.aws`. China and GovCloud
  are not permitted. No other filter writes a name of the signer: `x-amz-date`, `X-Amz-Signature` and the other
  names of `adr/0055` D7. No other filter sends the secret key.

## Check locally

```sh
pip install -r requirements.txt
python -m manifest_tools.format   # rewrite manifests in the canonical format
python -m manifest_tools.check    # the same check the pull request runs
python -m pytest -q               # the checks' own tests
```

Or install the hooks once with `pre-commit install`.

## Example

```yaml
scopes:
  - id: invoices.read
    title: Read invoices
    description: |
      Invoices that sellers reported with your tax number.

      Does **not** include receipts you issued yourself.
    operations:
      - tools/call:list_invoices_as_buyer
```

See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## Generated manifests

Most manifests are generated from the facts in Nango's open provider list (hosts, auth modes, OAuth addresses,
scopes, documentation links). The generator writes its own text and copies none of Nango's.

```sh
git clone --depth 1 https://github.com/NangoHQ/nango.git /tmp/nango
python -m importers.nango --nango /tmp/nango --report skipped.csv
```

A generated manifest carries `x-maturity: alpha`: it is not yet checked against the live API and has no
operations. The generator never changes a manifest without that mark.

Operations come from the vendor's own OpenAPI or Swagger description when there is one:

```sh
python -m importers.openapi <provider> https://vendor.example/openapi.json
```

It writes `METHOD /path` operations relative to `base-url`, one `.read` and one `.write` scope per tag, and the
spec address in `x-operations-source`.

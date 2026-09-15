# Live Credential Contract

## Purpose

This document defines the canonical credential boundary for controlled Facebook and Instagram live activation in the MRHOMES Marketing Agent.

It does not activate a provider, publish content, or store secret material.

## Canonical principle

Runtime publishing uses `credential_ref` as the canonical secret reference.

Secret material such as access tokens and app secrets must remain behind the runtime secret-provider boundary. Secret values must not be stored in application logs, database audit payloads, console output, API responses, diagnostic reports, or Git-tracked files.

## Canonical credential model

### Shared / Meta

| Field | Classification | Purpose |
|---|---|---|
| `credential_ref` | Reference | Points to secret material managed by the runtime secret provider |
| `app_secret` | Secret material | Provider-side Meta application secret; never exposed by precheck |

### Facebook

| Field | Classification | Purpose |
|---|---|---|
| `credential_ref` | Reference | Resolves Facebook publishing secret material |
| `page_id` | Production identity | Expected Facebook Page identity |
| `access_token` | Secret material | Resolved only through the credential provider |

### Instagram

| Field | Classification | Purpose |
|---|---|---|
| `credential_ref` | Reference | Resolves Instagram publishing secret material |
| `instagram_account_id` | Production identity | Expected Instagram professional account identity |
| `access_token` | Secret material | Resolved only through the credential provider |

## Canonical precheck environment names

The read-only precheck uses only reference and identity fields.

```text
MARKETING_META_CREDENTIAL_REF
MARKETING_FACEBOOK_CREDENTIAL_REF
MARKETING_FACEBOOK_PAGE_ID
MARKETING_INSTAGRAM_CREDENTIAL_REF
MARKETING_INSTAGRAM_ACCOUNT_ID
```

These variables must contain references or identifiers only. Do not place raw access tokens or app secrets in these fields.

## Secret-provider boundary

The following values are classified as secret material and are deliberately excluded from `tools/live_credential_precheck.py`:

```text
access_token
app_secret
page_access_token
client_secret
```

They must be resolved by the existing runtime credential/secret-provider path from `credential_ref`.

## Activation guards

Live activation must continue to require the existing governance and safety gates:

1. `credential_ref` is present and resolvable.
2. Provider is explicitly enabled for live operation.
3. Production identity matches the approved Facebook Page or Instagram account.
4. Canary target is registered and approved.
5. Canary verification succeeds.
6. CEO approval is present where required by the current activation flow.
7. Production promotion is explicit.
8. Publishing runtime remains auditable and idempotent.

A successful credential precheck does **not** bypass any of these guards.

## Read-only precheck

Run from Git Bash:

```bash
cd "/d/03. Marketing Agent/phase1/dashboard"
py tools/live_credential_precheck.py
```

Facebook only:

```bash
py tools/live_credential_precheck.py --channel facebook
```

Instagram only:

```bash
py tools/live_credential_precheck.py --channel instagram
```

The precheck outputs only:

- canonical field name,
- environment-variable name,
- whether it is configured,
- per-channel readiness,
- overall readiness.

It does not print values.

## Readiness interpretation

`PASS` means the canonical reference and identity inputs needed to begin the next controlled activation phase are present.

`BLOCKED` means at least one required reference or production identity is absent.

Neither state performs provider authentication, credential validation against Meta, network access, canary publishing, or production publishing.

## Prohibited practices

Do not:

- commit raw tokens or app secrets;
- paste secret values into issue reports, chat logs, or screenshots;
- store resolved secret material in SQLite or application audit tables;
- print secret values from diagnostics;
- bypass `credential_ref` by wiring tokens directly into publisher adapters;
- activate live delivery solely because the precheck returns `PASS`.

## Next controlled phase

After this contract and precheck are committed and validated, the next phase may verify that the required references and identities are configured.

Actual secret resolution, provider authentication, canary delivery, and production promotion remain separate controlled phases.

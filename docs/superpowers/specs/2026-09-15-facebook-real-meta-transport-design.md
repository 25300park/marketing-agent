# Facebook Real Meta Transport Design

## 1. Purpose

Implement the first real external delivery path for the MRHOMES Marketing Agent by adding a Facebook Page publishing transport that integrates with the existing governed publishing runtime.

This design intentionally limits scope to Facebook first. Instagram real transport remains out of scope until the Facebook implementation is validated as the reference implementation.

## 2. Current State

The repository already contains:

- publisher runtime and adapter registry;
- QA / CEO approval gates;
- idempotency and duplicate protection;
- retry coordination;
- delivery receipts;
- reconciliation and recovery;
- audit evidence;
- Facebook production activation facade;
- Facebook mock publisher adapter;
- credential resolver and runtime secret provider;
- production identity and canary governance.

The missing capability is the final real Meta Graph network transport.

The current Facebook production activation adapter is fail-closed and raises `FACEBOOK_REAL_TRANSPORT_UNAVAILABLE` rather than performing a real network request.

## 3. Architecture Decision

Do not replace or duplicate the current publisher runtime.

Add one narrow transport layer below the existing Facebook production activation facade.

```text
Publisher Runtime
  -> Approval / Publisher Gate
  -> Idempotency / Retry
  -> Facebook Production Activation Facade
  -> Facebook Real Publisher Adapter
  -> Facebook Graph Transport
  -> Meta Graph API
  -> Normalized Provider Result
  -> Existing Delivery Receipt / Reconciliation / Audit
```

The transport layer must not create its own queue, approval system, retry engine, receipt store, or audit subsystem.

## 4. New Components

### 4.1 `facebook_graph_transport.py`

Responsibility:

- own the HTTP boundary to Meta Graph API;
- build and execute the Facebook Page publishing HTTP request;
- enforce request timeout;
- parse provider responses;
- normalize provider errors;
- never log or return credential material.

It must be independently testable with an injected HTTP client or transport function.

It must not know about CEO approval, queue claims, retry schedules, or database persistence.

### 4.2 `facebook_real_publisher_adapter.py`

Responsibility:

- implement the existing publisher adapter contract for Facebook live execution;
- receive already-approved and already-prepared publish requests;
- resolve the Page identity and credential from the existing execution context;
- call `facebook_graph_transport.py`;
- convert the transport result into the repository's existing publish-result / receipt shape;
- remain fail-closed when live requirements are incomplete.

It must not perform credential persistence or bypass the existing `credential_resolver.py`.

## 5. Reused Existing Components

The implementation must reuse these existing capabilities rather than create replacements:

- `publisher_execution_engine.py`
- `publishing_execution_service.py`
- `publisher_adapter.py`
- `publisher_adapter_registry.py`
- `delivery_receipt_service.py`
- `publishing_retry_coordinator.py`
- `publishing_reconciliation_service.py`
- `publishing_recovery_coordinator.py`
- `publish_state_service.py`
- `live_publishing_safety_service.py`
- `live_preflight_service.py`
- `live_publish_confirm_service.py`
- `facebook_production_activation_service.py`
- `credential_resolver.py`
- `runtime_secret_provider.py`

## 6. Facebook Transport Contract

The canonical high-level operation is:

```python
publish_page_post(
    *,
    credential: str,
    page_id: str,
    prepared_payload: dict,
    idempotency_key: str,
    timeout_seconds: float,
) -> FacebookTransportResult
```

`credential` is an opaque secret string resolved from `credential_ref`.

`page_id` is the already-verified Facebook Page numeric ID.

`prepared_payload` is the already-approved provider-ready payload.

`idempotency_key` is supplied by the existing runtime and must remain traceable through the result.

`timeout_seconds` is explicit and bounded.

The transport result must contain only non-secret provider data.

## 7. Initial Publishing Scope

The first implementation is intentionally minimal.

Supported:

- Facebook Page text post;
- Facebook Page link post when a prepared link is present;
- Facebook Page photo post only if the current prepared payload contract already provides a supported hosted-media URL.

Not in first implementation:

- video upload;
- reels;
- stories;
- multi-photo carousel;
- comments/replies;
- deletion/editing;
- insights retrieval;
- ad creation;
- scheduled Page publishing implemented directly by the transport.

If existing prepared-payload contracts do not safely support photo posting, photo support must remain fail-closed rather than introduce a new asset-hosting subsystem.

## 8. Provider Endpoint Boundary

The real transport owns Meta Graph API endpoint construction.

For a normal Page feed post, the transport will use the Page identity as the provider resource and perform the equivalent of a Page feed publish operation.

The exact Graph API version must be centralized in the transport configuration rather than repeated across callers.

No caller outside the transport module may hard-code Graph API URLs.

## 9. Credential Rules

The adapter receives only an opaque resolved secret value.

Credential references remain in the existing form:

```text
credential-ref://facebook/page-publisher-primary
```

The secret-provider env name remains derived by the current resolver:

```text
MRHOMES_CRED_FACEBOOK_PAGE_PUBLISHER_PRIMARY
```

The transport must never:

- print the credential;
- include it in exceptions;
- include it in receipts;
- include it in audit payloads;
- persist it to SQLite;
- return it to the console or API.

## 10. Live Safety Gates

A real network request is allowed only when all existing upstream gates have passed.

Required conditions include:

- explicit live execution mode;
- Facebook live provider enabled;
- valid `credential_ref`;
- credential successfully resolved;
- production Page identity verified;
- approved canary target where canary mode is required;
- required approval state present;
- publisher gate passed;
- idempotency key present;
- current production safety policy permits delivery.

The new transport must not implement alternate ways around these gates.

## 11. Error Normalization

Provider/network failures must be normalized into existing runtime semantics.

Required categories:

```text
AUTH_ERROR
INSUFFICIENT_SCOPE
RATE_LIMIT
TRANSIENT_5XX
INVALID_PAYLOAD
IDENTITY_MISMATCH
PERMANENT_PROVIDER_ERROR
NETWORK_TIMEOUT
NETWORK_ERROR
```

The adapter must mark retryability explicitly.

Retryable examples:

- rate limit;
- timeout;
- transient provider 5xx;
- temporary network failure.

Non-retryable examples:

- invalid credential;
- insufficient scope;
- Page identity mismatch;
- invalid payload;
- permanent provider rejection.

Raw access tokens and secret-bearing provider error payloads must be sanitized before evidence or audit recording.

## 12. Normalized Success Result

Successful Facebook delivery must return a normalized result compatible with the existing publisher runtime.

Required result evidence:

```text
provider = FACEBOOK
delivery_status = CONFIRMED or existing canonical equivalent
execution_mode = LIVE
network_used = True
provider_post_id
idempotency_key
receipt_metadata
```

`receipt_metadata` may contain only audit-safe provider information.

## 13. Idempotency

The new adapter must use the idempotency key created by the existing runtime.

It must not generate a second independent idempotency mechanism.

Before a second live request is attempted, existing runtime duplicate/idempotency protections must remain authoritative.

If Meta does not expose a native idempotency facility for the specific publishing operation, the repository's existing execution-attempt and receipt state remains the protection boundary.

## 14. Retry and Recovery

The transport performs one bounded HTTP attempt per adapter invocation.

It must not contain its own retry loop.

Retry scheduling belongs to `publishing_retry_coordinator.py`.

Recovery belongs to the existing recovery and reconciliation components.

This keeps retry counts, evidence, and state transitions centralized.

## 15. Delivery Receipt

On confirmed delivery, the adapter must provide enough normalized evidence for the existing receipt service to persist the external outcome.

Minimum fields:

- provider;
- provider post ID;
- channel;
- execution mode;
- network used;
- idempotency / execution-attempt reference;
- provider response classification;
- timestamp if already supported by the canonical receipt contract.

No secret material may enter the receipt.

## 16. HTTP Client Boundary

The HTTP layer must be injectable for tests.

Production code should expose a small callable/client interface rather than importing network behavior directly throughout the adapter.

Example conceptual boundary:

```python
class FacebookGraphTransport:
    def publish_page_post(...): ...
```

Tests must use a fake transport/client and must not require external Meta access.

The project must not make a real Meta network call during implementation or regression testing.

## 17. Testing Strategy

Implementation follows TDD.

Required test groups:

1. request construction;
2. Page ID placement;
3. credential sent only to HTTP boundary and never included in normalized result;
4. success response normalization;
5. provider post ID extraction;
6. timeout normalization;
7. 401/invalid-token normalization;
8. insufficient-scope normalization;
9. rate-limit normalization;
10. provider 5xx normalization;
11. invalid-payload normalization;
12. fail-closed behavior when credential or Page identity is absent;
13. adapter-to-existing-runtime result compatibility;
14. no duplicated retry logic;
15. no external network use in tests;
16. existing mock publishing behavior unchanged;
17. existing critical verification remains green.

## 18. Canary Strategy

Real delivery will not be enabled automatically by merging the transport.

After implementation:

1. all unit/integration tests pass;
2. mock path regression passes;
3. credential resolution is tested read-only;
4. Facebook identity is verified;
5. a canary preflight is completed without delivery;
6. user gives a separate explicit approval for the first real canary post.

No canary or production post is permitted before that separate approval.

## 19. Rollback

Rollback must be simple:

- disable the Facebook real provider / live flag;
- preserve existing mock path;
- leave existing queues, receipts, audit, and governance intact;
- no database migration should be required for the transport itself unless an existing canonical receipt contract proves insufficient.

A database schema change is out of scope unless implementation evidence shows it is unavoidable.

## 20. Non-Goals

This phase does not implement:

- Instagram real transport;
- new approval workflows;
- new queue infrastructure;
- new retry infrastructure;
- new receipt persistence;
- new audit systems;
- new asset hosting;
- new credential storage;
- Meta app creation or permission approval;
- actual production publishing during implementation.

## 21. Completion Criteria

The Facebook real transport implementation is ready for canary preflight only when:

- production transport code exists;
- production adapter is wired through the existing publisher contract;
- all new tests pass;
- existing critical verify scripts pass;
- repository health passes;
- mock behavior remains unchanged;
- live path remains fail-closed without explicit live authorization;
- no secret values are logged or persisted;
- no real external delivery occurred during implementation;
- a separate canary approval is still required.

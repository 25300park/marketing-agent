# Facebook Real Meta Transport Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a production Facebook Page publishing transport that integrates with the existing governed publisher runtime while preserving existing approval, retry, receipt, reconciliation, audit, and fail-closed behavior.

**Architecture:** Keep the current publisher runtime authoritative. Add a narrow HTTP transport in `facebook_graph_transport.py` and a Facebook live publisher adapter in `facebook_real_publisher_adapter.py`; wire the adapter through the existing registry/runtime without creating new queues, retry loops, receipt stores, or approval systems.

**Tech Stack:** Python 3.12, existing publisher runtime, existing credential resolver / secret provider, stdlib or repository-standard HTTP boundary, existing pytest-style test modules.

**Spec:** `docs/superpowers/specs/2026-09-15-facebook-real-meta-transport-design.md`

## Global Constraints

- Facebook only; Instagram real transport remains out of scope.
- No real Meta API call during implementation or automated tests.
- No actual Facebook post during implementation.
- No secret value may be logged, persisted, returned in receipts, or printed by tests.
- Existing publisher runtime remains authoritative for approval, idempotency, retry, receipt, reconciliation, and audit.
- Transport performs one bounded HTTP attempt per invocation and contains no internal retry loop.
- Existing mock Facebook publishing behavior must remain unchanged.
- Live execution remains fail-closed unless current live authorization and safety gates have already passed.
- A separate explicit user approval is required before the first real canary post.
- No database schema change unless implementation evidence proves the existing canonical receipt contract is insufficient.
- Do not use `git add .`, `git clean`, `git reset --hard`, `git restore .`, or `git checkout .`.

---

## File Structure

### New files

- `facebook_graph_transport.py`
  - Owns Graph API endpoint construction, one bounded HTTP call, timeout handling, response parsing, and provider-error normalization.
  - Contains no approval, retry scheduling, receipt persistence, or credential storage logic.

- `facebook_real_publisher_adapter.py`
  - Implements the live Facebook publisher adapter boundary expected by the existing runtime.
  - Receives already-approved runtime input, invokes `facebook_graph_transport.py`, and converts transport output into the existing canonical publish-result shape.

- `tests/phase19/test_facebook_graph_transport.py`
  - Unit tests for request construction, success normalization, timeout, auth, scope, rate-limit, provider 5xx, invalid payload, and secret redaction.

- `tests/phase19/test_facebook_real_publisher_adapter.py`
  - Unit/integration tests for adapter fail-closed behavior, live request mapping, idempotency propagation, canonical result compatibility, and no secret leakage.

- `tests/phase19/test_facebook_real_transport_runtime_wiring.py`
  - Tests registry/runtime wiring, mock regression, live fail-closed default, and reuse of existing retry/receipt/idempotency/approval boundaries.

### Existing files expected to be modified

- `publisher_adapter_registry.py`
  - Register the real Facebook adapter under the existing live/provider selection boundary.

- `publishing_execution_service.py`
  - Only if required to select the registered live Facebook adapter using existing execution-mode/provider semantics.
  - Do not duplicate execution policy.

- `facebook_production_activation_adapter.py`
  - Replace only the current `FACEBOOK_REAL_TRANSPORT_UNAVAILABLE` terminal boundary with delegation to the new real publisher adapter, while preserving existing activation checks.

- `docs/operations/LIVE_CREDENTIAL_CONTRACT.md`
  - Add the confirmed Facebook real-transport credential usage note only if implementation changes the operational instructions.
  - No secret values.

---

### Task 1: Lock the Transport Contract With Failing Tests

**Files:**
- Create: `tests/phase19/test_facebook_graph_transport.py`
- Create later in this task: `facebook_graph_transport.py`

**Interfaces:**
- Produces:
  - `FacebookTransportResult`
  - `FacebookTransportError`
  - `FacebookGraphTransport.publish_page_post(...)`
- Consumes:
  - opaque `credential: str`
  - verified `page_id: str`
  - provider-ready `prepared_payload: dict`
  - existing `idempotency_key: str`
  - explicit `timeout_seconds: float`

- [ ] **Step 1: Write the failing transport-contract tests**

Create `tests/phase19/test_facebook_graph_transport.py` with tests equivalent to:

```python
from facebook_graph_transport import (
    FacebookGraphTransport,
    FacebookTransportError,
)

class FakeHttpClient:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def post(self, url, *, data, timeout):
        self.calls.append({
            "url": url,
            "data": dict(data),
            "timeout": timeout,
        })
        return self.response


def test_publish_page_post_builds_page_feed_request_without_exposing_secret():
    client = FakeHttpClient(
        {"status_code": 200, "json": {"id": "123_456"}}
    )
    transport = FacebookGraphTransport(
        http_client=client,
        graph_base_url="https://graph.facebook.com",
        graph_api_version="vXX.X",
    )

    result = transport.publish_page_post(
        credential="SECRET_TOKEN_VALUE",
        page_id="123",
        prepared_payload={"message": "hello"},
        idempotency_key="idem-1",
        timeout_seconds=10.0,
    )

    assert client.calls[0]["url"].endswith("/vXX.X/123/feed")
    assert client.calls[0]["data"]["message"] == "hello"
    assert client.calls[0]["data"]["access_token"] == "SECRET_TOKEN_VALUE"
    assert result.provider_post_id == "123_456"
    assert "SECRET_TOKEN_VALUE" not in repr(result)
```

Also add failing cases for:
- missing credential;
- missing `page_id`;
- missing idempotency key;
- timeout;
- HTTP 401 / invalid token;
- insufficient scope;
- rate limit;
- provider 5xx;
- invalid payload;
- permanent provider error.

- [ ] **Step 2: Run the new test file and verify RED**

Run:

```bash
py -m pytest tests/phase19/test_facebook_graph_transport.py -q
```

Expected: FAIL because `facebook_graph_transport` does not exist.

- [ ] **Step 3: Implement the minimal transport types and success path**

Create `facebook_graph_transport.py` with:

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FacebookTransportResult:
    provider: str
    provider_post_id: str
    network_used: bool
    idempotency_key: str
    receipt_metadata: dict[str, Any]


class FacebookTransportError(RuntimeError):
    def __init__(
        self,
        *,
        category: str,
        retryable: bool,
        safe_message: str,
        status_code: int | None = None,
    ):
        super().__init__(safe_message)
        self.category = category
        self.retryable = retryable
        self.safe_message = safe_message
        self.status_code = status_code


class FacebookGraphTransport:
    def __init__(
        self,
        *,
        http_client,
        graph_base_url: str,
        graph_api_version: str,
    ):
        self.http_client = http_client
        self.graph_base_url = graph_base_url.rstrip("/")
        self.graph_api_version = graph_api_version.strip("/")

    def publish_page_post(
        self,
        *,
        credential: str,
        page_id: str,
        prepared_payload: dict,
        idempotency_key: str,
        timeout_seconds: float,
    ) -> FacebookTransportResult:
        if not credential:
            raise FacebookTransportError(
                category="AUTH_ERROR",
                retryable=False,
                safe_message="Facebook credential is required.",
            )
        if not page_id:
            raise FacebookTransportError(
                category="IDENTITY_MISMATCH",
                retryable=False,
                safe_message="Facebook Page identity is required.",
            )
        if not idempotency_key:
            raise FacebookTransportError(
                category="INVALID_PAYLOAD",
                retryable=False,
                safe_message="Idempotency key is required.",
            )

        url = (
            f"{self.graph_base_url}/"
            f"{self.graph_api_version}/{page_id}/feed"
        )
        data = dict(prepared_payload)
        data["access_token"] = credential

        response = self.http_client.post(
            url,
            data=data,
            timeout=timeout_seconds,
        )
        return self._normalize_response(
            response=response,
            idempotency_key=idempotency_key,
        )
```

Do not add retry logic.

- [ ] **Step 4: Implement response and error normalization**

Add private helpers that:
- extract provider post ID from successful JSON;
- normalize timeout to `NETWORK_TIMEOUT`, retryable;
- normalize network failures to `NETWORK_ERROR`, retryable;
- normalize 401 / token errors to `AUTH_ERROR`, non-retryable;
- normalize permission errors to `INSUFFICIENT_SCOPE`, non-retryable;
- normalize rate-limit responses to `RATE_LIMIT`, retryable;
- normalize 5xx to `TRANSIENT_5XX`, retryable;
- normalize malformed provider payload to `INVALID_PAYLOAD`, non-retryable;
- normalize other permanent provider failures to `PERMANENT_PROVIDER_ERROR`.

Never include the credential value in `safe_message`, `receipt_metadata`, `repr(result)`, or exception text.

- [ ] **Step 5: Run transport tests and verify GREEN**

Run:

```bash
py -m pytest tests/phase19/test_facebook_graph_transport.py -q
```

Expected: all tests PASS.

- [ ] **Step 6: Run diff safety**

Run:

```bash
git diff --check
```

Expected: PASS.

- [ ] **Step 7: Commit Task 1**

```bash
git add -- facebook_graph_transport.py tests/phase19/test_facebook_graph_transport.py
git diff --cached --name-only
git diff --cached --check
git commit -m "feat: add facebook graph transport"
```

---

### Task 2: Implement the Real Facebook Publisher Adapter

**Files:**
- Create: `facebook_real_publisher_adapter.py`
- Create: `tests/phase19/test_facebook_real_publisher_adapter.py`
- Read: `publisher_adapter.py`
- Read: `facebook_production_activation_adapter.py`
- Read: `publishing_execution_service.py`

**Interfaces:**
- Consumes:
  - the repository's existing publisher request/job contract;
  - resolved opaque credential;
  - verified Page identity;
  - runtime idempotency/execution-attempt key.
- Produces:
  - the existing canonical publish-result shape expected by `publishing_execution_service.py`;
  - no new persistence model.

- [ ] **Step 1: Read and freeze the current canonical adapter/result interface**

Inspect:

```bash
grep -n "class .*Adapter\|def execute\|def execute_live\|def capabilities\|validate_publish_result" \
publisher_adapter.py publishing_execution_service.py facebook_production_activation_adapter.py
```

Record exact method signatures in the test file comments before implementing.

- [ ] **Step 2: Write failing adapter tests**

Create `tests/phase19/test_facebook_real_publisher_adapter.py`.

Cover:
- adapter capabilities advertise Facebook live support only where current contracts permit;
- missing credential fails closed;
- missing verified Page ID fails closed;
- missing idempotency/execution-attempt key fails closed;
- adapter invokes injected `FacebookGraphTransport` once;
- adapter does not retry internally;
- provider post ID maps into the existing result shape;
- `network_used=True` for confirmed live transport;
- secret value is absent from result/audit-safe metadata;
- `FacebookTransportError.retryable` maps into existing runtime retry semantics.

Use a fake transport:

```python
class FakeFacebookTransport:
    def __init__(self, result=None, error=None):
        self.calls = []
        self.result = result
        self.error = error

    def publish_page_post(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.result
```

- [ ] **Step 3: Run adapter tests and verify RED**

```bash
py -m pytest tests/phase19/test_facebook_real_publisher_adapter.py -q
```

Expected: FAIL because `facebook_real_publisher_adapter.py` does not exist.

- [ ] **Step 4: Implement the minimal adapter**

Create `facebook_real_publisher_adapter.py`.

Follow the exact existing adapter interface discovered in Step 1.

The adapter must:
- accept already-resolved credential from the existing execution path;
- use existing Facebook production identity/activation evidence;
- call only `FacebookGraphTransport`;
- convert transport success/failure into existing canonical result/error shapes;
- not call Meta directly;
- not persist receipts;
- not schedule retry;
- not perform approval checks already owned upstream.

- [ ] **Step 5: Run adapter tests and verify GREEN**

```bash
py -m pytest tests/phase19/test_facebook_real_publisher_adapter.py -q
```

Expected: PASS.

- [ ] **Step 6: Commit Task 2**

```bash
git add -- facebook_real_publisher_adapter.py tests/phase19/test_facebook_real_publisher_adapter.py
git diff --cached --check
git commit -m "feat: add facebook real publisher adapter"
```

---

### Task 3: Wire the Adapter Through Existing Runtime Selection

**Files:**
- Modify: `publisher_adapter_registry.py`
- Modify only if required: `publishing_execution_service.py`
- Modify: `facebook_production_activation_adapter.py`
- Create: `tests/phase19/test_facebook_real_transport_runtime_wiring.py`

**Interfaces:**
- Consumes:
  - existing provider/channel selection;
  - existing `execution_mode=LIVE`;
  - existing Facebook activation facade.
- Produces:
  - selection of the real Facebook adapter only under the current live path.

- [ ] **Step 1: Write failing runtime-wiring tests**

Test:
- mock execution still selects current Facebook mock adapter;
- non-live execution never selects real transport;
- live Facebook execution without activation evidence remains fail-closed;
- live Facebook execution with approved test fixture selects `facebook_real_publisher_adapter`;
- no second queue/retry/receipt system is instantiated;
- existing adapter registry remains the single adapter-selection authority.

- [ ] **Step 2: Run wiring tests and verify RED**

```bash
py -m pytest tests/phase19/test_facebook_real_transport_runtime_wiring.py -q
```

Expected: FAIL because real adapter is not registered/wired.

- [ ] **Step 3: Register the real adapter with the existing registry**

Modify `publisher_adapter_registry.py` using the repository's existing registration pattern.

Do not create a second registry.

The real adapter must be addressable only through the current live/provider selection semantics.

- [ ] **Step 4: Replace the current terminal fail-closed transport boundary**

Modify `facebook_production_activation_adapter.py` narrowly:
- retain all existing preflight/identity/permission/canary checks;
- replace only the final `FACEBOOK_REAL_TRANSPORT_UNAVAILABLE` branch with delegation to the registered/injected real Facebook publisher adapter;
- preserve fail-closed behavior whenever the real adapter is not configured.

- [ ] **Step 5: Modify execution service only if the existing selection API requires it**

If `publishing_execution_service.py` already delegates provider selection to the registry, do not change it.

If a minimal branch is required, add only the smallest selection hook and cover it with the wiring test.

- [ ] **Step 6: Run wiring tests and verify GREEN**

```bash
py -m pytest tests/phase19/test_facebook_real_transport_runtime_wiring.py -q
```

Expected: PASS.

- [ ] **Step 7: Run focused Facebook/mock regressions**

Run:

```bash
py -m pytest \
  tests/phase06/phase6_3_test.py \
  tests/phase21 \
  tests/phase22 \
  tests/phase19/test_facebook_graph_transport.py \
  tests/phase19/test_facebook_real_publisher_adapter.py \
  tests/phase19/test_facebook_real_transport_runtime_wiring.py \
  -q
```

Expected: PASS or only previously documented unrelated baseline exceptions. Any new Facebook/publisher failure blocks progress.

- [ ] **Step 8: Commit Task 3**

```bash
git add -- \
  publisher_adapter_registry.py \
  facebook_production_activation_adapter.py \
  tests/phase19/test_facebook_real_transport_runtime_wiring.py
```

If `publishing_execution_service.py` was changed, add it explicitly.

Then:

```bash
git diff --cached --check
git commit -m "feat: wire facebook real transport"
```

---

### Task 4: Add HTTP Client Boundary Without Real Network Use

**Files:**
- Modify: `facebook_graph_transport.py`
- Modify: `tests/phase19/test_facebook_graph_transport.py`
- Inspect: `live_http_transport.py`
- Inspect: `wordpress_real_adapter.py`

**Interfaces:**
- Consumes:
  - repository-standard HTTP behavior if reusable;
  - explicit timeout.
- Produces:
  - injectable production HTTP client boundary;
  - zero external network use in tests.

- [ ] **Step 1: Inspect existing reusable HTTP abstraction**

Run:

```bash
grep -n "class .*Transport\|def .*request\|def post\|timeout\|requests\|httpx" \
live_http_transport.py wordpress_real_adapter.py
```

Prefer reuse if its contract fits without importing WordPress-specific semantics.

- [ ] **Step 2: Write failing test for production client construction**

Add a test proving:
- transport can be instantiated with the repository-standard HTTP client or minimal generic client;
- URL/version is centralized;
- timeout is explicit;
- no request occurs during construction.

- [ ] **Step 3: Implement the smallest reusable HTTP boundary**

Use existing `live_http_transport.py` if it already offers a generic safe HTTP client.

If it is provider-specific or incompatible, add a tiny Facebook-local client wrapper in `facebook_graph_transport.py`; do not introduce a new dependency solely for this transport.

- [ ] **Step 4: Run transport tests**

```bash
py -m pytest tests/phase19/test_facebook_graph_transport.py -q
```

Expected: PASS with fake HTTP client only.

- [ ] **Step 5: Static network-safety check**

Verify tests do not contain a real Meta endpoint call outside fake assertion strings:

```bash
grep -RIn "graph.facebook.com" tests/phase19
```

Any live network invocation in tests blocks progress.

- [ ] **Step 6: Commit Task 4**

```bash
git add -- facebook_graph_transport.py tests/phase19/test_facebook_graph_transport.py
git diff --cached --check
git commit -m "refactor: harden facebook transport http boundary"
```

---

### Task 5: Validate Receipt, Retry, Idempotency, and Audit Reuse

**Files:**
- Modify tests only unless a compatibility defect is proven:
  - `tests/phase19/test_facebook_real_publisher_adapter.py`
  - `tests/phase19/test_facebook_real_transport_runtime_wiring.py`
- Read:
  - `delivery_receipt_service.py`
  - `publishing_retry_coordinator.py`
  - `publishing_reconciliation_service.py`
  - `publishing_recovery_coordinator.py`
  - `publisher_execution_engine.py`

**Interfaces:**
- Produces:
  - evidence that existing runtime components accept the real Facebook result/error shape.
- Must not introduce replacement subsystems.

- [ ] **Step 1: Add failing compatibility tests**

Add tests proving:
- successful live result carries provider post ID into existing receipt flow;
- retryable transport error remains retryable in existing coordinator semantics;
- non-retryable auth/scope errors do not become automatic retries;
- existing execution-attempt/idempotency key remains unchanged;
- no secret appears in receipt metadata;
- reconciliation can identify a Facebook provider result by provider/post ID without schema changes.

- [ ] **Step 2: Run compatibility tests and verify RED or GREEN**

```bash
py -m pytest \
  tests/phase19/test_facebook_real_publisher_adapter.py \
  tests/phase19/test_facebook_real_transport_runtime_wiring.py \
  -q
```

If already GREEN, document that existing contracts are compatible and do not modify production code.

If RED, make only the smallest compatibility correction in the existing canonical result mapping.

- [ ] **Step 3: Verify no duplicated retry loop**

Run:

```bash
grep -n "for .*retry\|while .*retry\|sleep(" \
facebook_graph_transport.py facebook_real_publisher_adapter.py
```

Expected: no transport-level retry loop.

- [ ] **Step 4: Verify no secret persistence**

Run:

```bash
grep -n "access_token\|credential" \
delivery_receipt_service.py facebook_real_publisher_adapter.py facebook_graph_transport.py
```

Review every hit. Secret material may enter only the HTTP request boundary; it must not be stored in normalized receipt metadata.

- [ ] **Step 5: Commit only if production/test files changed**

Use explicit paths only.

---

### Task 6: Full Regression and Repository Safety Gate

**Files:**
- No production changes unless verification reveals a defect.

**Interfaces:**
- Produces:
  - fresh evidence required before the implementation can be considered ready for canary preflight.

- [ ] **Step 1: Run all Phase 19 tests**

```bash
py -m pytest tests/phase19 -q
```

Expected: PASS.

- [ ] **Step 2: Run existing Facebook activation regression**

```bash
py -m pytest tests/phase06/phase6_3_test.py -q
```

Expected: PASS.

- [ ] **Step 3: Run critical verification**

```bash
py verification/phase08/phase8_3_verify.py
py verification/phase21/phase21_verify.py
py verification/phase22/phase22_verify.py
```

Expected: all return code 0.

- [ ] **Step 4: Run repository health**

Before the final implementation commit is pushed:

```bash
py tools/repository_health_check.py --allow-ahead 1
```

Expected:

```text
FAILED_CHECK_COUNT = 0
REPOSITORY_HEALTH = PASS
```

- [ ] **Step 5: Confirm no real delivery happened**

The implementation/test evidence must show:

```text
PROVIDER_AUTHENTICATION_PERFORMED = False
PROVIDER_ACTIVATION_PERFORMED = False
EXTERNAL_DELIVERY_TRIGGERED = False
```

No automated test may require Meta credentials or a real Page post.

- [ ] **Step 6: Confirm worktree scope**

```bash
git status --short
git diff --check
git log --oneline --decorate -8
```

Review that only Phase 19 Facebook real-transport implementation files changed.

- [ ] **Step 7: Final implementation commit if any validated changes remain**

Stage only explicit paths and commit with a focused message such as:

```bash
git commit -m "feat: complete facebook real meta transport"
```

Do not push until the implementation review gate approves the exact local HEAD.

---

### Task 7: Implementation Review Gate Before Any Push or Canary

**Files:**
- No code changes.

**Interfaces:**
- Produces:
  - exact local HEAD approved for push;
  - explicit statement that canary delivery remains disabled.

- [ ] **Step 1: Capture exact HEAD**

```bash
git rev-parse HEAD
git rev-parse origin/master
git status --short
```

Expected:
- clean worktree;
- local HEAD ahead only by the reviewed Phase 19 commits.

- [ ] **Step 2: Review implementation against the design spec**

Confirm:
- only Facebook real transport was added;
- Instagram remains unchanged;
- no new queue/retry/receipt/audit subsystem exists;
- Graph URL construction lives only in transport boundary;
- secret material is not logged/persisted;
- mock Facebook path remains intact;
- real network path remains inaccessible without current live gates;
- implementation tests used fake HTTP transport only.

- [ ] **Step 3: Do not perform canary yet**

The next phase after implementation approval is a separate credential-resolution/read-only preflight.

Actual Facebook canary publishing requires a new explicit user approval after all preflight evidence passes.

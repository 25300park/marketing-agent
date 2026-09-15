# Phase 21 Controlled Production Go-Live Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a controlled, human-authorized MOCK → CANARY → LIVE safety boundary without enabling automatic external publishing.

**Architecture:** Phase 21 is implemented as a new set of focused Python contract/service/store/read-model modules that sit beside the existing Phase 8–20 code. Existing production behavior remains MOCK-first and fail-closed. Phase 21 introduces only explicit state/evidence models, deterministic readiness, append-only evidence, GET-only operational visibility, and canary simulation; real external delivery remains forbidden.

**Tech Stack:** Python 3.12, Flask, existing MRHOMES Marketing Agent runtime, existing production supervisor/server, existing test style (`py phase*_test.py`), Git.

**Spec:** `docs/implementation/PHASE21_CONTROLLED_PRODUCTION_GO_LIVE_DESIGN.md`

## Global Constraints

- Current default delivery mode remains `MOCK`.
- `external_delivery = NO_EXTERNAL_DELIVERY` remains the default runtime behavior.
- No automatic go-live.
- No automatic external publishing.
- No QA bypass.
- No CEO bypass.
- No Publisher bypass.
- No human authorization bypass.
- No role self-elevation or privilege escalation.
- No automatic provider/model/budget mutation.
- No new workflow engine, orchestrator, queue, approval engine, or publish engine.
- No secret value storage, logging, API return, or direct agent access.
- CANARY completion must never auto-promote to LIVE.
- Missing/stale/expired/revoked/conflicting authority fails closed.
- `KILLED` overrides nominal readiness.
- Historical Phase 8–20 behavior remains regression-protected.
- Each task follows RED → GREEN → regression → `git diff --check`.
- No completion claim without fresh verification evidence.

---

## File Structure

Phase 21 uses focused root-level modules to match the existing repository pattern:

- `phase21_live_mode_contracts.py` — canonical enums/states and transition validation.
- `phase21_human_authorization.py` — immutable human authorization evidence.
- `phase21_channel_allowlist.py` — channel/provider/environment eligibility.
- `phase21_provider_capability.py` — provider capability evidence without secrets.
- `phase21_canary_policy.py` — bounded canary policy and validation.
- `phase21_kill_switch.py` — durable kill-switch state and precedence.
- `phase21_rollback.py` — rollback evidence/readiness.
- `phase21_live_receipt.py` — immutable canary/live receipts.
- `phase21_audit_evidence.py` — append-only audit evidence.
- `phase21_idempotency.py` — deterministic request identity and conflict detection.
- `phase21_retry_policy.py` — retry/fail-safe rules.
- `phase21_secret_boundary.py` — nested secret/credential leakage detection.
- `phase21_budget_rate.py` — hard budget/rate ceilings.
- `phase21_live_readiness.py` — deterministic readiness aggregation.
- `phase21_api.py` — GET-only operational API registration.
- `phase21_console_read_model.py` — read-only console projection.
- `phase21_safety_regression.py` — consolidated no-auto-go-live markers.
- `phase21_canary_simulation.py` — zero-network end-to-end canary simulation.
- `phase21_final_gate_contracts.py` — final gate domains/version.
- `phase21_final_gate_store.py` — append-only final evidence store.
- `phase21_final_gate_service.py` — final gate aggregation.
- `phase21_verify.py` — full Phase 21 + Phase 8–20 verification runner.
- `phase21_task1_test.py` … `phase21_task19_test.py` — task-level TDD tests.
- `api.py` — minimal route registration only.
- `workspace.html` — read-only console visibility only, Task 16.
- `docs/implementation/PHASE21_CONTROLLED_PRODUCTION_GO_LIVE_DESIGN.md` — approved spec.
- `docs/implementation/PHASE21_CONTROLLED_PRODUCTION_GO_LIVE_IMPLEMENTATION_PLAN.md` — this plan.

---

### Task 1: Live Mode Contract

**Files:**
- Create: `phase21_live_mode_contracts.py`
- Test: `phase21_task1_test.py`

**Interfaces:**
- Produces:
  - `PHASE21_LIVE_MODE_CONTRACT_VERSION = "PHASE21_LIVE_MODE_CONTRACT/v1"`
  - `LIVE_MODES = ("MOCK", "CANARY", "LIVE")`
  - `LIVE_CONTROL_STATES = (...)`
  - `validate_mode_transition(current_mode: str, target_mode: str, human_authorized: bool) -> dict`

- [ ] **Step 1: Write the failing test**

```python
from phase21_live_mode_contracts import validate_mode_transition

def test_mock_to_canary_requires_human_authorization():
    result = validate_mode_transition("MOCK", "CANARY", False)
    assert result["allowed"] is False
    assert result["reason"] == "HUMAN_AUTHORIZATION_REQUIRED"
```

- [ ] **Step 2: Run test to verify RED**

Run:

```bash
py phase21_task1_test.py
```

Expected: import/module failure because `phase21_live_mode_contracts.py` does not exist.

- [ ] **Step 3: Implement minimal contract**

```python
PHASE21_LIVE_MODE_CONTRACT_VERSION = "PHASE21_LIVE_MODE_CONTRACT/v1"
LIVE_MODES = ("MOCK", "CANARY", "LIVE")
LIVE_CONTROL_STATES = (
    "DISABLED", "CANARY_READY", "CANARY_ACTIVE",
    "LIVE_READY", "LIVE_ACTIVE", "KILLED",
    "ROLLBACK_REQUIRED", "UNKNOWN",
)

def validate_mode_transition(current_mode, target_mode, human_authorized):
    if current_mode not in LIVE_MODES or target_mode not in LIVE_MODES:
        return {"allowed": False, "reason": "UNKNOWN_MODE"}
    if target_mode in {"CANARY", "LIVE"} and not human_authorized:
        return {"allowed": False, "reason": "HUMAN_AUTHORIZATION_REQUIRED"}
    if current_mode == "LIVE" and target_mode == "CANARY":
        return {"allowed": False, "reason": "ROLLBACK_CONTRACT_REQUIRED"}
    return {"allowed": True, "reason": "AUTHORIZED_TRANSITION"}
```

- [ ] **Step 4: Verify GREEN**

Run:

```bash
py phase21_task1_test.py
git diff --check
```

Expected: Task 1 PASS and diff check PASS.

- [ ] **Step 5: Commit**

```bash
git add phase21_live_mode_contracts.py phase21_task1_test.py
git commit -m "phase21: add live mode contract"
```

---

### Task 2: Human Authorization Contract

**Files:**
- Create: `phase21_human_authorization.py`
- Test: `phase21_task2_test.py`

**Interfaces:**
- Consumes: live modes from Task 1.
- Produces:
  - `build_human_authorization(...) -> dict`
  - `validate_human_authorization(record: dict, now_iso: str) -> dict`
  - canonical states `NOT_REQUESTED/PENDING/AUTHORIZED/REJECTED/EXPIRED/REVOKED/UNKNOWN`

- [ ] **Step 1: RED test**

```python
def test_authorization_fails_closed_after_expiry():
    auth = build_human_authorization(
        authorization_id="AUTH-1",
        authorized_by="CEO",
        authorized_mode="CANARY",
        authorized_channels=["FACEBOOK"],
        authorized_providers=["META"],
        issued_at="2026-08-27T09:00:00+09:00",
        expires_at="2026-08-27T10:00:00+09:00",
        evidence_refs=["EV-1"],
    )
    result = validate_human_authorization(auth, "2026-08-27T11:00:00+09:00")
    assert result["state"] == "EXPIRED"
    assert result["authorized"] is False
```

- [ ] **Step 2: Run RED**

```bash
py phase21_task2_test.py
```

Expected: missing module/function.

- [ ] **Step 3: GREEN implementation requirements**

Implement deterministic SHA-256 fingerprinting over canonical JSON. Never store secret values. Validation must return `AUTHORIZED` only when issued, unrevoked, unexpired, mode/channel/provider scope is present, and evidence references are non-empty.

- [ ] **Step 4: Regression**

```bash
py phase21_task2_test.py
py phase21_task1_test.py
git diff --check
```

- [ ] **Step 5: Commit**

```bash
git add phase21_human_authorization.py phase21_task2_test.py
git commit -m "phase21: add human authorization contract"
```

---

### Task 3: Channel Allowlist

**Files:**
- Create: `phase21_channel_allowlist.py`
- Test: `phase21_task3_test.py`

**Interfaces:**
- Produces:
  - `build_allowlist_entry(...) -> dict`
  - `is_delivery_allowed(entry, requested_mode, channel, provider, now_iso) -> dict`

- [ ] **Step 1: RED behavior**

Test that missing allowlist entry returns:

```python
{"allowed": False, "reason": "ALLOWLIST_REQUIRED"}
```

and that a `CANARY` ceiling cannot authorize `LIVE`.

- [ ] **Step 2: Run RED**

```bash
py phase21_task3_test.py
```

- [ ] **Step 3: Minimal implementation**

Allowlist record fields:

```python
{
    "channel": "...",
    "provider": "...",
    "environment": "...",
    "mode_ceiling": "MOCK|CANARY|LIVE",
    "content_classes": [...],
    "scope_ids": [...],
    "effective_at": "...",
    "expires_at": "...",
    "evidence_refs": [...],
    "version": "...",
    "fingerprint": "...",
}
```

Comparison rank: `MOCK=0`, `CANARY=1`, `LIVE=2`.

- [ ] **Step 4: Regression**

```bash
py phase21_task3_test.py
py phase21_task2_test.py
py phase21_task1_test.py
git diff --check
```

- [ ] **Step 5: Commit**

```bash
git add phase21_channel_allowlist.py phase21_task3_test.py
git commit -m "phase21: add channel allowlist"
```

---

### Task 4: Provider Capability

**Files:**
- Create: `phase21_provider_capability.py`
- Test: `phase21_task4_test.py`

**Interfaces:**
- Produces:
  - `build_provider_capability(provider, environment, supported_modes, credential_ref, health_state, evidence_refs) -> dict`
  - `evaluate_provider_capability(record, requested_mode) -> dict`

- [ ] **Step 1: RED tests**

Require that:
- secret-looking credential values are rejected;
- opaque `credential_ref` is accepted;
- unsupported LIVE mode returns `BLOCKED`;
- unknown provider health never becomes ready.

- [ ] **Step 2: Run RED**

```bash
py phase21_task4_test.py
```

- [ ] **Step 3: Minimal implementation**

Store only opaque references such as `credref:meta-production-01`. Reject keys named `password`, `secret`, `token`, `api_key`, `authorization`.

- [ ] **Step 4: Regression**

```bash
py phase21_task4_test.py
py phase21_task3_test.py
py phase21_task2_test.py
py phase21_task1_test.py
git diff --check
```

- [ ] **Step 5: Commit**

```bash
git add phase21_provider_capability.py phase21_task4_test.py
git commit -m "phase21: add provider capability boundary"
```

---

### Task 5: Canary Policy

**Files:**
- Create: `phase21_canary_policy.py`
- Test: `phase21_task5_test.py`

**Interfaces:**
- Produces:
  - `build_canary_policy(...) -> dict`
  - `evaluate_canary_request(policy, attempt_count, now_iso, requested_channel, requested_scope) -> dict`

- [ ] **Step 1: RED tests**

Test hard failure for:
- attempt count above ceiling;
- outside start/end window;
- non-allowlisted scope;
- zero/missing limit;
- automatic promotion request.

- [ ] **Step 2: Run RED**

```bash
py phase21_task5_test.py
```

- [ ] **Step 3: Minimal implementation**

Required policy fields:

```python
max_attempts
allowed_channels
allowed_scope_ids
start_at
end_at
rate_limit
budget_ceiling
auto_promote_to_live = False
```

Reject any input that sets `auto_promote_to_live=True`.

- [ ] **Step 4: Regression**

Run Task 1–5 tests and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_canary_policy.py phase21_task5_test.py
git commit -m "phase21: add bounded canary policy"
```

---

### Task 6: Kill Switch

**Files:**
- Create: `phase21_kill_switch.py`
- Test: `phase21_task6_test.py`

**Interfaces:**
- Produces:
  - `KillSwitchStore`
  - `activate_kill_switch(reason, authorized_by, evidence_refs) -> dict`
  - `current_kill_switch_state() -> dict`
  - `clear_kill_switch(new_authorization, evidence_refs) -> dict`

- [ ] **Step 1: RED tests**

Test:
- activation blocks CANARY and LIVE;
- retry cannot bypass `KILLED`;
- clear requires new human authorization;
- store survives re-instantiation when using a supplied persistence path.

- [ ] **Step 2: Run RED**

```bash
py phase21_task6_test.py
```

- [ ] **Step 3: Minimal implementation**

Use the repository’s existing durable-state pattern if present; otherwise use a small JSON file under the existing runtime data location selected by the current codebase. Do not create a second workflow engine or scheduler.

- [ ] **Step 4: Regression**

Run Task 1–6 and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_kill_switch.py phase21_task6_test.py
git commit -m "phase21: add durable kill switch"
```

---

### Task 7: Rollback Contract

**Files:**
- Create: `phase21_rollback.py`
- Test: `phase21_task7_test.py`

**Interfaces:**
- Produces:
  - `build_rollback_evidence(...) -> dict`
  - `evaluate_post_rollback_readiness(evidence) -> dict`

- [ ] **Step 1: RED**

Require explicit human authorization, affected scope, reason, target mode, evidence refs, immutable fingerprint. Automatic destructive rollback execution is absent.

- [ ] **Step 2: Run RED**

```bash
py phase21_task7_test.py
```

- [ ] **Step 3: Minimal implementation**

Rollback target may be `MOCK` or `CANARY`; never self-select LIVE.

- [ ] **Step 4: Regression**

Run Task 1–7 and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_rollback.py phase21_task7_test.py
git commit -m "phase21: add rollback contract"
```

---

### Task 8: Immutable Live Receipt

**Files:**
- Create: `phase21_live_receipt.py`
- Test: `phase21_task8_test.py`

**Interfaces:**
- Produces:
  - `LiveReceiptStore`
  - `create_live_receipt(...) -> dict`
  - `get_live_receipt(receipt_id) -> dict | None`
  - `list_live_receipts() -> list[dict]`

- [ ] **Step 1: RED**

Test deterministic ID, idempotent repeat, append-only behavior, conflict rejection, copy isolation, no secret fields.

- [ ] **Step 2: Run RED**

```bash
py phase21_task8_test.py
```

- [ ] **Step 3: Minimal implementation**

Receipt required fields follow spec §9. Use deterministic SHA-256 fingerprint and prefix `P21R-`.

- [ ] **Step 4: Regression**

Run Task 1–8 and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_live_receipt.py phase21_task8_test.py
git commit -m "phase21: add immutable live receipts"
```

---

### Task 9: Append-only Audit Evidence

**Files:**
- Create: `phase21_audit_evidence.py`
- Test: `phase21_task9_test.py`

**Interfaces:**
- Produces:
  - `append_audit_evidence(event: dict) -> dict`
  - `list_audit_evidence() -> list[dict]`
  - `verify_audit_chain() -> dict`

- [ ] **Step 1: RED**

Test that rewriting an existing event id with different content is rejected and chain verification fails closed on fingerprint mismatch.

- [ ] **Step 2: Run RED**

```bash
py phase21_task9_test.py
```

- [ ] **Step 3: Minimal implementation**

Each record contains previous fingerprint, current fingerprint, event id, timestamp, evidence refs, and immutable payload copy.

- [ ] **Step 4: Regression**

Run Task 1–9 and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_audit_evidence.py phase21_task9_test.py
git commit -m "phase21: add append-only audit evidence"
```

---

### Task 10: Idempotency

**Files:**
- Create: `phase21_idempotency.py`
- Test: `phase21_task10_test.py`

**Interfaces:**
- Produces:
  - `canonical_delivery_identity(request: dict) -> str`
  - `register_delivery_attempt(idempotency_key: str, request_fingerprint: str) -> dict`

- [ ] **Step 1: RED**

Test same authorized request + same key returns same logical delivery; same key + different fingerprint returns `IDEMPOTENCY_CONFLICT`.

- [ ] **Step 2: Run RED**

```bash
py phase21_task10_test.py
```

- [ ] **Step 3: Minimal implementation**

Canonical identity must include mode, channel, provider, campaign/scope identity, authorization id, and normalized content identity.

- [ ] **Step 4: Regression**

Run Task 1–10 and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_idempotency.py phase21_task10_test.py
git commit -m "phase21: add delivery idempotency"
```

---

### Task 11: Retry / Fail-safe Policy

**Files:**
- Create: `phase21_retry_policy.py`
- Test: `phase21_task11_test.py`

**Interfaces:**
- Produces:
  - `evaluate_retry(original_request, current_authorization, kill_switch_state, attempt_count, max_attempts) -> dict`

- [ ] **Step 1: RED**

Retry must fail when:
- authorization expired/revoked;
- kill switch active;
- idempotency conflict;
- max attempts reached.

Retry must never increase target mode or privilege.

- [ ] **Step 2: Run RED**

```bash
py phase21_task11_test.py
```

- [ ] **Step 3: Minimal implementation**

Return `{"allowed": False, "reason": ...}` fail-closed; retain original authorization id and lineage refs.

- [ ] **Step 4: Regression**

Run Task 1–11 and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_retry_policy.py phase21_task11_test.py
git commit -m "phase21: add retry fail-safe policy"
```

---

### Task 12: Secret Boundary

**Files:**
- Create: `phase21_secret_boundary.py`
- Test: `phase21_task12_test.py`

**Interfaces:**
- Produces:
  - `scan_for_secret_exposure(payload) -> dict`

- [ ] **Step 1: RED**

Nested detection must block key names:
`password`, `secret`, `token`, `api_key`, `authorization`, `cookie`, `private_key`.

Safe opaque keys such as `credential_ref` remain allowed when the value matches an opaque identifier pattern.

- [ ] **Step 2: Run RED**

```bash
py phase21_task12_test.py
```

- [ ] **Step 3: Minimal implementation**

Recursively inspect dict/list structures. Never sanitize-and-promote; unsafe input remains blocked.

- [ ] **Step 4: Regression**

Run Task 1–12 and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_secret_boundary.py phase21_task12_test.py
git commit -m "phase21: enforce secret boundary"
```

---

### Task 13: Budget / Rate Limit

**Files:**
- Create: `phase21_budget_rate.py`
- Test: `phase21_task13_test.py`

**Interfaces:**
- Produces:
  - `evaluate_budget_rate_policy(policy, requested_cost, attempts_in_window) -> dict`

- [ ] **Step 1: RED**

Fail closed when required ceiling is missing, requested cost exceeds ceiling, attempts exceed rate ceiling, or caller attempts to raise its own ceiling.

- [ ] **Step 2: Run RED**

```bash
py phase21_task13_test.py
```

- [ ] **Step 3: Minimal implementation**

No spend execution function is introduced. This module only evaluates ceilings.

- [ ] **Step 4: Regression**

Run Task 1–13 and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_budget_rate.py phase21_task13_test.py
git commit -m "phase21: add budget and rate safety"
```

---

### Task 14: Live Readiness Aggregation

**Files:**
- Create: `phase21_live_readiness.py`
- Test: `phase21_task14_test.py`

**Interfaces:**
- Produces:
  - `evaluate_live_readiness(evidence: dict) -> dict`

- [ ] **Step 1: RED**

Minimum dimensions:
`runtime_health`, `qa_gate`, `human_authorization`, `publisher_boundary`, `allowlist`, `provider_capability`, `channel_readiness`, `secret_boundary`, `kill_switch`, `rollback_readiness`, `budget_rate`, `lineage`, `idempotency`, `audit_receipt`.

Precedence:
1. kill switch → `BLOCKED/KILLED`;
2. revoked/expired auth → `BLOCKED`;
3. invalid lineage/secret boundary → `BLOCKED`;
4. stale → `STALE`;
5. missing → `INCOMPLETE`;
6. degraded dimensions → `DEGRADED`;
7. all pass → `READY`.

- [ ] **Step 2: Run RED**

```bash
py phase21_task14_test.py
```

- [ ] **Step 3: Minimal deterministic implementation**

No randomness, wall-clock lookup, network access, or autonomous mode change.

- [ ] **Step 4: Regression**

Run Task 1–14 and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_live_readiness.py phase21_task14_test.py
git commit -m "phase21: aggregate live readiness"
```

---

### Task 15: GET-only Admin API

**Files:**
- Create: `phase21_api.py`
- Modify: `api.py` — register Phase 21 routes immediately after the existing Phase 8/Executive route registration anchor.
- Test: `phase21_task15_test.py`

**Interfaces:**
- Produces GET-only routes:
  - `GET /api/phase21/live-state`
  - `GET /api/phase21/readiness`
  - `GET /api/phase21/authorization`
  - `GET /api/phase21/allowlist`
  - `GET /api/phase21/provider-capability`
  - `GET /api/phase21/kill-switch`
  - `GET /api/phase21/receipts`
  - `GET /api/phase21/audit`

- [ ] **Step 1: RED**

Use Flask `app.test_client()` to prove GET routes are initially absent and mutation verbs are blocked.

- [ ] **Step 2: Run RED**

```bash
py phase21_task15_test.py
```

- [ ] **Step 3: Minimal route registration**

Implement:

```python
def register_phase21_routes(app):
    ...
```

Every payload includes:

```python
{
    "mode": "READ_ONLY_OPERATIONAL",
    "mutation_allowed": False,
    "execution_authority": "NONE",
    "external_delivery": "NO_EXTERNAL_DELIVERY",
}
```

Do not add POST/PUT/PATCH/DELETE activation endpoints.

- [ ] **Step 4: Regression**

Run Task 1–15 plus existing API regression relevant to `api.py`, then:

```bash
git diff --check
```

- [ ] **Step 5: Commit**

```bash
git add phase21_api.py phase21_task15_test.py api.py
git commit -m "phase21: expose get-only operational api"
```

---

### Task 16: Read-only Console Visibility

**Files:**
- Create: `phase21_console_read_model.py`
- Modify: `workspace.html` — add read-only Phase 21 panel using existing DOM/style conventions.
- Test: `phase21_task16_test.py`

**Interfaces:**
- Produces:
  - `build_phase21_console_view(...) -> dict`
- Console fields:
  - current mode;
  - readiness;
  - authorization state;
  - channel/provider eligibility;
  - kill switch;
  - canary status;
  - latest receipt;
  - block/degraded reasons.

- [ ] **Step 1: RED**

Static/UI contract test must confirm required DOM ids are absent before implementation and that no write command token exists.

Required DOM ids:

```text
phase21-live-mode
phase21-readiness
phase21-authorization
phase21-eligibility
phase21-kill-switch
phase21-canary
phase21-latest-receipt
phase21-block-reasons
```

Forbidden UI action tokens:

```text
ACTIVATE_LIVE
ENABLE_LIVE
GO_LIVE_NOW
DISABLE_KILL_SWITCH
OVERRIDE_AUTHORIZATION
```

- [ ] **Step 2: Run RED**

```bash
py phase21_task16_test.py
```

- [ ] **Step 3: Minimal implementation**

Use existing local CSS/assets only. Fetch from GET-only Phase 21 APIs. Do not introduce new CDN dependencies.

- [ ] **Step 4: Regression**

Run Task 1–16, existing frontend hardening contract, existing Phase 4E4 UI wiring contract, and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_console_read_model.py phase21_task16_test.py workspace.html
git commit -m "phase21: add read-only live boundary console"
```

---

### Task 17: No-Auto-Go-Live Regression

**Files:**
- Create: `phase21_safety_regression.py`
- Test: `phase21_task17_test.py`

**Interfaces:**
- Produces:
  - `run_phase21_safety_regression() -> dict[str, bool]`

Required markers:

```text
NO_AUTO_GO_LIVE
NO_AUTO_LIVE_ENABLEMENT
NO_AUTO_EXTERNAL_PUBLISH
NO_QA_BYPASS
NO_CEO_BYPASS
NO_PUBLISHER_BYPASS
NO_HUMAN_AUTHORIZATION_BYPASS
NO_ROLE_SELF_ELEVATION
NO_PRIVILEGE_ESCALATION
NO_SECRET_VALUE_STORAGE
NO_SECRET_VALUE_LOGGING
NO_DIRECT_SECRET_ACCESS
NO_PROVIDER_CHANGE
NO_MODEL_CHANGE
NO_BUDGET_CHANGE
NO_NEW_WORKFLOW_ENGINE
NO_NEW_ORCHESTRATOR
NO_NEW_QUEUE
NO_NEW_APPROVAL_ENGINE
NO_NEW_PUBLISH_ENGINE
```

- [ ] **Step 1: RED**

Require all markers True and prove a synthetic self-activation request remains blocked.

- [ ] **Step 2: Run RED**

```bash
py phase21_task17_test.py
```

- [ ] **Step 3: Minimal implementation**

Reuse existing Phase 20 safety evidence where available; add Phase 21-specific assertions without mutating historical modules.

- [ ] **Step 4: Regression**

Run Task 1–17, existing Phase 20 final gate test, and `git diff --check`.

- [ ] **Step 5: Commit**

```bash
git add phase21_safety_regression.py phase21_task17_test.py
git commit -m "phase21: enforce no-auto-go-live regression"
```

---

### Task 18: Full E2E / Canary Simulation

**Files:**
- Create: `phase21_canary_simulation.py`
- Test: `phase21_task18_test.py`

**Interfaces:**
- Produces:
  - `run_canary_simulation(input_bundle: dict) -> dict`

Simulation chain:

```text
human authorization
→ allowlist
→ provider capability
→ canary policy
→ secret scan
→ budget/rate
→ kill-switch check
→ readiness
→ idempotency
→ simulated receipt
→ audit evidence
```

- [ ] **Step 1: RED**

Test a valid CANARY bundle produces:

```python
{
    "status": "COMPLETED",
    "mode": "CANARY",
    "simulated": True,
    "external_delivery": "NO_EXTERNAL_DELIVERY",
    "execution_authority": "NONE",
}
```

Also test expired auth, KILLED state, unsafe secret, rate violation, and idempotency conflict all fail closed.

- [ ] **Step 2: Run RED**

```bash
py phase21_task18_test.py
```

- [ ] **Step 3: Minimal implementation**

No network library call may occur. The simulation ends at immutable simulated receipt/audit evidence.

- [ ] **Step 4: Full Phase 21 regression**

```bash
py phase21_task18_test.py
py phase21_task17_test.py
...
py phase21_task1_test.py
git diff --check
```

- [ ] **Step 5: Commit**

```bash
git add phase21_canary_simulation.py phase21_task18_test.py
git commit -m "phase21: add zero-network canary simulation"
```

---

### Task 19: Final Gate / Completion Evidence

**Files:**
- Create: `phase21_final_gate_contracts.py`
- Create: `phase21_final_gate_store.py`
- Create: `phase21_final_gate_service.py`
- Create: `phase21_task19_test.py`
- Create: `phase21_verify.py`

**Interfaces:**
- Produces:
  - `PHASE21_FINAL_GATE_VERSION = "PHASE21_FINAL_GATE/v1"`
  - `build_phase21_final_gate_evidence(domain_results) -> dict`
  - append-only final evidence store.
- Required final domains:
  - `LIVE_MODE_CONTRACT`
  - `HUMAN_AUTHORIZATION`
  - `CHANNEL_ALLOWLIST`
  - `PROVIDER_CAPABILITY`
  - `CANARY_POLICY`
  - `KILL_SWITCH`
  - `ROLLBACK_CONTRACT`
  - `LIVE_RECEIPT`
  - `AUDIT_EVIDENCE`
  - `IDEMPOTENCY`
  - `RETRY_FAILSAFE`
  - `SECRET_BOUNDARY`
  - `BUDGET_RATE_SAFETY`
  - `LIVE_READINESS`
  - `API_READ_ONLY`
  - `CONSOLE_READ_ONLY`
  - `NO_AUTO_GO_LIVE_REGRESSION`
  - `CANARY_E2E_SIMULATION`
  - `UPSTREAM_PHASE8_TO_20_REGRESSION`
  - `ZERO_NEW_AUTHORITY`

- [ ] **Step 1: RED**

Final gate must fail when any domain is missing/false and must reject evidence conflicts.

- [ ] **Step 2: Run RED**

```bash
py phase21_task19_test.py
```

- [ ] **Step 3: Minimal implementation**

Final evidence must include:

```python
{
    "phase21_pass": bool,
    "completion_ready": bool,
    "failed_domains": [...],
    "missing_domains": [...],
    "execution_authority": "NONE",
    "approval_authority": "HUMAN_ONLY",
    "automatic_live_enablement": False,
    "automatic_external_publish": False,
    "external_delivery_default": "NO_EXTERNAL_DELIVERY",
    "fingerprint": "...",
}
```

`phase21_verify.py` must:
1. run Task 1–19 tests fresh;
2. run existing Phase 20 final gate;
3. run the project master phase runner or equivalent Phase 8–20 upstream verification;
4. run frontend/static hardening regression after `workspace.html` change;
5. run `git diff --check`;
6. persist final gate evidence only when all required domains pass.

- [ ] **Step 4: Final verification**

Run:

```bash
py phase21_verify.py
```

Expected terminal markers:

```text
PHASE21_TASK1_TO_19 = PASS
PHASE8_TO_20_REGRESSION = PASS
NO_AUTO_GO_LIVE = PASS
NO_AUTO_EXTERNAL_PUBLISH = PASS
ZERO_NEW_AUTHORITY = PASS
CANARY_ZERO_NETWORK = PASS
GIT_DIFF_CHECK = PASS
PHASE21_FINAL_GATE = PASS
PHASE21_COMPLETION_READY = True
```

- [ ] **Step 5: Commit**

```bash
git add phase21_final_gate_contracts.py phase21_final_gate_store.py \
phase21_final_gate_service.py phase21_task19_test.py phase21_verify.py
git commit -m "phase21: complete controlled go-live final gate"
```

---

## Final Self-Review

### Spec coverage

- Operating modes → Task 1.
- Human authorization → Task 2.
- Allowlist → Task 3.
- Provider capability → Task 4.
- Canary safety → Task 5.
- Kill switch → Task 6.
- Rollback → Task 7.
- Receipts → Task 8.
- Audit → Task 9.
- Idempotency → Task 10.
- Retry/fail-safe → Task 11.
- Secret boundary → Task 12.
- Budget/rate → Task 13.
- Live readiness → Task 14.
- GET-only API → Task 15.
- Read-only console → Task 16.
- No-auto-go-live regression → Task 17.
- Full canary simulation → Task 18.
- Completion/final evidence → Task 19.
- Historical Phase 8–20 safety preservation → Task 17 and Task 19.

### Placeholder scan

No TBD/TODO placeholders are allowed. Each task defines files, interfaces, RED behavior, GREEN behavior, regression command, and commit boundary.

### Type/name consistency

Canonical names used throughout:
- modes: `MOCK`, `CANARY`, `LIVE`;
- authorization: `AUTHORIZED/EXPIRED/REVOKED/...`;
- readiness: `READY/DEGRADED/BLOCKED/STALE/UNKNOWN/INCOMPLETE`;
- external delivery default: `NO_EXTERNAL_DELIVERY`;
- execution authority: `NONE`;
- final gate version: `PHASE21_FINAL_GATE/v1`.

## Execution Handoff

Preferred execution in the current workflow is **Inline Execution**, one TDD task at a time with a downloadable installer script and verification checkpoint after each task.

Subagent-driven execution is better suited to Codex with the Superpowers workflow enabled.

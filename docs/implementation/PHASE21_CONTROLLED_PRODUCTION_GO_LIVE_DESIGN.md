# Phase 21 — Controlled Production Go-Live & Live Delivery Boundary

Status: PROPOSED
Project: MRHOMES Marketing Agent
Phase: 21
Scope: Controlled production go-live boundary only
Execution authority: HUMAN-ONLY
External delivery default: FORBIDDEN
Automatic go-live: FORBIDDEN

## 1. Purpose

Phase 21 introduces the controlled boundary required before any future real external publishing can be enabled.

The phase does **not** enable unrestricted live publishing. It establishes the contracts, evidence, authorization, safety, rollback, audit, and read-only operational surfaces required to move safely from the existing MOCK/SIMULATED operation toward a human-authorized CANARY/LIVE operating mode.

Phase 21 preserves the existing Phase 8–20 safety guarantees:

- no automatic go-live;
- no automatic external publishing;
- no QA bypass;
- no CEO bypass;
- no Publisher bypass;
- no human authorization bypass;
- no privilege escalation;
- no automatic provider/model/budget mutation;
- no new workflow/orchestrator/queue/approval/publish engine;
- no silent secret access;
- no mutation of historical Phase 8–20 source behavior unless explicitly required by a later approved integration task.

## 2. Operating Modes

The canonical delivery modes are:

1. `MOCK`
   - current safe default;
   - simulated publisher receipts only;
   - `external_delivery = NO_EXTERNAL_DELIVERY`.

2. `CANARY`
   - controlled pre-live mode;
   - requires explicit human authorization;
   - limited to approved channels/providers/scopes;
   - subject to rate, budget, and kill-switch policy;
   - does not imply general LIVE authority.

3. `LIVE`
   - highest-risk operating mode;
   - requires explicit human authorization and final readiness evidence;
   - restricted to allowlisted channel/provider combinations;
   - remains revocable by kill switch;
   - must emit immutable live receipts and audit evidence.

No mode may transition itself to a higher authority level.

## 3. Authority Model

Phase 21 does not create autonomous execution authority.

Required authority boundaries:

- QA remains responsible for quality gate evidence.
- CEO/human authority remains responsible for final business authorization.
- Publisher remains the delivery boundary.
- Provider/channel activation authority is separate from recommendation/intelligence logic.
- AI agents may recommend but may not self-authorize LIVE.
- Missing, expired, stale, conflicting, or unverifiable authority fails closed.

Every live-capable decision must carry:

- `authorization_id`;
- `authorized_by`;
- `authorization_scope`;
- `authorized_mode`;
- `authorized_channels`;
- `authorized_providers`;
- `issued_at`;
- `expires_at`;
- `evidence_refs`;
- immutable authorization fingerprint.

## 4. State Model

Canonical readiness states:

- `READY`
- `DEGRADED`
- `BLOCKED`
- `STALE`
- `UNKNOWN`
- `INCOMPLETE`

Canonical authorization states:

- `NOT_REQUESTED`
- `PENDING`
- `AUTHORIZED`
- `REJECTED`
- `EXPIRED`
- `REVOKED`
- `UNKNOWN`

Canonical live control states:

- `DISABLED`
- `CANARY_READY`
- `CANARY_ACTIVE`
- `LIVE_READY`
- `LIVE_ACTIVE`
- `KILLED`
- `ROLLBACK_REQUIRED`
- `UNKNOWN`

Precedence is fail-closed. `KILLED`, `REVOKED`, `EXPIRED`, conflicting evidence, or invalid lineage must override a nominal ready state.

## 5. Channel and Provider Allowlist

Live-capable delivery requires both:

- channel allowlist approval; and
- provider capability approval.

An allowlist entry must be immutable/versioned and include:

- channel;
- provider;
- environment;
- mode ceiling (`MOCK`, `CANARY`, or `LIVE`);
- permitted content class;
- permitted campaign/scope;
- effective time;
- expiry;
- approval evidence;
- version/fingerprint.

Absence of an allowlist entry means external delivery is forbidden.

## 6. Canary Policy

CANARY is a controlled validation mode, not a shortcut around LIVE authorization.

Canary policy must support:

- limited number of delivery attempts;
- restricted audience/scope;
- restricted channels;
- explicit start/end window;
- hard rate limit;
- hard budget ceiling where relevant;
- immediate kill-switch revocation;
- mandatory immutable receipt;
- deterministic replay/idempotency protection.

Canary completion must not automatically promote the system to LIVE.

## 7. Kill Switch

The kill switch is a human-controlled safety boundary.

Requirements:

- one-way immediate blocking effect on new live-capable delivery;
- cannot be disabled by AI agents;
- cannot be bypassed by retry logic;
- must survive restart/recovery;
- must be visible through read-only operational APIs;
- must emit immutable audit evidence;
- recovery from `KILLED` requires new explicit human authorization.

## 8. Rollback Contract

Rollback is an operational safety procedure, not automatic destructive repair.

Phase 21 defines:

- rollback reason;
- triggering evidence;
- affected scope;
- effective mode after rollback;
- human authorization record;
- immutable rollback receipt;
- post-rollback readiness state.

Automatic rollback execution remains forbidden unless a later approved phase explicitly introduces it.

## 9. Delivery Receipt and Audit Evidence

Every CANARY or LIVE attempt must produce an immutable receipt.

Required receipt fields:

- receipt id;
- campaign/scope identity;
- mode;
- channel;
- provider;
- authorization id;
- idempotency key;
- requested timestamp;
- completed timestamp;
- external delivery result;
- provider reference when available;
- safety policy version;
- lineage/evidence references;
- deterministic fingerprint.

Audit evidence is append-only. Existing evidence must never be rewritten to make an operation appear successful.

## 10. Idempotency and Retry

Live-capable delivery must be idempotent.

Requirements:

- same authorized request + same idempotency key = same logical delivery;
- duplicate external delivery is forbidden;
- retry cannot elevate authority;
- retry cannot bypass expired/revoked authorization;
- retry cannot bypass kill switch;
- retry must preserve original lineage and authorization evidence.

## 11. Secret Boundary

Phase 21 may reference configured connector/provider capabilities but must not expose or persist secret values in application-visible evidence.

Forbidden:

- secret value storage in receipts;
- secret value logging;
- secret value return through API;
- direct agent access to secret material;
- embedding credentials in authorization records.

Only opaque provider/credential references may be stored.

## 12. Budget and Rate Safety

Where delivery has monetary or quota implications, Phase 21 requires explicit ceilings.

Requirements:

- budget ceiling cannot be self-raised;
- rate ceiling cannot be self-raised;
- missing ceiling fails closed where policy requires it;
- provider/account quota errors degrade or block readiness;
- actual spend commands remain outside AI recommendation authority.

## 13. Live Readiness

LIVE readiness is derived only from verified evidence.

Minimum readiness dimensions:

- runtime health;
- QA gate;
- CEO/human authorization;
- publisher boundary;
- allowlist;
- provider capability;
- channel readiness;
- secret boundary health;
- kill-switch state;
- rollback readiness;
- rate/budget policy;
- lineage integrity;
- determinism/idempotency;
- audit/receipt capability.

LIVE readiness is advisory until explicit human activation occurs.

## 14. API Boundary

Phase 21 adds read-only operational visibility first.

Initial API boundary is GET-only and may expose:

- current live mode;
- authorization state;
- allowlist state;
- provider capability state;
- kill-switch state;
- rollback readiness;
- live readiness;
- receipt/audit summaries.

Mutation endpoints for LIVE activation are **not** included in the initial Phase 21 read-only boundary.

Any future write endpoint requires a separate approved task and explicit human authorization design.

## 15. Console Boundary

Console changes are read-only in the first Phase 21 UI integration.

The console may display:

- current mode;
- readiness;
- authorization status;
- channel/provider eligibility;
- kill-switch state;
- canary status;
- latest immutable receipt;
- reasons for BLOCKED/DEGRADED state.

The console must not silently perform LIVE activation.

## 16. Failure Semantics

Phase 21 is fail-closed.

Examples:

- missing authorization → `BLOCKED`;
- expired authorization → `BLOCKED`;
- revoked authorization → `BLOCKED`;
- stale evidence → `STALE` or `BLOCKED`;
- invalid lineage → `BLOCKED`;
- secret boundary violation → `BLOCKED`;
- kill switch active → `KILLED`;
- ambiguous provider capability → `UNKNOWN`/`BLOCKED`;
- conflicting authorization → `BLOCKED`;
- idempotency conflict → reject operation.

No unknown state may be promoted to LIVE.

## 17. Compatibility Rules

Phase 21 must preserve:

- existing Phase 8 Executive Intelligence behavior;
- Phase 9–20 acceptance/final-gate behavior;
- current MOCK publisher safety receipts;
- current production supervisor/server architecture;
- current scheduler;
- current QA/CEO/Publisher authority boundaries;
- current `NO_EXTERNAL_DELIVERY` behavior unless a specific later task explicitly authorizes a controlled change.

Historical Phase 8–20 tests remain regression gates.

## 18. Task Breakdown

### Task 1 — Live Mode Contract
Define canonical `MOCK/CANARY/LIVE` contract and state transitions.

### Task 2 — Human Authorization Contract
Define immutable, expiring, revocable human authorization evidence.

### Task 3 — Channel Allowlist
Define channel-level eligibility and versioned allowlist policy.

### Task 4 — Provider Capability
Define provider/environment capability evidence without exposing secrets.

### Task 5 — Canary Policy
Define bounded canary attempts, windows, limits, and non-promotion rule.

### Task 6 — Kill Switch
Define durable kill-switch state and fail-closed precedence.

### Task 7 — Rollback Contract
Define rollback evidence and post-rollback readiness.

### Task 8 — Live Receipt
Define immutable CANARY/LIVE delivery receipt contract.

### Task 9 — Audit Evidence
Define append-only audit evidence and fingerprinting.

### Task 10 — Idempotency
Define deterministic request identity and duplicate-delivery prevention.

### Task 11 — Retry / Fail-safe
Define retry semantics that preserve authority and kill-switch rules.

### Task 12 — Secret Boundary
Validate that secrets never enter receipts, logs, APIs, or agent-visible evidence.

### Task 13 — Budget / Rate Limit
Define hard ceiling evidence and fail-closed policy.

### Task 14 — Live Readiness
Aggregate readiness dimensions into deterministic READY/DEGRADED/BLOCKED output.

### Task 15 — Read-only Admin API
Expose Phase 21 operational state through GET-only endpoints.

### Task 16 — Console Visibility
Add read-only console visibility without activation controls.

### Task 17 — No-Auto-Go-Live Regression
Prove no automatic activation, publishing, privilege escalation, or approval bypass.

### Task 18 — Full E2E / Canary Simulation
Run end-to-end simulated canary flow with zero real external delivery.

### Task 19 — Final Gate / Completion Evidence
Run full Phase 21 regression, Phase 8–20 upstream verification, evidence finalization, and completion gate.

## 19. TDD Rules

Every task follows:

1. RED test proving missing behavior;
2. minimal GREEN implementation;
3. regression of all previous Phase 21 tasks;
4. upstream safety regression where relevant;
5. `git diff --check`;
6. no completion claim without fresh verification.

## 20. Phase 21 Completion Criteria

Phase 21 is complete only when:

- Tasks 1–19 pass;
- Final Gate passes;
- Phase 8–20 regression passes;
- zero new autonomous authority exists;
- no automatic LIVE enablement exists;
- no automatic external publishing exists;
- secret boundary passes;
- deterministic/idempotent evidence passes;
- kill switch and rollback contracts pass;
- CANARY simulation passes with no real external delivery;
- Git diff check passes.

Phase 21 completion does **not** mean unrestricted live delivery is enabled.

It means the system has a verified, controlled, human-authorized boundary capable of supporting a later explicitly approved live integration step.

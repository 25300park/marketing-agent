# Phase 10-6 — Controlled Agent Dispatcher

Goal: dispatch only Phase 10-5 ELIGIBLE immutable work requests to existing agent services through a controlled adapter, while preserving mock-only and no-external-delivery boundaries.

Hard boundaries:
- Existing Service Adapter only.
- ELIGIBLE decision required and authorization rechecked.
- Lineage/request/eligibility references locked.
- Existing agent and existing service resolution only.
- Dispatch payload server-derived; no caller payload override.
- Parameter/constraint integrity locked.
- Reuse existing idempotency; block duplicate/concurrent dispatch.
- Execution context immutable.
- Existing agent invocation only; no new agent engine or queue.
- Timeout/failure captured; no auto retry.
- Immutable dispatch receipt.
- No arbitrary target/service, external publish/delivery, real budget/provider/secret mutation.
- Existing tracked source remains immutable.

Tasks: 1 contracts, 2 eligibility intake, 3 authorization recheck, 4 lineage lock, 5 agent resolver, 6 service resolver, 7 payload builder, 8 integrity, 9 idempotency, 10 execution context, 11 invocation adapter, 12 timeout boundary, 13 failure capture, 14 receipt, 15 state transition, 16 concurrency guard, 17 dispatch API boundary, 18 safety/determinism/regression, 19 final gate.

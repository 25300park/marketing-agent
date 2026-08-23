# Phase 9-17 — Controlled Recovery Execution & Recovery Result Verification

Goal: execute only previously authorized and prepared RETRY/ROLLBACK recovery actions through an allowlisted registry, with freshness rechecks, target/parameter locks, precondition/dependency rechecks, idempotency, immutable result capture, and immediate recovery-result verification.

Hard boundaries:
- Recovery governance, authorization, and preparation records remain immutable.
- Authorization must be AUTHORIZED, current, not expired/superseded/revoked.
- Preparation must be READY, not stale/superseded.
- Only RETRY and ROLLBACK are system-executable recovery types.
- MANUAL_INTERVENTION and CORRECTIVE_ACTION are routing paths, not direct system execution.
- Target and parameter locks required.
- Preconditions/dependencies rechecked immediately before execution.
- Duplicate recovery blocked.
- No retry loop, rollback loop, or auto second recovery.
- Recovery-result mismatch goes to MANUAL_REVIEW_REQUIRED.
- No auto corrective action.
- No external publish/delivery, budget, policy, provider, or secret mutation.
- Recovery execution result immutable.
- New namespace only: `executive_controlled_recovery_*`, `phase9_17_*`.

Tasks:
1 Controlled Recovery Contracts
2 Authorized Recovery Intake
3 Recovery Authorization Validity Recheck
4 Recovery Type Allowlist
5 Recovery Target Lock Recheck
6 Recovery Parameter Integrity Recheck
7 Recovery Preconditions Recheck
8 Recovery Dependencies Recheck
9 Recovery Idempotency / Duplicate Guard
10 Recovery Execution Plan
11 Controlled Recovery Executor Registry
12 Recovery Result Capture
13 Retry Result Verification
14 Rollback Result Verification
15 Recovery Variance / Failure Classification
16 Recovery Read Model
17 Controlled Recovery Execution API
18 Safety / Authority / Determinism / Regression
19 Phase 9-17 Final Gate

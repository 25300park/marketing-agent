# Phase 9-16 Human Recovery Authorization & Controlled Recovery Preparation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build human recovery authorization plus controlled recovery preparation above Phase 9-15 without performing recovery.

**Architecture:** Phase 9-16 consumes immutable recovery-governance cases, records explicit human authorization for a selected recovery path, validates evidence/target/parameters/preconditions/dependencies/risk, and creates an immutable recovery-preparation packet. Retry, rollback, and other recovery execution remain out of scope.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_16_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `executive_recovery_authorization_*`, `executive_recovery_preparation_*`, `phase9_16_*`, `PHASE9_16_DESIGN.md`, `PHASE9_16_IMPLEMENTATION_PLAN.md`.
- Preserve execution-result, verification-record, and recovery-governance-record immutability.
- Require human authorization, allowed role, selected recovery path, and evidence.
- Require target and parameter locks.
- Require recovery precondition/dependency validation and risk acknowledgement.
- Require idempotency for retry.
- Never auto-authorize recovery.
- Never retry, rollback, or execute recovery.
- Never mutate external delivery, budget, policy, provider, or secrets.
- Run `py phase9_16_verify.py` in the real worktree.
- Confirm Phase 9-15 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_16_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the production module named by Task N in `PHASE9_16_DESIGN.md`.
- [ ] Run `py phase9_16_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_16_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

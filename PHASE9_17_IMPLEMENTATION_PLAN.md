# Phase 9-17 Controlled Recovery Execution & Recovery Result Verification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the controlled recovery executor for authorized RETRY/ROLLBACK paths and immediately verify recovery outcomes.

**Architecture:** Phase 9-17 consumes immutable Phase 9-16 authorization/preparation records, rechecks freshness, locks, dependencies, preconditions and idempotency, dispatches only allowlisted recovery handlers, and writes an immutable verified recovery result. Any failed/partial/mismatched recovery stops at human review without automatic second recovery.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_17_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `executive_controlled_recovery_*`, `phase9_17_*`, `PHASE9_17_DESIGN.md`, `PHASE9_17_IMPLEMENTATION_PLAN.md`.
- Require current AUTHORIZED recovery authorization and READY preparation.
- Allow only RETRY and ROLLBACK execution.
- Require target/parameter integrity.
- Recheck preconditions and dependencies immediately before dispatch.
- Require idempotency and duplicate-recovery blocking.
- Verify observed recovery outcome immediately.
- Never retry or rollback again automatically.
- Never auto-create corrective action.
- Never mutate external delivery, budget, policy, provider, or secrets.
- Recovery execution result immutable after creation.
- Run `py phase9_17_verify.py` in the real worktree.
- Confirm Phase 9-16 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_17_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the production module named by Task N in `PHASE9_17_DESIGN.md`.
- [ ] Run `py phase9_17_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_17_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

# Phase 9-13 Controlled Execution Orchestration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first controlled execution layer, strictly limited to authorized allowlisted internal/simulated actions.

**Architecture:** Phase 9-13 consumes an immutable READY preparation packet plus immutable AUTHORIZED execution authorization. Before dispatch, it revalidates authorization freshness, target lock, parameter integrity, preconditions, dependencies, and idempotency. Dispatch occurs only through an explicit executor registry; results and audits are immutable, and partial failure only prepares rollback.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_13_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `executive_controlled_execution_*`, `phase9_13_*`, `PHASE9_13_DESIGN.md`, `PHASE9_13_IMPLEMENTATION_PLAN.md`.
- Require READY preparation and AUTHORIZED non-expired/non-superseded/non-revoked authorization.
- Require allowlisted action.
- Require target lock and parameter integrity.
- Recheck preconditions and dependencies immediately before execution.
- Require idempotency / duplicate blocking.
- Use only registered executor handlers.
- No arbitrary/raw execution.
- No external publish/delivery.
- No budget/policy/provider/secret mutation.
- No rollback execution in this phase.
- Run `py phase9_13_verify.py` in the real worktree.
- Confirm Phase 9-12 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_13_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the production module named by Task N in `PHASE9_13_DESIGN.md`.
- [ ] Run `py phase9_13_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_13_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

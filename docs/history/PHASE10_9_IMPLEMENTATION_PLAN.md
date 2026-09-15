# Phase 10-9 Runtime Failure / Retry Control Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Classify runtime failures and prepare governed retry metadata/records without retry execution.

**Architecture:** Phase 10-9 consumes immutable Phase 10-8 results, normalizes failure semantics, binds existing retry policy, rechecks attempt/idempotency/authorization/integrity/precondition/dependency conditions, classifies provider failures, computes backoff metadata, escalates ambiguous/high-risk cases to human review, and emits immutable retry-preparation or terminal-failure records.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE10_9_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `runtime_retry_*`, `phase10_9_*`, `PHASE10_9_DESIGN.md`, `PHASE10_9_IMPLEMENTATION_PLAN.md`.
- No auto retry, redispatch, or auto recovery.
- No new retry engine or queue.
- No result/context/lineage mutation.
- No authorization/idempotency/attempt/backoff bypass.
- No gate approval/bypass.
- Preserve no-external-delivery.
- Run `py phase10_9_verify.py` in real worktree.
- Confirm Phase 10-8..10-1, Phase 9, 8, 7 regressions PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase10_9_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the Task production module.
- [ ] Run `py phase10_9_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase10_9_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

# Phase 10-6 Controlled Agent Dispatcher Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dispatch only ELIGIBLE Phase 10 work requests to existing Marketing Agent services through a controlled adapter.

**Architecture:** Phase 10-6 is the first controlled write/dispatch boundary. The caller supplies only immutable record identifiers; the dispatcher resolves existing records/services, rechecks authorization and integrity, claims idempotency/concurrency, invokes an existing service adapter under mock-only/no-external-delivery constraints, and records an immutable receipt.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE10_6_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `runtime_controlled_dispatch_*`, `phase10_6_*`, `PHASE10_6_DESIGN.md`, `PHASE10_6_IMPLEMENTATION_PLAN.md`.
- Existing service adapter only; no new agent engine/queue.
- Caller cannot override work type, target, parameters, or constraints.
- Authorization and ELIGIBLE decision must be current.
- Parameter/constraint integrity and idempotency required.
- No auto retry.
- Preserve mock-only / no-external-delivery.
- Run `py phase10_6_verify.py` in real worktree.
- Confirm Phase 10-5..10-1, Phase 9, 8, 7 regressions PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase10_6_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the Task production module.
- [ ] Run `py phase10_6_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase10_6_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

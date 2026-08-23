# Phase 9-12 Human Execution Authorization Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a controlled human authorization layer above Phase 9-11 execution preparation without executing anything.

**Architecture:** Phase 9-12 consumes only READY immutable preparation packets, requires explicit human-origin authorization and confirmation of execution-relevant safety inputs, then records an immutable authorization decision. The API contains no execution, rollback, publish, budget, policy, provider, or campaign mutation endpoint.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_12_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `executive_execution_authorization_*`, `phase9_12_*`, `PHASE9_12_DESIGN.md`, `PHASE9_12_IMPLEMENTATION_PLAN.md`.
- READY preparation packet required.
- Require `authorization_origin=HUMAN_MANUAL`.
- Require authorized role and evidence.
- Require target/parameter/constraint/dependency/precondition confirmations.
- Require impact acknowledgement and rollback confirmation.
- Never auto-authorize or auto-execute.
- Never execute or rollback.
- Never mutate campaign, budget, policy, publisher, or provider.
- Authorization record immutable after creation.
- Run `py phase9_12_verify.py` in the real worktree.
- Confirm Phase 9-11 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_12_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the production module named by Task N in `PHASE9_12_DESIGN.md`.
- [ ] Run `py phase9_12_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_12_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

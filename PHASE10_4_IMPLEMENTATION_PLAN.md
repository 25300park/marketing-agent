# Phase 10-4 Runtime Work Request Builder Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build immutable, canonical runtime work requests from validated Phase 10-3 task mappings without dispatching work.

**Architecture:** Phase 10-4 snapshots mapping inputs, binds existing agent/service/gates/dependencies, generates deterministic request identity and idempotency, evaluates structural readiness, and exposes read-only request lookup. Runtime dispatch remains Phase 10-5+.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE10_4_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `runtime_work_request_*`, `phase10_4_*`, `PHASE10_4_DESIGN.md`, `PHASE10_4_IMPLEMENTATION_PLAN.md`.
- No runtime dispatch/direct agent execution.
- No authorization/mapping/agent mutation.
- No gate approval/bypass.
- No new agent/work type/queue.
- Preserve mock/no-external-delivery constraints.
- Run `py phase10_4_verify.py` in real worktree.
- Confirm Phase 10-3, 10-2, 10-1, Phase 9, 8, 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase10_4_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the Task production module.
- [ ] Run `py phase10_4_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase10_4_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

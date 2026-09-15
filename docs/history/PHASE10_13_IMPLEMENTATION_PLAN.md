# Phase 10-13 Controlled Publish Preparation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce immutable publish preparation records from PUBLISH_READY Publisher Gate outputs.

**Architecture:** Phase 10-13 consumes immutable Phase 10-12 Publisher Gate results, rebinds governance lineage, rechecks target/channel integrity, freezes the preview payload, binds artifact/evidence references, snapshots connector readiness and credential-reference presence, evaluates publish preconditions, prepares an idempotency key, and emits an immutable preparation record. Phase 10-14 remains the human publish-authorization boundary.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE10_13_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `runtime_publish_preparation_*`, `phase10_13_*`, `PHASE10_13_DESIGN.md`, `PHASE10_13_IMPLEMENTATION_PLAN.md`.
- No publish authorization/execution/external delivery.
- No target/channel retargeting.
- No payload/content mutation or auto rewrite.
- No artifact generation/store.
- Connector readiness snapshot only; no connector mutation.
- Credential references only; never secret material.
- No QA/CEO/Publisher override.
- No result/context/lineage mutation.
- Run `py phase10_13_verify.py` in real worktree.
- Confirm Phase 10-12..10-1, Phase 9, 8, 7 regressions PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase10_13_taskN_test.py` before implementation and confirm RED.
- [ ] Create the Task production module.
- [ ] Run `py phase10_13_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase10_13_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

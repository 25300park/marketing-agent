# Phase 10-18 Runtime Operations Final Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a read-only Phase 10 operations integration layer that correlates the existing runtime lifecycle without new authority.

**Architecture:** Phase 10-18 inventories Phase 10 components, correlates request/result and agent/dispatch, integrates QA/CEO/Publisher and publish lifecycle states, validates end-to-end lineage/state consistency, aggregates evidence/audit references, derives attention and canonical stage, and exposes a read-only operations model/API.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE10_18_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `runtime_operations_*`, `phase10_18_*`, and Phase 10-18 docs.
- No new operational authority or decisions/execution.
- No auto retry/recovery/repair/republish.
- No state/result/context/lineage/evidence/audit mutation.
- No new orchestrator/workflow/queue/approval/publish/recovery engine.
- No provider/secret/budget change.
- Run `py phase10_18_verify.py` in real worktree.
- Confirm Phase 10-17..10-1, Phase 9, 8, 7 regressions PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase10_18_taskN_test.py` before implementation and confirm RED.
- [ ] Create the Task production module.
- [ ] Run `py phase10_18_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase10_18_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

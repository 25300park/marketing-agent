# Phase 9-11 Controlled Execution Preparation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a preparation-only execution packet pipeline above approved Phase 9-10 corrective decisions.

**Architecture:** Phase 9-11 accepts only approved human-origin corrective decisions, binds the chosen action and execution target, validates parameters/constraints/dependencies/preconditions, creates impact and rollback previews, and produces an immutable preparation packet. The subsystem explicitly has no execution authorization or execution endpoint.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_11_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `executive_execution_preparation_*`, `phase9_11_*`, `PHASE9_11_DESIGN.md`, and `PHASE9_11_IMPLEMENTATION_PLAN.md`.
- Require APPROVED corrective decision with `decision_origin=HUMAN_MANUAL`.
- Require authorized preparer and evidence.
- Validate target, parameters, constraints, dependencies, preconditions, impact preview, and rollback preparation.
- No execution authorization.
- No execution authority.
- No execution endpoint.
- No campaign/budget/policy/provider/publish mutation.
- Preparation packet immutable after creation.
- Run `py phase9_11_verify.py` in the real worktree.
- Confirm Phase 9-10 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_11_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the production module named by Task N in `PHASE9_11_DESIGN.md`.
- [ ] Run `py phase9_11_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_11_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

# Phase 9-1 Console Foundation & Contracts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the contract/read-model foundation for the Executive Operations & Management Console.

**Architecture:** Phase 9-1 adapts immutable Phase 8 read models into a console-specific read model. Session, role, permission, navigation, panel, widget, filter, view-state, evidence, alert, and action-availability components remain isolated from business state and execution authority. APIs are GET-only.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_1_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only new `executive_console_*`, `phase9_1_*` files.
- GET-only API.
- UI state must never mutate business state.
- No execution authority.
- Preserve Phase 8 human-decision and governance boundaries.
- Run `py phase9_1_verify.py` in the real worktree.
- Confirm Phase 8-19 through Phase 7 regression gates PASS.
- Run `git diff --check` and ensure no existing tracked source shows `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_1_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact production module defined by `PHASE9_1_DESIGN.md`.
- [ ] Run `py phase9_1_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_1_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

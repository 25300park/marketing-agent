# Phase 9-7 Human Decision Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a controlled Human Decision Console that records explicit human decisions without creating execution authority.

**Architecture:** Phase 9-7 consumes Phase 9-6 decision-preparation context and Phase 8 human-decision/governance records. It exposes read views for decision context and a single controlled POST for immutable human decision records. Decision recording remains distinct from execution instructions.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_7_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only new `executive_human_decision_console_*`, `phase9_7_*` files.
- Require `decision_origin=HUMAN_MANUAL`.
- Require an authorized human role.
- Require decision evidence.
- Never auto-decide, auto-approve, or auto-select.
- Never create an execution instruction.
- Decision records are immutable after creation.
- No execution authority.
- Run `py phase9_7_verify.py` in the real worktree.
- Confirm Phase 9-6 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_7_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact production module defined by `PHASE9_7_DESIGN.md`.
- [ ] Run `py phase9_7_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_7_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

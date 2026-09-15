# Phase 9-8 Decision Outcome & Follow-up Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the read-only Decision Outcome & Follow-up Console above Phase 9-7 and Phase 8 outcome read models.

**Architecture:** Phase 9-8 adapts existing expected/actual outcome, variance, effectiveness, risk-materialization, observation-window, confidence, follow-up trigger/readiness, and evidence state into a console-specific read model. It never changes the original human decision or executes follow-up actions.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_8_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only new `executive_outcome_console_*`, `phase9_8_*` files.
- Never fabricate actual outcomes.
- Never mutate expected outcomes.
- Never manipulate variance.
- Never reclassify effectiveness.
- Never execute follow-up.
- Never reverse the original decision.
- GET-only API.
- No execution authority.
- Run `py phase9_8_verify.py` in the real worktree.
- Confirm Phase 9-7 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_8_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact production module defined by `PHASE9_8_DESIGN.md`.
- [ ] Run `py phase9_8_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_8_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

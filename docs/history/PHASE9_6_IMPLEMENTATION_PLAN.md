# Phase 9-6 Decision Preparation Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the read-only Decision Preparation Console above Phase 9-5 and Phase 8 decision-preparation read models.

**Architecture:** Phase 9-6 adapts existing decision-preparation evidence, assumptions, conflicts, alternatives, risk, expected outcome, confidence, readiness, and missing-evidence state into a console-specific pre-decision read model. It does not make, approve, or execute decisions.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_6_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only new `executive_decision_prep_console_*`, `phase9_6_*` files.
- Never generate decisions.
- Never auto-select options.
- Never auto-approve.
- Never reclassify readiness.
- Never mutate confidence.
- Never recalculate risk.
- GET-only API.
- No execution authority.
- Preserve Phase 8 human-decision/governance boundaries.
- Run `py phase9_6_verify.py` in the real worktree.
- Confirm Phase 9-5 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_6_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact production module defined by `PHASE9_6_DESIGN.md`.
- [ ] Run `py phase9_6_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_6_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

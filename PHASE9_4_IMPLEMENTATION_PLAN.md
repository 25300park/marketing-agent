# Phase 9-4 Advisory & Recommendation Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the read-only Advisory & Recommendation Console above Phase 9-3 and Phase 8 advisory read models.

**Architecture:** Phase 9-4 adapts existing Phase 8 advisory/recommendation state into console-specific views for detail, priority, confidence, risk, benefit, constraints, evidence, historical similarity, contradiction, comparison, and review-state preparation. It never recalculates the recommendation or mutates priority/confidence.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_4_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only new `executive_advisory_console_*`, `phase9_4_*` files.
- Never recalculate recommendations.
- Never mutate priority or confidence.
- GET-only API.
- No execution authority.
- Preserve Phase 8 human-decision/governance boundaries.
- Run `py phase9_4_verify.py` in the real worktree.
- Confirm Phase 9-3, 9-2, 9-1, Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_4_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact production module defined by `PHASE9_4_DESIGN.md`.
- [ ] Run `py phase9_4_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_4_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

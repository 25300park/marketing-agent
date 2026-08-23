# Phase 9-5 Scenario / Strategic Options Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the read-only Scenario / Strategic Options Console above Phase 9-4 and Phase 8 scenario read models.

**Architecture:** Phase 9-5 adapts existing strategic scenarios and options into console-specific views for strategic questions, options, benefits, risks, cost/resource requirements, dependencies, constraints, evidence quality, historical effectiveness, comparison matrices, and trade-off displays. It does not generate options, recalculate scenarios, mutate scores, or auto-select an option.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_5_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only new `executive_scenario_console_*`, `phase9_5_*` files.
- Never recalculate scenarios.
- Never generate new strategic options.
- Never mutate option scores.
- Never auto-select options.
- GET-only API.
- No execution authority.
- Preserve Phase 8 human-decision/governance boundaries.
- Run `py phase9_5_verify.py` in the real worktree.
- Confirm Phase 9-4 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_5_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact production module defined by `PHASE9_5_DESIGN.md`.
- [ ] Run `py phase9_5_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_5_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

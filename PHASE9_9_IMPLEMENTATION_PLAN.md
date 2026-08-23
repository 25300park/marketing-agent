# Phase 9-9 Corrective Action Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a read-only Corrective Action Console above Phase 9-8 and Phase 8 corrective-action read models.

**Architecture:** Phase 9-9 adapts material variance, root cause, risk-materialization, corrective candidates, constraints, cost/benefit, trade-off, revisit recommendation, readiness, evidence, and confidence into a console-specific read model. It never approves or executes corrective actions.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_9_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only new `executive_corrective_console_*`, `phase9_9_*` files.
- Never auto-execute corrective actions.
- Never reverse decisions.
- Never auto-select corrective candidates.
- Never mutate campaigns, budget, or policy.
- GET-only API.
- No execution authority.
- Preserve Phase 8 human-decision/governance boundaries.
- Run `py phase9_9_verify.py` in the real worktree.
- Confirm Phase 9-8 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_9_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact production module defined by `PHASE9_9_DESIGN.md`.
- [ ] Run `py phase9_9_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_9_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

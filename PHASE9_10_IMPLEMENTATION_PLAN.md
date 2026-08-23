# Phase 9-10 Corrective Human Approval & Decision Record Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the controlled corrective human approval and decision-recording console above Phase 9-9.

**Architecture:** Phase 9-10 consumes corrective review context and records a human-origin corrective decision with evidence, constraints acknowledgement, expected corrective outcome, accountability, and immutable decision state. Approval never creates execution authority or an execution instruction.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_10_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only new `executive_corrective_decision_console_*`, `phase9_10_*` files.
- Require `decision_origin=HUMAN_MANUAL`.
- Require an authorized role.
- Require corrective evidence.
- Never auto-decide, auto-approve, or auto-select.
- Never create an execution instruction.
- Never mutate original decision or outcome records.
- Corrective decision records are immutable after creation.
- No execution authority.
- Run `py phase9_10_verify.py` in the real worktree.
- Confirm Phase 9-9 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_10_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact production module defined by `PHASE9_10_DESIGN.md`.
- [ ] Run `py phase9_10_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_10_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

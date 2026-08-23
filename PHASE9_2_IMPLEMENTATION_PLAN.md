# Phase 9-2 Executive Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Executive Dashboard aggregation/read layer above Phase 9-1.

**Architecture:** Phase 9-2 consumes Phase 9-1 and Phase 8 read models and only aggregates/presents them. Dashboard components expose company/marketing/campaign health, financial and lead-quality summaries, critical alerts, decision/advisory/outcome/corrective queues, governance status, evidence freshness, and GET-only APIs.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_2_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only new `executive_dashboard_*`, `phase9_2_*` files.
- Do not recalculate business metrics inside the dashboard.
- GET-only API.
- UI/read-model state must never mutate business state.
- No execution authority.
- Preserve Phase 8 human-decision/governance boundaries.
- Run `py phase9_2_verify.py` in the real worktree.
- Confirm Phase 9-1 and Phase 8-19 through Phase 7 regressions PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_2_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact production module defined by `PHASE9_2_DESIGN.md`.
- [ ] Run `py phase9_2_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_2_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

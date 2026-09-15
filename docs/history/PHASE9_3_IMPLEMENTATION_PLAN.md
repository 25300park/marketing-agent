# Phase 9-3 KPI & Health Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the read-only KPI & Health Console above Phase 9-2 and Phase 8 KPI read models.

**Architecture:** Phase 9-3 adapts existing KPI observations and governance-derived health/freshness/confidence state into an explainable console model. It supports definition, observation, trend display, health/freshness/confidence views, evidence, windows, dimensions, comparison, exceptions, drill-down context, aggregation, and GET-only APIs without metric recalculation or threshold mutation.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_3_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only new `executive_kpi_console_*`, `phase9_3_*` files.
- Never recalculate source metrics.
- Never mutate thresholds or reclassify Phase 8 health.
- GET-only API.
- No execution authority.
- Preserve Phase 8 human-decision/governance boundaries.
- Run `py phase9_3_verify.py` in the real worktree.
- Confirm Phase 9-2, Phase 9-1, Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_3_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact production module defined by `PHASE9_3_DESIGN.md`.
- [ ] Run `py phase9_3_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_3_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

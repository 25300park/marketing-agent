# Phase 9-15 Exception / Recovery Governance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build recovery governance above Phase 9-14 verification results without executing retry, rollback, or recovery.

**Architecture:** Phase 9-15 consumes immutable verification exceptions, classifies exception/severity/blast radius/recoverability, evaluates retry and rollback eligibility, builds recovery options/trade-offs/recommendation, and writes an immutable human-review governance record. Recovery execution remains outside this phase.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE9_15_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `executive_recovery_governance_*`, `phase9_15_*`, `PHASE9_15_DESIGN.md`, `PHASE9_15_IMPLEMENTATION_PLAN.md`.
- Preserve execution result and verification record immutability.
- Require exception/severity/blast-radius/recoverability assessment.
- Retry eligibility only.
- Rollback eligibility only.
- Human review required for recovery.
- Never auto retry, rollback, recover, correct, or authorize.
- Never mutate external delivery, budget, policy, provider, or secrets.
- Recovery record immutable after creation.
- Run `py phase9_15_verify.py` in the real worktree.
- Confirm Phase 9-14 through Phase 9-1 and Phase 8-19 through Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase9_15_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the production module named by Task N in `PHASE9_15_DESIGN.md`.
- [ ] Run `py phase9_15_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase9_15_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

# Phase 8-19 Executive Corrective Decision Recording & Governance Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the final human corrective-decision recording and Phase 8 governance closure layer.

**Architecture:** Phase 8-19 consumes Phase 8-18 human corrective-decision packets and records the human result using isolated new modules. It validates authority/consistency, binds rationale/evidence, preserves accountability and trace, emits an immutable closure packet, and verifies Phase 8-wide closure without execution authority.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE8_19_DESIGN.md`

## Global Constraints
- Never modify prior Phase tracked source.
- Use only new `executive_corrective_governance_*`, `executive_corrective_decision_record_*`, `phase8_19_*` production/test files.
- Human decision origin is mandatory.
- No automatic approval or execution authority.
- GET-only API.
- Deterministic immutable snapshots.
- Run `py phase8_19_verify.py` in the real worktree.
- Confirm Phase 8-18 through Phase 7 regressions PASS.
- Confirm no prior tracked source is modified before staging.

---

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase8_19_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the exact module defined by `PHASE8_19_DESIGN.md`.
- [ ] Run `py phase8_19_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase8_19_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

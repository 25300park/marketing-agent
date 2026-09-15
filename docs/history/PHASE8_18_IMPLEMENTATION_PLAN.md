# Phase 8-18 Executive Corrective Action Decision Preparation & Human Approval Governance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a corrective-action decision preparation and human-approval governance layer above Phase 8-17.

**Architecture:** Phase 8-18 consumes Phase 8-17 review packets and corrective-action candidates, validates candidates and evidence, checks constraints and authority, compares alternatives, reassesses risk/benefit, ranks actions, classifies human-review recommendations, and emits immutable human-only corrective-decision packets. All production files use the new `executive_corrective_decision_*` namespace to avoid prior-phase file collisions.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE8_18_DESIGN.md`

## Global Constraints
- Never modify prior Phase source.
- Never reuse or overwrite existing tracked filenames from prior Phases.
- Never add automatic approval, execution, reversal, decision mutation, budget, publication, provider, or policy authority.
- Human approval remains mandatory.
- Preserve evidence lineage and missing/unknown semantics.
- Corrective-decision snapshots are immutable and deterministic.
- Deterministic SHA-256 identities.
- Run `py phase8_18_verify.py` in the real worktree.

---

### Task 1-19 Execution Pattern

Each task follows this fixed TDD cycle:
- [ ] Write the corresponding `phase8_18_taskN_test.py`.
- [ ] Run it and confirm failure because the production module is absent.
- [ ] Create the task-specific production module shown in `PHASE8_18_DESIGN.md`.
- [ ] Run the task test and confirm PASS.
- [ ] Continue to the next task.
- [ ] After Task 19, run `py phase8_18_verify.py`.
- [ ] Confirm Phase 8-17 through Phase 7 regressions PASS in the real worktree.
- [ ] Run `git diff --check` before staging.

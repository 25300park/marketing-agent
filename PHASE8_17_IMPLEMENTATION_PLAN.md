# Phase 8-17 Executive Decision Review & Corrective Action Preparation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a decision review and corrective-action preparation layer above Phase 8-16.

**Architecture:** Phase 8-17 consumes follow-up triggers and outcome evidence, creates immutable review cases, evaluates material variance and risk realization, classifies root causes, produces advisory corrective-action candidates, checks constraints and trade-offs, and emits a human-only executive review packet.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE8_17_DESIGN.md`

## Global Constraints
- Never modify prior Phase source.
- Never add automatic execution, reversal, decision mutation, budget, publication, provider, or policy authority.
- Human review remains authoritative.
- Preserve evidence lineage and missing/unknown semantics.
- Review snapshots are immutable and deterministic.
- Deterministic SHA-256 identities.
- Run `py phase8_17_verify.py` in the real worktree.

---

### Task 1-19 Execution Pattern

Each task follows this fixed TDD cycle:
- [ ] Write the corresponding `phase8_17_taskN_test.py`.
- [ ] Run it and confirm failure because the production module is absent.
- [ ] Create the task-specific production module shown in `PHASE8_17_DESIGN.md`.
- [ ] Run the task test and confirm PASS.
- [ ] Continue to the next task.
- [ ] After Task 19, run `py phase8_17_verify.py`.
- [ ] Confirm Phase 8-16 through Phase 7 regressions PASS in the real worktree.
- [ ] Run `git diff --check` before staging.

# Phase 10-3 Executive Command → Agent Task Mapping Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert authorized executive commands into validated, non-dispatched task mappings for existing Marketing Agents.

**Architecture:** Phase 10-3 consumes Phase 10-1 contracts and Phase 10-2 agent adapters. It produces deterministic mapping descriptors and read-only lookup surfaces only. Dispatch, execution, new authorization, and new operational authority remain out of scope.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE10_3_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `runtime_command_*`, `phase10_3_*`, `PHASE10_3_DESIGN.md`, `PHASE10_3_IMPLEMENTATION_PLAN.md`.
- No runtime dispatch/direct agent execution.
- No new agents/work types.
- Require Phase 9 authorization lineage and existing-agent compatibility.
- Preserve mock/no-external-delivery constraints.
- Run `py phase10_3_verify.py` in the real worktree.
- Confirm Phase 10-2, 10-1, Phase 9, 8, 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase10_3_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the Task production module.
- [ ] Run `py phase10_3_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase10_3_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

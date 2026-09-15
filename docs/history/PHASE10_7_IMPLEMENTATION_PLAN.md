# Phase 10-7 Agent Execution Context Binding Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create immutable execution contexts for controlled existing-agent dispatches.

**Architecture:** Phase 10-7 snapshots complete lineage and runtime identity after Phase 10-6 accepts/starts a dispatch. It binds immutable inputs, evidence, gate requirements, execution mode, and read-only provider metadata, then fingerprints the context for Phase 10-8 result capture and later recovery/audit.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE10_7_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `runtime_execution_context_*`, `phase10_7_*`, `PHASE10_7_DESIGN.md`, `PHASE10_7_IMPLEMENTATION_PLAN.md`.
- Valid immutable ACCEPTED/RUNNING dispatch receipt required.
- Full lineage and existing agent/service/work-type bindings required.
- No agent/service/work-type retargeting.
- No parameter/constraint/gate mutation.
- Provider/model metadata read-only.
- No new agent/queue/execution engine.
- Preserve no-external-delivery.
- Run `py phase10_7_verify.py` in real worktree.
- Confirm Phase 10-6..10-1, Phase 9, 8, 7 regressions PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase10_7_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the Task production module.
- [ ] Run `py phase10_7_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase10_7_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

# Phase 10-1 Runtime Integration Contracts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Define contract-first runtime integration between the Phase 9 Executive Control Plane and the existing Marketing Agent runtime.

**Architecture:** Phase 10-1 creates only immutable/validation contracts. It does not dispatch runtime work, create new agents, create a new queue, or create duplicate approval systems. Runtime requests bind authorized Phase 9 lineage to existing agents, allowlisted work types, existing QA/CEO/Publisher gates, and common result/failure/idempotency contracts.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE10_1_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `runtime_*_contracts.py`, `phase10_1_*`, `PHASE10_1_DESIGN.md`, `PHASE10_1_IMPLEMENTATION_PLAN.md`.
- Contract-only; no actual dispatch implementation.
- Reuse existing 10-agent registry concept only; do not create a new agent.
- Reuse existing QA, CEO approval, and Publisher gates by binding only.
- No duplicate engine, queue, or approval system.
- Require Phase 9 authorization binding, allowlisted work type, allowlisted existing agent, parameters, constraints, preconditions, evidence, and idempotency.
- No authorization/QA/CEO/Publisher bypass.
- No arbitrary/raw command execution.
- No external publish/delivery.
- No budget/provider/secret mutation.
- Run `py phase10_1_verify.py` in the real worktree.
- Confirm Phase 9, Phase 8, and Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase10_1_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the production module for Task N.
- [ ] Run `py phase10_1_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase10_1_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

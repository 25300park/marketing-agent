# Phase 10-2 Existing Agent Registry Adapter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a read-only adapter from existing Marketing Agent definitions to canonical Phase 10 runtime descriptors.

**Architecture:** Phase 10-2 discovers and maps existing agents only. It exposes canonical IDs, roles, capabilities, bindings, metadata, gates, validation, duplicate detection, and read-only lookup. It does not create a second registry or dispatch runtime work.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE10_2_DESIGN.md`

## Global Constraints
- Never modify prior tracked Phase source.
- Use only `runtime_agent_*`, `phase10_2_*`, `PHASE10_2_DESIGN.md`, `PHASE10_2_IMPLEMENTATION_PLAN.md`.
- Existing-agent-only adapter.
- No agent creation/deletion/replacement.
- No duplicate registry.
- Require canonical ID, source ref, runtime target, and service ref.
- Require role/capability/work-type mapping.
- Provider/model/config metadata read-only.
- Bind existing safety and approval gates only.
- Registry API read-only.
- No runtime dispatch or external delivery.
- No provider/model/secret mutation.
- Run `py phase10_2_verify.py` in real worktree.
- Confirm Phase 10-1, Phase 9, Phase 8, Phase 7 regression PASS.
- Run `git diff --check`; existing tracked source must not show `M`.

### Task 1-19 TDD Execution
For every Task N:
- [ ] Run `py phase10_2_taskN_test.py` before implementation and confirm missing-module failure.
- [ ] Create the production module for Task N.
- [ ] Run `py phase10_2_taskN_test.py` and confirm PASS.
- [ ] After Task 19 run `py phase10_2_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short` and ensure no existing tracked source shows `M`.

# Phase 13 Credential / Secret / Environment Production Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Phase 13 production credential-reference and secret-safety layer without persisting secret values.

**Architecture:** Metadata and credential references are persistent; secret values are resolved only at runtime through an injected loader, validated against environment/scope, and never included in logs or audit records. Startup readiness, expiry metadata, redaction, and mutation boundaries preserve Phase 12 connector behavior.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE13_DESIGN.md`

## Full-Build TDD
For each Task 1-19:
- [ ] Run `py phase13_taskN_test.py` before implementation and confirm RED.
- [ ] Implement the smallest production module needed.
- [ ] Re-run the test and confirm GREEN.

After Task 19:
- [ ] Run `py phase13_verify.py`.
- [ ] Run `git diff --check`.
- [ ] Run `git status --short`.
- [ ] Confirm Phase 12 / 11 / 10 / 9 / 8 / 7 regressions PASS in real worktree.
- [ ] Confirm no prior tracked source shows unexpected `M`.

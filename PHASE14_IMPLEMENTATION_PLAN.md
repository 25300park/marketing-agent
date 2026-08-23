# Phase 14 Production Security & Access Hardening Implementation Plan

> **For agentic workers:** Use superpowers:subagent-driven-development or superpowers:executing-plans to implement task-by-task.

**Goal:** Build production RBAC and security boundaries around the existing runtime, governance, publisher, and secret architecture.

**Architecture:** Existing roles and gates remain canonical. Phase 14 adds immutable role-permission views, deny-by-default authorization checks, role-specific authority bindings, rate-limit and escalation boundaries, safe security audit records, and revocation/readiness checks.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE14_DESIGN.md`

For Tasks 1-19:
- write test first and confirm RED
- implement minimal module
- confirm GREEN

After Task 19:
- run `py phase14_verify.py`
- run `git diff --check`
- run `git status --short`
- confirm Phase 13 / 12 / 11 / 10 / 9 / 8 / 7 regressions PASS in real worktree
- confirm prior tracked source has no unexpected `M`

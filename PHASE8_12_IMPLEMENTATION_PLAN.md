# Phase 8-12 Executive Governance Knowledge Retrieval Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an additive archive-first governance knowledge retrieval and decision-support layer above Phase 8-11.

**Architecture:** The Phase 8-11 archive remains canonical and immutable. Phase 8-12 creates deterministic read-only indexing, retrieval, similarity, applicability, conflict, ranking, confidence, and decision-support packet modules without adding any execution authority.

**Tech Stack:** Python 3.12+, standard library only.

**Spec:** `PHASE8_12_DESIGN.md`

## Global Constraints
- Never modify prior Phase source.
- Never add policy execution, approval, rollout, budget, publication, or provider authority.
- Archive is canonical and immutable.
- Decision-support packets are human-only advisory artifacts.
- Preserve evidence lineage and missing/unknown semantics.
- Deterministic SHA-256 identities.
- Run `py phase8_12_verify.py` in the real worktree.

---

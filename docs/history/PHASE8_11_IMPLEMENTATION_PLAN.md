# Phase 8-11 Executive Policy Lifecycle Archive Implementation Plan

Goal: additive archival and governance-knowledge consolidation layer above Phase 8-10.
Architecture: focused Python modules, task-level tests, immutable archive artifacts, version registry, advisory retention evaluation, GET-only APIs, unified verifier.
Tech Stack: Python 3.12+, standard library only.
Spec: PHASE8_11_DESIGN.md

Global constraints:
- Never modify prior Phase source.
- Never auto-retire, auto-purge, auto-delete, or auto-reactivate policies.
- Human closure remains authoritative.
- Preserve evidence lineage and auditability.
- Deterministic SHA-256 identities.
- Run `py phase8_11_verify.py` in the real worktree.

# Phase 8-3 Executive Decision Intelligence Implementation Plan

Goal: additive Phase 8-3 subsystem above Phase 8-2.
Architecture: focused Python modules, one test per task, immutable recommendation snapshots, GET-only APIs, unified verifier.
Tech Stack: Python 3.12+, standard library only.
Spec: PHASE8_3_DESIGN.md

Global constraints:
- Never modify Phase 7, 8-1 or 8-2 source.
- Never add execution/approval/publishing/budget/provider authority.
- Preserve evidence lineage and missing semantics.
- Deterministic SHA-256 identity.
- Run `py phase8_3_verify.py` after copying to the real worktree.

# Phase 8-4 Executive Scenario Planning Implementation Plan

Goal: additive scenario-planning layer above Phase 8-3.
Architecture: focused Python modules, task-level tests, deterministic comparison/ranking, immutable snapshots, GET-only APIs, unified final verifier.
Tech Stack: Python 3.12+, standard library only.
Spec: PHASE8_4_DESIGN.md

Global constraints:
- Never modify Phase 7, 8-1, 8-2 or 8-3 source.
- Never add execution/approval/publishing/budget/provider authority.
- Keep scenario outputs advisory.
- Preserve lineage and missing/unknown semantics.
- Use deterministic SHA-256 identities.
- Run `py phase8_4_verify.py` after copying files to the real worktree.

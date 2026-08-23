# Phase 16 Operations Console / Admin Integration Implementation Plan

**Mode:** PHASE FULL-BUILD MODE

**Goal:** Integrate canonical Phase 8-15 read models and existing action boundaries into an operations-console layer.

**Architecture:** Read models feed console views. Console actions only invoke existing canonical APIs/services after RBAC and authority checks. Direct persistence/state/connector/secret access is blocked.

**Tech Stack:** Python 3.12+, standard library only.

For Tasks 1-19:
- write failing test first and confirm RED
- implement minimal module
- confirm GREEN

After Task 19:
- run `py phase16_verify.py`
- run `git diff --check`
- run `git status --short`
- confirm Phase 15 / 14 / 13 / 12 / 11 / 10 / 9 / 8 / 7 regressions PASS in real worktree
- confirm no prior tracked source shows unexpected `M`

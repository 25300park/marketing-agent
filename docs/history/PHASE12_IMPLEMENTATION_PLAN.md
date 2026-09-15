# Phase 12 Live Connector Integration — Full-Build Implementation Plan

**Mode:** PHASE FULL-BUILD MODE

**Goal:** Implement connector integration boundaries for WordPress, Meta, Instagram, YouTube, and TikTok while keeping all actual live delivery disabled by default.

**Testing:** Task 1-19 TDD RED→GREEN, then `phase12_verify.py`.

**Production safety:** package tests and dry-run adapters must not perform external network publication.

After implementation:
- run `py phase12_verify.py`
- run `git diff --check`
- run `git status --short`
- confirm Phase 11 / 10 / 9 / 8 / 7 regressions PASS in the real worktree.

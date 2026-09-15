# Repository Maintenance Guide

## Purpose

This guide defines the safe maintenance baseline for the MRHOMES Marketing Agent repository.

The repository cleanup reduced the tracked Git root to fewer than 1,000 entries and moved historical validation assets into structured locations. The maintenance policy is intended to prevent root bloat, local diagnostic artifacts, and accidental production or Git mutations from reappearing.

## Standard health check

Run from Git Bash:

```bash
cd "/d/03. Marketing Agent/phase1/dashboard"
py tools/repository_health_check.py
```

The health check is read-only. It does not add files, commit, push, restart production, or perform external network delivery.

A healthy repository returns:

```text
REPOSITORY_HEALTH = PASS
```

Any failed guard returns:

```text
REPOSITORY_HEALTH = BLOCKED
```

## Required guards

The standard health check verifies:

1. Branch is `master`.
2. Local `HEAD` matches local `origin/master`.
3. Git worktree is clean.
4. Tracked root entries remain below `1000`.
5. Local diagnostic and backup artifact probes are covered by `.gitignore`.
6. Critical verification scripts pass:
   - `verification/phase08/phase8_3_verify.py`
   - `verification/phase21/phase21_verify.py`
   - `verification/phase22/phase22_verify.py`
7. Production has exactly one supervisor and one server with the expected parent-child relationship.

## Root-entry policy

The hard maintenance threshold is:

```text
tracked Git root entries < 1000
```

New tests, verification scripts, generated evidence, snapshots, reports, and historical artifacts must be placed under an appropriate subdirectory rather than added directly to the repository root.

Preferred locations include:

- `tests/`
- `verification/`
- `tools/`
- `docs/`
- `docs/history/`

## Local-only artifact policy

The following classes are intentionally ignored and should remain local-only:

```text
.cleanup_*
.pre_phase23_*
.phase23_*
*.bak
*.backup
*.db
*.sqlite
*.sqlite3
*.log
*.tmp
```

Do not stage these artifacts merely to make `git status` clean.

## Production safety

The production runtime follows:

```text
production_supervisor.py
  -> production_server.py
  -> Waitress
  -> wsgi.py
  -> api.py
```

Maintenance work must not terminate or restart this chain unless restart is the explicit phase objective.

The Marketing Agent MVP external-delivery policy remains:

```text
MOCK
SIMULATED
NO_EXTERNAL_DELIVERY
```

Repository maintenance must not trigger actual SNS publication or other external delivery.

## Prohibited cleanup shortcuts

Do not use these commands as cleanup shortcuts:

```text
git add .
git clean
git reset --hard
git restore .
git checkout .
```

Do not bulk-delete unfamiliar files merely because they are untracked.

Use explicit path manifests or narrowly scoped commands for cleanup and staging.

## Safe staging policy

Stage only the intended paths.

Example:

```bash
git add -- .gitignore
```

Before committing:

```bash
git diff --cached --name-only
git diff --cached --check
```

The staged path list must match the phase scope exactly.

## Failure response

If `tools/repository_health_check.py` returns `BLOCKED`:

1. Do not commit or push.
2. Identify the specific failed guard.
3. Diagnose the root cause before applying a fix.
4. Re-run the health check after correction.
5. Commit only after fresh verification returns `PASS`.

## Pre-push validation

Immediately after creating a local maintenance commit and before pushing it, local `HEAD` is expected to be one commit ahead of `origin/master`.

Use:

```bash
py tools/repository_health_check.py --allow-ahead 1
```

This exception only permits local commits ahead of `origin/master`. A repository that is behind `origin/master` still fails.

The default health check remains strict and requires zero ahead / zero behind after push.

## Optional focused checks

To omit the regression verification scripts temporarily:

```bash
py tools/repository_health_check.py --skip-verify
```

To omit production-process validation temporarily:

```bash
py tools/repository_health_check.py --skip-process
```

These options are diagnostic conveniences only. Final maintenance approval should use the full default health check.

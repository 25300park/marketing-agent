# MRHOMES Marketing Agent
# Production Deployment Runbook

## 1. Purpose

This runbook defines the production deployment, validation,
restart, recovery, and rollback procedure for the
MRHOMES Marketing Agent runtime.

Production runtime path:

production_supervisor.py
-> production_server.py
-> Waitress
-> wsgi.py
-> runtime lifecycle
-> Flask application
-> multi-source runtime

---

## 2. Production Entry Point

Do not run:

py api.py

Do not directly run in normal production operation:

py production_server.py

Normal production startup:

py production_supervisor.py

Windows helper:

start_production.cmd

---

## 3. Pre-Deployment Checklist

Before deployment:

1. Confirm current working directory.
2. Confirm .env exists.
3. Confirm credentials directory exists.
4. Confirm secrets are not tracked by Git.
5. Confirm APP_ENV target profile.
6. Confirm requirements are installed.
7. Confirm current database integrity.
8. Create a pre-deployment database backup.
9. Compile critical Python modules.
10. Stop existing production supervisor cleanly.

---

## 4. Pre-Deployment Commands

### Approved release candidate verification

Before any production restart or cutover, run:

```bash
git status --short
git rev-parse --short HEAD
git log -1 --oneline --decorate
git diff --check
```

Proceed only when:
- the worktree is clean;
- there are no staged or untracked deployment artifacts;
- HEAD matches the explicitly approved release candidate;
- `git diff --check` passes.

If any condition fails, stop the deployment procedure.


Working directory:

D:\03. Marketing Agent\phase1\dashboard

Git Bash:

cd "/d/03. Marketing Agent/phase1/dashboard"

Check environment:

grep '^APP_ENV=' .env

Database integrity:

py - <<'PY'
from database_safety import sqlite_integrity_check
from memory_store import DB_PATH

result = sqlite_integrity_check(DB_PATH)

print(result)

if not result.get("ok"):
    raise SystemExit("DATABASE_INTEGRITY_FAILED")
PY

Create backup:

py - <<'PY'
from database_safety import create_database_backup

result = create_database_backup(
    "pre_deployment"
)

print(result)
PY

Compile:

py -m py_compile \
api.py \
wsgi.py \
production_server.py \
production_supervisor.py \
app_config.py \
database_safety.py \
logging_config.py \
security_hardening.py

---

## 5. Production Startup

Start only the supervisor:

py production_supervisor.py

Expected process chain:

production_supervisor.py
production_server.py

api.py must not appear as a standalone process.

Process check:

wmic process where \
"name='python.exe'" \
get ProcessId,CommandLine | \
grep -E \
"production_supervisor.py|production_server.py|api.py"

---

## 6. Liveness Validation

curl -i \
http://127.0.0.1:5000/health/live

Expected:

HTTP 200
status = ALIVE
Server = waitress

---

## 7. Readiness Validation

curl -i \
http://127.0.0.1:5000/health/ready

Expected:

HTTP 200
status = READY

Readiness verifies:

- SQLite database
- persistent runtime consistency
- operational mode
- runtime lifecycle

---

## 8. Security Validation

curl -i \
http://127.0.0.1:5000/health/live

Required headers:

X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Referrer-Policy: no-referrer
Permissions-Policy
Cache-Control: no-store

Production endpoint must be served by Waitress,
not Werkzeug development server.

---

## 9. Dashboard Validation

Open:

http://127.0.0.1:5000/

Validate:

- System Dashboard loads
- Production Runtime section loads
- lifecycle state available
- scheduler state available
- source circuit states available
- orchestrator history available
- production alert state available

API:

http://127.0.0.1:5000/api/dashboard

---

## 10. Graceful Restart

In supervisor terminal:

Ctrl+C

Confirm supervisor and child terminate.

Restart:

py production_supervisor.py

Then validate:

/health/live
/health/ready
/api/dashboard

---

## 11. Abnormal Child Failure

If production_server.py terminates unexpectedly,
production_supervisor.py must restart it automatically.

Do not start a second supervisor while one is already active.

Verify process state before manual intervention.

---

## 12. Database Migration Safety

Before every schema migration:

create_migration_checkpoint(migration_id)

After migration:

validate_migration_result()

Never perform a production schema change without
a pre-migration checkpoint.

---

## 13. Rollback Triggers

Rollback should be considered when:

- application does not start
- readiness remains NOT_READY
- database integrity fails
- persistent runtime consistency fails
- production enters unexpected SAFE_READ_ONLY
- critical API regression occurs
- dashboard cannot load after deployment
- security controls fail
- migration causes schema/runtime failure

---

## 14. Application Rollback Procedure

1. Stop production supervisor.
2. Preserve current logs.
3. Preserve current database.
4. Restore previous application files or Git revision.
5. Recompile.
6. Start supervisor.
7. Validate liveness.
8. Validate readiness.
9. Validate dashboard.
10. Validate production security headers.

---

## 15. Database Rollback Procedure

Database rollback must not be automatic.

1. Stop production supervisor.
2. Identify known-good backup.
3. Validate backup integrity.
4. Preserve current database as emergency copy.
5. Restore backup.
6. Validate restored database integrity.
7. Start production supervisor.
8. Validate readiness.
9. Validate application data.
10. Record rollback event.

Use database_safety.restore_database_backup()
only while the production application is stopped.

---

## 16. Log Locations

Production:

logs/production.log

Supervisor:

logs/supervisor.log

Rotation and retention are controlled by:

LOG_MAX_BYTES
LOG_BACKUP_COUNT

---

## 17. Backup Location

backups/database/

Database backups and credentials must never be
committed to Git.

---

## 18. Production Prohibitions

Never:

- run Flask debug server as production
- expose .env
- commit credentials
- commit private keys
- run multiple supervisors intentionally
- bypass database integrity checks
- auto-promote external RAW data to VERIFIED
- bypass QA / CEO approval / Publisher gate
- restore database while application is actively writing

---

## 19. Emergency Minimal Recovery

If production is unhealthy:

1. Stop supervisor.
2. Check logs.
3. Run database integrity check.
4. Run persistent runtime consistency check.
5. Check .env profile.
6. Check credentials availability.
7. Check latest production backup.
8. Restart supervisor.
9. Test /health/live.
10. Test /health/ready.

If readiness still fails, keep production stopped
until the blocking condition is identified.

---

## 20. Final Production Rule

Normal operation must always follow:

Supervisor
-> Waitress
-> WSGI
-> Runtime Lifecycle
-> Application

Standalone api.py is development-only.

# MRHOMES Production Rollback Quick Guide

## Application rollback

### Command checklist

Run from the repository root. Replace `<KNOWN_GOOD_COMMIT>` only with an explicitly approved revision.

```bash
git status --short
git rev-parse --short HEAD
git log -1 --oneline --decorate

# Stop the production supervisor using the normal environment process-control method.
# Restore the approved known-good application revision only after production is stopped.
git checkout <KNOWN_GOOD_COMMIT> -- .

py -m py_compile api.py wsgi.py production_server.py production_supervisor.py
py production_supervisor.py
```

After restart, validate:
- `/health/live`
- `/health/ready`
- `/api/dashboard`

Database restore remains manual-only and must only be performed while production writes are stopped.


1. Stop supervisor.
2. Preserve logs.
3. Preserve DB.
4. Restore known-good code revision.
5. Compile.
6. Start supervisor.
7. Check /health/live.
8. Check /health/ready.
9. Check /api/dashboard.

## Database rollback

1. Stop supervisor.
2. Select known-good backup.
3. Validate backup integrity.
4. Preserve current DB.
5. Restore backup.
6. Validate restored DB.
7. Start supervisor.
8. Validate readiness.

## Never

- restore DB while production is writing
- delete failed deployment logs
- expose .env
- run api.py as production
- run multiple supervisors

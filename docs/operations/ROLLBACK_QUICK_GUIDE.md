# MRHOMES Production Rollback Quick Guide

## Application rollback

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

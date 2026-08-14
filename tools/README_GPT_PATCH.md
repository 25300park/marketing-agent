# DEV-TOOL-01 — GPT Patch Deployment System

From the project root:

```bash
py tools/phase_apply.py patches/<bundle>.json
```

The runner performs:
1. clean-worktree check
2. `git apply --check`
3. patch apply
4. compile/tests from the bundle manifest
5. automatic reverse-patch rollback if a check fails

Recommended: commit each successful phase before applying the next one.
Do not commit `.env`, credentials, logs, backups, private keys, or secrets.

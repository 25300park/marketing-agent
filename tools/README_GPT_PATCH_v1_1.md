# DEV-TOOL-01 v1.1

Run from the project root:

```bash
py tools/phase_apply.py patches/<bundle>.json
```

The runner:
1. checks for unrelated Git changes
2. ignores the bundle manifest and `.patch` file themselves
3. runs `git apply --check`
4. applies the patch
5. runs bundle compile/tests
6. reverses the patch automatically if a check fails

After a successful real phase, review and commit the changes.

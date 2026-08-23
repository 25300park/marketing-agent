from production_secret_rotation_metadata import evaluate_rotation_metadata
r=evaluate_rotation_metadata(expires_at="2026-12-31T00:00:00Z",rotation_due_at="2026-12-01T00:00:00Z",now="2026-08-24T00:00:00Z")
assert r["credential_state"]=="VALID"
r2=evaluate_rotation_metadata(expires_at="2026-01-01T00:00:00Z",rotation_due_at="2025-12-01T00:00:00Z",now="2026-08-24T00:00:00Z")
assert r2["credential_state"]=="EXPIRED"
print("PHASE13_TASK_10_ROTATION = PASS")
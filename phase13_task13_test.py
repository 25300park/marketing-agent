from production_secret_redaction import redact_secret_fields
r=redact_secret_fields({"credential_ref":"wp-prod","access_token":"abc","nested":{"password":"pw"},"status":"VALID"})
assert r["access_token"]=="***REDACTED***" and r["nested"]["password"]=="***REDACTED***" and r["credential_ref"]=="wp-prod"
print("PHASE13_TASK_13_REDACTION = PASS")
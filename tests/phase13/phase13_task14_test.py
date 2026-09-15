from src.ops.production_secret_audit_safety import build_secret_safe_audit_record
r=build_secret_safe_audit_record({"credential_ref":"wp-prod","credential_type":"WORDPRESS_TOKEN","availability_state":"VALID","access_token":"abc"})
assert "access_token" not in r and r["credential_ref"]=="wp-prod" and r["secret_value_stored"] is False
print("PHASE13_TASK_14_AUDIT_SAFETY = PASS")
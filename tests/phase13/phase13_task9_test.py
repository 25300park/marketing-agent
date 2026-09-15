from production_secret_scope import validate_credential_scope
r=validate_credential_scope(credential_scope="CONNECTOR",requested_scope="CONNECTOR",credential_environment="production",runtime_environment="production")
assert r["scope_state"]=="VALID"
r2=validate_credential_scope(credential_scope="PROVIDER",requested_scope="CONNECTOR",credential_environment="production",runtime_environment="production")
assert r2["scope_state"]=="BLOCKED"
print("PHASE13_TASK_09_SCOPE = PASS")
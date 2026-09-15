from production_secret_environment_isolation import verify_secret_environment_isolation
r=verify_secret_environment_isolation(credential_environment="production",runtime_environment="production",credential_classification="PRODUCTION")
assert r["isolation_state"]=="VALID"
r2=verify_secret_environment_isolation(credential_environment="development",runtime_environment="production",credential_classification="DEVELOPMENT")
assert r2["isolation_state"]=="BLOCKED"
print("PHASE13_TASK_11_ENV_ISOLATION = PASS")
from src.stores.production_secret_database_boundary import build_database_credential_boundary
r=build_database_credential_boundary(credential_ref="db-prod",environment="production",scope="DATABASE",plaintext_allowed=False)
assert r["boundary_state"]=="READY" and r["plaintext_persistence_allowed"] is False
print("PHASE13_TASK_06_DATABASE_BOUNDARY = PASS")
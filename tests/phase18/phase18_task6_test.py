from src.stores.production_release_persistence import evaluate_database_readiness
r=evaluate_database_readiness(database_reachable=True,schema_compatible=True,transaction_ready=True,persistence_healthy=True,backup_available=True)
assert r["database_state"]=="PASS" and r["auto_migration_allowed"] is False
print("PHASE18_TASK_06_DATABASE = PASS")
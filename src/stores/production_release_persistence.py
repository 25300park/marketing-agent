def evaluate_database_readiness(*,database_reachable,schema_compatible,transaction_ready,persistence_healthy,backup_available):
    ok=all((database_reachable,schema_compatible,transaction_ready,persistence_healthy,backup_available))
    return {"database_state":"PASS" if ok else "BLOCKED","auto_migration_allowed":False,"auto_schema_repair_allowed":False}

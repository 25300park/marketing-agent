def evaluate_persistence_stability(*,connection_stable,read_stable,write_stable,transaction_stable,schema_compatible,backup_available,persistence_audit_healthy):
    ok=all((connection_stable,read_stable,write_stable,transaction_stable,schema_compatible,backup_available,persistence_audit_healthy))
    return {"persistence_stability":"PASS" if ok else "BLOCKED","auto_database_repair_allowed":False,"auto_schema_change_allowed":False}

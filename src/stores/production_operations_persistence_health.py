def evaluate_persistence_health(*,connection_available,read_capable,write_capable,transaction_capable,storage_ok,last_successful_persistence_at):
    critical=not connection_available or not read_capable or not write_capable or not transaction_capable or not storage_ok
    return {"health_state":"INCIDENT" if critical else "HEALTHY","last_successful_persistence_at":last_successful_persistence_at,"auto_repair_allowed":False}

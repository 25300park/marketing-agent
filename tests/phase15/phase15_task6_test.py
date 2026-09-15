from src.stores.production_operations_persistence_health import evaluate_persistence_health
r=evaluate_persistence_health(connection_available=True,read_capable=True,write_capable=True,transaction_capable=True,storage_ok=True,last_successful_persistence_at="2026-08-24T00:00:00Z")
assert r["health_state"]=="HEALTHY"
print("PHASE15_TASK_06_PERSISTENCE_HEALTH = PASS")
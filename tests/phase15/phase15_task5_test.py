from src.adapters.production_operations_connector_health import evaluate_connector_health
r=evaluate_connector_health(connector="WORDPRESS",configured=True,credential_reference_valid=True,provider_reachable=True,rate_limited=False,last_success_at="2026-08-24T00:00:00Z",failure_count=0)
assert r["health_state"]=="HEALTHY"
print("PHASE15_TASK_05_CONNECTOR_HEALTH = PASS")
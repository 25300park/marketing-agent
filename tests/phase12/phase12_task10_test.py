from src.adapters.live_connector_health import evaluate_connector_health
r=evaluate_connector_health(connector="WORDPRESS",configured=True,credential_reference_ready=True,provider_reachable=True,rate_limit_ok=True)
assert r["health_state"]=="HEALTHY"
print("PHASE12_TASK_10_HEALTH = PASS")
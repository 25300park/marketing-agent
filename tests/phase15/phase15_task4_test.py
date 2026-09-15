from src.adapters.production_operations_provider_health import evaluate_provider_health
r=evaluate_provider_health(provider="GEMINI",available=True,latency_ms=500,timeout_count=0,rate_limited=False,auth_valid=True,recent_failure_rate=0.01)
assert r["health_state"]=="HEALTHY" and r["auto_provider_switch_allowed"] is False
print("PHASE15_TASK_04_PROVIDER_HEALTH = PASS")
from production_operations_agent_health import evaluate_agent_health
r=evaluate_agent_health(agent_id="05_CONTENT",available=True,failure_count=0,timeout_count=0,last_success_at="2026-08-24T00:00:00Z")
assert r["health_state"]=="HEALTHY"
print("PHASE15_TASK_03_AGENT_HEALTH = PASS")
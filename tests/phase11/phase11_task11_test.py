from src.orchestration.production_runtime_health import build_runtime_health_snapshot
r=build_runtime_health_snapshot(runtime_ready=True,database_ready=True,agent_registry_ready=True,qa_ready=True,ceo_ready=True,publisher_ready=True,attention_count=0)
assert r["health_state"]=="HEALTHY" and r["readiness_state"]=="READY"
print("PHASE11_TASK_11_HEALTH = PASS")
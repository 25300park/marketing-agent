from src.orchestration.production_operations_runtime_health import aggregate_runtime_health
r=aggregate_runtime_health(runtime_ready=True,active_execution_count=1,failed_execution_count=0,pending_result_count=0,attention_required_count=0)
assert r["health_state"]=="HEALTHY"
print("PHASE15_TASK_02_RUNTIME_HEALTH = PASS")
from src.orchestration.runtime_result_metrics import capture_execution_metrics
r=capture_execution_metrics(started_at="t1",completed_at="t2",duration_ms=120,token_usage=100,request_count=1,provider_latency_ms=50)
assert r["duration_ms"]==120
print("P108_TASK_09_METRICS = PASS")
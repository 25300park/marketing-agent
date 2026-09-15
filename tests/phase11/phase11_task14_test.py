from src.orchestration.production_runtime_observability import bind_runtime_observability
r=bind_runtime_observability(log_sink_ready=True,health_metrics_ready=True,audit_stream_ready=True,secret_redaction_enabled=True)
assert r["observability_state"]=="READY" and r["secret_redaction_enabled"] is True
print("PHASE11_TASK_14_OBSERVABILITY = PASS")
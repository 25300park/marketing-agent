def bind_runtime_observability(*,log_sink_ready,health_metrics_ready,audit_stream_ready,secret_redaction_enabled):
    ready=all((log_sink_ready,health_metrics_ready,audit_stream_ready,secret_redaction_enabled))
    return {"observability_state":"READY" if ready else "BLOCKED","secret_redaction_enabled":bool(secret_redaction_enabled),"mutation_authority":False}

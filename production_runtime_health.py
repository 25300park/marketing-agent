def build_runtime_health_snapshot(**checks):
    attention=int(checks.get("attention_count") or 0)
    required=("runtime_ready","database_ready","agent_registry_ready","qa_ready","ceo_ready","publisher_ready")
    failed=[k for k in required if not checks.get(k)]
    health="HEALTHY" if not failed and attention==0 else "DEGRADED" if not failed else "UNHEALTHY"
    readiness="READY" if not failed else "BLOCKED"
    return {"health_state":health,"readiness_state":readiness,"failed_checks":failed,"attention_count":attention}

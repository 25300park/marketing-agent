def verify_health_check(*,runtime_healthy,persistence_healthy,provider_healthy,connectors_not_critical,security_boundary_healthy):
    ok=all((runtime_healthy,persistence_healthy,provider_healthy,connectors_not_critical,security_boundary_healthy))
    return {"health_state":"HEALTH_VERIFIED" if ok else "HEALTH_CHECK_FAILED"}

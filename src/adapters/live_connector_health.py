def evaluate_connector_health(*,connector,configured,credential_reference_ready,provider_reachable,rate_limit_ok):
    checks=(configured,credential_reference_ready,provider_reachable,rate_limit_ok)
    if all(checks): state="HEALTHY"
    elif configured and credential_reference_ready: state="DEGRADED"
    else: state="BLOCKED"
    return {"connector":str(connector).upper(),"health_state":state}

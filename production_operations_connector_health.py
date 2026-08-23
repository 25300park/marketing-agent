def evaluate_connector_health(*,connector,configured,credential_reference_valid,provider_reachable,rate_limited,last_success_at,failure_count):
    if not configured or not credential_reference_valid or not provider_reachable: state="INCIDENT"
    elif rate_limited or failure_count>0: state="DEGRADED"
    else: state="HEALTHY"
    return {"connector":connector,"health_state":state,"last_success_at":last_success_at,"failure_count":failure_count,"auto_connector_switch_allowed":False}

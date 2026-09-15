def evaluate_provider_health(*,provider,available,latency_ms,timeout_count,rate_limited,auth_valid,recent_failure_rate):
    if not available or not auth_valid: state="INCIDENT"
    elif rate_limited or timeout_count>0 or recent_failure_rate>=0.1: state="DEGRADED"
    else: state="HEALTHY"
    return {"provider":provider,"health_state":state,"latency_ms":latency_ms,"auto_provider_switch_allowed":False,"auto_model_switch_allowed":False}

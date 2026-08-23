def evaluate_agent_health(*,agent_id,available,failure_count,timeout_count,last_success_at):
    if not available: state="INCIDENT"
    elif failure_count>0 or timeout_count>0: state="DEGRADED"
    else: state="HEALTHY"
    return {"agent_id":agent_id,"health_state":state,"failure_count":failure_count,"timeout_count":timeout_count,"last_success_at":last_success_at}

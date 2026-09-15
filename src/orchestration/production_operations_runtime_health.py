def aggregate_runtime_health(*,runtime_ready,active_execution_count,failed_execution_count,pending_result_count,attention_required_count):
    if not runtime_ready:
        state="INCIDENT"
    elif failed_execution_count>0 or attention_required_count>0:
        state="DEGRADED"
    else:
        state="HEALTHY"
    return {"health_state":state,"active_execution_count":active_execution_count,"failed_execution_count":failed_execution_count,"pending_result_count":pending_result_count,"attention_required_count":attention_required_count}

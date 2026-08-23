def capture_execution_metrics(*,started_at,completed_at,duration_ms,token_usage,request_count,provider_latency_ms):
    return {"started_at":started_at,"completed_at":completed_at,"duration_ms":duration_ms,"token_usage":token_usage,"request_count":request_count,"provider_latency_ms":provider_latency_ms,"read_only":True}

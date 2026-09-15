def evaluate_runtime_readiness(**checks):
    required=("request_ready","dispatch_ready","execution_ready","result_ready","qa_ready","ceo_ready","publisher_ready","preparation_ready","authorization_ready","publish_execution_ready","verification_ready","closure_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"runtime_state":"PASS" if not failed else "BLOCKED","blocking_reasons":failed}

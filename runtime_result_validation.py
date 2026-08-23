def validate_runtime_result(result):
    r=dict(result or {})
    required=("execution_context_id","context_fingerprint","result_state","output_payload","result_fingerprint")
    valid=all(k in r and r.get(k) is not None for k in required)
    return {"validation_state":"VALID" if valid else "BLOCKED"}

def evaluate_final_execution_preconditions(**checks):
    required=("authorization_valid","authorization_fresh","scope_valid","target_locked","channel_locked","payload_lock_valid","connector_ready","target_supported","credential_resolved","idempotency_valid","not_previously_executed","external_delivery_allowed")
    valid=all(bool(checks.get(k)) for k in required)
    return {"preconditions_valid":valid,"execution_state":"READY" if valid else "BLOCKED","blocking_reasons":[k for k in required if not checks.get(k)]}

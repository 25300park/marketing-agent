def evaluate_publish_preconditions(**checks):
    required=("publisher_gate_ready","qa_valid","ceo_valid","target_locked","channel_locked","payload_fingerprint_valid","artifacts_present","evidence_complete","connector_configured","target_supported","idempotency_prepared")
    valid=all(bool(checks.get(k)) for k in required)
    blocking=[k for k in required if not checks.get(k)]
    return {"preconditions_valid":valid,"preparation_state":"PREPARED" if valid else "BLOCKED","blocking_reasons":blocking}

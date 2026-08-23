def bind_publish_lifecycle_lineage(**kwargs):
    required=("runtime_request_id","runtime_result_id","execution_context_id","qa_gate_record_id","ceo_approval_record_id","publisher_gate_record_id","publish_preparation_id","publish_authorization_record_id","publish_execution_record_id","publish_verification_record_id","external_resource_id","publish_idempotency_key")
    valid=all(bool(kwargs.get(k)) for k in required)
    return {**kwargs,"lineage_state":"VALID" if valid else "BLOCKED","immutable":True}

def bind_publish_authorization_lineage(**kwargs):
    required=("publish_preparation_id","runtime_result_id","execution_context_id","runtime_request_id","qa_gate_record_id","ceo_approval_record_id","publisher_gate_record_id","context_fingerprint","result_fingerprint","qa_fingerprint","ceo_approval_fingerprint","publisher_gate_fingerprint","preparation_fingerprint")
    valid=all(bool(kwargs.get(k)) for k in required)
    return {**kwargs,"lineage_state":"VALID" if valid else "BLOCKED","immutable":True}

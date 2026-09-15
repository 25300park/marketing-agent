def validate_runtime_operations_lineage(**kwargs):
    required=("runtime_request_id","execution_context_id","runtime_result_id","agent_id","dispatch_record_id","qa_gate_record_id","ceo_approval_record_id","publisher_gate_record_id","publish_preparation_id","publish_authorization_record_id","publish_execution_record_id","publish_verification_record_id","delivery_reconciliation_record_id","delivery_closure_record_id")
    missing=[k for k in required if not kwargs.get(k)]
    return {**kwargs,"lineage_valid":not missing,"missing_lineage":missing,"rebinding_allowed":False,"synthesis_allowed":False}

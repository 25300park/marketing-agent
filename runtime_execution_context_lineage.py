def bind_execution_lineage(**kwargs):
    required=("source_command_id","source_authorization_id","source_task_mapping_id","runtime_request_id","eligibility_decision_id","dispatch_id","dispatch_receipt_id")
    valid=all(bool(kwargs.get(k)) for k in required)
    return {**kwargs,"lineage_state":"VALID" if valid else "BLOCKED","immutable":True}

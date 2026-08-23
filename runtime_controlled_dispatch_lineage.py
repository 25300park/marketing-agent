def lock_dispatch_lineage(**kwargs):
    valid=all(bool(kwargs.get(k)) for k in ("source_command_id","source_authorization_id","source_task_mapping_id","runtime_request_id","eligibility_decision_id"))
    return {**kwargs,"lineage_locked":valid,"immutable":True}

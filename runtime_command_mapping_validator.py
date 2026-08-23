def validate_task_mapping(mapping):
    m=dict(mapping or {})
    required=("task_mapping_id","source_command_id","source_authorization_id","command_type","work_type","target_agent","parameters","constraints","evidence_refs","priority","depends_on")
    valid=all(k in m and m.get(k) is not None for k in required)
    return {"mapping_state":"VALID" if valid else "BLOCKED"}

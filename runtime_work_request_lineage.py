def bind_work_request_lineage(*,source_command_id,source_authorization_id,source_task_mapping_id):
    valid=all(bool(x) for x in (source_command_id,source_authorization_id,source_task_mapping_id))
    return {"source_command_id":source_command_id,"source_authorization_id":source_authorization_id,"source_task_mapping_id":source_task_mapping_id,"lineage_state":"VALID" if valid else "BLOCKED"}

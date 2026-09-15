def bind_task_mapping(*,source_task_mapping_id,mapping_state):
    valid=bool(source_task_mapping_id) and str(mapping_state or "").upper()=="VALID"
    return {"source_task_mapping_id":source_task_mapping_id,"binding_state":"VALID" if valid else "BLOCKED","immutable":True}

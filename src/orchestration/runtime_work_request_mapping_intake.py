def intake_valid_task_mapping(mapping):
    m=dict(mapping or {})
    valid=bool(m.get("task_mapping_id")) and str(m.get("mapping_state","")).upper()=="VALID"
    return {"task_mapping_id":m.get("task_mapping_id"),"intake_state":"VALID" if valid else "BLOCKED"}

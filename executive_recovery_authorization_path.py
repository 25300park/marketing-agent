def select_recovery_path(*,selected_path,allowed_paths):
    path=str(selected_path or "UNKNOWN").upper()
    allowed={str(x).upper() for x in (allowed_paths or [])}
    return {"selected_path":path,"selection_state":"VALID" if path in allowed else "BLOCKED","recovery_executed":False}

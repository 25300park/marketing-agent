def bind_rollback_authorization(*,recovery_path,rollback_eligible):
    ok=str(recovery_path or "").upper()=="ROLLBACK" and bool(rollback_eligible)
    return {"rollback_authorized":ok,"rollback_executed":False}

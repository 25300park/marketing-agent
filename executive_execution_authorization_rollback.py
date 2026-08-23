def confirm_rollback_readiness(*,rollback_required,rollback_prepared,owner_role):
    confirmed=(not rollback_required) or bool(rollback_prepared and owner_role)
    return {"rollback_required":bool(rollback_required),"rollback_prepared":bool(rollback_prepared),"owner_role":str(owner_role),"rollback_confirmed":confirmed,"execution_performed":False}

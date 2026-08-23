def prepare_rollback_trigger(*,execution_state,rollback_strategy):
    required=str(execution_state).upper() in ("PARTIAL","ROLLBACK_REQUIRED")
    return {"rollback_required":required,"rollback_strategy":str(rollback_strategy),"rollback_executed":False}

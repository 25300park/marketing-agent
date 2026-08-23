def evaluate_rollback_eligibility(*,execution_state,rollback_prepared):
    state=str(execution_state or "UNKNOWN").upper()
    eligible=bool(rollback_prepared) and state in ("PARTIAL","ROLLBACK_REQUIRED","FAILED")
    return {"rollback_eligible":eligible,"rollback_executed":False}

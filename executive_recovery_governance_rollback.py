def assess_rollback_eligibility(*,exception_type,rollback_prepared):
    ok=bool(rollback_prepared) and str(exception_type).upper() in ("EXECUTION_PARTIAL","STATE_MISMATCH","SIDE_EFFECT_MISMATCH","TARGET_MISMATCH","PARAMETER_MISMATCH")
    return {"rollback_eligible":ok,"rollback_executed":False}

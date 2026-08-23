def classify_recovery_exception(*,execution_state,verification_state,variance_type):
    es=str(execution_state or "").upper(); vt=str(variance_type or "").upper(); vs=str(verification_state or "").upper()
    if es=="PARTIAL": et="EXECUTION_PARTIAL"
    elif es=="FAILED": et="EXECUTION_FAILED"
    elif vt in {"STATE_MISMATCH","PARAMETER_MISMATCH","TARGET_MISMATCH","SIDE_EFFECT_MISMATCH","DEPENDENCY_FAILURE","PRECONDITION_DRIFT","AUTHORIZATION_DRIFT"}: et=vt
    elif vs=="INCOMPLETE": et="EVIDENCE_INCOMPLETE"
    else: et="UNKNOWN_EXECUTION_VARIANCE"
    return {"exception_type":et}

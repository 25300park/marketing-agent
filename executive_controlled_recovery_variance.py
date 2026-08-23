def classify_recovery_variance(*,recovery_state,expected,observed):
    state=str(recovery_state or "UNKNOWN").upper()
    if state=="FAILED": c="FAILED"
    elif state=="PARTIAL": c="PARTIAL"
    elif expected!=observed: c="RECOVERY_RESULT_MISMATCH"
    elif state=="SUCCEEDED": c="VERIFIED"
    else: c=state
    return {"classification":c,"human_review_required":c in ("FAILED","PARTIAL","RECOVERY_RESULT_MISMATCH")}

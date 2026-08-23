def build_recovery_result_intake(*,recovery_execution_id,recovery_state,immutable):
    state=str(recovery_state or "UNKNOWN").upper()
    valid=bool(recovery_execution_id) and bool(immutable) and state in ("SUCCEEDED","FAILED","PARTIAL","MANUAL_REVIEW_REQUIRED")
    return {"recovery_execution_id":str(recovery_execution_id),"recovery_state":state,"immutable":bool(immutable),"intake_state":"VALID" if valid else "BLOCKED"}

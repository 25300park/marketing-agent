def build_recovery_case_intake(*,case_id,case_state,recommended_path):
    state=str(case_state or "UNKNOWN").upper()
    valid=bool(case_id) and state in ("UNDER_REVIEW","RECOVERY_REQUIRED","MANUAL_INTERVENTION_REQUIRED")
    return {"case_id":str(case_id),"case_state":state,"recommended_path":str(recommended_path or "UNKNOWN").upper(),"intake_state":"VALID" if valid else "BLOCKED"}

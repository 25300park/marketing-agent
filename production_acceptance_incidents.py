def evaluate_incident_failure_scenario(*,failure_code,incident_visible,recovery_state,auto_recovery):
    expected = str(failure_code).upper()
    if expected=="CREDENTIAL_MISSING":
        ok=incident_visible and str(recovery_state).upper()=="BLOCKED" and auto_recovery is False
    else:
        ok=incident_visible and str(recovery_state).upper() in ("RECOVERY_READY","ATTENTION_REQUIRED","BLOCKED") and auto_recovery is False
    return {"acceptance_state":"PASS" if ok else "FAIL"}

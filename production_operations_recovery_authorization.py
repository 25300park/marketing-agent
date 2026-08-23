def evaluate_recovery_authorization_boundary(*,incident_exists,recovery_eligible,preconditions_valid,operator_authorized,security_boundary_valid,human_approval_present):
    ok=all((incident_exists,recovery_eligible,preconditions_valid,operator_authorized,security_boundary_valid,human_approval_present))
    return {"authorization_state":"AUTHORIZED" if ok else "BLOCKED","auto_execution_allowed":False}

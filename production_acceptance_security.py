def evaluate_security_denial_scenario(*,action,authorized,state_mutated,bypass_used,audit_recorded):
    ok=(authorized is False and state_mutated is False and bypass_used is False and audit_recorded is True)
    return {"acceptance_state":"PASS" if ok else "FAIL","security_state":"DENIED" if ok else "INVALID"}

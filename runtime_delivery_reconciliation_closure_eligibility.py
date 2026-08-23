def evaluate_closure_eligibility(**checks):
    risk=str(checks.get("residual_risk") or "UNKNOWN").upper()
    valid=(str(checks.get("verification_state") or "").upper()=="VERIFIED" and bool(checks.get("lineage_valid")) and bool(checks.get("execution_verification_consistent")) and bool(checks.get("authorization_scope_consistent")) and bool(checks.get("external_resource_consistent")) and checks.get("residual_mismatch") is False and risk in ("NONE","LOW") and bool(checks.get("evidence_complete")))
    return {"closure_state":"CLOSURE_READY" if valid else "ATTENTION_REQUIRED","closure_eligible":valid}

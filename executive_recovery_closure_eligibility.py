def evaluate_closure_eligibility(**checks):
    risk=str(checks.get("residual_risk","UNKNOWN")).upper()
    ok=all([
        bool(checks.get("recovery_verified")),
        str(checks.get("resolution_state","")).upper()=="RESOLVED",
        str(checks.get("objective_state","")).upper()=="ACHIEVED",
        not bool(checks.get("critical_variance")),
        risk in ("NONE","LOW","MODERATE"),
        bool(checks.get("side_effects_acceptable")),
        bool(checks.get("evidence_complete")),
        not bool(checks.get("pending_recovery")),
        not bool(checks.get("pending_corrective_action")),
    ])
    return {"closure_eligible":ok,"human_signoff_required":True}

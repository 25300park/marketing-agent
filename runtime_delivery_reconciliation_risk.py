def assess_residual_risk(*,residual_mismatch,verification_state,evidence_complete):
    state=str(verification_state or "UNKNOWN").upper()
    if not evidence_complete: risk="UNKNOWN"
    elif residual_mismatch and state=="MISMATCH": risk="HIGH"
    elif residual_mismatch: risk="MEDIUM"
    elif state=="VERIFIED": risk="NONE"
    else: risk="UNKNOWN"
    return {"residual_risk":risk}

def build_reconciliation_readiness(*,evidence_verified,state_verified,side_effects_verified,variance_detected):
    if evidence_verified and state_verified and side_effects_verified and not variance_detected:
        readiness="VERIFIED_COMPLETE"
    else:
        readiness="HUMAN_REVIEW_REQUIRED"
    return {"readiness":readiness,"auto_action":False}

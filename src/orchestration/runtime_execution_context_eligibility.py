def bind_eligibility_decision(*,eligibility_decision_id,eligibility_state,immutable):
    valid=bool(eligibility_decision_id) and str(eligibility_state or "").upper()=="ELIGIBLE" and bool(immutable)
    return {"eligibility_decision_id":eligibility_decision_id,"binding_state":"VALID" if valid else "BLOCKED","immutable_source":bool(immutable)}

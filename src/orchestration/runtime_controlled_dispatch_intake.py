def intake_eligibility_decision(decision):
    d=dict(decision or {})
    valid=bool(d.get("eligibility_decision_id")) and bool(d.get("runtime_request_id")) and str(d.get("eligibility_state","")).upper()=="ELIGIBLE" and bool(d.get("immutable"))
    return {"eligibility_decision_id":d.get("eligibility_decision_id"),"runtime_request_id":d.get("runtime_request_id"),"intake_state":"VALID" if valid else "BLOCKED"}

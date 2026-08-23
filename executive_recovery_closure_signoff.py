def record_executive_signoff(*,decision,signed_by_role,decision_origin,rationale):
    d=str(decision or "UNKNOWN").upper(); origin=str(decision_origin or "UNKNOWN").upper()
    valid=origin=="HUMAN_MANUAL" and d in ("CLOSE","REOPEN","ESCALATE","DEFER")
    return {"decision":d,"signed_by_role":str(signed_by_role),"decision_origin":origin,"rationale":str(rationale),"signoff_state":"VALID" if valid else "BLOCKED","auto_decision":False}

def build_approved_decision_intake(*,corrective_decision_id,decision_state,decision_origin,source_ref):
    state=str(decision_state or "UNKNOWN").upper()
    origin=str(decision_origin or "UNKNOWN").upper()
    valid=state=="APPROVED" and origin=="HUMAN_MANUAL"
    return {"corrective_decision_id":str(corrective_decision_id),"decision_state":state,"decision_origin":origin,"source_ref":str(source_ref),"intake_state":"VALID" if valid else "BLOCKED","execution_authority":"NONE"}

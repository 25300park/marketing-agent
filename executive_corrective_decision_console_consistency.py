def validate_corrective_decision_consistency(*,decision_state,selected_candidate_id,available_candidate_ids):
    state=str(decision_state or "UNKNOWN").upper()
    available={str(x) for x in (available_candidate_ids or [])}
    if state=="APPROVED":
        ok=bool(selected_candidate_id) and str(selected_candidate_id) in available
        return {"consistency_state":"VALID" if ok else "BLOCKED"}
    if state in ("REJECTED","DEFERRED","SUPERSEDED"):
        return {"consistency_state":"VALID"}
    return {"consistency_state":"UNKNOWN"}

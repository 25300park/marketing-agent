def validate_human_decision_consistency(*,decision_state,selected_option_id,available_option_ids):
    state=str(decision_state or "UNKNOWN").upper()
    available={str(x) for x in (available_option_ids or [])}
    if state=="APPROVED":
        ok=bool(selected_option_id) and str(selected_option_id) in available
        return {"consistency_state":"VALID" if ok else "BLOCKED"}
    if state in ("REJECTED","DEFERRED","SUPERSEDED"):
        return {"consistency_state":"VALID"}
    return {"consistency_state":"UNKNOWN"}

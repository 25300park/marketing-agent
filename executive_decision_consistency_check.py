CONSISTENCY_VERSION = "EXECUTIVE_DECISION_CONSISTENCY_CHECK/v1"

def check_decision_consistency(*, selected_option_id, available_option_ids, decision_state):
    state=str(decision_state or "UNKNOWN").upper()
    ids={str(x) for x in (available_option_ids or [])}
    if state=="UNKNOWN":
        return {"consistency_state":"UNKNOWN"}
    if state=="RECORDED":
        if selected_option_id is None or str(selected_option_id) not in ids:
            return {"consistency_state":"BLOCKED"}
    return {"consistency_state":"VALID"}

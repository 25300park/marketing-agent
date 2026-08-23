def check_corrective_decision_consistency(*,decision_state,selected_action_ids,available_action_ids):
    state=str(decision_state or "UNKNOWN").upper()
    selected={str(x) for x in (selected_action_ids or [])}; available={str(x) for x in (available_action_ids or [])}
    if state=="APPROVED" and (not selected or not selected.issubset(available)): return {"consistency_state":"BLOCKED"}
    return {"consistency_state":"VALID" if state!="UNKNOWN" else "UNKNOWN"}

BOUNDARY_VERSION = "EXECUTIVE_HUMAN_DECISION_BOUNDARY/v1"

def record_human_decision(*, item_id, decision_state, reviewer_id=None):
    allowed=("PENDING_REVIEW","REVIEWED","DEFERRED","REJECTED","APPROVED_FOR_MANUAL_ACTION","UNKNOWN")
    state=str(decision_state or "UNKNOWN").upper()
    if state not in allowed:
        raise ValueError("INVALID_HUMAN_DECISION_STATE")
    return {"item_id":str(item_id),"decision_state":state,"reviewer_id":reviewer_id}

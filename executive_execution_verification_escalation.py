def build_human_review_escalation(*,reconciliation_state,reason):
    state=str(reconciliation_state or "UNKNOWN").upper()
    required=state in ("RECONCILIATION_REQUIRED","HUMAN_REVIEW_REQUIRED")
    return {"reconciliation_state":state,"reason":str(reason),"human_review_required":required,"auto_action":False}

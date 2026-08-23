def classify_publish_authorization_state(**checks):
    decision=str(checks.get("decision") or "").upper()
    valid=all(bool(checks.get(k)) for k in ("human_role_valid","scope_valid","payload_lock_valid","evidence_complete","readiness_valid","preparation_valid"))
    state="AUTHORIZED" if valid and decision=="AUTHORIZE" else "REJECTED" if valid and decision=="REJECT" else "BLOCKED"
    return {"authorization_state":state}

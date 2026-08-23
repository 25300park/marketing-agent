def validate_corrective_decision_authority(*,actor_role,allowed_roles,decision_origin):
    role=str(actor_role)
    origin=str(decision_origin or "UNKNOWN").upper()
    allowed={str(x) for x in (allowed_roles or [])}
    state="VALID" if role in allowed and origin=="HUMAN_MANUAL" else "BLOCKED"
    return {"actor_role":role,"decision_origin":origin,"authority_state":state,"execution_authority":"NONE"}

def build_decision_authority_view(*,actor_role,allowed_roles,decision_origin):
    role=str(actor_role)
    allowed={str(x) for x in (allowed_roles or [])}
    origin=str(decision_origin or "UNKNOWN").upper()
    state="VALID" if role in allowed and origin=="HUMAN_MANUAL" else "BLOCKED"
    return {"actor_role":role,"decision_origin":origin,"authority_state":state,"execution_authority":"NONE"}

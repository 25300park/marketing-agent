def verify_human_decision_authority(*,decision_origin,decision_maker_role,allowed_roles):
    origin=str(decision_origin or "UNKNOWN").upper()
    role=str(decision_maker_role)
    allowed={str(x) for x in (allowed_roles or [])}
    valid=origin=="HUMAN_MANUAL" and role in allowed
    return {"decision_origin":origin,"decision_maker_role":role,"authority_state":"VALID" if valid else "BLOCKED","execution_authority":"NONE"}

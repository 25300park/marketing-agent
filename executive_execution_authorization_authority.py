def validate_execution_authorization_authority(*,actor_role,allowed_roles,authorization_origin):
    role=str(actor_role); origin=str(authorization_origin or "UNKNOWN").upper()
    allowed={str(x) for x in (allowed_roles or [])}
    valid=origin=="HUMAN_MANUAL" and role in allowed
    return {"actor_role":role,"authorization_origin":origin,"authority_state":"VALID" if valid else "BLOCKED","execution_performed":False}

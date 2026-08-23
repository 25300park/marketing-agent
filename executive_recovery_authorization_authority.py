def validate_human_recovery_authority(*,actor_role,allowed_roles,authorization_origin):
    role=str(actor_role); origin=str(authorization_origin or "UNKNOWN").upper()
    valid=origin=="HUMAN_MANUAL" and role in {str(x) for x in (allowed_roles or [])}
    return {"actor_role":role,"authorization_origin":origin,"authority_state":"VALID" if valid else "BLOCKED","recovery_executed":False}

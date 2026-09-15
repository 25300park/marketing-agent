AUTHORITY_VALIDATION_VERSION = "EXECUTIVE_DECISION_AUTHORITY_VALIDATION/v1"

def validate_human_decision_authority(*, actor_role, allowed_roles, execution_authority):
    role=str(actor_role or "")
    allowed={str(x) for x in (allowed_roles or [])}
    if str(execution_authority or "NONE").upper()!="NONE":
        return {"authority_state":"BLOCKED","reason":"EXECUTION_AUTHORITY_FORBIDDEN"}
    if not role:
        return {"authority_state":"UNKNOWN","reason":"ACTOR_ROLE_UNKNOWN"}
    if role not in allowed:
        return {"authority_state":"BLOCKED","reason":"ACTOR_ROLE_NOT_ALLOWED"}
    return {"authority_state":"VALID","reason":"HUMAN_ROLE_VALIDATED"}

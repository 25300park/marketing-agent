def validate_corrective_human_authority(*,actor_role,allowed_roles,execution_authority):
    if str(execution_authority or "NONE").upper()!="NONE": return {"authority_state":"BLOCKED"}
    if str(actor_role or "") not in {str(x) for x in (allowed_roles or [])}: return {"authority_state":"BLOCKED"}
    return {"authority_state":"VALID"}

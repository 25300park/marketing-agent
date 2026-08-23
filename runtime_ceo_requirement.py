def resolve_ceo_requirement(*,ceo_approval_required):
    return {"ceo_approval_required":bool(ceo_approval_required),"ceo_state":"PENDING" if ceo_approval_required else "NOT_REQUIRED","override_allowed":False}

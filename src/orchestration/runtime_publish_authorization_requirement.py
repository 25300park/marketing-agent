def resolve_publish_authorization_requirement(*,preparation_state):
    required=str(preparation_state or "").upper()=="PREPARED"
    return {"authorization_required":required,"authorization_state":"PENDING" if required else "BLOCKED"}

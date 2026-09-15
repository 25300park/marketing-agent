def resolve_publisher_requirement(*,publisher_gate_required):
    return {"publisher_gate_required":bool(publisher_gate_required),"publisher_state":"PENDING" if publisher_gate_required else "NOT_REQUIRED","override_allowed":False}

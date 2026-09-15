def validate_publisher_gate_binding(*,publisher_gate_required,existing_gate_name):
    valid=(not publisher_gate_required) or str(existing_gate_name)=="EXISTING_PUBLISHER_GATE"
    return {"binding_state":"VALID" if valid else "BLOCKED","new_publisher_gate_created":False}

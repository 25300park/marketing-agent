def map_command_constraints(constraints):
    c=dict(constraints or {})
    valid=c.get("mock_only") is True and c.get("no_external_delivery") is True
    return {"constraints":c,"mapping_state":"VALID" if valid else "BLOCKED"}

def intake_agent_output(output):
    o=dict(output or {})
    valid=bool(o.get("type")) and "content" in o
    return {"output":o,"intake_state":"VALID" if valid else "BLOCKED"}

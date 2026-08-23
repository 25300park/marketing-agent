def intake_publisher_gate_output(output):
    o=dict(output or {})
    state=str(o.get("state") or "UNKNOWN").upper()
    valid=state in ("PUBLISH_READY","BLOCKED")
    return {"output":o,"publisher_state":state,"intake_state":"VALID" if valid else "BLOCKED"}

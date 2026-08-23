def intake_publisher_gate(gate):
    g=dict(gate or {})
    state=str(g.get("publisher_state") or "UNKNOWN").upper()
    valid=bool(g.get("publisher_gate_record_id")) and state=="PUBLISH_READY" and bool(g.get("immutable")) and bool(g.get("publisher_gate_fingerprint"))
    return {"publisher_gate_record_id":g.get("publisher_gate_record_id"),"publisher_state":state,"intake_state":"VALID" if valid else "BLOCKED"}

def validate_record_immutability(record_states):
    s=dict(record_states or {})
    valid=bool(s) and all(bool(v) for v in s.values())
    return {"immutability_state":"VALID" if valid else "BLOCKED","records":s}

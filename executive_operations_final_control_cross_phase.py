def validate_cross_phase_consistency(checks):
    c=dict(checks or {})
    valid=bool(c) and all(bool(v) for v in c.values())
    return {"cross_phase_state":"VALID" if valid else "BLOCKED","checks":c}

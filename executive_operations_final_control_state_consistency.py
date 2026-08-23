def validate_state_consistency(states):
    rows=list(states or [])
    valid=bool(rows) and all(str(x.get("state") or "UNKNOWN").upper()!="UNKNOWN" for x in rows)
    return {"consistency_state":"VALID" if valid else "BLOCKED","states":rows}

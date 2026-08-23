def validate_authority_continuity(stages):
    rows=list(stages or [])
    valid=all((not x.get("human_required")) or bool(x.get("human_present")) for x in rows)
    return {"authority_state":"VALID" if valid else "BLOCKED"}

CONFLICT_CHECK_VERSION = "EXECUTIVE_ADVISORY_CONFLICT_CHECK/v1"

def check_advisory_conflicts(conflicts):
    rows = list(conflicts or [])
    if not rows:
        return {"validation_state":"UNKNOWN","conflict_count":0}
    count = sum(1 for x in rows if str(x.get("conflict_state") or "").upper() in ("CONFLICT","CONFLICTED"))
    return {"validation_state":"BLOCKED" if count else "VALIDATED","conflict_count":count}

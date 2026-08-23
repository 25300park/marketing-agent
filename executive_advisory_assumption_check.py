ASSUMPTION_CHECK_VERSION = "EXECUTIVE_ADVISORY_ASSUMPTION_CHECK/v1"

def check_advisory_assumptions(assumptions):
    rows = list(assumptions or [])
    if not rows:
        return {"assumption_state":"UNKNOWN","confirmed_count":0,"total_count":0}
    confirmed = sum(1 for x in rows if str(x.get("state") or "").upper()=="CONFIRMED")
    blocked = sum(1 for x in rows if str(x.get("state") or "").upper()=="BLOCKED")
    total = len(rows)
    if blocked:
        state = "BLOCKED"
    elif confirmed == total:
        state = "VALIDATED"
    elif confirmed > 0:
        state = "PARTIAL"
    else:
        state = "UNKNOWN"
    return {"assumption_state":state,"confirmed_count":confirmed,"total_count":total}

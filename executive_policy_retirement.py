RETIREMENT_VERSION = "EXECUTIVE_POLICY_RETIREMENT/v1"

def evaluate_retirement(*, lifecycle_state, closure_state, unresolved_followups):
    if unresolved_followups:
        return "BLOCKED"
    if lifecycle_state in ("SUPERSEDED","CLOSED") and closure_state=="READY_TO_CLOSE":
        return "RETIRED"
    if lifecycle_state=="UNKNOWN" or closure_state=="UNKNOWN":
        return "UNKNOWN"
    return "ACTIVE"

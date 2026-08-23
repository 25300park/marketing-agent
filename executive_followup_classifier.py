FOLLOWUP_VERSION = "EXECUTIVE_FOLLOWUP_CLASSIFIER/v1"

def classify_followup(*, outcome_state, variance_level, readiness):
    if readiness == "BLOCKED":
        return "ESCALATION_REQUIRED"
    if outcome_state in ("FAILED","OFF_TRACK") or variance_level in ("HIGH","CRITICAL"):
        return "REVIEW_REQUIRED"
    if outcome_state == "UNKNOWN" or variance_level == "UNKNOWN":
        return "UNKNOWN"
    return "NONE"

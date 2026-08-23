FOLLOWUP_VERSION = "EXECUTIVE_ADOPTION_FOLLOWUP/v1"

def classify_adoption_followup(*, validation_state, rollback_triggered):
    if rollback_triggered:
        return "ESCALATION_REQUIRED"
    if validation_state=="FAIL":
        return "REVIEW_REQUIRED"
    if validation_state in ("UNKNOWN","PENDING"):
        return "UNKNOWN"
    return "NONE"

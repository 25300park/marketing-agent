FOLLOWUP_REVIEW_VERSION = "EXECUTIVE_POLICY_FOLLOWUP_REVIEW/v1"

def classify_policy_followup(*, effectiveness, closure_state):
    if closure_state=="BLOCKED":
        return "ESCALATION_REQUIRED"
    if effectiveness=="INEFFECTIVE" or closure_state=="REVIEW_REQUIRED":
        return "REVIEW_REQUIRED"
    if closure_state=="UNKNOWN":
        return "UNKNOWN"
    return "NONE"

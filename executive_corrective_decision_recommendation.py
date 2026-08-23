RECOMMENDATION_VERSION = "EXECUTIVE_CORRECTIVE_DECISION_RECOMMENDATION/v1"

def classify_approval_recommendation(*, readiness, candidate_count, conflict_state):
    if readiness=="BLOCKED" or conflict_state in ("CONFLICT","CONFLICTED"):
        return "BLOCKED"
    if readiness=="READY" and int(candidate_count or 0)>0:
        return "HUMAN_REVIEW_REQUIRED"
    if int(candidate_count or 0)==0:
        return "NO_ACTION"
    return "UNKNOWN"

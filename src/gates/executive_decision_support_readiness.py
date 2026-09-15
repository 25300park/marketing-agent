READINESS_VERSION = "EXECUTIVE_DECISION_SUPPORT_READINESS/v1"

def evaluate_decision_support_readiness(*, evidence_state, conflict_state, confidence, authority_status, retrieval_count):
    if authority_status=="BLOCKED" or evidence_state=="BLOCKED" or conflict_state=="CONFLICT":
        return "BLOCKED"
    if evidence_state=="UNKNOWN" or conflict_state=="UNKNOWN":
        return "UNKNOWN"
    if int(retrieval_count or 0) <= 0:
        return "INCOMPLETE"
    if confidence < .5:
        return "DEGRADED"
    return "READY"

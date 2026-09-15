READINESS_VERSION = "EXECUTIVE_POLICY_OUTCOME_READINESS/v1"

def evaluate_policy_outcome_readiness(*, evidence_state, confidence, authority_status, validation_complete):
    if authority_status=="BLOCKED" or evidence_state=="BROKEN":
        return "BLOCKED"
    if evidence_state=="UNKNOWN":
        return "UNKNOWN"
    if validation_complete is not True:
        return "INCOMPLETE"
    if confidence < .50:
        return "DEGRADED"
    return "READY"

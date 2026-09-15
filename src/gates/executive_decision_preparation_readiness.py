READINESS_VERSION = "EXECUTIVE_DECISION_PREPARATION_READINESS/v1"

def evaluate_decision_preparation_readiness(*, evidence_state, assumption_state, conflict_state, option_state, confidence, authority_status):
    if authority_status=="BLOCKED" or evidence_state=="BLOCKED" or assumption_state=="BLOCKED" or conflict_state=="BLOCKED" or option_state=="BLOCKED":
        return "BLOCKED"
    if "UNKNOWN" in (evidence_state, assumption_state, conflict_state, option_state):
        return "UNKNOWN"
    if "INCOMPLETE" in (evidence_state, assumption_state, conflict_state, option_state):
        return "INCOMPLETE"
    if "DEGRADED" in (evidence_state, assumption_state, conflict_state, option_state) or confidence < .5:
        return "DEGRADED"
    return "READY"

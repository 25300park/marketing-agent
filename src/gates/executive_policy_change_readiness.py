READINESS_VERSION = "EXECUTIVE_POLICY_CHANGE_READINESS/v1"

def evaluate_policy_change_readiness(*, validation_state, control_state, rollback_state, confidence, authority_status):
    if authority_status=="BLOCKED" or validation_state=="BLOCKED" or control_state=="BLOCKED":
        return "BLOCKED"
    if validation_state=="UNKNOWN" or rollback_state=="UNKNOWN":
        return "UNKNOWN"
    if rollback_state!="DEFINED":
        return "INCOMPLETE"
    if confidence < .50:
        return "DEGRADED"
    return "READY"

CLOSURE_VERSION = "EXECUTIVE_POLICY_CLOSURE_READINESS/v1"

def evaluate_closure_readiness(*, evidence_state, effectiveness, rollback_state, authority_status):
    if authority_status=="BLOCKED" or evidence_state=="BROKEN" or rollback_state=="BLOCKED":
        return "BLOCKED"
    if evidence_state=="UNKNOWN" or effectiveness=="UNKNOWN" or rollback_state=="UNKNOWN":
        return "UNKNOWN"
    if effectiveness=="INEFFECTIVE" and rollback_state not in ("ROLLED_BACK","NOT_REQUIRED"):
        return "REVIEW_REQUIRED"
    if effectiveness in ("EFFECTIVE","PARTIAL") and rollback_state in ("ROLLED_BACK","NOT_REQUIRED"):
        return "READY_TO_CLOSE"
    return "INCOMPLETE"

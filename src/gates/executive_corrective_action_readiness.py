READINESS_VERSION = "EXECUTIVE_CORRECTIVE_ACTION_READINESS/v1"

def evaluate_corrective_action_readiness(*, constraint_state, lineage_status, confidence, authority_status, candidate_count):
    if authority_status=="BLOCKED" or constraint_state=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if constraint_state=="UNKNOWN" or lineage_status=="UNKNOWN":
        return "UNKNOWN"
    if int(candidate_count or 0)<=0:
        return "INCOMPLETE"
    if constraint_state=="DEGRADED" or confidence<.5:
        return "DEGRADED"
    return "READY"

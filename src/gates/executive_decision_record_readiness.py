READINESS_VERSION = "EXECUTIVE_DECISION_RECORD_READINESS/v1"

def evaluate_decision_record_readiness(*, authority_state, consistency_state, evidence_state, lineage_status, confidence):
    if authority_state=="BLOCKED" or consistency_state=="BLOCKED" or evidence_state=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if "UNKNOWN" in (authority_state, consistency_state, evidence_state, lineage_status):
        return "UNKNOWN"
    if confidence < .5:
        return "DEGRADED"
    return "READY"

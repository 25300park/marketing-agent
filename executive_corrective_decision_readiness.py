READINESS_VERSION = "EXECUTIVE_CORRECTIVE_DECISION_READINESS/v1"

def evaluate_corrective_decision_readiness(*, candidate_state, evidence_state, constraint_state, lineage_status, confidence, authority_status):
    if authority_status=="BLOCKED" or candidate_state=="BLOCKED" or evidence_state=="BLOCKED" or constraint_state=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if "UNKNOWN" in (candidate_state,evidence_state,constraint_state,lineage_status):
        return "UNKNOWN"
    if "INCOMPLETE" in (candidate_state,evidence_state,constraint_state):
        return "INCOMPLETE"
    if "DEGRADED" in (candidate_state,evidence_state,constraint_state) or confidence<.5:
        return "DEGRADED"
    return "READY"

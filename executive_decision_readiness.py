READINESS_VERSION="EXECUTIVE_DECISION_READINESS/v1"
def evaluate_decision_readiness(*, recommendation_state, lineage_status, freshness, confidence, authority_status):
    if authority_status=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH"): return "BLOCKED"
    if lineage_status=="UNKNOWN" or freshness=="UNKNOWN": return "UNKNOWN"
    if freshness=="EXPIRED": return "STALE"
    if recommendation_state=="BLOCKED": return "BLOCKED"
    if confidence<0.50: return "DEGRADED"
    if recommendation_state in ("DRAFT","UNKNOWN"): return "INCOMPLETE"
    return "READY"

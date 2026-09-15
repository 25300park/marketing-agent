READINESS_VERSION = "EXECUTIVE_LEARNING_READINESS/v1"

def evaluate_learning_readiness(*, lineage_status, freshness, confidence, authority_status, evidence_complete):
    if authority_status=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if lineage_status=="UNKNOWN" or freshness=="UNKNOWN":
        return "UNKNOWN"
    if freshness=="EXPIRED":
        return "STALE"
    if evidence_complete is not True:
        return "INCOMPLETE"
    if confidence < .50:
        return "DEGRADED"
    return "READY"

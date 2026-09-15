READINESS_VERSION = "EXECUTIVE_REVIEW_READINESS/v1"

def evaluate_review_readiness(*, lineage_status, freshness, confidence, authority_status, observations_complete):
    if authority_status=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if lineage_status=="UNKNOWN" or freshness=="UNKNOWN":
        return "UNKNOWN"
    if freshness=="EXPIRED":
        return "STALE"
    if observations_complete is not True:
        return "INCOMPLETE"
    if confidence < .50:
        return "DEGRADED"
    return "READY"

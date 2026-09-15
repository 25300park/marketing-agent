READINESS_VERSION = "EXECUTIVE_SCENARIO_READINESS/v1"

def evaluate_scenario_readiness(*, lineage_status, freshness, confidence, authority_status, assumptions_complete):
    if authority_status == "BLOCKED" or lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if lineage_status == "UNKNOWN" or freshness == "UNKNOWN":
        return "UNKNOWN"
    if freshness == "EXPIRED":
        return "STALE"
    if assumptions_complete is not True:
        return "INCOMPLETE"
    if confidence < 0.50:
        return "DEGRADED"
    return "READY"

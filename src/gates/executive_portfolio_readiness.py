READINESS_VERSION = "EXECUTIVE_PORTFOLIO_READINESS/v1"

def evaluate_portfolio_readiness(*, governance_status, conflicts, constraints_status, freshness, lineage_status, confidence):
    if governance_status=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if lineage_status=="UNKNOWN" or freshness=="UNKNOWN":
        return "UNKNOWN"
    if freshness=="EXPIRED":
        return "STALE"
    if any(x.get("conflict_level") in ("HIGH","CRITICAL") for x in conflicts or []):
        return "BLOCKED"
    if constraints_status=="CONSTRAINED" or confidence<0.50:
        return "DEGRADED"
    if constraints_status=="UNKNOWN":
        return "INCOMPLETE"
    return "READY"

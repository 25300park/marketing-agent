EVIDENCE_VALIDATION_VERSION = "EXECUTIVE_ADOPTION_EVIDENCE_VALIDATION/v1"

def validate_adoption_evidence(*, evidence_count, lineage_status, freshness):
    if lineage_status in ("BROKEN","MISMATCH"):
        return "BROKEN"
    if lineage_status=="UNKNOWN" or freshness=="UNKNOWN":
        return "UNKNOWN"
    if evidence_count is None or int(evidence_count) <= 0:
        return "BROKEN"
    if freshness=="STALE":
        return "DEGRADED"
    if freshness=="EXPIRED":
        return "BROKEN"
    return "VALID"

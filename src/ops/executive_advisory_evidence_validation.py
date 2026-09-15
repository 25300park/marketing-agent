EVIDENCE_VALIDATION_VERSION = "EXECUTIVE_ADVISORY_EVIDENCE_VALIDATION/v1"

def validate_advisory_evidence(*, evidence_count, lineage_status, freshness):
    lineage = str(lineage_status or "UNKNOWN").upper()
    fresh = str(freshness or "UNKNOWN").upper()
    if lineage in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if lineage == "UNKNOWN" or fresh == "UNKNOWN" or evidence_count is None:
        return "UNKNOWN"
    if int(evidence_count) <= 0 or fresh == "EXPIRED":
        return "BLOCKED"
    if fresh == "STALE":
        return "DEGRADED"
    return "VALIDATED"

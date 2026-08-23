FAILURE_TAXONOMY_VERSION = "EXECUTIVE_FAILURE_TAXONOMY/v1"

def classify_failure(*, outcome_state, variance_level, lineage_status, freshness, assumption_complete):
    if lineage_status != "VALID":
        return "EVIDENCE_GAP"
    if freshness in ("UNKNOWN","EXPIRED"):
        return "EVIDENCE_GAP"
    if assumption_complete is not True:
        return "ASSUMPTION_GAP"
    if outcome_state in ("OFF_TRACK","FAILED") or variance_level in ("HIGH","CRITICAL"):
        return "FAILURE_PATTERN"
    if outcome_state == "ON_TRACK":
        return "SUCCESS_PATTERN"
    return "UNKNOWN"

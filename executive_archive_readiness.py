READINESS_VERSION = "EXECUTIVE_ARCHIVE_READINESS/v1"

def evaluate_archive_readiness(*, lifecycle_state, retention_state, lineage_status, confidence, authority_status):
    if authority_status=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if lineage_status=="UNKNOWN" or retention_state=="UNKNOWN":
        return "UNKNOWN"
    if lifecycle_state not in ("RETIRED","CLOSED","SUPERSEDED"):
        return "INCOMPLETE"
    if confidence < .50:
        return "DEGRADED"
    return "READY"

READINESS_VERSION = "EXECUTIVE_FOLLOWUP_READINESS/v1"

def evaluate_followup_readiness(*, evidence_state, lineage_status, confidence, followup_trigger, authority_status):
    if authority_status=="BLOCKED" or evidence_state=="BROKEN" or lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if evidence_state=="UNKNOWN" or lineage_status=="UNKNOWN" or followup_trigger=="UNKNOWN":
        return "UNKNOWN"
    if confidence < .5:
        return "DEGRADED"
    return "READY"

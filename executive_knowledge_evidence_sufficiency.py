EVIDENCE_SUFFICIENCY_VERSION = "EXECUTIVE_KNOWLEDGE_EVIDENCE_SUFFICIENCY/v1"

def evaluate_evidence_sufficiency(*, evidence_count, lineage_status, confidence):
    if lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if lineage_status=="UNKNOWN" or evidence_count is None or confidence is None:
        return "UNKNOWN"
    if int(evidence_count) <= 0:
        return "BLOCKED"
    if float(confidence) < .5:
        return "DEGRADED"
    return "SUFFICIENT"

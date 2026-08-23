CONFIDENCE_VERSION = "EXECUTIVE_DECISION_RECORD_CONFIDENCE/v1"

def calculate_decision_record_confidence(*, authority_state, consistency_state, evidence_state, lineage_status):
    if authority_state=="BLOCKED" or consistency_state=="BLOCKED" or evidence_state=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH"):
        return 0.0
    if "UNKNOWN" in (authority_state, consistency_state, evidence_state, lineage_status):
        return 0.0
    score=1.0
    if authority_state=="RESTRICTED": score*=.8
    if evidence_state=="DEGRADED": score*=.8
    return round(score,6)

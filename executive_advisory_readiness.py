READINESS_VERSION = "EXECUTIVE_ADVISORY_READINESS/v1"

def evaluate_advisory_readiness(*, synthesis_state, evidence_state, confidence, authority_status):
    if authority_status=="BLOCKED" or synthesis_state=="CONFLICTED" or evidence_state=="BLOCKED":
        return "BLOCKED"
    if synthesis_state in ("UNKNOWN","INSUFFICIENT") or evidence_state=="UNKNOWN":
        return "UNKNOWN"
    if confidence < .5:
        return "DEGRADED"
    return "READY"

READINESS_VERSION = "EXECUTIVE_ADOPTION_READINESS/v1"

def evaluate_adoption_readiness(*, precheck_state, rollback_readiness, risk_gate, authority_status, lineage_status):
    if authority_status=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH"):
        return "BLOCKED"
    if lineage_status=="UNKNOWN" or risk_gate=="UNKNOWN":
        return "UNKNOWN"
    if precheck_state=="FAIL" or rollback_readiness=="BLOCKED" or risk_gate=="BLOCKED":
        return "BLOCKED"
    if rollback_readiness=="INCOMPLETE":
        return "INCOMPLETE"
    if risk_gate=="DEGRADED":
        return "DEGRADED"
    return "READY"

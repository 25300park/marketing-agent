def evaluate_corrective_closure_readiness(*,decision_state,authority_state,consistency_state,lineage_status,evidence_state):
    if authority_state=="BLOCKED" or consistency_state=="BLOCKED" or lineage_status in ("BROKEN","MISMATCH") or evidence_state=="BLOCKED": return "BLOCKED"
    if "UNKNOWN" in (decision_state,authority_state,consistency_state,lineage_status,evidence_state): return "UNKNOWN"
    if decision_state=="DEFERRED": return "DEFERRED"
    if decision_state in ("APPROVED","REJECTED","SUPERSEDED") and authority_state=="VALID" and consistency_state=="VALID" and lineage_status=="VALID" and evidence_state=="VALIDATED": return "CLOSURE_READY"
    return "INCOMPLETE"

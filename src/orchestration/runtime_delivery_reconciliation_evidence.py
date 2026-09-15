def assess_closure_evidence(**groups):
    normalized={k:sorted(set(v or [])) for k,v in groups.items()}
    required=("execution_evidence_refs","verification_evidence_refs","provider_readback_evidence_refs","audit_evidence_refs","reconciliation_findings")
    complete=all(bool(normalized.get(k)) for k in required)
    return {**normalized,"evidence_complete":complete,"immutable":True}

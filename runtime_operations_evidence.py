def aggregate_runtime_operations_evidence(**groups):
    normalized={k:sorted(set(v or [])) for k,v in groups.items()}
    required=("runtime_evidence_refs","qa_evidence_refs","ceo_evidence_refs","publisher_evidence_refs","preparation_evidence_refs","authorization_evidence_refs","execution_evidence_refs","verification_evidence_refs","closure_evidence_refs","audit_event_refs")
    complete=all(bool(normalized.get(k)) for k in required)
    return {**normalized,"evidence_complete":complete,"immutable":True,"mutation_allowed":False}

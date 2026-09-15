def bind_runtime_evidence(evidence_refs):
    return {"evidence_refs":sorted(set(evidence_refs or [])),"evidence_required":True}

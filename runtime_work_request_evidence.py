def snapshot_evidence(evidence_refs):
    refs=sorted(set(evidence_refs or []))
    return {"evidence_refs":refs,"evidence_present":bool(refs),"immutable_snapshot":True}

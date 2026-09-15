def bind_output_evidence(refs):
    vals=sorted(set(refs or []))
    return {"output_evidence_refs":vals,"immutable":True}

def verify_execution_evidence(*,required_refs,observed_refs):
    req=set(required_refs or []); obs=set(observed_refs or [])
    ok=req.issubset(obs)
    return {"required_refs":sorted(req),"observed_refs":sorted(obs),"evidence_state":"VERIFIED" if ok else "MISMATCH","read_only":True}
